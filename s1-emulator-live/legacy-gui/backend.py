"""Host-side controller for a clean S1 QEMU loader/NAND session.

This module deliberately does not import the research ``rtos_patchboot`` helper and
never writes guest RAM, peer flags, or a ready value.  The natural entry is the
unmodified loader-1 reset blob at address 0 with the selected NAND image attached.
QEMU is started by ``wsl.exe`` on Windows and is controlled only through QMP.

The module is stdlib-only.  It is usable without Tkinter for tests and headless
status collection; :mod:`gui` provides the optional Tk UI.
"""
from __future__ import annotations

import dataclasses
import enum
import json
import os
import queue
import re
import shlex
import socket
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Optional

SOURCE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_ROOT = SOURCE_ROOT / "_scratch" / "s1-qemu-gui"
DEFAULT_QEMU = "/root/s1/qemu-install/bin/qemu-system-arm"
DEFAULT_DISTRO = "Ubuntu-24.04"
DEFAULT_LOADER1 = SOURCE_ROOT / "_scratch" / "s1_plain" / "00_loader1.bin"
DEFAULT_PROGRAM = SOURCE_ROOT / "_scratch" / "s1_plain" / "03_program.bin"
DEFAULT_NAND = SOURCE_ROOT / "_scratch" / "qemu-rtos" / "nand" / "bootlayout" / "s1-nand-bootlayout-l3p27.bin"
STANDARD_NAND = SOURCE_ROOT / "_scratch" / "qemu-rtos" / "nand" / "s1-nand.bin"


class FirmwareMode(str, enum.Enum):
    """What is loaded at reset.  ``PROGRAM`` is explicitly test-only."""

    NATURAL_LOADER1 = "natural-loader1"
    CUSTOM_TEST = "custom-test"


class NandMode(str, enum.Enum):
    RELIABLE_LAYOUT = "reliable-layout"
    STANDARD = "standard"
    CUSTOM = "custom"
    NONE = "none"


class CalibrationProfile(str, enum.Enum):
    ORIGINAL = "original"
    SYNTHETIC = "synthetic"


class SessionState(str, enum.Enum):
    IDLE = "idle"
    STARTING = "starting"
    PAUSED = "paused"
    RUNNING = "running"
    STOPPED = "stopped"
    EXITED = "exited"
    ERROR = "error"


