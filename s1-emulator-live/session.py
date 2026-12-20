"""One owned stock-firmware VM, QOM inputs and verified latest-frame reader.

The GPU export copies a successfully published Guest surface into a seqlock
mailbox in host memory. This controller never writes Guest memory or uses GDB.
"""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import importlib.util
import io
import json
import mmap
import os
from pathlib import Path
import re
import signal
import socket
import struct
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / '_scratch'
LIVE_ROOT = SCRATCH / 's1-live'
CASE_ROOT = LIVE_ROOT / 'cases'
LOCK = SCRATCH / 's1-coordination/vm.lock'
BUILD = LIVE_ROOT / 'build-001'
FROZEN = SCRATCH / 's1-explore/device-build-001/gpu-051'
SEED = SCRATCH / 'boot-baseline-20261212-g3-task294-command05-v20/case-actual43-next01/nvme.raw'
NAND = SCRATCH / 'qemu-rtos/nand/analysis-phy-full53-image-20261203-01/candidate.bin'
LOADER = SCRATCH / 's1_plain/00_loader1.bin'
UART_PEER = SCRATCH / 'qemu_harness/s1_uart2_command14_peer.py'
PINS = {
    'seed': (SEED, 'ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b'),
    'nand': (NAND, '2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905'),
    'loader': (LOADER, '4913f493636ed435d185ca3e5bea7a49eec28195606c99845d38ec68d91ccc5b'),
    'plugin': (FROZEN / 's1_gpu_events.so', '220c8e8532b802bea58d2f7c990052029023721d700bff9a480b50518f8b853e'),
    'uart_peer': (UART_PEER, '0ec852661a1ab5abf3447811541d836974419a43fbe453db40e8f9b1a16a2cfd'),
}
FRAME_WIDTH, FRAME_HEIGHT, HEADER_BYTES = 1600, 1200, 256
FRAME_BYTES = FRAME_WIDTH * FRAME_HEIGHT * 4
MAILBOX_BYTES = HEADER_BYTES + FRAME_BYTES
MACHINE = ('s1-rtos,adc11-sample=936,spi-open-bus-mask=65,'
           's1-center-key-released=on,s1-pcie-phy-status=1,'
           's1-key-inputs-idle=on,s1-aux-detect-released=on')
ENVIRONMENT = {
    'S1_NAND': '1', 'S1_NAND_BOOT': '1', 'S1_NAND_ALLOW_WRITE': '0',
    'S1_NAND_IMAGE': str(NAND), 'S1_ERET_T': '1', 'S1_BOOT_PHY_CAL_FIXTURE': '1',
    'S1_APU_BOOT_FIXTURE': '1', 'S1_APU_RUNTIME_FIXTURE': '1',
    'S1_APU_OUTPUT_PRESENT_FIXTURE': '1', 'S1_LOG_UNDEF': '1',
    'S1_PCIE_CFG_WINDOW': '1', 'S1_PCIE': '1',
    'S1_EXPLORE_DMP': '1', 'S1_EXPLORE_FIELDS': '1',
}
# Candidate mapping, calibrated against original ADC consumption in live cases.
ADC_LEVELS = {'up': 0, 'left': 184, 'down': 387, 'right': 602}


class SessionState:
    IDLE = 'idle'
    STARTING = 'starting'
    RUNNING = 'running'
    PAUSED = 'paused'
    STOPPING = 'stopping'
    STOPPED = 'stopped'
    ERROR = 'error'


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save_json(path, data):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    os.replace(temp, path)


