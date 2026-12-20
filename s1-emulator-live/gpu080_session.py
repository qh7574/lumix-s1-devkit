"""GPU080 live VM session with full Lumix S1 physical body QOM controls.

Drives the 10/10-verified GPU080 QEMU binary + TCG plugin natively (no sudo),
streams genuine 1600x1200 GPU-published Guest frames via QMP pmemsave, exposes
all decoded S1 body buttons/dials/switches via QOM, tracks NVMe blockstats and
Tier-1 safety diff alerts, and shuts down cleanly via QMP SHUTDOWN(host-qmp-quit).
"""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / "_scratch"
LIVE_ROOT = Path(__file__).resolve().parent / "runtime"
CASE_ROOT = LIVE_ROOT / "cases"
LOCK = SCRATCH / "s1-coordination/vm.lock"
GPU080_DIR = ROOT / "s1-emulator/bin"
QEMU_BIN = GPU080_DIR / "qemu-system-arm"
GPU_PLUGIN = GPU080_DIR / "s1_gpu_events.so"
SEED = SCRATCH / "boot-baseline-20261212-g3-task294-command05-v20/case-actual43-next01/nvme.raw"
NAND = SCRATCH / "qemu-rtos/nand/analysis-phy-full53-image-20261203-01/candidate.bin"
LOADER = SCRATCH / "s1_plain/00_loader1.bin"
UART_PEER = ROOT / "s1-emulator/runner/s1_uart2_command14_peer.py"
ALLOWLIST = ROOT / "s1-emulator/runner/stock_trace_allowlist.json"

CORE_PINS = {
    "qemu": (QEMU_BIN, "328374b255b212253cdf635ccdee843a4a2f5f08333996709e3d54f594bac74e"),
    "plugin": (GPU_PLUGIN, "220c8e8532b802bea58d2f7c990052029023721d700bff9a480b50518f8b853e"),
    "loader": (LOADER, "4913f493636ed435d185ca3e5bea7a49eec28195606c99845d38ec68d91ccc5b"),
    "nand": (NAND, "2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905"),
    "uart_peer": (UART_PEER, "0ec852661a1ab5abf3447811541d836974419a43fbe453db40e8f9b1a16a2cfd"),
}

MACHINE = (
    "s1-rtos,adc11-sample=936,spi-open-bus-mask=65,"
    "s1-center-key-released=on,s1-pcie-phy-status=1,"
    "s1-key-inputs-idle=on,s1-aux-detect-released=on,"
    "s1-input-gpio-7f08103c-bit4=0,s1-input-gpio-7f081c4c-bit4=1"
)

ENVIRONMENT = {
    "S1_NAND": "1",
    "S1_NAND_BOOT": "1",
    "S1_NAND_ALLOW_WRITE": "0",
    "S1_NAND_IMAGE": str(NAND),
    "S1_ERET_T": "1",
    "S1_BOOT_PHY_CAL_FIXTURE": "1",
    "S1_APU_BOOT_FIXTURE": "1",
    "S1_APU_RUNTIME_FIXTURE": "1",
    "S1_APU_OUTPUT_PRESENT_FIXTURE": "1",
    "S1_LOG_UNDEF": "1",
    "S1_PCIE_CFG_WINDOW": "1",
    "S1_PCIE": "1",
    "S1_EXPLORE_DMP": "1",
    "S1_EXPLORE_FIELDS": "1",
}

FRAME_WIDTH, FRAME_HEIGHT = 1600, 1200
FRAME_BYTES = FRAME_WIDTH * FRAME_HEIGHT * 4
UINT32_MAX = 0xFFFFFFFF

PUB_RE = re.compile(
    r"S1_GPU published batch=(\d+) pa=([0-9a-f]{8}) jobs=(\d+) "
    r"writes=(\d+) after=([0-9a-f]{64})"
)
FAULT_RE = re.compile(r"S1_GPU .*(?:poison|deny|denied|fault=[1-9])", re.IGNORECASE)
UNMODELED_RE = re.compile(r"S5_RTOS_UNMODELED cpu=\d+ (read|write) addr=(0x[0-9a-f]+)")
UNDEF_RE = re.compile(r"\[s1dbg\] UNDEF pc=([0-9a-f]+)")