@dataclasses.dataclass
class LaunchConfig:
    """Safe, serialisable launch settings.

    Paths are host paths when they point into the checkout.  They are converted
    to WSL paths only while building the command.  ``qemu_path`` is a WSL path by
    default and may be overridden with a Windows path (it is converted too).
    """

    qemu_path: str = DEFAULT_QEMU
    wsl_distribution: str = DEFAULT_DISTRO
    wsl_executable: str = "wsl.exe"
    project_root: Path = SOURCE_ROOT
    output_root: Path = DEFAULT_OUTPUT_ROOT
    firmware_mode: FirmwareMode = FirmwareMode.NATURAL_LOADER1
    firmware_path: Path = DEFAULT_LOADER1
    load_address: int = 0
    nand_mode: NandMode = NandMode.RELIABLE_LAYOUT
    nand_path: Path = DEFAULT_NAND
    calibration: CalibrationProfile = CalibrationProfile.ORIGINAL
    machine: str = "s5-rtos"
    cpu: str = "cortex-a7"
    ram: str = "512M"
    smp: int = 4
    qmp_host: str = "127.0.0.1"
    qmp_port: Optional[int] = None
    qmp_timeout: float = 20.0
    serial_enabled: bool = True
    auto_continue: bool = False

    def __post_init__(self) -> None:
        self.project_root = Path(self.project_root)
        self.output_root = Path(self.output_root)
        self.firmware_path = Path(self.firmware_path)
        self.nand_path = Path(self.nand_path)
        if isinstance(self.firmware_mode, str):
            self.firmware_mode = FirmwareMode(self.firmware_mode)
        if isinstance(self.nand_mode, str):
            self.nand_mode = NandMode(self.nand_mode)
        if isinstance(self.calibration, str):
            self.calibration = CalibrationProfile(self.calibration)
        if self.smp < 1 or self.smp > 4:
            raise ValueError("smp must be between 1 and 4")
        if self.load_address < 0 or self.load_address > 0xFFFFFFFF:
            raise ValueError("load_address must be a 32-bit address")

    @classmethod
    def defaults(cls, root: Optional[Path] = None) -> "LaunchConfig":
        root = Path(root) if root else SOURCE_ROOT
        return cls(
            project_root=root,
            output_root=root / "_scratch" / "s1-qemu-gui",
            firmware_path=root / "_scratch" / "s1_plain" / "00_loader1.bin",
            nand_path=root / "_scratch" / "qemu-rtos" / "nand" / "bootlayout" / "s1-nand-bootlayout-l3p27.bin",
        )

    def effective_firmware(self) -> Path:
        if self.firmware_mode is FirmwareMode.NATURAL_LOADER1:
            return self.project_root / "_scratch" / "s1_plain" / "00_loader1.bin"
        return self.firmware_path

    def effective_nand(self) -> Optional[Path]:
        if self.nand_mode is NandMode.RELIABLE_LAYOUT:
            return self.project_root / "_scratch" / "qemu-rtos" / "nand" / "bootlayout" / "s1-nand-bootlayout-l3p27.bin"
        if self.nand_mode is NandMode.STANDARD:
            return self.project_root / "_scratch" / "qemu-rtos" / "nand" / "s1-nand.bin"
        if self.nand_mode is NandMode.NONE:
            return None
        return self.nand_path

    @property
    def natural_chain(self) -> bool:
        return self.firmware_mode is FirmwareMode.NATURAL_LOADER1 and self.nand_mode is not NandMode.NONE

    def validate(self, *, require_firmware: bool = True, require_nand: bool = True) -> list[str]:
        """Return human-readable errors; this does not probe or launch QEMU."""
        errors: list[str] = []
        if not self.wsl_distribution.strip():
            errors.append("WSL distribution is empty")
        if not self.qemu_path.strip():
            errors.append("QEMU path is empty")
        fw = self.effective_firmware()
        if require_firmware and not fw.is_file():
            errors.append(f"firmware not found: {fw}")
        nand = self.effective_nand()
        if require_nand and nand is not None and not nand.is_file():
            errors.append(f"NAND image not found: {nand}")
        if self.nand_mode is NandMode.NONE and self.firmware_mode is FirmwareMode.NATURAL_LOADER1:
            errors.append("natural loader-1 mode requires a NAND image")
        if self.firmware_mode is FirmwareMode.CUSTOM_TEST and not self.firmware_path.is_file():
            errors.append(f"custom firmware not found: {self.firmware_path}")
        if require_firmware and fw.is_file():
            size = fw.stat().st_size
            if not 4 <= size <= 32 * 1024 * 1024 or size % 4:
                errors.append("raw reset firmware must be 4-byte aligned and 4 bytes..32 MiB")
            with fw.open("rb") as stream:
                if stream.read(4) in (bytes((127, 69, 76, 70)), b"PK" + bytes((3, 4))):
                    errors.append("select a raw ARM reset binary, not ELF or ZIP")
        if self.load_address != 0:
            errors.append("this reset launcher currently supports raw firmware at address 0 only")
        if require_nand and nand is not None and nand.is_file():
            size = nand.stat().st_size
            if size == 0 or size % 2112 or size > 138412032:
                errors.append("NAND must contain 2112-byte physical pages, at most 138412032 bytes")
        return errors


@dataclasses.dataclass
class SessionPaths:
    root: Path
    stderr: Path
    serial: Path
    qemu_trace: Path
    command: Path
    metadata: Path
    events: Path

    @classmethod
    def create(cls, output_root: Path) -> "SessionPaths":
        output_root.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        root = output_root / (stamp + "-" + str(os.getpid()))
        suffix = 1
        while root.exists():
            suffix += 1
            root = output_root / f"{stamp}-{os.getpid()}-{suffix}"
        root.mkdir(parents=True)
        return cls(root, root / "qemu-stderr.log", root / "serial.log", root / "qemu-trace.log", root / "cmdline.json", root / "session.json", root / "events.jsonl")


@dataclasses.dataclass
class RuntimeSnapshot:
    state: SessionState
    qmp_connected: bool
    qmp_status: Optional[str]
    pc: Optional[int]
    pc_text: str
    process_returncode: Optional[int]
    stderr_tail: str
    serial_tail: str
    timestamp: float
    message: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "state": self.state.value,
            "qmp_connected": self.qmp_connected,
            "qmp_status": self.qmp_status,
            "pc": None if self.pc is None else f"0x{self.pc:08X}",
            "pc_source": "QMP human-monitor-command info registers (R15/PC)" if self.pc is not None else None,
            "process_returncode": self.process_returncode,
            "timestamp": self.timestamp,
            "message": self.message,
        }