class QMP:
    def __init__(self, sock):
        self.sock = sock
        sock.settimeout(3)
        self.stream = sock.makefile('rb')
        self.seq = 0
        self.events = []
        if 'QMP' not in self._read():
            raise RuntimeError('invalid QMP greeting')
        self.cmd('qmp_capabilities')

    def _read(self):
        raw = self.stream.readline(1024 * 1024)
        if not raw:
            raise ConnectionError('QMP disconnected')
        return json.loads(raw)

    def cmd(self, name, args=None):
        self.seq += 1
        msg = {'execute': name, 'id': self.seq}
        if args is not None:
            msg['arguments'] = args
        self.sock.sendall(json.dumps(msg).encode() + b'\n')
        while True:
            reply = self._read()
            if 'event' in reply:
                self.events.append(reply)
                self.events[:] = self.events[-64:]
            if reply.get('id') != self.seq:
                continue
            if 'error' in reply:
                raise RuntimeError(str(reply['error']))
            return reply['return']

    def close(self):
        self.stream.close()
        self.sock.close()


def mailbox_frame(mailbox, last_seq=0):
    """Bounded stable read; reject unknown ABI, torn pixels and wrong digest."""
    seq = struct.unpack_from('<Q', mailbox, 48)[0]
    if seq == 0 or seq == last_seq or seq & 1:
        return None
    header = bytes(mailbox[:HEADER_BYTES])
    if header[:8] != b'S1LIVE01':
        raise ValueError('unknown frame mailbox magic')
    version, size, width, height, stride, fmt = struct.unpack_from('<6I', header, 8)
    if (version, size, width, height, stride, fmt) != (1, 256, 1600, 1200, 6400, 1):
        raise ValueError('unknown frame layout')
    pa, batch, seq_header, length, monotonic_ns = struct.unpack_from('<5Q', header, 32)
    if length != FRAME_BYTES or seq_header != seq or pa % 4 or batch == 0:
        raise ValueError('invalid frame identity')
    raw = bytes(mailbox[HEADER_BYTES:MAILBOX_BYTES])
    if seq != struct.unpack_from('<Q', mailbox, 48)[0]:
        return None
    expected = header[72:136].decode('ascii')
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError('published frame SHA mismatch')
    return dict(seq=seq, batch=batch, pa=hex(pa), sha256=actual,
                producer_monotonic_ns=monotonic_ns, raw=raw)