# Complete Lumix S1 body button map decoded directly from stock V2.40 scanner
# (0x2e2830..0x2e3630 + 0xc3aab4 aligned key table).
# Format: key_id -> list of (path, property, press_value, release_value)
BODY_KEYS: dict[str, list[tuple[str, str, object, object]]] = {
    # Navigation & MENU/SET
    "enter": [("/machine", "s1-center-key-released", False, True)],
    "up": [("/machine", "s1-direction-adc2-sample", 0, 4095)],
    "left": [("/machine", "s1-direction-adc2-sample", 184, 4095)],
    "down": [("/machine", "s1-direction-adc2-sample", 387, 4095)],
    "right": [("/machine", "s1-direction-adc2-sample", 602, 4095)],
    # 2-stage Shutter & Top-plate keys
    "shutter_half": [("/machine", "s1-input-gpio-7f08103c-bit4", 1, 0)],
    "shutter_full": [
        ("/machine", "s1-input-gpio-7f08103c-bit4", 1, 0),
        ("/machine", "s1-input-gpio-7f081038-bit4", 0, UINT32_MAX),
    ],
    "rec": [("/machine", "s1-input-adc-b1-c1", 184, UINT32_MAX)],
    "wb": [("/machine", "s1-input-adc-b0-c3", 1023, UINT32_MAX)],
    "iso": [("/machine", "s1-input-adc-b0-c3", 0, UINT32_MAX)],
    "ev": [("/machine", "s1-input-gpio-7f08106c-bit4", 0, UINT32_MAX)],
    # Rear controls
    "q_menu": [("/machine", "s1-input-adc-b0-c5", 0, UINT32_MAX)],
    "back": [("/machine", "s1-input-adc-b0-c5", 1023, UINT32_MAX)],
    "disp": [("/machine", "s1-input-adc-b1-c6", 240, UINT32_MAX)],
    "delete": [("/machine", "s1-input-adc-b1-c6", 1023, UINT32_MAX)],
    "play": [("/machine", "s1-input-adc-b1-c0", 387, UINT32_MAX)],
    "lvf": [("/machine", "s1-input-adc-b1-c0", 0, UINT32_MAX)],
    "af_on": [("/machine", "s1-input-gpio-7f08040c-bit4", 0, UINT32_MAX)],
    "fn1": [("/machine", "s1-input-adc-b1-c3", 511, UINT32_MAX)],
    "fn2": [("/machine", "s1-input-adc-b1-c3", 0, UINT32_MAX)],
    "fn3": [("/machine", "s1-input-adc-b1-c1", 0, UINT32_MAX)],
    "fn4": [("/machine", "s1-input-adc-b1-c0", 184, UINT32_MAX)],
}

# Physical switches (latched states)
BODY_SWITCHES: dict[str, dict] = {
    # LOCK lever: unlocked (False) -> C4C.bit4 = 1; locked (True) -> C4C.bit4 = 0
    "lock": {"path": "/machine", "property": "s1-input-gpio-7f081c4c-bit4",
             "off": 1, "on": 0, "default": False},
    # Lens release button: normal (False) -> True; pressed (True) -> False
    "lens_release": {"path": "/machine/rtc-peer", "property": "lens-release-input-high",
                     "off": True, "on": False, "default": False},
}

# Physical dials (latched multi-position ADC states)
MODE_DIAL_POSITIONS: dict[str, tuple[int, int]] = {
    "ia": (417, 1023),
    "p": (184, 1023),
    "a": (0, 1023),
    "s": (1023, 0),
    "m": (1023, 184),
    "movie": (1023, 417),
    "c1": (1023, 615),
    "c2": (805, 1023),
}

DRIVE_DIAL_POSITIONS: dict[str, int] = {
    "single": 490,
    "burst": 672,
    "self": 156,
    "post_focus": 0,
}


class SessionState:
    IDLE = "idle"
    STARTING = "starting"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


def sha256(path: Path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save_json(path: Path, data) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)


class QMPClient:
    """Thread-safe QMP client that records SHUTDOWN events cleanly."""

    def __init__(self, sock: socket.socket):
        self.sock = sock
        sock.settimeout(5.0)
        self.stream = sock.makefile("rb")
        self.seq = 0
        self.events: list[dict] = []
        if "QMP" not in self._read():
            raise RuntimeError("invalid QMP greeting")
        self.cmd("qmp_capabilities")

    def _read(self) -> dict:
        raw = self.stream.readline(1024 * 1024)
        if not raw:
            raise ConnectionError("QMP disconnected")
        return json.loads(raw)

    def cmd(self, name: str, args=None):
        self.seq += 1
        msg = {"execute": name, "id": self.seq}
        if args is not None:
            msg["arguments"] = args
        self.sock.sendall(json.dumps(msg).encode() + b"\n")
        while True:
            reply = self._read()
            if "event" in reply:
                self.events.append(reply)
                self.events[:] = self.events[-64:]
            if reply.get("id") != self.seq:
                continue
            if "error" in reply:
                raise RuntimeError(str(reply["error"]))
            return reply["return"]

    def hmp(self, command_line: str) -> str:
        return self.cmd("human-monitor-command", {"command-line": command_line})

    def quit_gracefully(self) -> dict:
        """Send single QMP quit and capture SHUTDOWN(host-qmp-quit) or return."""
        info: dict = {"quit_sent": True, "qmp_return_received": False,
                      "qmp_shutdown_event": None, "qmp_acknowledged": False}
        self.seq += 1
        req_id = self.seq
        try:
            self.sock.sendall((json.dumps({"execute": "quit", "id": req_id}) + "\n").encode())
            self.sock.settimeout(2.0)
            for _ in range(16):
                msg = self._read()
                if msg.get("id") == req_id and "return" in msg:
                    info["qmp_return_received"] = True
                    break
                if msg.get("event") == "SHUTDOWN":
                    info["qmp_shutdown_event"] = msg
                    if (msg.get("data") or {}).get("reason") == "host-qmp-quit":
                        self.sock.settimeout(0.2)
        except Exception as err:
            info["close_note"] = f"{type(err).__name__}: {err}"
        reason = ((info["qmp_shutdown_event"] or {}).get("data") or {}).get("reason")
        info["qmp_acknowledged"] = bool(info["qmp_return_received"] or reason == "host-qmp-quit")
        return info

    def close(self) -> None:
        try:
            self.stream.close()
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