def _clean_wsl_arg(value: str) -> str:
    """Escape one argument for ``bash -lc`` only when that mode is used."""
    return shlex.quote(value)


def to_wsl_path(path: Path | str, project_root: Path = SOURCE_ROOT) -> str:
    """Convert a Windows/checkout path to a path readable by WSL.

    Already absolute POSIX paths are returned unchanged.  The conversion is
    intentionally local and deterministic; it does not call ``wslpath`` or use
    the network.
    """
    raw = os.fspath(path)
    if raw.startswith("/"):
        return raw
    # Drive-letter forms: C:\foo and C:/foo.
    m = re.match(r"^([A-Za-z]):[\\/](.*)$", raw)
    if m:
        rest = m.group(2).replace(chr(92), "/")
        return f"/mnt/{m.group(1).lower()}/{rest}"
    p = Path(raw)
    if not p.is_absolute():
        p = Path(project_root) / p
    # pathlib on Windows may use backslashes; normalise without resolving
    # (custom WSL paths should not be accidentally rewritten).
    text = str(p).replace(chr(92), "/")
    m = re.match(r"^([A-Za-z]):/(.*)$", text)
    if m:
        return f"/mnt/{m.group(1).lower()}/{m.group(2)}"
    return text


def choose_free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


def _jsonable_config(cfg: LaunchConfig) -> dict[str, Any]:
    result = dataclasses.asdict(cfg)
    for key, value in list(result.items()):
        if isinstance(value, Path):
            result[key] = str(value)
        elif isinstance(value, enum.Enum):
            result[key] = value.value
    return result


def build_command(cfg: LaunchConfig, paths: SessionPaths, *, qmp_port: Optional[int] = None) -> tuple[list[str], dict[str, str], dict[str, Any]]:
    """Build, but do not execute, the WSL QEMU command.

    The command intentionally contains exactly one ``-device loader`` for the
    selected image.  No RAM patch, synthetic ready flag, or PC write is added.
    """
    errors = cfg.validate()
    if errors:
        raise ValueError("; ".join(errors))
    port = int(qmp_port or cfg.qmp_port or choose_free_port(cfg.qmp_host))
    firmware = cfg.effective_firmware()
    nand = cfg.effective_nand()
    qemu = to_wsl_path(cfg.qemu_path, cfg.project_root)
    fw_wsl = to_wsl_path(firmware, cfg.project_root)
    serial_wsl = to_wsl_path(paths.serial, cfg.project_root)
    out_wsl = to_wsl_path(paths.root, cfg.project_root)
    cmd = [cfg.wsl_executable, "-d", cfg.wsl_distribution, "-u", "root", "--", "env", "-i"]
    env: dict[str, str] = {
        "WSL_UTF8": "1",
        "S1_NAND_ALLOW_WRITE": "0",
        "S1_ERET_T": "1",
        "S1_LOG_UNDEF": "1",
    }
    if nand is not None:
        env["S1_NAND"] = "1"
        env["S1_NAND_IMAGE"] = to_wsl_path(nand, cfg.project_root)
        env["S1_NAND_BOOT"] = "1"
    # The original profile is the model default.  Synthetic is explicitly
    # opt-in and is surfaced in the GUI as a fixture, not physical calibration.
    env["S1_BOOT_PHY_CAL_FIXTURE"] = "1" if cfg.calibration is CalibrationProfile.SYNTHETIC else "0"
    # Keep env tokens in the command visible and auditable rather than shell
    # interpolation.  Values are inserted below in deterministic order.
    cmd = [cfg.wsl_executable, "-d", cfg.wsl_distribution, "-u", "root", "--", "env", "-i"]
    for key in ("PATH", "HOME", "LANG", "WSL_UTF8", "S1_NAND", "S1_NAND_IMAGE", "S1_NAND_BOOT", "S1_NAND_ALLOW_WRITE", "S1_ERET_T", "S1_LOG_UNDEF", "S1_BOOT_PHY_CAL_FIXTURE"):
        if key in env:
            cmd.append(f"{key}={env[key]}")
    cmd += [qemu, "-M", cfg.machine, "-cpu", cfg.cpu, "-m", cfg.ram]
    if cfg.smp > 1:
        cmd += ["-smp", str(cfg.smp)]
    cmd += [
        "-S", "-accel", "tcg,thread=single", "-display", "none",
        "-monitor", "none", "-nodefaults", "-no-user-config",
        "-qmp", f"tcp:{cfg.qmp_host}:{port},server=on,wait=off",
        "-device", f"loader,file={fw_wsl},addr=0x{cfg.load_address:x},force-raw=on",
    ]
    if cfg.serial_enabled:
        cmd += ["-serial", f"file:{serial_wsl}"]
    else:
        cmd += ["-serial", "none"]
    metadata = {
        "config": _jsonable_config(cfg),
        "firmware": str(firmware),
        "firmware_wsl": fw_wsl,
        "nand": None if nand is None else str(nand),
        "nand_wsl": None if nand is None else env.get("S1_NAND_IMAGE"),
        "qmp_host": cfg.qmp_host,
        "qmp_port": port,
        "natural_chain": cfg.natural_chain,
        "guest_writes": "not performed by host controller",
        "camera_gui": "not implemented; no S1 framebuffer/VNC/real frame evidence",
    }
    # Write the PID before exec so an early QMP failure can still stop only
    # this session's Linux process, not merely the Windows wsl.exe client.
    pid_path = paths.root / "qemu.pid"
    wrapper = Path(__file__).with_name("run_qemu.sh")
    cmd = cmd[:5] + ["--exec", "/bin/sh", to_wsl_path(wrapper), to_wsl_path(pid_path)] + cmd[6:]
    metadata["pid_file"] = str(pid_path)
    paths.command.write_text(json.dumps({"argv": cmd, "metadata": metadata}, indent=2), encoding="utf-8")
    return cmd, env, metadata