class LiveSession:
    def __init__(self, case=None, *, max_seconds=600, build_dir=BUILD):
        if case is not None and not re.fullmatch(r'live-\d{3}', case):
            raise ValueError('case must be live-NNN')
        if not 10 <= max_seconds <= 1800:
            raise ValueError('session deadline must be 10..1800 seconds')
        self.case = case or 'pending'
        self.output = CASE_ROOT / self.case
        self.max_seconds = max_seconds
        self.build_dir = Path(build_dir).resolve()
        self.input_trace = None
        self.state = SessionState.IDLE
        self.started_at = None
        self.start_monotonic = None
        self.error = None
        self.last_input = None
        self.last_frame = {}
        self.frame_count = 0
        self.changed_frames = 0
        self.first_frame_seconds = None
        self.png_bytes = None
        self.command_lock = threading.RLock()
        self.input_state_lock = threading.Lock()
        self.input_generation = 0
        self.active_input_cancel = None
        self.lifecycle_pending = 0
        self.record_lock = threading.Lock()
        self.frame_lock = threading.Lock()
        self.worker_stop = threading.Event()
        self.worker = None
        self.proc = self.qmp = self.peer = self.aux = self.mailbox = None
        self.lock_fd = None
        self.logs = []
        self.receipts = []
        self.frame_times = []
        self._requested_case = case
        self._qmp_broken = False

    def _record(self, kind, **fields):
        with self.record_lock:
            row = dict(kind=kind, at=time.time(), monotonic=time.monotonic(), **fields)
            self.receipts.append(row)
            if self.output.is_dir():
                with (self.output / 'events.jsonl').open('a') as stream:
                    stream.write(json.dumps(row, ensure_ascii=False) + '\n')
        return row

    def _acquire(self):
        self.lock_fd = os.open(LOCK, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(self.lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            # A stale owner does not authorize controlling an unrelated process.
            result = subprocess.run(['ps', '-eo', 'pid=,comm=,args='], capture_output=True, text=True, check=True)
            active = [line for line in result.stdout.splitlines()
                      if re.search(r'^\s*\d+\s+qemu-system-', line)]
            if active:
                raise RuntimeError('发现其他 QEMU，保留现场并让 Agent A 优先: ' + '\n'.join(active))
        except BaseException:
            os.close(self.lock_fd)
            self.lock_fd = None
            raise

    def _inputs(self):
        identities = {}
        for label, (path, expected) in PINS.items():
            if not path.resolve().is_relative_to(ROOT) or sha256(path) != expected:
                raise RuntimeError('input mismatch: ' + label)
            identities[label] = dict(path=str(path), sha256=expected)
        if not self.build_dir.is_relative_to(LIVE_ROOT):
            raise RuntimeError('B build must be below _scratch/s1-live')
        receipt_path = self.build_dir / 'build.json'
        receipt = json.loads(receipt_path.read_text())
        binary = self.build_dir / 'qemu-system-arm'
        actual = sha256(binary)
        if receipt.get('sha256') != actual:
            raise RuntimeError('B display build mismatch')
        identities['qemu'] = dict(path=str(binary), sha256=actual)
        identities['build'] = dict(path=str(receipt_path), sha256=sha256(receipt_path),
                                   variant=receipt.get('variant'))
        self.input_trace = receipt.get('input_trace')
        if self.input_trace is not None:
            trace = self.input_trace
            identities['frozen_plugin'] = identities['plugin']
            plugin = self.build_dir / 's1_gpu_events.so'
            if (receipt.get('variant') != 'GPU051-live-input-002' or
                    trace.get('guest_writes') is not False or
                    trace.get('events') != {'100': '0x002e35e4', '101': '0x002e1b1a', '102': '0x0049be76'} or
                    Path(trace.get('plugin', '')).resolve() != plugin or
                    sha256(plugin) != trace.get('plugin_sha256')):
                raise RuntimeError('B input trace build mismatch')
            identities['plugin'] = dict(path=str(plugin), sha256=trace['plugin_sha256'])
        elif receipt.get('variant') != 'GPU051-live-display-001':
            raise RuntimeError('unknown B display build variant')
        return identities

    def _connect(self, path, deadline):
        while time.monotonic() < deadline:
            sock = socket.socket(socket.AF_UNIX)
            try:
                sock.settimeout(1)
                sock.connect(str(path))
                return sock
            except OSError:
                sock.close()
                if self.proc.poll() is not None:
                    raise RuntimeError(f'QEMU exited during startup ({self.proc.returncode})')
                time.sleep(.05)
        raise TimeoutError('QEMU private socket deadline: ' + str(path))

    def start(self):
        with self.command_lock:
            if self.state in ('starting', 'running', 'paused', 'stopping'):
                return self.status()
            if self.state != 'idle':
                self._requested_case = None
            self.state = SessionState.STARTING
            self.worker_stop = threading.Event()
            self._qmp_broken = False
            self.error = None
            self.started_at = time.time()
            self.start_monotonic = time.monotonic()
            try:
                self._acquire()
                identities = self._inputs()
                CASE_ROOT.mkdir(parents=True, exist_ok=True)
                if self._requested_case:
                    self.case = self._requested_case
                else:
                    numbers = [int(p.name[5:]) for p in CASE_ROOT.iterdir()
                               if re.fullmatch(r'live-\d{3}', p.name)]
                    self.case = f'live-{max(numbers, default=0)+1:03d}'
                self.output = CASE_ROOT / self.case
                self.output.mkdir(exist_ok=False)
                self.last_frame, self.png_bytes, self.frame_count = {}, None, 0
                self.changed_frames, self.frame_times, self.first_frame_seconds = 0, [], None
                self.receipts = []
                disk = self.output / 'nvme.raw'
                subprocess.run(['cp', '--reflink=auto', '--sparse=always', '--', str(SEED), str(disk)],
                               check=True, timeout=60)
                disk.chmod(0o600)
                if sha256(disk) != PINS['seed'][1]:
                    raise RuntimeError('independent disk copy hash mismatch')
                frame_file = self.output / 'frame.mailbox'
                fd = os.open(frame_file, os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600)
                try:
                    os.ftruncate(fd, MAILBOX_BYTES)
                    self.mailbox = mmap.mmap(fd, MAILBOX_BYTES, access=mmap.ACCESS_READ)
                finally:
                    os.close(fd)
                env = {k: v for k, v in os.environ.items() if not k.startswith('S1_')}
                env.update(ENVIRONMENT, S1_LIVE_FRAME_FILE=str(frame_file))
                if self.input_trace is not None:
                    trace_file = self.output / 'input-trace.jsonl'
                    fd = os.open(trace_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
                    os.close(fd)
                    env['S1_LIVE_INPUT_TRACE'] = str(trace_file)
                vm = self.output / 'vm'
                vm.mkdir()
                qmp_path, uart_path = vm / 'qmp.sock', vm / 'uart.sock'
                argv = [identities['qemu']['path'], '-M', MACHINE, '-cpu', 'cortex-a7',
                        '-smp', '4', '-m', '512M', '-display', 'none', '-monitor', 'none', '-S',
                        '-accel', 'tcg,thread=single', '-no-user-config', '-nodefaults',
                        '-qmp', f'unix:{qmp_path},server=on,wait=off',
                        '-serial', 'none', '-serial', 'none',
                        '-chardev', f'socket,id=s1aux,path={uart_path},server=on,wait=off',
                        '-serial', 'chardev:s1aux',
                        '-drive', f'file={disk},format=raw,if=none,id=s1strict',
                        '-device', 'nvme,drive=s1strict,serial=s1-original-axi-24,bus=dw-pcie,addr=0,x-msi=on',
                        '-device', f'loader,file={LOADER},addr=0,force-raw=on',
                        '-plugin', identities['plugin']['path'], '-d', 'unimp', '-D', str(vm / 'qemu-trace.log')]
                manifest = dict(schema='s1-live-v2', kind='DEVELOPMENT_EXPLORATION', case=self.case,
                                owner_pid=os.getpid(), created_at=self.started_at, inputs=identities,
                                argv=argv, environment={k: v for k, v in env.items() if k.startswith('S1_')},
                                disk_copy_sha256=PINS['seed'][1], max_seconds=self.max_seconds,
                                limits=dict(log_bytes=128*1024*1024),
                                fixtures='inherited APU/PHY fixtures and synthetic UART2 command14 peer',
                                 frame_meaning='successful GPU Guest surface publication; LCD scanout unproven',
                                input_trace=self.input_trace,
                                 formal_pass=False)
                save_json(self.output / 'manifest.json', manifest)
                self.logs = [(vm / name).open('wb') for name in ('stdout.log', 'stderr.log')]
                self.proc = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL,
                                             stdout=self.logs[0], stderr=self.logs[1])
                save_json(self.output / 'owner.json', dict(owner_pid=os.getpid(), qemu_pid=self.proc.pid,
                                                         case=self.case, binary=identities['qemu']))
                self.qmp = QMP(self._connect(qmp_path, time.monotonic()+25))
                self.aux = self._connect(uart_path, time.monotonic()+3)
                spec = importlib.util.spec_from_file_location('s1_live_uart', UART_PEER)
                peer_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(peer_module)
                self.peer = peer_module.Command14Peer(self.aux, self.output)
                self.release_inputs()
                self._command('cont')
                self.state = SessionState.RUNNING
                self.worker = threading.Thread(target=self._observe, name=self.case, daemon=True)
                self.worker.start()
                self._record('started')
                return self.status()
            except BaseException as error:
                self.error = f'{type(error).__name__}: {error}'
                self.state = SessionState.ERROR
                self._cleanup()
                raise

    def _command(self, command, arguments=None):
        if self.qmp is None or self._qmp_broken:
            raise RuntimeError('QMP unavailable; input outcome unknown')
        try:
            return self.qmp.cmd(command, arguments)
        except BaseException:
            self._qmp_broken = True
            raise

    def _level(self, prop, value):
        args = dict(path='/machine', property=prop)
        self._command('qom-set', dict(args, value=value))
        actual = self._command('qom-get', args)
        if actual != value:
            raise RuntimeError('input property readback mismatch')
        self._record('input-level', property=prop, value=value, readback=actual)

    def _center_state(self):
        """Read the optional Guest-side CENTER MMIO sampling witness.

        Older display builds do not expose this property.  Their QOM error is
        therefore reported as an unavailable witness while the QMP connection
        remains usable for ordinary input control.
        """
        if self.qmp is None or self._qmp_broken or not hasattr(self.qmp, 'cmd'):
            return None
        args = dict(path='/machine', property='s1-center-state-json')
        try:
            raw = self.qmp.cmd('qom-get', args)
            state = json.loads(raw) if isinstance(raw, str) else raw
            if not isinstance(state, dict):
                raise ValueError('CENTER state is not an object')
        except RuntimeError as error:
            # QOM property absence on build-006 and earlier is expected.
            self._record('input-state', available=False, error=str(error))
            return None
        except BaseException as error:
            self._qmp_broken = True
            self._record('input-state', available=False, error=str(error))
            return None
        self._record('input-state', available=True, state=state)
        return state

    def _cancel_input(self):
        # This lock must never be held while waiting for command_lock.
        with self.input_state_lock:
            self.input_generation += 1
            if self.active_input_cancel is not None:
                self.active_input_cancel.set()

    @contextlib.contextmanager
    def _lifecycle_command(self):
        # Pending intents block new pulses even if they win command_lock first.
        # Finally removes rejected/finished intents, so no stale blocker survives.
        with self.input_state_lock:
            self.lifecycle_pending += 1
        self._cancel_input()
        try:
            with self.command_lock:
                yield
        finally:
            with self.input_state_lock:
                self.lifecycle_pending -= 1

    def release_inputs(self):
        self._cancel_input()
        with self.command_lock:
            if self.qmp is None:
                return dict(released=False, reason='VM inactive')
            failures = []
            for prop, value in (('s1-center-key-released', True),
                                ('s1-direction-adc2-sample', 4095)):
                try:
                    self._level(prop, value)
                except Exception as error:
                    failures.append(f'{prop}: {error}')
            if failures:
                self.error = 'input release unconfirmed: ' + '; '.join(failures)
                raise RuntimeError('input release unconfirmed: ' + '; '.join(failures))
            return dict(released=True, physical_release_only=True)

    def key(self, key, *, hold_ms=160):
        if key not in {'enter', *ADC_LEVELS}:
            raise ValueError('unknown key')
        if isinstance(hold_ms, bool) or not isinstance(hold_ms, int) or not 160 <= hold_ms <= 5000:
            raise ValueError('hold_ms must be an integer in 160..5000')
        with self.input_state_lock:
            request_generation = self.input_generation
        if not self.command_lock.acquire(blocking=False):
            raise RuntimeError('controller busy; key not queued')
        attempted = False
        try:
            if self.state != SessionState.RUNNING or self.error:
                raise RuntimeError('VM not ready for input')
            prop, value = (('s1-center-key-released', False) if key == 'enter' else
                           ('s1-direction-adc2-sample', ADC_LEVELS[key]))
            start = time.monotonic()
            with self.input_state_lock:
                if self.lifecycle_pending or self.input_generation != request_generation:
                    raise RuntimeError('input cancelled before press')
                input_cancel = threading.Event()
                self.active_input_cancel = input_cancel
            before = {k: self.last_frame.get(k) for k in ('batch', 'seq', 'sha256')}
            self._record('input-request', key=key, hold_ms=hold_ms, before=before)
            cancelled = False
            pressed_at = None
            center_state_before = None
            center_state_after = None
            try:
                attempted = True
                center_state_before = self._center_state()
                self._level(prop, value)
                # Finite hardware pulse. Firmware scan/dispatch is separately observed.
                pressed_at = time.monotonic()
                cancelled = input_cancel.wait(hold_ms / 1000)
            finally:
                release_started = time.monotonic()
                try:
                    self.release_inputs()
                finally:
                    with self.input_state_lock:
                        if self.active_input_cancel is input_cancel:
                            self.active_input_cancel = None
                    center_state_after = self._center_state()
            self.last_input = dict(key=key, value=value, at=time.time(), request_monotonic=start,
                                   hold_ms=hold_ms, cancelled=cancelled,
                                   measured_hold_ms=(release_started-pressed_at)*1000,
                                   before=before,
                                   after={k: self.last_frame.get(k) for k in ('batch', 'seq', 'sha256')},
                                   center_state_before=center_state_before,
                                   center_state_after=center_state_after,
                                   released=True, consumption='not yet verified')
            self._record('input-result', input=dict(self.last_input))
            return self.last_input
        except Exception as error:
            if attempted:
                self.error = 'input outcome unknown: ' + str(error)
            raise
        finally:
            self.command_lock.release()

    def center(self):
        return self.key('enter')

    def direction(self, key):
        return self.key(key)

    def _observe(self):
        last_seq = 0
        trace_position = 0
        try:
            while not self.worker_stop.wait(.025):
                self.peer.pump()
                if self.proc.poll() is not None:
                    raise RuntimeError(f'owned QEMU exited: {self.proc.returncode}')
                if time.monotonic() - self.start_monotonic > self.max_seconds:
                    self._record('deadline')
                    self.stop()
                    return
                trace = self.output / 'vm/qemu-trace.log'
                if trace.is_file():
                    with trace.open('r', errors='replace') as stream:
                        stream.seek(trace_position)
                        chunk = stream.read(512*1024)
                        trace_position = stream.tell()
                    if 'S1_GPU fault ' in chunk:
                        raise RuntimeError('GPU fault: last frame is stale; execution stopped')
                if any(p.stat().st_size > 128*1024*1024 for p in (self.output/'vm').glob('*.log')):
                    raise RuntimeError('log byte limit reached')
                frame = mailbox_frame(self.mailbox, last_seq)
                if frame:
                    last_seq = frame['seq']
                    self._publish(frame)
        except Exception as error:
            if not self.worker_stop.is_set():
                self.error = f'{type(error).__name__}: {error}'
                self._record('fault', error=self.error)
                self.stop(fault=True)

    def _publish(self, frame):
        from PIL import Image
        raw = frame.pop('raw')
        now = time.monotonic()
        image = Image.frombytes('RGBA', (FRAME_WIDTH, FRAME_HEIGHT), raw)
        buffer = io.BytesIO()
        image.save(buffer, format='PNG', compress_level=1)
        data = buffer.getvalue()
        changed = frame['sha256'] != self.last_frame.get('sha256')
        frame.update(published_at=time.time(), received_monotonic=now, bytes=FRAME_BYTES,
                     meaning='live Guest GPU published surface; LCD ownership unknown',
                     png=str(self.output/'latest.png'), changed=changed)
        if self.first_frame_seconds is None:
            self.first_frame_seconds = now-self.start_monotonic
        # Keep changed frames as evidence, not every static publication.
        if changed:
            dest = self.output / f"guest-{frame['batch']:06d}.png"
            dest.write_bytes(data)
            frame['evidence_png'] = str(dest)
            self.changed_frames += 1
        temp = self.output / 'latest.png.tmp'
        temp.write_bytes(data)
        os.replace(temp, self.output/'latest.png')
        with self.frame_lock:
            self.png_bytes, self.last_frame = data, frame
            self.frame_count += 1
            self.frame_times.append(now)
        self._record('frame', **frame)

    def pause(self):
        with self._lifecycle_command():
            if self.state != SessionState.RUNNING:
                raise RuntimeError('VM is not running')
            self.release_inputs()
            self._command('stop')
            result = self._command('query-status')
            if result['running']:
                raise RuntimeError('QEMU did not pause')
            self.state = SessionState.PAUSED
            self._record('pause', qmp=result)
            return self.status()

    def resume(self):
        with self.command_lock:
            if self.state != SessionState.PAUSED or self.error:
                raise RuntimeError('VM cannot resume')
            self.release_inputs()
            self._command('cont')
            result = self._command('query-status')
            if not result['running']:
                raise RuntimeError('QEMU did not resume')
            self.state = SessionState.RUNNING
            self._record('resume', qmp=result)
            return self.status()

    def screenshot(self):
        with self.frame_lock:
            if self.png_bytes is None:
                raise RuntimeError('No live Guest frame yet')
            data, frame = self.png_bytes, dict(self.last_frame)
        dest = self.output / f'screenshot-{time.time_ns()}.png'
        dest.write_bytes(data)
        save_json(dest.with_suffix('.json'), frame)
        return dict(frame, screenshot=str(dest))

    def _cleanup(self):
        self.worker_stop.set()
        if self.qmp:
            for action, operation in (('release', self.release_inputs),
                                      ('quit', lambda: self._command('quit'))):
                try:
                    operation()
                except Exception as error:
                    self._record('cleanup-unconfirmed', action=action, error=str(error))
        if self.proc:
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._record('owned-process-fallback', action='terminate', qemu_pid=self.proc.pid)
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=3)
            if self.output.is_dir():
                save_json(self.output/'exit.json', dict(qemu_pid=self.proc.pid, returncode=self.proc.returncode,
                                                       error=self.error, at=time.time()))
        for conn in (self.qmp, self.aux):
            if conn:
                with contextlib.suppress(Exception):
                    conn.close()
        self.qmp = self.aux = self.peer = None
        for stream in self.logs:
            stream.close()
        self.logs = []
        # The observer may finish its current image encode before it sees stop.
        if self.worker and self.worker is not threading.current_thread():
            self.worker.join(timeout=3)
        if self.mailbox and (not self.worker or not self.worker.is_alive() or self.worker is threading.current_thread()):
            self.mailbox.close()
            self.mailbox = None
        if self.lock_fd is not None:
            os.close(self.lock_fd)
            self.lock_fd = None

    def stop(self, fault=False):
        with self._lifecycle_command():
            if self.state in (SessionState.IDLE, SessionState.STOPPED) and not self.proc:
                return self.status()
            self.state = SessionState.STOPPING
            self._cleanup()
            self.proc = None
            self.state = SessionState.ERROR if fault else SessionState.STOPPED
            self._record('stopped', error=self.error)
            save_json(self.output/'status.json', self.status()) if self.output.is_dir() else None
            return self.status()

    def status(self):
        with self.frame_lock:
            frame = dict(self.last_frame)
        duration = (self.frame_times[-1]-self.frame_times[0]) if len(self.frame_times)>1 else 0
        return dict(schema='s1-live-status-v2', case=self.case, state=self.state, error=self.error,
                    started_at=self.started_at, frame=frame, frame_count=self.frame_count,
                    changed_frames=self.changed_frames, first_frame_seconds=self.first_frame_seconds,
                    effective_publication_fps=(len(self.frame_times)-1)/duration if duration else 0,
                    frame_age_ms=max(0, (time.monotonic()-frame['received_monotonic'])*1000) if frame else None,
                    last_input=self.last_input, deadline_seconds=self.max_seconds)

    def close(self):
        return self.stop()
