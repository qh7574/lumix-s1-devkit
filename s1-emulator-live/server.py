"""Loopback-only HTTP UI for the live S1 session."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

_LIVE_DIR = str(Path(__file__).resolve().parent)
if _LIVE_DIR not in sys.path:
    sys.path.insert(0, _LIVE_DIR)

from gpu080_session import BODY_KEYS, BODY_SWITCHES, GPU080LiveSession
from session import LiveSession
from ui_runtime import BUILD, UISession

HTML_PATH = Path(__file__).with_name('web.html')
HTML = HTML_PATH.read_text(encoding='utf-8')

LOG_KINDS = {
    'started': ('boot', '会话启动（GPU080 原生冷启动）'),
    'boot': ('boot', '引导/自动化事件'),
    'deadline': ('boot', '达到会话运行时限'),
    'stopped': ('boot', '会话已停止'),
    'frame': ('gpu', '收到校验通过的 Guest 帧'),
    'pause': ('ipc', '暂停已确认'),
    'resume': ('ipc', '继续运行已确认'),
    'fault': ('exceptions', '会话故障'),
    'exceptions': ('exceptions', '安全/异常警告'),
    'cleanup-unconfirmed': ('exceptions', '清理未确认'),
    'owned-process-fallback': ('exceptions', '正在回收本会话进程'),
    'input-level': ('input', '开关/拨盘状态已读回'),
    'input-state': ('input', '输入状态采样'),
    'input-request': ('input', '按键触发'),
    'input-result': ('input', '按键释放完成'),
}


def web_status(server):
    """Bounded summaries from the current session, never raw transport payloads."""
    session = server.session
    state = session.status()
    logs = {name: [] for name in ('uart', 'boot', 'gpu', 'ipc', 'exceptions', 'input')}
    lock = getattr(session, 'record_lock', None)
    if lock is not None:
        with lock:
            rows = session.receipts[-360:]
        if session.case != state.get('case'):
            rows = []
        for row in rows:
            match = LOG_KINDS.get(row.get('kind'))
            if not match:
                continue
            channel, message = match
            if channel == 'gpu':
                message += f" · seq={row.get('seq', '—')}, batch={row.get('batch', '—')}, pa={row.get('pa', '—')}"
            elif channel == 'boot' and row.get('note'):
                message += f" · {row['note']}"
            elif channel == 'input' and row['kind'] == 'input-request':
                message += f" · {row.get('key', '—')} ({row.get('hold_ms', '—')} ms)"
            elif channel == 'input' and row['kind'] == 'input-level':
                message += f" · {row.get('property', '—')} = {row.get('value', '—')}"
            elif channel == 'exceptions' and row.get('error'):
                message += ' · ' + str(row['error'])[:180]
            logs[channel].append(dict(at=row['at'], text=message))
    if state.get('error') and not logs['exceptions']:
        logs['exceptions'].append(dict(at=time.time(), text=str(state['error'])[:180]))
    peer = getattr(session, 'peer', None)
    if peer is not None:
        records = getattr(peer, 'records', None)
        if isinstance(records, list):
            with server.uart_lock:
                point = (state.get('case'), len(records))
                if point != server.uart_point:
                    server.uart_point, server.uart_time = point, time.time()
    with server.uart_lock:
        if server.uart_point and server.uart_point[0] == state.get('case'):
            logs['uart'].append(dict(at=server.uart_time,
                text=f'已记录 {server.uart_point[1]} 条测试回复（累计计数，不含原始内容）'))
    output = getattr(session, 'output', None)
    disk = bool(isinstance(output, Path) and output.name == state.get('case') and
                state['case'] != 'pending' and (output / 'nvme.raw').is_file())
    state['web'] = dict(profile=server.firmware_profile, storage=disk,
                        logs={name: items[-40:] for name, items in logs.items()})
    return state


KEYS = frozenset(BODY_KEYS.keys())
MAX_BODY_BYTES = 4096


class Handler(BaseHTTPRequestHandler):
    server_version = "S1Live/1"

    @property
    def session(self):
        return self.server.session

    def log_message(self, format, *args):
        return

    def _send(self, status, body, content_type="application/json", *, attachment=None):
        raw = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if attachment:
            self.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
        self.end_headers()
        self.wfile.write(raw)

    def _error(self, status, message):
        return self._send(status, json.dumps({"error": message}, ensure_ascii=False))

    def _trusted(self, *, mutation=False):
        """Check socket peer, DNS-rebinding Host, and browser origin separately."""
        peer = ipaddress.ip_address(self.client_address[0])
        hosts = {f"127.0.0.1:{self.server.server_port}",
                 f"localhost:{self.server.server_port}", f"[::1]:{self.server.server_port}"}
        host_values = self.headers.get_all('Host', [])
        if not peer.is_loopback or len(host_values) != 1 or host_values[0] not in hosts:
            self._error(403, "仅接受 loopback Host 和本机连接")
            return False
        if self.headers.get('Sec-Fetch-Site') not in (None, 'none', 'same-origin'):
            self._error(403, "禁止跨站请求")
            return False
        origins = self.headers.get_all('Origin', [])
        expected = 'http://' + host_values[0]
        if (mutation and len(origins) != 1) or (origins and origins != [expected]):
            self._error(403, "请求 Origin 必须与本页完全同源")
            return False
        if not self.path.startswith('/') or self.path.startswith('//'):
            self._error(400, "请求路径无效")
            return False
        return True

    def _json(self):
        if self.headers.get('Transfer-Encoding') is not None:
            raise ValueError("不接受 Transfer-Encoding")
        lengths = self.headers.get_all('Content-Length', [])
        if len(lengths) > 1:
            raise ValueError("重复 Content-Length")
        text = lengths[0] if lengths else '0'
        if not text.isascii() or not text.isdecimal():
            raise ValueError("无效 Content-Length")
        length = int(text)
        if length > MAX_BODY_BYTES:
            raise ValueError("请求过大")
        if self.headers.get_content_type() != 'application/json':
            raise ValueError("仅接受 application/json")
        raw = self.rfile.read(length) if length else b"{}"
        value = json.loads(raw)
        if not isinstance(value, dict):
            raise ValueError("请求必须为 JSON 对象")
        return value

    def do_GET(self):
        if not self._trusted():
            return
        url = urlsplit(self.path)
        path = url.path
        if path == "/":
            return self._send(200, HTML, "text/html; charset=utf-8")
        if path == "/api/status":
            return self._send(200, json.dumps(web_status(self.server), ensure_ascii=False))
        if path == "/api/frame":
            state = self.session.status()
            try:
                requested = parse_qs(url.query, max_num_fields=8).get('case')
            except ValueError:
                return self._error(400, "无效的画面查询")
            if requested and requested != [state.get('case')]:
                return self._error(404, "该会话的画面不再可用")
            frame = state.get("frame") or {}
            png = Path(frame.get("png", ""))
            try:
                if not png.is_file():
                    return self._error(404, "尚未有真实 Guest 发布表面")
                raw = png.read_bytes()
            except OSError:
                return self._error(404, "Guest 帧已不可读取")
            return self._send(200, raw, "image/png")
        if path == "/api/screenshot":
            saved = self.server.screenshot
            if not saved:
                return self._error(404, "尚未有可下载的截图")
            try:
                raw = saved.read_bytes()
            except OSError:
                return self._error(404, "截图已不可读取")
            return self._send(200, raw, "image/png", attachment=saved.name)
        return self._error(404, "not found")

    def do_POST(self):
        if not self._trusted(mutation=True):
            return
        if self.server.closing:
            return self._error(409, 'Web 服务正在关闭')
        try:
            body = self._json()
            path = urlsplit(self.path).path
            actions = {'/api/start': 'start', '/api/pause': 'pause', '/api/resume': 'resume',
                       '/api/stop': 'stop', '/api/screenshot': 'screenshot', '/api/release': 'release_inputs',
                       '/api/restart': 'restart'}
            if path == '/api/key':
                if (set(body) not in ({'key'}, {'key', 'hold_ms'}) or
                        not isinstance(body['key'], str) or body['key'] not in KEYS):
                    raise ValueError('无效按键请求')
                hold_ms = body.get('hold_ms', 450)
                if isinstance(hold_ms, bool) or not isinstance(hold_ms, int) or not 160 <= hold_ms <= 5000:
                    raise ValueError('hold_ms 必须为 160..5000 的整数')
                status = self.session.status()
                if status.get('state') != 'running' or status.get('error'):
                    return self._error(409, '当前会话状态禁止输入')
                if not self.server.key_lock.acquire(blocking=False):
                    return self._error(409, '上一个按键尚未完成')
                try:
                    result = self.session.key(body['key'], hold_ms=hold_ms)
                finally:
                    self.server.key_lock.release()
            elif path == '/api/switch':
                if (set(body) != {'switch', 'on'} or not isinstance(body['switch'], str) or
                        body['switch'] not in BODY_SWITCHES or not isinstance(body['on'], bool)):
                    raise ValueError('无效开关请求')
                if not hasattr(self.session, 'set_switch'):
                    return self._error(400, '当前后端不支持拨杆开关')
                result = self.session.set_switch(body['switch'], body['on'])
            elif path == '/api/dial':
                if (set(body) != {'dial', 'position'} or not isinstance(body['dial'], str) or
                        not isinstance(body['position'], str)):
                    raise ValueError('无效拨盘请求')
                if not hasattr(self.session, 'set_dial'):
                    return self._error(400, '当前后端不支持拨盘控制')
                result = self.session.set_dial(body['dial'], body['position'])
            elif path == '/api/auto-setup':
                if body:
                    raise ValueError('此操作不接受额外参数')
                if not hasattr(self.session, 'auto_setup'):
                    return self._error(400, '当前后端不支持自动首次设置')
                result = self.session.auto_setup()
            elif path in actions:
                if body:
                    raise ValueError('此操作不接受额外参数')
                action = actions[path]
                if action == 'release_inputs':
                    result = self.session.release_inputs()
                else:
                    if not self.server.action_lock.acquire(blocking=False):
                        return self._error(409, '上一个会话操作尚未完成')
                    try:
                        if self.server.closing:
                            return self._error(409, 'Web 服务正在关闭')
                        if action == 'restart':
                            state = self.session.status().get('state')
                            if state not in ('running', 'paused', 'stopped', 'error'):
                                return self._error(409, '当前会话状态不能重启')
                            self.session.stop()
                            result = self.session.start()
                        else:
                            result = getattr(self.session, action)()
                        if action == 'screenshot':
                            saved = Path(result['screenshot'])
                            if (re.fullmatch(r'screenshot-[0-9]+[.]png', saved.name)
                                    and saved.parent == getattr(self.session, 'output', None)):
                                self.server.screenshot = saved
                    finally:
                        self.server.action_lock.release()
            else:
                return self._error(404, 'not found')
            return self._send(200, json.dumps(result, ensure_ascii=False, default=str))
        except (ValueError, UnicodeError) as error:
            return self._error(400, str(error))
        except Exception as error:
            return self._error(409, str(error))


def create_server(host, port, session):
    """Construct without starting a VM; public interfaces are never accepted."""
    if host == 'localhost':
        host = '127.0.0.1'
    try:
        address = ipaddress.ip_address(host)
    except ValueError as error:
        raise ValueError('host 必须为 loopback IP 或 localhost') from error
    if not address.is_loopback:
        raise ValueError('host 必须为 loopback IP 或 localhost')
    # Keep the Host allowlist and bind address in agreement.
    if str(address) not in ('127.0.0.1', '::1'):
        raise ValueError('仅支持 127.0.0.1、::1 或 localhost')
    family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
    server_type = type('LoopbackServer', (ThreadingHTTPServer,), {'address_family': family, 'daemon_threads': True})
    server = server_type((str(address), port), Handler)
    server.session = session
    server.key_lock = threading.Lock()
    server.action_lock = threading.Lock()
    server.closing = False
    server.screenshot = None
    server.uart_lock = threading.Lock()
    server.uart_point = None
    server.uart_time = None
    server.firmware_profile = 'Original Firmware'
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="S1 拟物风格实时 Web 控制台（默认 GPU080 全按键后端）")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8761)
    parser.add_argument("--nand", type=Path, default=None,
                        help="可选自定义 NAND 镜像路径（用于非原厂固件实时交互调试）")
    parser.add_argument("--seed", type=Path, default=None,
                        help="可选自定义 FAT32 NVMe 种子盘镜像（用于 Stage-1/Stage-2 卡引导调试）")
    parser.add_argument("--stage2", action="store_true",
                        help="一键加载已构建的 Stage-1 NAND + Stage-2 动态 Hook 与 .s1p 卡插件盘")
    parser.add_argument("--legacy-build", "--build-dir", dest="legacy_build", type=Path, default=None,
                        help="回退使用旧 _scratch/s1-live/build-NNN 后端")
    parser.add_argument("--max-seconds", type=int, default=1800,
                        help="单轮会话最长运行秒数（默认 1800 秒）")
    args = parser.parse_args(argv)
    if args.stage2:
        root = Path(__file__).resolve().parents[1]
        if args.nand is None:
            safe_nand = root / "_scratch/s1-updater-proto/candidate_stage1_safe.bin"
            args.nand = safe_nand if safe_nand.is_file() else (root / "_scratch/s1-stage1-proto/candidate_stage1.bin")
        if args.seed is None:
            safe_seed = root / "_scratch/s1-updater-proto/nvme_stage2_backup.raw"
            args.seed = safe_seed if safe_seed.is_file() else (root / "_scratch/s1-stage2-proto/nvme_stage2.raw")
    try:
        # Validate the bind address before constructing the session.
        server = create_server(args.host, args.port, None)
    except (ValueError, OSError, OverflowError) as error:
        parser.error(str(error))
    if args.legacy_build is not None:
        if args.legacy_build.resolve() == BUILD.resolve():
            session = UISession()
            server.firmware_profile = 'Original Firmware · build-016（旧兼容）'
        else:
            session = LiveSession(build_dir=args.legacy_build)
            server.firmware_profile = 'Original Firmware · 旧 CLI 本地构建'
    else:
        if args.stage2:
            label = 'Stage-1 Card Boot + Stage-2 Hook & .s1p Plugins (GPU080)'
        elif args.nand:
            label = f'Custom NAND · {args.nand.name} (GPU080)'
        else:
            label = 'Original Firmware · GPU080 (10/10 Baseline)'
        session = GPU080LiveSession(max_seconds=args.max_seconds, nand_image=args.nand,
                                    seed_disk=args.seed, firmware_label=label)
        server.firmware_profile = label
    server.session = session
    authority = f'[{args.host}]' if ':' in args.host else args.host
    print(f"S1 live Web: http://{authority}:{server.server_port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.closing = True
        server.server_close()
        with server.action_lock:
            if session.status().get('state') != 'idle':
                session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