class QMPClient:
    """Small line-oriented QMP client that preserves asynchronous events."""

    def __init__(self, sock: socket.socket, timeout: float = 10.0, on_event: Optional[Callable[[dict[str, Any]], None]] = None):
        self.sock = sock
        self.sock.settimeout(timeout)
        self.timeout = timeout
        self.on_event = on_event
        self.buffer = bytearray()
        self.sequence = 0
        self.lock = threading.RLock()

    @classmethod
    def connect(cls, host: str, port: int, timeout: float = 20.0, on_event: Optional[Callable[[dict[str, Any]], None]] = None) -> "QMPClient":
        deadline = time.monotonic() + timeout
        last: Optional[BaseException] = None
        while time.monotonic() < deadline:
            try:
                sock = socket.create_connection((host, port), timeout=min(1.0, max(0.1, deadline - time.monotonic())))
                client = cls(sock, timeout=timeout, on_event=on_event)
                greeting = client._recv()
                if "QMP" not in greeting:
                    raise RuntimeError(f"unexpected QMP greeting: {greeting!r}")
                client.execute("qmp_capabilities")
                return client
            except (OSError, TimeoutError, RuntimeError) as exc:
                last = exc
                try:
                    sock.close()  # type: ignore[name-defined]
                except Exception:
                    pass
                time.sleep(0.05)
        raise TimeoutError(f"QMP connection to {host}:{port} timed out: {last}")

    def _recv(self) -> dict[str, Any]:
        while b"\n" not in self.buffer:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("QMP connection closed")
            self.buffer.extend(chunk)
        line, _, rest = self.buffer.partition(b"\n")
        self.buffer = bytearray(rest)
        return json.loads(line.decode("utf-8"))

    def execute(self, name: str, arguments: Optional[Mapping[str, Any]] = None) -> Any:
        with self.lock:
            self.sequence += 1
            ident = self.sequence
            message: dict[str, Any] = {"execute": name, "id": ident}
            if arguments:
                message["arguments"] = dict(arguments)
            self.sock.sendall(json.dumps(message, separators=(",", ":")).encode() + b"\n")
            while True:
                reply = self._recv()
                if "event" in reply:
                    if self.on_event:
                        self.on_event(reply)
                    continue
                if reply.get("id") != ident:
                    continue
                if "error" in reply:
                    raise RuntimeError(f"QMP {name} failed: {reply['error']}")
                return reply.get("return")

    def hmp(self, command_line: str) -> str:
        value = self.execute("human-monitor-command", {"command-line": command_line})
        return value if isinstance(value, str) else str(value or "")

    def close(self) -> None:
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()


_PC_PATTERNS = (
    re.compile(r"\bR15\s*=\s*([0-9A-Fa-f]{1,16})\b", re.I),
    re.compile(r"\bPC\s*=\s*([0-9A-Fa-f]{1,16})\b", re.I),
)