class GPU080LiveSession:
    """Single-owner live GPU080 VM controller for the skeuomorphic web console."""

    def __init__(self, *, max_seconds: int = 1800, nand_image: Path | None = None,
                 seed_disk: Path | None = None,
                 firmware_label: str = "Original Firmware · GPU080 (10/10 Baseline)"):
        self.case = "pending"
        self.output = CASE_ROOT / self.case
        self.max_seconds = max_seconds
        self.nand_image = Path(nand_image).resolve() if nand_image else NAND
        self.seed_disk = Path(seed_disk).resolve() if seed_disk else SEED
        self.firmware_label = firmware_label
        self.state = SessionState.IDLE
        self.started_at = None
        self.start_monotonic = None
        self.error = None
        self.last_input = None
        self.last_frame: dict = {}
        self.frame_count = 0
        self.changed_frames = 0
        self.first_frame_seconds = None
        self.png_bytes: bytes | None = None
        self.storage_stats: dict = {"rd_operations": 0, "rd_bytes": 0, "wr_operations": 0, "wr_bytes": 0}
        self.safety_alerts: list[str] = []
        self.switches = {k: v["default"] for k, v in BODY_SWITCHES.items()}
        self.dials = {"mode": "p", "drive": "single"}
        self.auto_setup_running = False
        self.command_lock = threading.RLock()
        self.input_lock = threading.Lock()
        self.input_state_lock = threading.Lock()
        self.input_generation = 0
        self.active_input_cancel: threading.Event | None = None
        self.lifecycle_pending = 0
        self.record_lock = threading.Lock()
        self.frame_lock = threading.Lock()
        self.worker_stop = threading.Event()
        self.worker: threading.Thread | None = None
        self.proc = self.qmp = self.peer = self.aux = None
        self.lock_fd = None
        self.logs = []
        self.receipts: list[dict] = []
        self.frame_times: list[float] = []
        self._qmp_broken = False
        self._allowlist = self._load_allowlist()

    @staticmethod
    def _load_allowlist() -> dict:
        if ALLOWLIST.is_file():
            data = json.loads(ALLOWLIST.read_text(encoding="utf-8"))
            return {
                "writes": set(data.get("unmodeled_write_addrs", [])),
                "reads": set(data.get("unmodeled_read_addrs", [])),
                "undefs": set(data.get("undef_pcs", [])),
            }
        return {"writes": set(), "reads": set(), "undefs": set()}

    def _record(self, kind: str, **fields) -> dict:
        with self.record_lock:
            row = dict(kind=kind, at=time.time(), monotonic=time.monotonic(), **fields)
            self.receipts.append(row)
            if len(self.receipts) > 1000:
                self.receipts = self.receipts[-600:]
            if self.output.is_dir():
                with (self.output / "events.jsonl").open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    def _acquire(self) -> None:
        LOCK.parent.mkdir(parents=True, exist_ok=True)
        self.lock_fd = os.open(LOCK, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(self.lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            res = subprocess.run(["ps", "-eo", "pid=,comm=,args="], capture_output=True, text=True, check=True)
            active = [ln for ln in res.stdout.splitlines() if re.search(r"^\s*\d+\s+qemu-system-", ln)]
            if active:
                raise RuntimeError("已有其他 QEMU 正在运行，请等待其结束：" + active[0].strip())
        except BaseException:
            os.close(self.lock_fd)
            self.lock_fd = None
            raise

    def _verify_inputs(self) -> dict:
        ids = {}
        for name, (path, expected) in CORE_PINS.items():
            if name == "nand" and self.nand_image != NAND:
                if not self.nand_image.is_file():
                    raise RuntimeError(f"自定义 NAND 不存在: {self.nand_image}")
                ids["nand"] = {"path": str(self.nand_image), "sha256": sha256(self.nand_image), "custom": True}
                continue
            if not path.is_file() or sha256(path) != expected:
                raise RuntimeError(f"关键输入校验失败: {name}")
            ids[name] = {"path": str(path), "sha256": expected}
        if not self.seed_disk.is_file():
            raise RuntimeError(f"缺少 NVMe 种子盘: {self.seed_disk}")
        ids["seed"] = {"path": str(self.seed_disk), "custom": self.seed_disk != SEED}
        return ids

    def _connect(self, path: Path, deadline: float) -> socket.socket:
        while time.monotonic() < deadline:
            sock = socket.socket(socket.AF_UNIX)
            try:
                sock.settimeout(2.0)
                sock.connect(str(path))
                return sock
            except OSError:
                sock.close()
                if self.proc and self.proc.poll() is not None:
                    raise RuntimeError(f"QEMU 启动期异常退出 ({self.proc.returncode})")
                time.sleep(0.05)
        raise TimeoutError(f"连接 QEMU 套接字超时: {path}")

    def start(self) -> dict:
        with self.command_lock:
            if self.state in (SessionState.STARTING, SessionState.RUNNING, SessionState.PAUSED, SessionState.STOPPING):
                return self.status()
            self.state = SessionState.STARTING
            self.worker_stop = threading.Event()
            self._qmp_broken = False
            self.error = None
            self.safety_alerts = []
            self.auto_setup_running = False
            self.switches = {k: v["default"] for k, v in BODY_SWITCHES.items()}
            self.dials = {"mode": "p", "drive": "single"}
            self.started_at = time.time()
            self.start_monotonic = time.monotonic()
            try:
                self._acquire()
                identities = self._verify_inputs()
                CASE_ROOT.mkdir(parents=True, exist_ok=True)
                numbers = [int(p.name[5:]) for p in CASE_ROOT.iterdir() if re.fullmatch(r"live-\d{3}", p.name)]
                self.case = f"live-{max(numbers, default=0) + 1:03d}"
                self.output = CASE_ROOT / self.case
                self.output.mkdir(exist_ok=False)
                self.last_frame, self.png_bytes, self.frame_count = {}, None, 0
                self.changed_frames, self.frame_times, self.first_frame_seconds = 0, [], None
                self.storage_stats = {"rd_operations": 0, "rd_bytes": 0, "wr_operations": 0, "wr_bytes": 0}
                self.receipts = []

                disk = self.output / "nvme.raw"
                subprocess.run(["cp", "--reflink=auto", "--sparse=always", "--", str(self.seed_disk), str(disk)],
                               check=True, timeout=60)
                disk.chmod(0o600)

                env = {k: v for k, v in os.environ.items() if not k.startswith("S1_")}
                env.update(ENVIRONMENT)
                env["S1_NAND_IMAGE"] = str(self.nand_image)

                vm = self.output / "vm"
                vm.mkdir()
                qmp_path, uart_path = vm / "qmp.sock", vm / "uart.sock"
                argv = [
                    str(QEMU_BIN), "-M", MACHINE, "-cpu", "cortex-a7",
                    "-smp", "4", "-m", "512M", "-display", "none", "-monitor", "none", "-S",
                    "-accel", "tcg,thread=single", "-no-user-config", "-nodefaults",
                    "-qmp", f"unix:{qmp_path},server=on,wait=off",
                    "-serial", "none", "-serial", "none",
                    "-chardev", f"socket,id=s1aux,path={uart_path},server=on,wait=off",
                    "-serial", "chardev:s1aux",
                    "-drive", f"file={disk},format=raw,if=none,id=s1strict",
                    "-device", "nvme,drive=s1strict,serial=s1-original-axi-24,bus=dw-pcie,addr=0,x-msi=on",
                    "-device", f"loader,file={LOADER},addr=0,force-raw=on",
                    "-plugin", str(GPU_PLUGIN),
                    "-d", "unimp", "-D", str(vm / "qemu-trace.log"),
                ]
                manifest = {
                    "schema": "s1-live-gpu080-v1", "case": self.case,
                    "owner_pid": os.getpid(), "created_at": self.started_at,
                    "firmware_label": self.firmware_label, "inputs": identities,
                    "argv": argv, "max_seconds": self.max_seconds,
                }
                save_json(self.output / "manifest.json", manifest)
                self.logs = [(vm / name).open("wb") for name in ("stdout.log", "stderr.log")]
                self.proc = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL,
                                             stdout=self.logs[0], stderr=self.logs[1])
                self.qmp = QMPClient(self._connect(qmp_path, time.monotonic() + 25))
                self.aux = self._connect(uart_path, time.monotonic() + 5)

                spec = importlib.util.spec_from_file_location("s1_live_uart_gpu080", UART_PEER)
                peer_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(peer_module)
                self.peer = peer_module.Command14Peer(self.aux, self.output)

                # Pre-instruction QOM setup matching 10/10 verified cold-boot baseline
                self._qom_set("/machine", "s1-input-gpio-7f081c4c-bit4", 1)
                self._qom_set("/machine", "s1-input-gpio-7f08103c-bit4", 0)
                self._qom_set("/machine/rtc-peer", "lens-release-input-high", True)
                self.release_inputs()
                self._command("cont")
                self.state = SessionState.RUNNING
                self.worker = threading.Thread(target=self._observe, name=f"live-{self.case}", daemon=True)
                self.worker.start()
                self._record("started", firmware=self.firmware_label)
                return self.status()
            except BaseException as error:
                self.error = f"{type(error).__name__}: {error}"
                self.state = SessionState.ERROR
                self._cleanup()
                raise

    def _command(self, name: str, args=None):
        if self.qmp is None or self._qmp_broken:
            raise RuntimeError("QMP 不可用")
        try:
            return self.qmp.cmd(name, args)
        except BaseException:
            self._qmp_broken = True
            raise

    def _qom_set(self, path: str, prop: str, value) -> None:
        args = {"path": path, "property": prop}
        self._command("qom-set", {**args, "value": value})
        actual = self._command("qom-get", args)
        if actual != value:
            raise RuntimeError(f"QOM 读回不匹配 {path}:{prop} ({actual!r} != {value!r})")

    def _cancel_input(self) -> None:
        with self.input_state_lock:
            self.input_generation += 1
            if self.active_input_cancel is not None:
                self.active_input_cancel.set()

    @contextlib.contextmanager
    def _lifecycle_command(self):
        with self.input_state_lock:
            self.lifecycle_pending += 1
        self._cancel_input()
        try:
            with self.command_lock:
                yield
        finally:
            with self.input_state_lock:
                self.lifecycle_pending -= 1

    def release_inputs(self) -> dict:
        self._cancel_input()
        with self.command_lock:
            if self.qmp is None:
                return {"released": False, "reason": "VM inactive"}
            # Release all momentary buttons (preserve latched switches & dials)
            seen = set()
            for entries in BODY_KEYS.values():
                for path, prop, _press, release in entries:
                    if (path, prop) in seen:
                        continue
                    seen.add((path, prop))
                    try:
                        self._qom_set(path, prop, release)
                    except Exception:
                        pass
            return {"released": True}

    def key(self, key_id: str, *, hold_ms: int = 450) -> dict:
        if key_id not in BODY_KEYS:
            raise ValueError(f"未知按键: {key_id}")
        if isinstance(hold_ms, bool) or not isinstance(hold_ms, int) or not 160 <= hold_ms <= 5000:
            raise ValueError("hold_ms 必须为 160..5000 的整数")
        with self.input_state_lock:
            gen = self.input_generation
        if not self.input_lock.acquire(blocking=False):
            raise RuntimeError("控制器忙，上一个按键尚未释放")
        try:
            if self.state != SessionState.RUNNING or self.error:
                raise RuntimeError("当前会话状态不可接收按键")
            with self.input_state_lock:
                if self.lifecycle_pending or self.input_generation != gen:
                    raise RuntimeError("按键已被取消")
                cancel_evt = threading.Event()
                self.active_input_cancel = cancel_evt
            entries = BODY_KEYS[key_id]
            self._record("input-request", key=key_id, hold_ms=hold_ms)
            t0 = time.monotonic()
            cancelled = False
            try:
                with self.command_lock:
                    if self.state != SessionState.RUNNING or self.error:
                        raise RuntimeError("当前会话状态不可接收按键")
                    for path, prop, press_val, _rel in entries:
                        self._qom_set(path, prop, press_val)
                cancelled = cancel_evt.wait(hold_ms / 1000.0)
            finally:
                with self.command_lock:
                    for path, prop, _press, rel_val in reversed(entries):
                        try:
                            if self.qmp is not None and not self._qmp_broken:
                                self._qom_set(path, prop, rel_val)
                        except Exception:
                            pass
                with self.input_state_lock:
                    if self.active_input_cancel is cancel_evt:
                        self.active_input_cancel = None
            measured = round((time.monotonic() - t0) * 1000.0, 1)
            self.last_input = {"key": key_id, "hold_ms": hold_ms, "measured_ms": measured,
                               "cancelled": cancelled, "at": time.time()}
            self._record("input-result", input=self.last_input)
            return self.last_input
        finally:
            self.input_lock.release()

    def set_switch(self, switch_id: str, on: bool) -> dict:
        if switch_id not in BODY_SWITCHES:
            raise ValueError(f"未知开关: {switch_id}")
        if not isinstance(on, bool):
            raise ValueError("开关值必须为布尔值")
        spec = BODY_SWITCHES[switch_id]
        with self.command_lock:
            if self.state not in (SessionState.RUNNING, SessionState.PAUSED) or self.error:
                raise RuntimeError("当前会话状态不可切换开关")
            val = spec["on"] if on else spec["off"]
            self._qom_set(spec["path"], spec["property"], val)
            self.switches[switch_id] = on
            self._record("input-level", property=f"switch:{switch_id}", value=on, qom_value=val)
            return {"switch": switch_id, "on": on, "switches": dict(self.switches)}

    def set_dial(self, dial_id: str, position: str) -> dict:
        with self.command_lock:
            if self.state not in (SessionState.RUNNING, SessionState.PAUSED) or self.error:
                raise RuntimeError("当前会话状态不可旋转拨盘")
            if dial_id == "mode":
                if position not in MODE_DIAL_POSITIONS:
                    raise ValueError(f"未知模式拨盘档位: {position}")
                p_val, s_val = MODE_DIAL_POSITIONS[position]
                self._qom_set("/machine", "s1-input-adc-b1-c2", p_val)
                self._qom_set("/machine", "s1-input-adc-b1-c5", s_val)
                self.dials["mode"] = position
            elif dial_id == "drive":
                if position not in DRIVE_DIAL_POSITIONS:
                    raise ValueError(f"未知驱动拨盘档位: {position}")
                self._qom_set("/machine", "s1-input-adc-b0-c1", DRIVE_DIAL_POSITIONS[position])
                self.dials["drive"] = position
            else:
                raise ValueError(f"未知拨盘: {dial_id}")
            self._record("input-level", property=f"dial:{dial_id}", value=position)
            return {"dial": dial_id, "position": position, "dials": dict(self.dials)}

    def auto_setup(self) -> dict:
        """Run non-blocking real QOM key sequence to pass first-time setup into Shooting HUD."""
        if self.state != SessionState.RUNNING or self.error:
            raise RuntimeError("请先启动 VM 并等待画面出现后再执行自动首次设置")
        if self.auto_setup_running:
            raise RuntimeError("自动首次设置正在进行中")
        self.auto_setup_running = True

        def _seq():
            steps = [
                ("enter", 900, 3.0),   # 确认时区弹窗
                ("right", 700, 2.5),   # 选择地区
                ("enter", 900, 3.5),   # 确认地区 -> 进入日期提示
                ("enter", 900, 3.0),   # 打开日期编辑
                ("up", 600, 1.8),      # 调整日期字段
                ("enter", 900, 3.0),   # 保存日期
                ("enter", 900, 3.0),   # 确认保存 -> 返回拍摄 HUD
            ]
            try:
                self._record("boot", note="开始自动首次设置序列（等待启动画面稳定后注入真实 QOM 按键）")
                wait_deadline = time.monotonic() + 35.0
                while time.monotonic() < wait_deadline:
                    if self.worker_stop.is_set() or self.state != SessionState.RUNNING:
                        return
                    if (self.last_frame.get("batch", 0) >= 15 and
                            self.storage_stats.get("rd_bytes", 0) > 0):
                        break
                    if self.worker_stop.wait(0.4):
                        return
                if self.worker_stop.wait(2.0):
                    return
                for k, hold, pause_s in steps:
                    if self.worker_stop.is_set() or self.state != SessionState.RUNNING:
                        return
                    self.key(k, hold_ms=hold)
                    if self.worker_stop.wait(pause_s):
                        return
                self._record("boot", note="自动首次设置按键序列完成")
            except Exception as err:
                self._record("exceptions", error=f"自动首次设置中断: {err}")
            finally:
                self.auto_setup_running = False

        threading.Thread(target=_seq, name=f"auto-setup-{self.case}", daemon=True).start()
        return {"started": True, "message": "已启动自动首次设置（约 25 秒进入拍摄主界面）"}

    def _capture_published_frame(self, batch: int, pa_hex: str, expected_sha: str) -> None:
        from PIL import Image
        if not self.command_lock.acquire(timeout=0.15):
            return
        try:
            if self.qmp is None or self._qmp_broken or self.state not in (SessionState.RUNNING, SessionState.PAUSED):
                return
            pa = int(pa_hex, 16)
            tmp_rgba = self.output / "live-readback.rgba"
            self.qmp.hmp(f'pmemsave {pa:#x} {FRAME_BYTES:#x} "{tmp_rgba}"')
            raw = tmp_rgba.read_bytes()
            tmp_rgba.unlink(missing_ok=True)
            if len(raw) != FRAME_BYTES:
                return
            actual_sha = hashlib.sha256(raw).hexdigest()
            sha_exact = (actual_sha == expected_sha)
        finally:
            self.command_lock.release()

        now = time.monotonic()
        img = Image.frombytes("RGBA", (FRAME_WIDTH, FRAME_HEIGHT), raw)
        buf = io.BytesIO()
        img.save(buf, format="PNG", compress_level=1)
        png_data = buf.getvalue()
        changed = actual_sha != self.last_frame.get("sha256")
        frame = {
            "seq": self.frame_count + 1, "batch": batch, "pa": f"0x{pa_hex}",
            "sha256": actual_sha, "device_sha256": expected_sha, "sha_exact": sha_exact,
            "published_at": time.time(), "received_monotonic": now,
            "bytes": FRAME_BYTES, "png": str(self.output / "latest.png"), "changed": changed,
        }
        if self.first_frame_seconds is None:
            self.first_frame_seconds = round(now - self.start_monotonic, 3)
        if changed:
            self.changed_frames += 1
        tmp_png = self.output / "latest.png.tmp"
        tmp_png.write_bytes(png_data)
        os.replace(tmp_png, self.output / "latest.png")
        with self.frame_lock:
            self.png_bytes, self.last_frame = png_data, frame
            self.frame_count += 1
            self.frame_times.append(now)
            self.frame_times = self.frame_times[-30:]
        self._record("frame", seq=frame["seq"], batch=batch, pa=frame["pa"], sha_exact=sha_exact)

    def _poll_storage_stats(self) -> None:
        if not self.command_lock.acquire(blocking=False):
            return
        try:
            if self.qmp is None or self._qmp_broken:
                return
            rows = self.qmp.cmd("query-blockstats")
            total = {"rd_operations": 0, "rd_bytes": 0, "wr_operations": 0, "wr_bytes": 0}
            for row in rows:
                st = row.get("stats", {})
                if row.get("device") == "s1strict" or row.get("qdev", "").endswith("nvme"):
                    self.storage_stats = {
                        "rd_operations": st.get("rd_operations", 0),
                        "rd_bytes": st.get("rd_bytes", 0),
                        "wr_operations": st.get("wr_operations", 0),
                        "wr_bytes": st.get("wr_bytes", 0),
                    }
                    return
                for k in total:
                    total[k] += st.get(k, 0)
            self.storage_stats = total
        except Exception:
            pass
        finally:
            self.command_lock.release()

    def _scan_safety_chunk(self, trace_chunk: str, stderr_chunk: str) -> None:
        for m in UNMODELED_RE.finditer(trace_chunk):
            op, addr = m.group(1), m.group(2)
            key = "writes" if op == "write" else "reads"
            if self._allowlist[key] and addr not in self._allowlist[key]:
                alert = f"NEW_UNMODELED_{op.upper()}:{addr}"
                if alert not in self.safety_alerts:
                    self.safety_alerts.append(alert)
                    self._record("exceptions", error=f"Tier-1 安全警告: {alert}")
        for line in stderr_chunk.splitlines():
            if "eret fix T" in line:
                alert = "ERET_FIX_T_TRIGGERED"
                if alert not in self.safety_alerts:
                    self.safety_alerts.append(alert)
                    self._record("exceptions", error=f"Tier-1 安全警告: {line.strip()}")
            elif "s1nand: PROGRAM" in line:
                alert = f"UNEXPECTED_NAND_PROGRAM:{line.strip()}"
                if alert not in self.safety_alerts:
                    self.safety_alerts.append(alert)
                    self._record("exceptions", error=f"Tier-1 安全警告: {alert}")
            else:
                m = UNDEF_RE.search(line)
                if m:
                    pc = "0x" + m.group(1)
                    if self._allowlist["undefs"] and pc not in self._allowlist["undefs"]:
                        alert = f"NEW_UNDEF_PC:{pc}"
                        if alert not in self.safety_alerts:
                            self.safety_alerts.append(alert)
                            self._record("exceptions", error=f"Tier-1 安全警告: {alert}")

    def _observe(self) -> None:
        trace_pos = 0
        stderr_pos = 0
        captured_batch = 0
        pending_pub: tuple[int, str, str] | None = None
        last_frame_grab = 0.0
        last_storage_poll = 0.0
        trace_path = self.output / "vm/qemu-trace.log"
        stderr_path = self.output / "vm/stderr.log"
        try:
            while not self.worker_stop.wait(0.03):
                if self.peer:
                    self.peer.pump()
                if self.proc.poll() is not None:
                    raise RuntimeError(f"QEMU 提前退出 (rc={self.proc.returncode})")
                now = time.monotonic()
                if now - self.start_monotonic > self.max_seconds:
                    self._record("deadline")
                    self.stop()
                    return
                t_chunk, e_chunk = "", ""
                if trace_path.is_file():
                    with trace_path.open("r", errors="replace") as f:
                        f.seek(trace_pos)
                        t_chunk = f.read(1024 * 1024)
                        trace_pos = f.tell()
                if stderr_path.is_file():
                    with stderr_path.open("r", errors="replace") as f:
                        f.seek(stderr_pos)
                        e_chunk = f.read(512 * 1024)
                        stderr_pos = f.tell()
                if t_chunk:
                    if FAULT_RE.search(t_chunk):
                        raise RuntimeError("GPU080 报告硬件/预算 fault，已安全停止")
                    pubs = list(PUB_RE.finditer(t_chunk))
                    if pubs:
                        cand = next((p for p in reversed(pubs) if p.group(2) in ("88cbe800", "89411800")), None)
                        if cand:
                            pending_pub = (int(cand.group(1)), cand.group(2), cand.group(5))
                if pending_pub and pending_pub[0] > captured_batch and (now - last_frame_grab) >= 0.18:
                    b_id, pa_hex, sha_hex = pending_pub
                    captured_batch = b_id
                    last_frame_grab = now
                    self._capture_published_frame(b_id, pa_hex, sha_hex)
                if t_chunk or e_chunk:
                    self._scan_safety_chunk(t_chunk, e_chunk)
                if now - last_storage_poll >= 2.0:
                    last_storage_poll = now
                    self._poll_storage_stats()
        except Exception as error:
            if not self.worker_stop.is_set():
                self.error = f"{type(error).__name__}: {error}"
                self._record("fault", error=self.error)
                self.stop(fault=True)

    def pause(self) -> dict:
        with self._lifecycle_command():
            if self.state != SessionState.RUNNING:
                raise RuntimeError("VM 未在运行")
            self.release_inputs()
            self._command("stop")
            st = self._command("query-status")
            if st.get("running"):
                raise RuntimeError("QEMU 未进入暂停态")
            self.state = SessionState.PAUSED
            self._record("pause", qmp=st)
            return self.status()

    def resume(self) -> dict:
        with self.command_lock:
            if self.state != SessionState.PAUSED or self.error:
                raise RuntimeError("VM 无法恢复运行")
            self.release_inputs()
            self._command("cont")
            st = self._command("query-status")
            if not st.get("running"):
                raise RuntimeError("QEMU 未恢复运行")
            self.state = SessionState.RUNNING
            self._record("resume", qmp=st)
            return self.status()

    def screenshot(self) -> dict:
        with self.frame_lock:
            if self.png_bytes is None:
                raise RuntimeError("尚未收到 Guest 画面")
            data, frame = self.png_bytes, dict(self.last_frame)
        dest = self.output / f"screenshot-{time.time_ns()}.png"
        dest.write_bytes(data)
        save_json(dest.with_suffix(".json"), frame)
        return dict(frame, screenshot=str(dest))

    def _cleanup(self) -> None:
        self.worker_stop.set()
        quit_info = None
        if self.qmp:
            try:
                self.release_inputs()
            except Exception:
                pass
            try:
                st = self.qmp.cmd("query-status")
                if st.get("running"):
                    self.qmp.cmd("stop")
                    time.sleep(0.05)
            except Exception:
                pass
            try:
                quit_info = self.qmp.quit_gracefully()
            except Exception:
                pass
            self.qmp.close()
            self.qmp = None
        if self.proc:
            try:
                rc = self.proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                rc = self.proc.wait(timeout=5.0)
            if self.output.is_dir():
                save_json(self.output / "exit-receipt.json", {"returncode": rc, "qmp": quit_info})
            self.proc = None
        if self.aux:
            try:
                self.aux.close()
            except Exception:
                pass
            self.aux = None
        for stream in self.logs:
            try:
                stream.close()
            except Exception:
                pass
        self.logs = []
        if self.lock_fd is not None:
            try:
                os.close(self.lock_fd)
            except Exception:
                pass
            self.lock_fd = None

    def stop(self, *, fault: bool = False) -> dict:
        with self._lifecycle_command():
            if self.state in (SessionState.IDLE, SessionState.STOPPED):
                return self.status()
            self.state = SessionState.STOPPING
            self.worker_stop.set()
            worker = self.worker
            self.worker = None
            if worker and worker is not threading.current_thread():
                worker.join(timeout=3.0)
            self._cleanup()
            self.state = SessionState.ERROR if fault or self.error else SessionState.STOPPED
            self._record("stopped", fault=fault)
            return self.status()

    def close(self) -> dict:
        return self.stop()

    def status(self) -> dict:
        with self.frame_lock:
            frame = dict(self.last_frame)
            count = self.frame_count
            times = list(self.frame_times)
        age_ms = None
        if frame.get("received_monotonic") is not None:
            age_ms = round((time.monotonic() - frame["received_monotonic"]) * 1000.0, 1)
        fps = 0.0
        if len(times) >= 2 and times[-1] > times[0]:
            fps = round((len(times) - 1) / (times[-1] - times[0]), 2)
        return {
            "case": self.case,
            "state": self.state,
            "error": self.error,
            "frame": frame if frame else None,
            "frame_count": count,
            "changed_frames": self.changed_frames,
            "frame_age_ms": age_ms,
            "fps": fps,
            "first_frame_seconds": self.first_frame_seconds,
            "last_input": self.last_input,
            "switches": dict(self.switches),
            "dials": dict(self.dials),
            "storage_stats": dict(self.storage_stats),
            "safety_alerts": list(self.safety_alerts),
            "auto_setup_running": self.auto_setup_running,
            "backend": "gpu080",
            "supported_keys": sorted(BODY_KEYS.keys()),
            "supported_switches": sorted(BODY_SWITCHES.keys()),
            "supported_dials": {"mode": list(MODE_DIAL_POSITIONS.keys()),
                                "drive": list(DRIVE_DIAL_POSITIONS.keys())},
        }
