#!/usr/bin/env python3
"""Clean native stock S1 cold-boot & real-input UI verification runner.

Runs the pinned GPU080 QEMU + TCG plugin natively as the current Linux user
(no sudo, no legacy /mnt/e mount alias, no Python OpenVG HLE mirror).

In one single cold boot on a fresh independent 3 GiB NVMe workdisk, verifies:
  1. Pre-instruction QOM input state (C4C=1 unlocked, HALF=0, RTC lens-release=True).
  2. Natural NAND boot and loaded stock program SHA256 verification.
  3. Passive in-run storage evidence: QMP query-blockstats (real NVMe reads/writes)
     and stock RPC responses at 0x48e850 (primary mount command 0x29 [293,141] == 0).
  4. Real QOM input first-time setup consumed by stock scan (0x2e35e4):
     timezone -> region -> date edit/save (clock_valid=0100) -> shooting HUD.
  5. MENU/SET (CENTER) open -> Shooting Menu -> HALF shutter natural return -> HUD.
  6. Three fresh GPU080-published 1600x1200 RGBA frames (HUD, Menu, Returned HUD),
     each verified against qemu-trace.log publication SHA256 and PNG roundtrip.
  7. 128 distinct post-return firmware scan ticks in stable released HUD state.
  8. Zero GPU fault/poison/deny events and clean QMP quit ACK + exit code 0.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import select
import socket
import struct
import subprocess
import sys
import time

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SCRATCH = ROOT / "_scratch"
RUNNER_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(RUNNER_DIR))

from qarm import QemuArm, _free_port  # noqa: E402
from s1_uart2_command14_peer import Command14Peer  # noqa: E402

GPU080_DIR = ROOT / "s1-emulator/bin"
QEMU_BIN = GPU080_DIR / "qemu-system-arm"
GPU_PLUGIN = GPU080_DIR / "s1_gpu_events.so"
SEED_DISK = SCRATCH / "boot-baseline-20261212-g3-task294-command05-v20/case-actual43-next01/nvme.raw"
NAND_IMAGE = SCRATCH / "qemu-rtos/nand/analysis-phy-full53-image-20261203-01/candidate.bin"
LOADER_BIN = SCRATCH / "s1_plain/00_loader1.bin"
PROGRAM_BIN = SCRATCH / "s1_plain/03_program.bin"
VM_LOCK = SCRATCH / "s1-coordination/vm.lock"
OUT_ROOT = SCRATCH / "s1-stock-coldboot"

CORE_PINS = {
    "qemu": (QEMU_BIN, "328374b255b212253cdf635ccdee843a4a2f5f08333996709e3d54f594bac74e"),
    "plugin": (GPU_PLUGIN, "220c8e8532b802bea58d2f7c990052029023721d700bff9a480b50518f8b853e"),
    "loader": (LOADER_BIN, "4913f493636ed435d185ca3e5bea7a49eec28195606c99845d38ec68d91ccc5b"),
    "nand": (NAND_IMAGE, "2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905"),
    "program": (PROGRAM_BIN, "1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06"),
    "seed": (SEED_DISK, "ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b"),
}

MACHINE = (
    "s1-rtos,adc11-sample=936,spi-open-bus-mask=65,"
    "s1-center-key-released=on,s1-pcie-phy-status=1,"
    "s1-key-inputs-idle=on,s1-aux-detect-released=on,"
    "s1-input-gpio-7f08103c-bit4=0,s1-input-gpio-7f081c4c-bit4=1"
)

S1_ENV = {
    "S1_NAND": "1",
    "S1_NAND_BOOT": "1",
    "S1_NAND_ALLOW_WRITE": "0",
    "S1_NAND_IMAGE": str(NAND_IMAGE),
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

PROGRAM_BASE = 0x130000
PROGRAM_SIZE = 0xE20000
PC_PROGRAM_ENTRY = 0x130004
PC_SCAN = 0x2E35E4
PC_SCENE_WRITE = 0x4BB3E4
PC_RPC_RESP = 0x48E850
PC_GUEST_ERROR = 0x2772B8
FRAME_BYTES = 1600 * 1200 * 4
REGS_ORDER = [f"r{i}" for i in range(13)] + ["sp", "lr", "pc", "cpsr"]

PUB_RE = re.compile(
    r"S1_GPU published batch=(\d+) pa=([0-9a-f]{8}) jobs=(\d+) "
    r"writes=(\d+) after=([0-9a-f]{64})"
)
FAULT_RE = re.compile(r"S1_GPU .*(?:poison|deny|denied|fault=[1-9])", re.IGNORECASE)
ALLOWLIST_PATH = Path(__file__).with_name("stock_trace_allowlist.json")
UNMODELED_RE = re.compile(r"S5_RTOS_UNMODELED cpu=\d+ (read|write) addr=(0x[0-9a-f]+)")
UNDEF_RE = re.compile(r"\[s1dbg\] UNDEF pc=([0-9a-f]+)")
NAND_ERASE_RE = re.compile(r"s1nand: ERASE (?:block )?page=(\d+)")


def sha256_file(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


@contextlib.contextmanager
def exclusive_vm_lock(lock_path: Path = VM_LOCK):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as err:
            raise RuntimeError(f"Another VM holds {lock_path}") from err
        yield
    finally:
        os.close(fd)


def verify_core_pins(skip_seed_hash: bool = False) -> dict:
    info = {}
    for name, (path, expected) in CORE_PINS.items():
        if not path.is_file():
            raise RuntimeError(f"Missing required input {name}: {path}")
        if name == "seed" and skip_seed_hash:
            info[name] = {"path": str(path), "expected_sha256": expected, "verified": "skipped"}
            continue
        actual = sha256_file(path)
        if actual != expected:
            raise RuntimeError(f"SHA256 mismatch for {name}: {actual} != {expected}")
        info[name] = {"path": str(path), "sha256": actual, "verified": True}
    return info


class ColdBootSession:
    """Single-owner QEMU session with passive RPC capture and real QOM UI input."""

    def __init__(self, emu: QemuArm, peer: Command14Peer, out_dir: Path, deadline: float):
        self.emu = emu
        self.peer = peer
        self.out_dir = out_dir
        self.trace_path = out_dir / "vm/qemu-trace.log"
        self.deadline = deadline
        self.breakpoints: set[int] = set()
        self.parked_cpu: int | None = None
        self.rpc_responses: list[dict] = []
        self.input_edges: list[dict] = []
        self.frames: dict[str, dict] = {}
        self.stop_count = 0

    def check_deadline(self, phase: str) -> None:
        if time.monotonic() >= self.deadline:
            raise TimeoutError(f"Global deadline exceeded during {phase}")

    def read_regs(self, cpu: int) -> dict[str, int]:
        if self.emu.select_thread(cpu) != "OK":
            raise RuntimeError(f"select_thread({cpu}) failed")
        raw = bytes.fromhex(self.emu.rsp.req("g"))
        if len(raw) != 68:
            raise RuntimeError(f"unexpected register packet length {len(raw)}")
        return dict(zip(REGS_ORDER, struct.unpack("<17I", raw)))

    def word(self, addr: int, size: int = 4) -> int:
        return int.from_bytes(self.emu.read_mem(addr, size), "little")

    def ui_state(self) -> dict:
        self.emu.select_thread(0)
        route = self.word(0x26C6ABC, 4)
        scene = self.emu.read_mem(0x26C6A8C, 12)
        selector = int.from_bytes(scene[:4], "little")
        modal = int.from_bytes(scene[8:], "little")
        handler = self.word(0x7C9C9C + 12 * route + 4) if route < 256 else 0
        gate = {
            "mode": self.word(0x26D17A0),
            "state": self.word(0x26D5CD0),
            "flag_d5": self.word(0x29009D5, 1),
            "flag_d6": self.word(0x29009D6, 1),
            "owner": self.word(0x26D222C),
            "phase": self.word(0x26D2228),
            "masks": [self.word(0x2918040 + 4 * i) for i in range(5)],
        }
        gate["allows_input"] = (
            gate["mode"] in (0, 1)
            and (gate["state"] == 0 or (gate["flag_d5"] != 0 and gate["flag_d6"] == 0))
            and gate["owner"] == 0xFF
            and gate["phase"] in (0, 1)
            and not any(gate["masks"])
        )
        return {
            "stop": self.stop_count,
            "tick": self.word(0x26D6E2C),
            "route": route,
            "route_handler": handler,
            "selector": selector,
            "modal": modal,
            "gpio": self.word(0x7F082814),
            "raw": self.word(0x2A6AB50),
            "logical": self.word(0x28E8F74),
            "adc2_ladder_logic": self.word(0x26D72C0),
            "clock_valid": self.emu.read_mem(0x165C08, 2).hex(),
            "date_saved": self.word(0x26C6BE4, 1),
            "allows_input": gate["allows_input"],
            "transaction_busy": [self.word(0x26D1DA4 + 4 * i) for i in range(2)],
            "lcd": self.word(0x26E9AA4, 4),
        }

    def set_breakpoints(self, pcs: set[int]) -> None:
        for old in list(self.breakpoints - pcs):
            self.emu.unwatch(old, 2, 0)
            self.breakpoints.discard(old)
        for new in sorted(pcs - self.breakpoints):
            if self.emu.bp(new, 2) != "OK":
                raise RuntimeError(f"Failed to set breakpoint at {new:#x}")
            self.breakpoints.add(new)

    def _run_vcont(self, command: str = "vCont;c", timeout: float = 30.0) -> str:
        rsp = self.emu.rsp
        payload = command.encode("ascii")
        rsp.sock.sendall(b"$" + payload + b"#" + f"{sum(payload) % 256:02x}".encode())
        end = min(self.deadline, time.monotonic() + timeout)
        timed_out = False
        while True:
            self.peer.pump()
            remaining = end - time.monotonic()
            if remaining <= 0 and not timed_out:
                timed_out = True
                self.emu.qmp.cmd("stop")
                end = time.monotonic() + 2.0
                continue
            if remaining <= 0:
                raise TimeoutError(f"No RSP stop after {command}")
            start = rsp.buf.find(b"$")
            finish = rsp.buf.find(b"#", start + 1) if start >= 0 else -1
            if start < 0 or finish < 0 or len(rsp.buf) < finish + 3:
                if start < 0:
                    rsp.buf.clear()
                if select.select([rsp.sock], [], [], min(0.01, remaining))[0]:
                    chunk = rsp.sock.recv(65536)
                    if not chunk:
                        raise RuntimeError("RSP closed during execution")
                    rsp.buf.extend(chunk)
                continue
            reply = rsp._packet().decode("ascii")
            if reply.startswith("O") and reply != "OK":
                rsp.console.extend(bytes.fromhex(reply[1:]))
                continue
            if reply.startswith(("T", "S", "W", "X")):
                if timed_out:
                    raise TimeoutError(f"{command} timed out; stopped with {reply}")
                return reply
            raise RuntimeError(f"Unexpected RSP reply: {reply!r}")

    def _stop_cpu_from_packet(self, pkt: str) -> int:
        if not pkt.startswith("T05"):
            raise RuntimeError(f"Unexpected stop packet: {pkt!r}")
        for field in pkt[3:].split(";"):
            if field.startswith("thread:"):
                return int(field[7:], 16) - 1
        raise RuntimeError(f"Stop packet missing thread: {pkt!r}")

    def step_over_bp(self, cpu: int) -> None:
        regs = self.read_regs(cpu)
        pc = regs["pc"]
        had_bp = pc in self.breakpoints
        if had_bp:
            self.emu.unwatch(pc, 2, 0)
        if self.emu.select_thread(cpu) != "OK":
            raise RuntimeError(f"select_thread({cpu}) failed before step")
        self._run_vcont(f"vCont;s:{cpu + 1}", timeout=5.0)
        if had_bp:
            if self.emu.bp(pc, 2) != "OK":
                raise RuntimeError(f"Failed to restore bp {pc:#x}")

    def continue_until(self, target_pcs: set[int], *, observe_rpc: bool = True,
                       timeout: float = 40.0) -> tuple[int, dict[str, int]]:
        watch_pcs = set(target_pcs) | {PC_GUEST_ERROR}
        if observe_rpc:
            watch_pcs.add(PC_RPC_RESP)
        self.set_breakpoints(watch_pcs)
        end = min(self.deadline, time.monotonic() + timeout)
        while True:
            self.check_deadline("continue_until")
            if self.parked_cpu is not None:
                cpu_to_step = self.parked_cpu
                self.parked_cpu = None
                self.step_over_bp(cpu_to_step)
            rem = max(0.5, end - time.monotonic())
            pkt = self._run_vcont("vCont;c", timeout=rem)
            self.stop_count += 1
            cpu = self._stop_cpu_from_packet(pkt)
            regs = self.read_regs(cpu)
            pc = regs["pc"]
            if pc == PC_GUEST_ERROR:
                raise RuntimeError(f"Guest fatal error stop at 0x2772b8 r0={regs['r0']:#x}")
            if observe_rpc and pc == PC_RPC_RESP:
                self._record_rpc_response(cpu, regs)
                self.parked_cpu = cpu
                if pc in target_pcs:
                    return cpu, regs
                continue
            if pc in target_pcs:
                self.parked_cpu = cpu
                return cpu, regs
            # Step over any incidental bp hit
            self.parked_cpu = cpu

    def _record_rpc_response(self, cpu: int, regs: dict[str, int]) -> None:
        self.emu.select_thread(cpu)
        packet = regs["r4"] - 0x10
        try:
            client = self.emu.read_mem(packet, 0x28)
            envelope = self.emu.read_mem(regs["r5"] - 0x18, 0x24)
        except Exception as err:
            self.rpc_responses.append({"stop": self.stop_count, "cpu": cpu, "error": str(err)})
            return
        group = int.from_bytes(client[0:4], "little")
        context = [int.from_bytes(client[0x18:0x1C], "little"),
                   int.from_bytes(client[0x1C:0x20], "little")]
        command = int.from_bytes(client[0x20:0x24], "little")
        server_group = int.from_bytes(envelope[0:4], "little")
        server_command = int.from_bytes(envelope[0x1C:0x20], "little")
        row = {
            "stop": self.stop_count,
            "cpu": cpu,
            "packet": hex(packet),
            "group": hex(group),
            "command": command,
            "command_hex": hex(command),
            "context": context,
            "status": regs["r0"],
            "status_hex": hex(regs["r0"]),
            "server_match": (server_group == group and server_command == command),
        }
        self.rpc_responses.append(row)
        if command in (0x29, 0x52):
            print(f"  [RPC] cmd={command:#x} ctx={context} status={regs['r0']:#x} match={row['server_match']}",
                  flush=True)

    def scan_once(self, observe_rpc: bool = True, timeout: float = 20.0) -> dict:
        cpu, regs = self.continue_until({PC_SCAN}, observe_rpc=observe_rpc, timeout=timeout)
        if cpu not in (0, 1, 2) or (regs["cpsr"] & 0x3F) != 0x33:
            raise RuntimeError(f"Invalid scan stop CPU={cpu} cpsr={regs['cpsr']:#x}")
        return self.ui_state()

    def scan_many(self, count: int, observe_rpc: bool = True) -> list[dict]:
        return [self.scan_once(observe_rpc=observe_rpc) for _ in range(count)]

    def wait_state(self, label: str, predicate, limit: int = 32,
                   observe_rpc: bool = True) -> dict:
        last = None
        for i in range(limit):
            s = self.scan_once(observe_rpc=observe_rpc)
            last = s
            if predicate(s):
                return s
        raise RuntimeError(f"Timeout waiting for {label} after {limit} scans; last={last}")

    def wait_distinct_ready_scans(self, label: str, predicate, required: int,
                                  limit: int = 48, observe_rpc: bool = True) -> list[dict]:
        streak: list[dict] = []
        last = None
        for _ in range(limit):
            s = self.scan_once(observe_rpc=observe_rpc)
            last = s
            ok = (
                predicate(s)
                and bool(s["gpio"] & 0x10)
                and not (s["raw"] | s["logical"] | s["adc2_ladder_logic"])
                and s["allows_input"]
                and not any(s["transaction_busy"])
            )
            if ok:
                if not streak or s["tick"] != streak[-1]["tick"]:
                    streak.append(s)
                if len(streak) >= required:
                    return streak
            else:
                streak = []
        raise RuntimeError(
            f"Ready-scan gate '{label}' exhausted ({len(streak)}/{required}); last={last}"
        )

    def qom_set(self, path: str, prop: str, value, phase: str) -> None:
        args = {"path": path, "property": prop}
        self.emu.qmp.cmd("qom-set", {**args, "value": value})
        rb = self.emu.qmp.cmd("qom-get", args)
        self.input_edges.append({
            "phase": phase, "path": path, "property": prop,
            "value": value, "readback": rb, "stop": self.stop_count,
        })
        if rb != value:
            raise RuntimeError(f"QOM readback mismatch for {path}:{prop}: {rb!r} != {value!r}")

    def press_center(self, phase: str, wait_consumed: bool = False,
                     held_scans: int = 3, released_scans: int = 0) -> None:
        self.qom_set("/machine", "s1-center-key-released", False, f"{phase}-down")
        try:
            if wait_consumed:
                for _ in range(12):
                    s = self.scan_once()
                    if not (s["gpio"] & 0x10) and (s["raw"] & s["logical"] & 0x10):
                        break
                else:
                    raise RuntimeError(f"CENTER consumed bits not observed during {phase}")
            else:
                self.scan_many(held_scans)
        finally:
            self.qom_set("/machine", "s1-center-key-released", True, f"{phase}-up")
        if released_scans:
            self.scan_many(released_scans)

    def gpu_publications(self) -> list[dict]:
        if not self.trace_path.is_file():
            return []
        text = self.trace_path.read_text(errors="replace")
        pubs = []
        for m in PUB_RE.finditer(text):
            pubs.append({
                "batch": int(m.group(1)),
                "pa": m.group(2),
                "jobs": int(m.group(3)),
                "writes": int(m.group(4)),
                "sha256": m.group(5),
            })
        return pubs

    def latest_batch(self) -> int:
        pubs = self.gpu_publications()
        return pubs[-1]["batch"] if pubs else 0

    def capture_fresh_frame(self, stage: str, min_batch: int, settle_predicate,
                            max_scans: int = 24, min_settle_scans: int = 3) -> dict:
        """Wait for fresh GPU publication after min_batch and verify pmemsave SHA256."""
        settled = 0
        for _ in range(max_scans):
            s = self.scan_once()
            if settle_predicate(s):
                settled += 1
            else:
                settled = 0
            if settled < min_settle_scans:
                continue
            pubs = self.gpu_publications()
            fresh = [p for p in pubs if p["batch"] > min_batch and p["pa"] in ("88cbe800", "89411800")]
            if not fresh:
                continue
            # Pick the latest fresh publication whose PA is the latest publication for that PA
            cand = fresh[-1]
            pa_hex = cand["pa"]
            pa = int(pa_hex, 16)
            rgba_path = self.out_dir / f"{stage}-batch{cand['batch']}-{pa_hex}.rgba"
            png_path = self.out_dir / f"{stage}.png"
            self.emu.qmp.hmp(f'pmemsave {pa:#x} {FRAME_BYTES:#x} "{rgba_path}"')
            raw = rgba_path.read_bytes()
            actual_sha = hashlib.sha256(raw).hexdigest()
            if len(raw) != FRAME_BYTES or actual_sha != cand["sha256"]:
                # Buffer may have been partially updated by an in-flight batch; retry next scan
                rgba_path.unlink(missing_ok=True)
                continue
            img = Image.frombytes("RGBA", (1600, 1200), raw)
            img.save(png_path)
            with Image.open(png_path) as check_img:
                decoded = check_img.convert("RGBA").tobytes()
            if decoded != raw:
                raise RuntimeError(f"PNG decode mismatch for {stage}")
            # Remove bulky 7.68 MB raw dump after PNG roundtrip verified? Keep SHA & PNG!
            rgba_path.unlink(missing_ok=True)
            record = {
                "stage": stage,
                "batch": cand["batch"],
                "pa": pa_hex,
                "jobs": cand["jobs"],
                "writes": cand["writes"],
                "device_sha256": cand["sha256"],
                "readback_sha256": actual_sha,
                "png_path": str(png_path),
                "png_sha256": sha256_file(png_path),
                "tick": s["tick"],
                "route": s["route"],
                "selector": s["selector"],
                "modal": s["modal"],
            }
            self.frames[stage] = record
            print(f"  [FRAME] {stage}: batch={cand['batch']} pa={pa_hex} sha={actual_sha[:16]} -> {png_path.name}",
                  flush=True)
            return record
        raise RuntimeError(f"Could not capture verified fresh GPU frame for {stage} after batch {min_batch}")

    def blockstats_nvme(self) -> dict:
        stats = self.emu.qmp.cmd("query-blockstats")
        for row in stats:
            if row.get("device") == "s1strict" or row.get("qdev", "").endswith("nvme"):
                st = row.get("stats", {})
                return {
                    "device": row.get("device"),
                    "rd_operations": st.get("rd_operations", 0),
                    "rd_bytes": st.get("rd_bytes", 0),
                    "wr_operations": st.get("wr_operations", 0),
                    "wr_bytes": st.get("wr_bytes", 0),
                }
        # Fallback: sum all block devices with non-zero activity
        total = {"device": "aggregate", "rd_operations": 0, "rd_bytes": 0,
                 "wr_operations": 0, "wr_bytes": 0}
        for row in stats:
            st = row.get("stats", {})
            for k in ("rd_operations", "rd_bytes", "wr_operations", "wr_bytes"):
                total[k] += st.get(k, 0)
        return total


def check_gpu_health(trace_path: Path) -> dict:
    if not trace_path.is_file():
        return {"trace_present": False, "publications": 0, "fault_lines": []}
    text = trace_path.read_text(errors="replace")
    pubs = len(PUB_RE.findall(text))
    faults = [line for line in text.splitlines() if FAULT_RE.search(line)]
    return {"trace_present": True, "publications": pubs, "fault_count": len(faults),
            "fault_lines": faults[:20]}


def audit_safety_diff(trace_path: Path, stderr_path: Path,
                      allowlist_path: Path = ALLOWLIST_PATH,
                      *, allow_nand_write: bool = False) -> dict:
    """Tier-1 safety diff guard against the 10-run stock allowlist.

    Flags any hardware/emulator escape not present in the 10/10 stock baseline:
      - New S5_RTOS_UNMODELED MMIO write or read addresses
      - Any [s1dbg] eret fix T heuristic Thumb repair
      - Any new [s1dbg] UNDEF instruction PC
      - Any s1nand: PROGRAM command (or ERASE outside stock pages) unless opted in
    """
    if not allowlist_path.is_file():
        return {"clean": False, "error": f"Missing allowlist: {allowlist_path}"}
    al = json.loads(allowlist_path.read_text(encoding="utf-8"))
    allowed_reads = set(al.get("unmodeled_read_addrs", []))
    allowed_writes = set(al.get("unmodeled_write_addrs", []))
    allowed_undefs = set(al.get("undef_pcs", []))
    allowed_erases = set(al.get("nand_erase_pages", []))

    trace_text = trace_path.read_text(errors="replace") if trace_path.is_file() else ""
    stderr_text = stderr_path.read_text(errors="replace") if stderr_path.is_file() else ""

    obs_reads, obs_writes = set(), set()
    for m in UNMODELED_RE.finditer(trace_text):
        (obs_reads if m.group(1) == "read" else obs_writes).add(m.group(2))

    obs_undefs = {"0x" + m.group(1) for m in UNDEF_RE.finditer(stderr_text)}
    eret_lines = [line for line in stderr_text.splitlines() if "eret fix T" in line]
    nand_prog_lines = [line for line in stderr_text.splitlines() if "s1nand: PROGRAM" in line]
    obs_erases = {int(m.group(1)) for m in NAND_ERASE_RE.finditer(stderr_text)}

    new_writes = sorted(obs_writes - allowed_writes)
    new_reads = sorted(obs_reads - allowed_reads)
    new_undefs = sorted(obs_undefs - allowed_undefs)
    new_erases = sorted(obs_erases - allowed_erases)

    alerts: list[str] = []
    if new_writes:
        alerts.append(f"new_unmodeled_mmio_writes:{len(new_writes)}")
    if new_reads:
        alerts.append(f"new_unmodeled_mmio_reads:{len(new_reads)}")
    if eret_lines and not al.get("eret_fix_t_allowed", False):
        alerts.append(f"eret_fix_t_triggered:{len(eret_lines)}")
    if new_undefs:
        alerts.append(f"new_undef_pcs:{len(new_undefs)}")
    if nand_prog_lines and not allow_nand_write and not al.get("nand_program_allowed", False):
        alerts.append(f"unexpected_nand_program:{len(nand_prog_lines)}")
    if new_erases and not allow_nand_write:
        alerts.append(f"new_nand_erase_pages:{len(new_erases)}")

    return {
        "clean": len(alerts) == 0,
        "alerts": alerts,
        "allowlist": str(allowlist_path),
        "new_unmodeled_writes": new_writes[:64],
        "new_unmodeled_reads": new_reads[:64],
        "new_undef_pcs": new_undefs[:64],
        "eret_fix_t_count": len(eret_lines),
        "eret_fix_t_samples": eret_lines[:10],
        "nand_program_count": len(nand_prog_lines),
        "nand_program_samples": nand_prog_lines[:10],
        "new_nand_erase_pages": new_erases[:64],
    }


def clean_qmp_quit(emu: QemuArm) -> dict:
    """Pause guest if needed, issue single QMP quit, capture SHUTDOWN/return + exit code."""
    proc = emu.proc
    qmp = emu.qmp
    info: dict = {
        "pid": proc.pid if proc else None,
        "quit_sent": False,
        "qmp_return_received": False,
        "qmp_shutdown_event": None,
        "qmp_acknowledged": False,
        "returncode": None,
        "clean": False,
    }
    if not proc or not qmp:
        return info
    try:
        st = qmp.cmd("query-status")
        if st.get("running"):
            qmp.cmd("stop")
            time.sleep(0.05)
    except Exception as err:
        info["pre_quit_status_error"] = f"{type(err).__name__}: {err}"
    # Keep GDB RSP connected while paused: closing RSP causes QEMU's gdbstub
    # to resume the guest, which races QMP quit reply flush.
    info["quit_sent"] = True
    t0 = time.monotonic()
    qmp.seq += 1
    req_id = qmp.seq
    try:
        qmp.sock.sendall((json.dumps({"execute": "quit", "id": req_id}) + "\n").encode())
        qmp.sock.settimeout(2.0)
        for _ in range(16):
            msg = qmp._msg()
            if msg.get("id") == req_id and "return" in msg:
                info["qmp_return_received"] = True
                break
            if msg.get("event") == "SHUTDOWN":
                info["qmp_shutdown_event"] = msg
                if (msg.get("data") or {}).get("reason") == "host-qmp-quit":
                    # QEMU 9.2.4 emits SHUTDOWN(host-qmp-quit) and may exit immediately
                    # before flushing the {"return": {}} packet; keep draining briefly
                    # for {"return": {}} without treating EOF/RST as failure.
                    qmp.sock.settimeout(0.2)
    except (ConnectionResetError, BrokenPipeError, TimeoutError, RuntimeError) as err:
        info["qmp_post_event_close"] = f"{type(err).__name__}: {err}"
    shutdown_reason = ((info["qmp_shutdown_event"] or {}).get("data") or {}).get("reason")
    info["qmp_acknowledged"] = bool(
        info["qmp_return_received"] or shutdown_reason == "host-qmp-quit"
    )
    try:
        rc = proc.wait(timeout=5.0)
        info["returncode"] = rc
    except subprocess.TimeoutExpired:
        info["timed_out"] = True
        proc.kill()
        info["returncode"] = proc.wait(timeout=5.0)
    info["elapsed_s"] = round(time.monotonic() - t0, 4)
    info["clean"] = (info["qmp_acknowledged"] is True and info["returncode"] == 0)
    return info


def run_coldboot(case_id: str, total_seconds: float = 360.0,
                 skip_seed_hash: bool = False, *,
                 nand_image: Path | None = None,
                 loader_bin: Path | None = None,
                 seed_disk: Path | None = None,
                 allow_modified_program: bool = False,
                 allow_nand_write: bool = False,
                 label: str = "stock") -> dict:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", case_id):
        raise ValueError(f"Invalid case_id: {case_id}")
    out_dir = OUT_ROOT / case_id
    if out_dir.exists() or out_dir.is_symlink():
        raise RuntimeError(f"Case directory already exists (never reuse): {out_dir}")

    use_nand = Path(nand_image).resolve() if nand_image else NAND_IMAGE
    use_loader = Path(loader_bin).resolve() if loader_bin else LOADER_BIN
    use_seed = Path(seed_disk).resolve() if seed_disk else SEED_DISK
    custom_inputs = (use_nand != NAND_IMAGE or use_loader != LOADER_BIN or use_seed != SEED_DISK)

    t_start = time.monotonic()
    deadline = t_start + total_seconds

    with exclusive_vm_lock():
        pins = verify_core_pins(skip_seed_hash=(skip_seed_hash or custom_inputs))
        if custom_inputs:
            for p, name in ((use_nand, "custom_nand"), (use_loader, "custom_loader"), (use_seed, "custom_seed")):
                if not p.is_file():
                    raise RuntimeError(f"Missing {name}: {p}")
            pins["custom_override"] = {
                "label": label,
                "nand": {"path": str(use_nand), "sha256": sha256_file(use_nand)},
                "loader": {"path": str(use_loader), "sha256": sha256_file(use_loader)},
                "seed": {"path": str(use_seed), "sha256": sha256_file(use_seed) if not skip_seed_hash else "skipped"},
            }
        out_dir.mkdir(parents=True, exist_ok=False)
        disk = out_dir / "nvme.raw"
        subprocess.run(
            ["cp", "--reflink=auto", "--sparse=always", "--", str(use_seed), str(disk)],
            check=True,
        )
        disk.chmod(0o600)

        report: dict = {
            "schema": "s1-stock-coldboot-v1",
            "case_id": case_id,
            "label": label,
            "started_unix": time.time(),
            "pins": pins,
            "disk": str(disk),
            "verdict": "FAIL",
            "checks": {},
            "stages": {},
        }

        def save_report():
            (out_dir / "coldboot-report.json").write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )

        save_report()

        old_s1_env = {k: v for k, v in os.environ.items() if k.startswith("S1_")}
        emu = None
        uart_conn = None
        try:
            for k in list(os.environ):
                if k.startswith("S1_"):
                    del os.environ[k]
            run_env = dict(S1_ENV)
            run_env["S1_NAND_IMAGE"] = str(use_nand)
            if allow_nand_write:
                run_env["S1_NAND_ALLOW_WRITE"] = "1"
            os.environ.update(run_env)

            uart_port = _free_port()
            extra = [
                "-serial", "none",
                "-chardev", f"socket,id=s1aux,host=127.0.0.1,port={uart_port},server=on,wait=off,nodelay=on",
                "-serial", "chardev:s1aux",
                "-drive", f"file={disk},format=raw,if=none,id=s1strict",
                "-device", "nvme,drive=s1strict,serial=s1-original-axi-24,bus=dw-pcie,addr=0,x-msi=on",
                "-plugin", str(GPU_PLUGIN),
            ]
            emu = QemuArm(
                QEMU_BIN, out_dir / "vm", machine=MACHINE, smp=4,
                log_mask="unimp", extra=extra, loads=[(use_loader, 0)],
            )
            emu.__enter__()
            emu.qmp.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            emu.qmp.sock.settimeout(5.0)
            report["qemu_pid"] = emu.proc.pid

            # 1. Pre-instruction QOM preload (while paused at -S)
            st = emu.qmp.cmd("query-status")
            if st.get("running") is not False:
                raise RuntimeError(f"Expected paused guest at -S, got {st}")
            c4c = emu.qmp.cmd("qom-get", {"path": "/machine", "property": "s1-input-gpio-7f081c4c-bit4"})
            half = emu.qmp.cmd("qom-get", {"path": "/machine", "property": "s1-input-gpio-7f08103c-bit4"})
            if c4c != 1 or half != 0:
                raise RuntimeError(f"Unexpected startup GPIO: C4C={c4c}, HALF={half}")
            emu.qmp.cmd("qom-set", {"path": "/machine/rtc-peer", "property": "lens-release-input-high", "value": True})
            lens_rb = emu.qmp.cmd("qom-get", {"path": "/machine/rtc-peer", "property": "lens-release-input-high"})
            if lens_rb is not True:
                raise RuntimeError(f"RTC lens-release readback failed: {lens_rb!r}")
            report["checks"]["pre_instruction_qom"] = True

            uart_conn = socket.create_connection(("127.0.0.1", uart_port), timeout=2.0)
            peer = Command14Peer(uart_conn, out_dir)
            sess = ColdBootSession(emu, peer, out_dir, deadline)
            report["storage_before"] = sess.blockstats_nvme()
            save_report()

            # 2. Boot to loaded program entry & verify stock program bytes
            print(f"[{case_id}] Booting to program entry 0x130004...", flush=True)
            sess.continue_until({PC_PROGRAM_ENTRY}, observe_rpc=False, timeout=90.0)
            loaded_path = out_dir / "loaded-program.bin"
            emu.qmp.hmp(f'pmemsave {PROGRAM_BASE:#x} {PROGRAM_SIZE:#x} "{loaded_path}"')
            loaded_sha = sha256_file(loaded_path)
            loaded_path.unlink(missing_ok=True)
            matches_stock_prog = (loaded_sha == CORE_PINS["program"][1])
            if not matches_stock_prog and not allow_modified_program:
                raise RuntimeError(f"Loaded program SHA mismatch: {loaded_sha}")
            report["checks"]["loaded_program_sha_match"] = (matches_stock_prog or allow_modified_program)
            report["loaded_program_matches_stock"] = matches_stock_prog
            report["loaded_program_sha256"] = loaded_sha
            tag = "Stock" if matches_stock_prog else "Modified"
            print(f"[{case_id}] {tag} program verified ({loaded_sha[:16]}). Waiting for initial UI modal...", flush=True)

            # 3. Run boot without scan-loop breakpoints until stock UI writes
            #    selector=0x1001 (route=1) at 0x4bb3e4, while passively recording RPCs.
            print(f"[{case_id}] Waiting for stock UI route=1 (0x4bb3e4)...", flush=True)
            for _ in range(32):
                cpu_sw, regs_sw = sess.continue_until(
                    {PC_SCENE_WRITE}, observe_rpc=True, timeout=90.0
                )
                # Step past the store so memory reflects the new scene selector
                sess.parked_cpu = None
                sess.step_over_bp(cpu_sw)
                sw_state = sess.ui_state()
                print(f"  [SCENE] tick={sw_state['tick']} route={sw_state['route']} sel={sw_state['selector']:#x} modal={sw_state['modal']} lcd={sw_state['lcd']} allows={sw_state['allows_input']}",
                      flush=True)
                if sw_state["selector"] == 0x1001 and sw_state["route"] == 1:
                    break
            else:
                raise RuntimeError("Did not reach selector=0x1001 at 0x4bb3e4")

            tz_ready_pred = lambda s: (
                s["route"] == 1
                and s["selector"] == 0x1001
                and s["modal"] == 575
                and s["lcd"] == 4
                and s["allows_input"]
            )
            tz_state = sess.wait_state(
                "initial timezone modal 575 ready",
                tz_ready_pred,
                limit=256,
                observe_rpc=True,
            )
            report["stages"]["initial_timezone_modal"] = tz_state
            print(f"[{case_id}] Reached live timezone modal 575 (lcd=4) at tick={tz_state['tick']}", flush=True)

            # 4. Timezone confirm via CENTER
            sess.wait_distinct_ready_scans(
                "timezone ready", tz_ready_pred, required=4, limit=64
            )
            sess.press_center("timezone-confirm", wait_consumed=True, released_scans=2)
            region_state = sess.wait_state(
                "region screen",
                lambda s: (s["route"], s["selector"], s["modal"]) == (32, 0x70DB, 0),
                limit=32,
            )
            report["stages"]["region_screen"] = region_state
            print(f"[{case_id}] Reached region screen at tick={region_state['tick']}", flush=True)

            # 5. Region select (ADC2=602) & confirm (CENTER)
            sess.qom_set("/machine", "s1-direction-adc2-sample", 602, "region-next")
            sess.scan_many(3)
            sess.qom_set("/machine", "s1-direction-adc2-sample", 4095, "region-release")
            sess.scan_many(2)
            sess.wait_distinct_ready_scans(
                "region confirm ready",
                lambda s: (s["route"], s["selector"], s["modal"]) == (32, 0x70DB, 0),
                required=4,
                limit=32,
            )
            sess.press_center("region-confirm", wait_consumed=True, released_scans=2)
            date_prompt = sess.wait_state(
                "date prompt modal 14", lambda s: s["modal"] == 14, limit=32
            )
            report["stages"]["date_prompt"] = date_prompt
            print(f"[{case_id}] Reached date prompt (modal 14) at tick={date_prompt['tick']}", flush=True)

            # 6. Date setup (12 distinct released ready scans matching proven GPU080 cadence)
            sess.wait_distinct_ready_scans(
                "date prompt ready 12", lambda s: s["modal"] == 14, required=12, limit=48
            )
            sess.press_center("date-open", wait_consumed=True, released_scans=2)
            date_edit = sess.wait_state(
                "date edit route 31",
                lambda s: s["route"] == 31 and s["modal"] == 0,
                limit=32,
            )
            report["stages"]["date_edit"] = date_edit

            sess.qom_set("/machine", "s1-direction-adc2-sample", 0, "date-key5-down")
            sess.scan_many(3)
            sess.qom_set("/machine", "s1-direction-adc2-sample", 4095, "date-key5-up")
            sess.scan_many(4)

            sess.press_center("date-submit", wait_consumed=True, released_scans=2)
            date_saved = sess.wait_state(
                "date saved modal 0x9c",
                lambda s: s["modal"] == 0x9C and s["clock_valid"] == "0100" and s["date_saved"] == 1,
                limit=32,
            )
            report["stages"]["date_saved"] = date_saved
            print(f"[{case_id}] Date saved (clock_valid=0100) at tick={date_saved['tick']}", flush=True)

            sess.wait_distinct_ready_scans(
                "date confirm ready",
                lambda s: s["route"] == 31 and s["modal"] == 0x9C,
                required=4,
                limit=32,
            )
            batch_before_hud = sess.latest_batch()
            sess.press_center("date-confirm", wait_consumed=True, released_scans=2)
            hud_pred = lambda s: (
                (s["route"], s["route_handler"], s["selector"], s["modal"])
                == (1, 0x58B7D7, 0x1001, 0)
                and s["clock_valid"] == "0100"
                and bool(s["gpio"] & 0x10)
                and s["raw"] == 0
                and s["logical"] == 0
            )
            hud_state = sess.wait_state("shooting HUD", hud_pred, limit=192)
            report["stages"]["shooting_hud"] = hud_state
            print(f"[{case_id}] Reached Shooting HUD at tick={hud_state['tick']}!", flush=True)

            # 7. Capture Stage 1 fresh HUD frame
            sess.capture_fresh_frame("stage-1-hud", batch_before_hud, hud_pred)
            report["checks"]["stage_1_hud_frame"] = True

            # 8. Open Shooting Menu via real MENU/SET (CENTER) press
            sess.wait_distinct_ready_scans("HUD ready for MENU", hud_pred, required=4, limit=32)
            batch_before_menu = sess.latest_batch()
            sess.press_center("menu-open", wait_consumed=True, released_scans=0)
            menu_pred = lambda s: (s["route"], s["selector"], s["modal"]) == (2, 0x1002, 0)
            menu_state = sess.wait_state("Shooting Menu", menu_pred, limit=32)
            report["stages"]["shooting_menu"] = menu_state
            print(f"[{case_id}] Opened Shooting Menu (route=2, sel=0x1002) at tick={menu_state['tick']}!", flush=True)

            # 9. Capture Stage 2 fresh Menu frame
            sess.capture_fresh_frame("stage-2-menu", batch_before_menu, menu_pred)
            report["checks"]["stage_2_menu_frame"] = True

            # 10. Return to HUD via real HALF shutter press/release
            sess.wait_distinct_ready_scans("Menu ready for HALF", menu_pred, required=4, limit=32)
            batch_before_return = sess.latest_batch()
            sess.qom_set("/machine", "s1-input-gpio-7f08103c-bit4", 1, "half-press-down")
            try:
                ret_hit = sess.wait_state(
                    "HALF return to HUD",
                    lambda s: (s["route"], s["route_handler"], s["selector"], s["modal"])
                    == (1, 0x58B7D7, 0x1001, 0),
                    limit=16,
                )
            finally:
                sess.qom_set("/machine", "s1-input-gpio-7f08103c-bit4", 0, "half-press-up")
            ret_released = sess.wait_state("returned HUD released", hud_pred, limit=16)
            report["stages"]["returned_hud"] = ret_released
            print(f"[{case_id}] HALF returned naturally to HUD at tick={ret_released['tick']}!", flush=True)

            # 11. Capture Stage 3 fresh Returned HUD frame
            sess.capture_fresh_frame("stage-3-returned-hud", batch_before_return, hud_pred)
            report["checks"]["stage_3_returned_hud_frame"] = True

            # 12. Collect 128 distinct post-return firmware ticks in stable released HUD
            seen_ticks: set[int] = set()
            scan_calls = 0
            first_tick = None
            last_tick = None
            while len(seen_ticks) < 128 and scan_calls < 2048:
                s = sess.scan_once()
                scan_calls += 1
                if not hud_pred(s):
                    raise RuntimeError(f"Post-return HUD state lost at scan {scan_calls}: {s}")
                t = s["tick"]
                if first_tick is None:
                    first_tick = t
                last_tick = t
                seen_ticks.add(t)
            if len(seen_ticks) < 128:
                raise RuntimeError(f"Only collected {len(seen_ticks)}/128 distinct ticks")
            report["post_return_128"] = {
                "distinct_ticks": len(seen_ticks),
                "scan_calls": scan_calls,
                "first_tick": first_tick,
                "last_tick": last_tick,
            }
            report["checks"]["post_return_128_ticks"] = True
            print(f"[{case_id}] Verified 128 distinct post-return HUD ticks ({first_tick}..{last_tick}, {scan_calls} scans)!",
                  flush=True)

            # 13. Record final in-run storage & RPC evidence
            storage_after = sess.blockstats_nvme()
            report["storage_after"] = storage_after
            primary_op29 = [
                r for r in sess.rpc_responses
                if r.get("command") == 0x29 and r.get("context") == [293, 141]
            ]
            followup_op29 = [
                r for r in sess.rpc_responses
                if r.get("command") == 0x29 and r.get("context") != [293, 141]
            ]
            normal_fs_ok = [
                r for r in sess.rpc_responses
                if r.get("command") in (0x2, 0x3, 0x4, 0x16, 0x21, 0x36, 0x37, 0x51, 0x58)
                and r.get("status") == 0
            ]
            report["rpc_summary"] = {
                "total_responses": len(sess.rpc_responses),
                "primary_op29_293_141": primary_op29,
                "followup_op29": followup_op29,
                "normal_fs_zero_responses": len(normal_fs_ok),
            }
            report["frames"] = sess.frames
            report["input_edges"] = sess.input_edges
            report["checks"]["nvme_reads_observed"] = (
                storage_after["rd_operations"] > 0 and storage_after["rd_bytes"] > 0
            )
            report["checks"]["primary_op29_mount_ok"] = (
                len(primary_op29) == 1 and primary_op29[0].get("status") == 0
            )

            # 14. Clean QMP exit & GPU health audit
            exit_info = clean_qmp_quit(emu)
            report["owner_exit"] = exit_info
            report["checks"]["clean_qmp_exit"] = exit_info["clean"]
            gpu_health = check_gpu_health(out_dir / "vm/qemu-trace.log")
            report["gpu_health"] = gpu_health
            report["checks"]["zero_gpu_faults"] = (
                gpu_health["trace_present"] and gpu_health["publications"] > 0
                and gpu_health["fault_count"] == 0
            )
            safety_diff = audit_safety_diff(
                out_dir / "vm/qemu-trace.log",
                out_dir / "vm/qemu-stderr.log",
                allow_nand_write=allow_nand_write,
            )
            report["safety_diff"] = safety_diff
            report["checks"]["safety_diff_clean"] = safety_diff["clean"]
            report["elapsed_s"] = round(time.monotonic() - t_start, 2)
            report["verdict"] = "PASS" if all(report["checks"].values()) else "FAIL"
            save_report()
            return report
        except Exception as err:
            report["error"] = f"{type(err).__name__}: {err}"
            report["elapsed_s"] = round(time.monotonic() - t_start, 2)
            try:
                if emu is not None and emu.proc is not None and emu.proc.poll() is None:
                    report["storage_after"] = sess.blockstats_nvme()
                    report["cores_on_error"] = [
                        {k: hex(v) for k, v in sess.read_regs(i).items() if k in ("pc", "lr", "sp", "cpsr")}
                        for i in range(4)
                    ]
                    report["rpc_count_on_error"] = len(sess.rpc_responses)
            except Exception:
                pass
            if emu is not None and emu.proc is not None and emu.proc.poll() is None:
                report["owner_exit"] = clean_qmp_quit(emu)
            report["gpu_health"] = check_gpu_health(out_dir / "vm/qemu-trace.log")
            report["safety_diff"] = audit_safety_diff(
                out_dir / "vm/qemu-trace.log",
                out_dir / "vm/qemu-stderr.log",
                allow_nand_write=allow_nand_write,
            )
            save_report()
            raise
        finally:
            if uart_conn is not None:
                try:
                    uart_conn.close()
                except Exception:
                    pass
            if emu is not None:
                # Close any remaining sockets/stderr cleanly without double-quit
                try:
                    if emu.proc and emu.proc.poll() is None:
                        emu.proc.kill()
                        emu.proc.wait(timeout=5)
                    if emu.rsp:
                        emu.rsp.close()
                    if emu.qmp:
                        emu.qmp.close()
                    if getattr(emu, "stderr", None):
                        emu.stderr.close()
                except Exception:
                    pass
            for k in list(os.environ):
                if k.startswith("S1_"):
                    del os.environ[k]
            os.environ.update(old_s1_env)


def compare_stage_frames(reports: list[dict]) -> dict:
    """Compare PNG pixels across runs for each stage (exact byte & differing pixel count)."""
    if len(reports) < 2:
        return {}
    ref = reports[0]
    summary = {}
    for stage in ("stage-1-hud", "stage-2-menu", "stage-3-returned-hud"):
        ref_path = Path(ref["frames"][stage]["png_path"])
        with Image.open(ref_path) as im0:
            ref_bytes = im0.convert("RGBA").tobytes()
        comparisons = []
        for other in reports[1:]:
            other_path = Path(other["frames"][stage]["png_path"])
            with Image.open(other_path) as im1:
                other_bytes = im1.convert("RGBA").tobytes()
            if ref_bytes == other_bytes:
                diff_pixels = 0
            else:
                diff_pixels = sum(
                    1 for i in range(0, len(ref_bytes), 4)
                    if ref_bytes[i:i + 4] != other_bytes[i:i + 4]
                )
            comparisons.append({
                "ref": ref["case_id"],
                "other": other["case_id"],
                "exact_match": diff_pixels == 0,
                "diff_pixels": diff_pixels,
                "total_pixels": 1600 * 1200,
            })
        summary[stage] = comparisons
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", help="Single new case ID under _scratch/s1-stock-coldboot/")
    parser.add_argument("--series-prefix", help="Prefix for a multi-run fresh-disk series (e.g. baseline-v1)")
    parser.add_argument("--runs", type=int, default=3, help="Number of fresh-disk runs in --series-prefix mode")
    parser.add_argument("--aba-compare", action="store_true",
                        help="Run Stock A -> Custom B -> Stock A comparison using --series-prefix and --nand")
    parser.add_argument("--audit-case", type=Path,
                        help="Read-only Tier-1 safety diff audit of an existing saved case directory")
    parser.add_argument("--nand", type=Path, help="Custom NAND image path (for third-party firmware evaluation)")
    parser.add_argument("--loader", type=Path, help="Custom loader1 binary path")
    parser.add_argument("--seed", type=Path, help="Custom NVMe seed disk path")
    parser.add_argument("--allow-modified-program", action="store_true",
                        help="Allow loaded program SHA to differ from stock 03_program.bin")
    parser.add_argument("--allow-nand-write", action="store_true",
                        help="Enable S1_NAND_ALLOW_WRITE=1 and permit NAND program/erase in safety audit")
    parser.add_argument("--label", default="stock", help="Firmware label recorded in report")
    parser.add_argument("--timeout", type=float, default=360.0)
    parser.add_argument("--skip-seed-hash", action="store_true",
                        help="Skip hashing the 3 GiB seed file (saves ~5s during dev iteration)")
    args = parser.parse_args(argv)

    if args.audit_case:
        vm_dir = args.audit_case / "vm"
        diff = audit_safety_diff(
            vm_dir / "qemu-trace.log", vm_dir / "qemu-stderr.log",
            allow_nand_write=args.allow_nand_write,
        )
        print(json.dumps(diff, indent=2, ensure_ascii=False))
        return 0 if diff["clean"] else 1

    if args.aba_compare:
        if not args.series_prefix or not args.nand:
            parser.error("--aba-compare requires --series-prefix and --nand <custom_nand>")
        plan = [
            (f"{args.series_prefix}-A1-stock", "stock-A1", None, False),
            (f"{args.series_prefix}-B-custom", args.label if args.label != "stock" else "custom-B",
             args.nand, True),
            (f"{args.series_prefix}-A2-stock", "stock-A2", None, False),
        ]
        results = []
        for cid, lbl, nand_path, mod_ok in plan:
            print(f"\n=== ABA step {lbl}: {cid} ===", flush=True)
            rep = run_coldboot(
                cid, total_seconds=args.timeout, skip_seed_hash=args.skip_seed_hash,
                nand_image=nand_path, loader_bin=args.loader if mod_ok else None,
                seed_disk=args.seed if mod_ok else None,
                allow_modified_program=(mod_ok and args.allow_modified_program),
                allow_nand_write=(mod_ok and args.allow_nand_write),
                label=lbl,
            )
            results.append(rep)
        aba_summary = {
            "schema": "s1-aba-comparison-v1",
            "series_prefix": args.series_prefix,
            "stock_brackets_passed": results[0]["verdict"] == "PASS" and results[2]["verdict"] == "PASS",
            "custom_verdict": results[1]["verdict"],
            "runs": [
                {
                    "case_id": r["case_id"], "label": r.get("label"), "verdict": r["verdict"],
                    "elapsed_s": r.get("elapsed_s"),
                    "loaded_program_matches_stock": r.get("loaded_program_matches_stock"),
                    "storage_after": r.get("storage_after"),
                    "checks": r.get("checks"),
                    "safety_alerts": r.get("safety_diff", {}).get("alerts", []),
                    "frame_sha256": {k: v["readback_sha256"] for k, v in r.get("frames", {}).items()},
                }
                for r in results
            ],
            "frame_comparisons": compare_stage_frames(results) if all(r.get("frames") for r in results) else {},
        }
        out_path = OUT_ROOT / f"{args.series_prefix}-aba-summary.json"
        out_path.write_text(json.dumps(aba_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(aba_summary, indent=2, ensure_ascii=False))
        return 0 if aba_summary["stock_brackets_passed"] and aba_summary["custom_verdict"] == "PASS" else 1

    if not args.case and not args.series_prefix:
        parser.error("Provide --case, --series-prefix, --aba-compare, or --audit-case")

    if args.case:
        report = run_coldboot(
            args.case, total_seconds=args.timeout, skip_seed_hash=args.skip_seed_hash,
            nand_image=args.nand, loader_bin=args.loader, seed_disk=args.seed,
            allow_modified_program=args.allow_modified_program,
            allow_nand_write=args.allow_nand_write, label=args.label,
        )
        print(json.dumps({
            "case_id": report["case_id"],
            "label": report.get("label"),
            "verdict": report["verdict"],
            "elapsed_s": report.get("elapsed_s"),
            "checks": report["checks"],
            "safety_diff": {
                "clean": report.get("safety_diff", {}).get("clean"),
                "alerts": report.get("safety_diff", {}).get("alerts"),
            },
            "storage_after": report.get("storage_after"),
            "rpc_summary": {
                k: v for k, v in report.get("rpc_summary", {}).items()
                if k != "primary_op29_293_141"
            },
            "owner_exit": report.get("owner_exit"),
        }, indent=2, ensure_ascii=False))
        return 0 if report["verdict"] == "PASS" else 1

    reports = []
    passed = 0
    for idx in range(1, args.runs + 1):
        cid = f"{args.series_prefix}-r{idx:02d}"
        print(f"\n=== Starting series run {idx}/{args.runs}: {cid} ===", flush=True)
        rep = run_coldboot(
            cid, total_seconds=args.timeout, skip_seed_hash=(args.skip_seed_hash and idx > 1),
            nand_image=args.nand, loader_bin=args.loader, seed_disk=args.seed,
            allow_modified_program=args.allow_modified_program,
            allow_nand_write=args.allow_nand_write, label=args.label,
        )
        reports.append(rep)
        if rep["verdict"] == "PASS":
            passed += 1
        else:
            print(f"Series aborted on {cid}: verdict={rep['verdict']}", file=sys.stderr)
            break

    series_summary = {
        "schema": "s1-stock-coldboot-series-v1",
        "series_prefix": args.series_prefix,
        "requested_runs": args.runs,
        "completed_runs": len(reports),
        "passed_runs": passed,
        "all_passed": passed == args.runs,
        "runs": [
            {
                "case_id": r["case_id"],
                "verdict": r["verdict"],
                "elapsed_s": r.get("elapsed_s"),
                "storage_after": r.get("storage_after"),
                "rpc_total": r.get("rpc_summary", {}).get("total_responses"),
                "followup_op29": len(r.get("rpc_summary", {}).get("followup_op29", [])),
                "post_return_128": r.get("post_return_128"),
                "gpu_publications": r.get("gpu_health", {}).get("publications"),
                "gpu_faults": r.get("gpu_health", {}).get("fault_count"),
                "safety_clean": r.get("safety_diff", {}).get("clean"),
                "safety_alerts": r.get("safety_diff", {}).get("alerts", []),
                "owner_exit_clean": r.get("owner_exit", {}).get("clean"),
                "qmp_shutdown_reason": ((r.get("owner_exit", {}).get("qmp_shutdown_event") or {}).get("data") or {}).get("reason"),
                "frame_sha256": {k: v["readback_sha256"] for k, v in r.get("frames", {}).items()},
            }
            for r in reports
        ],
        "frame_comparisons": compare_stage_frames(reports) if passed >= 2 else {},
    }
    summary_path = OUT_ROOT / f"{args.series_prefix}-summary.json"
    summary_path.write_text(json.dumps(series_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n=== SERIES SUMMARY ===", flush=True)
    print(json.dumps(series_summary, indent=2, ensure_ascii=False))
    return 0 if series_summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