def parse_pc(register_text: str) -> Optional[int]:
    """Parse only a real ARM ``info registers`` R15/PC field."""
    for pattern in _PC_PATTERNS:
        match = pattern.search(register_text)
        if match:
            return int(match.group(1), 16)
    return None


def tail_text(path: Path, limit: int = 12000) -> str:
    try:
        with path.open("rb") as stream:
            stream.seek(0, 2)
            size = stream.tell()
            stream.seek(max(0, size - limit))
            data = stream.read(limit)
    except OSError:
        return ""
    return data.decode("utf-8", errors="replace")


class QemuSession:
    """Own one QEMU process and its QMP connection.

    All state transitions are driven by QMP or the child process.  The class has
    no method for writing guest registers/memory, which is an intentional safety
    boundary for the GUI.
    """

    def __init__(self, config: LaunchConfig, on_snapshot: Optional[Callable[[RuntimeSnapshot], None]] = None):
        self.config = config
        self.on_snapshot = on_snapshot
        self.paths: Optional[SessionPaths] = None
        self.process: Optional[subprocess.Popen[bytes]] = None
        self.qmp: Optional[QMPClient] = None
        self.qmp_port: Optional[int] = None
        self.state = SessionState.IDLE
        self.last_status: Optional[str] = None
        self.last_registers = ""
        self.last_pc: Optional[int] = None
        self.error_message = ""
        self._stderr_file: Optional[Any] = None
        self._event_queue: queue.Queue[dict[str, Any]] = queue.Queue()
        self._lock = threading.RLock()

    def _event(self, event: dict[str, Any]) -> None:
        self._event_queue.put(event)
        self._record("qmp-event", event)

    def _record(self, kind: str, payload: Any) -> None:
        if not self.paths:
            return
        row = {"time": time.time(), "kind": kind, "payload": payload}
        try:
            with self.paths.events.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _emit(self, message: str = "") -> RuntimeSnapshot:
        snap = self.snapshot(message)
        if self.on_snapshot:
            self.on_snapshot(snap)
        return snap

    def start(self) -> RuntimeSnapshot:
        with self._lock:
            if self.state not in (SessionState.IDLE, SessionState.STOPPED, SessionState.EXITED, SessionState.ERROR):
                raise RuntimeError(f"session already active: {self.state.value}")
            errors = self.config.validate()
            if errors:
                self.state = SessionState.ERROR
                self.error_message = "; ".join(errors)
                return self._emit(self.error_message)
            self.paths = SessionPaths.create(self.config.output_root)
            try:
                cmd, env, metadata = build_command(self.config, self.paths, qmp_port=self.config.qmp_port)
                self.qmp_port = int(metadata["qmp_port"])
                self.paths.metadata.write_text(json.dumps({"metadata": metadata, "started_at": time.time()}, indent=2), encoding="utf-8")
                self._stderr_file = self.paths.stderr.open("wb")
                # Environment is deliberately minimal; QEMU runs under WSL and
                # receives only the explicit S1 model controls above.
                self.process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=self._stderr_file)
                self.state = SessionState.STARTING
                self._record("spawn", {"pid": self.process.pid, "argv": cmd})
                self._emit("QEMU spawned; waiting for QMP")
                self.qmp = QMPClient.connect(self.config.qmp_host, self.qmp_port, self.config.qmp_timeout, self._event)
                self.state = SessionState.PAUSED
                self._record("qmp-connected", {"port": self.qmp_port})
                snap = self.refresh()
                if self.config.auto_continue:
                    self.resume()
                    snap = self.refresh()
                return snap
            except Exception as exc:
                self.state = SessionState.ERROR
                self.error_message = str(exc)
                self._record("error", self.error_message)
                self._terminate_process()
                return self._emit(self.error_message)

    def refresh(self) -> RuntimeSnapshot:
        with self._lock:
            if self.process and self.process.poll() is not None and self.state not in (SessionState.STOPPED, SessionState.ERROR):
                self.state = SessionState.EXITED
            if self.qmp:
                try:
                    status = self.qmp.execute("query-status") or {}
                    self.last_status = str(status.get("status")) if isinstance(status, Mapping) else None
                    if self.state not in (SessionState.STOPPED, SessionState.ERROR, SessionState.EXITED):
                        self.state = SessionState.RUNNING if status.get("running") else SessionState.PAUSED
                    self.last_registers = self.qmp.hmp("info registers")
                    self.last_pc = parse_pc(self.last_registers)
                except Exception as exc:
                    if self.process and self.process.poll() is None:
                        self.state = SessionState.ERROR
                        self.error_message = f"QMP refresh failed: {exc}"
            return self._emit()

    def pause(self) -> RuntimeSnapshot:
        with self._lock:
            self._require_qmp()
            self.qmp.execute("stop")
            self._record("command", {"execute": "stop"})
            self.state = SessionState.PAUSED
            return self.refresh()

    def resume(self) -> RuntimeSnapshot:
        with self._lock:
            self._require_qmp()
            self.qmp.execute("cont")
            self._record("command", {"execute": "cont"})
            self.state = SessionState.RUNNING
            return self.refresh()

    def stop(self) -> RuntimeSnapshot:
        with self._lock:
            if self.qmp:
                try:
                    self.qmp.execute("quit")
                    self._record("command", {"execute": "quit"})
                except Exception as exc:
                    self._record("quit-error", str(exc))
            self._terminate_process()
            self.state = SessionState.STOPPED
            return self._emit("stopped")

    def _require_qmp(self) -> None:
        if not self.qmp or not self.process or self.process.poll() is not None:
            raise RuntimeError("QEMU/QMP is not running")

    def _terminate_process(self) -> None:
        if self.qmp:
            try:
                self.qmp.close()
            except Exception:
                pass
            self.qmp = None
        if self.process and self.process.poll() is None and self.paths:
            pid_file = self.paths.root / "qemu.pid"
            try:
                pid = int(pid_file.read_text().strip())
                if pid > 1:
                    subprocess.run([self.config.wsl_executable, "-d", self.config.wsl_distribution,
                                    "-u", "root", "--", "/bin/kill", "-TERM", str(pid)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
            except (OSError, ValueError, subprocess.SubprocessError):
                pass
        if self.process and self.process.poll() is None:
            try:
                self.process.terminate()
                self.process.wait(timeout=3)
            except Exception:
                try:
                    self.process.kill()
                    self.process.wait(timeout=2)
                except Exception:
                    pass
        if self._stderr_file:
            try:
                self._stderr_file.close()
            except Exception:
                pass
            self._stderr_file = None

    def snapshot(self, message: str = "") -> RuntimeSnapshot:
        code = self.process.poll() if self.process else None
        stderr = tail_text(self.paths.stderr) if self.paths else ""
        serial = tail_text(self.paths.serial) if self.paths else ""
        return RuntimeSnapshot(self.state, self.qmp is not None, self.last_status, self.last_pc, self.last_registers[-4000:], code, stderr, serial, time.time(), message or self.error_message)

    def read_memory(self, address: int, length: int) -> bytes:
        """Read bounded guest RAM while paused; never drive MMIO from a viewer."""
        with self._lock:
            self._require_qmp()
            if self.state is not SessionState.PAUSED:
                raise RuntimeError("pause the VM before reading a framebuffer")
            if not isinstance(address, int) or not isinstance(length, int):
                raise ValueError("RAM address and length must be integers")
            if not 1 <= length <= 32 * 1024 * 1024:
                raise ValueError("RAM reads are bounded to 32 MiB")
            end = address + length
            if not ((0 <= address < end <= 0x20000000) or
                    (0x70028000 <= address < end <= 0x7002c000)):
                raise ValueError("viewer reads support DRAM or native SRAM only; MMIO is excluded")
            destination = self.paths.root / ("ram-read-" + str(time.time_ns()) + ".bin")
            name = to_wsl_path(destination)
            reply = self.qmp.hmp('pmemsave 0x%x 0x%x "%s"' % (address, length, name))
            if not destination.is_file():
                raise RuntimeError("QEMU could not export RAM: " + reply)
            data = destination.read_bytes()
            if len(data) != length:
                raise RuntimeError("QEMU returned an incomplete RAM snapshot")
            self._record("ram-read", {"address": address, "bytes": length, "file": str(destination)})
            return data

    def close(self) -> None:
        if self.state not in (SessionState.IDLE, SessionState.STOPPED, SessionState.EXITED):
            self.stop()
        else:
            self._terminate_process()


__all__ = [
    "CalibrationProfile", "DEFAULT_NAND", "DEFAULT_OUTPUT_ROOT", "DEFAULT_QEMU",
    "FirmwareMode", "LaunchConfig", "NandMode", "QMPClient", "QemuSession",
    "RuntimeSnapshot", "SessionState", "SessionPaths", "build_command",
    "choose_free_port", "parse_pc", "tail_text", "to_wsl_path",
]
