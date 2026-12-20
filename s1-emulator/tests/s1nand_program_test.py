#!/usr/bin/env python3
"""S1 NAND writable-MMIO regression harness.

This is deliberately a bare-metal ARM guest probe: all NAND commands and data
transfers are emitted by ARM instructions through 0x70021000.  It exercises the
existing QEMU *research model* only; it does not claim to test a real NAND
chip's ECC, timing, wear, retention, or endurance behaviour.

The harness has no compiler dependency.  It builds a small ARM32 stub with
literal instruction encoders, runs it with the qarm.py QMP/GDB API, reads every
quarter back through the guest data port, and independently snapshots the
model's RAM-backed flash through QMP ``pmemsave``.

Typical use (Linux/WSL):
    S1_QEMU=/path/to/qemu-system-arm \\
      python3 _scratch/qemu_harness/s1nand_program_test.py \\
      --out _scratch/qemu-nand-fidelity-20261203/baseline-tests

The caller may select a different binary with --qemu.  The test clears all
inherited S1_* variables before setting only the variables documented below.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
SCRATCH = ROOT / "_scratch"
sys.path.insert(0, str(SCRATCH))
from qarm import QemuArm  # noqa: E402  (local, stdlib-only helper)


MMIO = 0x70021000
# The existing controller recognizes this PC window as the RTOS physical-row
# helper, even with S1_NAND_BOOT=1.  This keeps readback of pages with row bit 6
# set physical instead of exercising the unrelated loader1 plane-hint mapping.
STUB = 0x00264000
RESULT = 0x00110000
DATA = 0x00200000
FLASH_BASE = 0x100000000
FLASH_SIZE = 1 << 20
PAGE_SIZE = 2112
QUARTER = 520
QOFF = (0, 534, 1060, 1586)
READ_PAGE2 = RESULT + 0x1000
READ_PAGE3 = RESULT + 0x2000
READ_PAGE4 = RESULT + 0x3000
READ_PAGE64 = RESULT + 0x4000
READ_PAGE500 = RESULT + 0x5000
READ_AND = RESULT + 0x6000
READ_FF = RESULT + 0x7000
READ_PAGE63 = RESULT + 0x8000
READ_PAGE127 = RESULT + 0x9000
READ_PAGE128 = RESULT + 0xA000
DONE = 0x4E414E44
PARTIAL_SIZE = 540  # all q0 data/OOB plus 20 bytes of q1; BCH is skipped

# Input-stream offsets in the guest data file.  All streams are even sized so
# the guest can write them with STRH without a byte-tail special case.
SRC_AND = DATA + 0x0000
SRC_FF = DATA + 0x0820
SRC_MASK = DATA + 0x1040
SRC_PARTIAL = DATA + 0x1860
SRC_RESET = DATA + 0x1A80
SRC_OOB = DATA + 0x1AB0
SRC_READONLY = DATA + 0x1AB8

META = {
    "id": 0,
    "initial_status": 4,
    "program_and": 8,
    "program_ff": 12,
    "program_mask": 16,
    "partial": 20,
    "reset100": 24,
    "erase": 28,
    "oob": 32,
    "readonly_program": 36,
    "readonly_erase": 40,
    "oob_error": 44,
    "oob_erase": 48,
    "oob_erase_error": 52,
    "done": 56,
}


# ---------------------------------------------------------------------------
# Tiny ARM assembler (ARM state, little-endian, no compiler/toolchain needed)


def movw(rd: int, imm: int) -> int:
    return 0xE3000000 | ((imm >> 12) << 16) | (rd << 12) | (imm & 0xFFF)


def movt(rd: int, imm: int) -> int:
    return 0xE3400000 | ((imm >> 12) << 16) | (rd << 12) | (imm & 0xFFF)


def add_imm(rd: int, rn: int, imm: int) -> int:
    if not 0 <= imm <= 0xFFF:
        raise ValueError("add immediate out of range")
    return 0xE2800000 | (rn << 16) | (rd << 12) | imm


def subs_imm(rd: int, rn: int, imm: int) -> int:
    if not 0 <= imm <= 0xFFF:
        raise ValueError("subs immediate out of range")
    return 0xE2500000 | (rn << 16) | (rd << 12) | imm


def ins_ldrh(rd: int, rn: int, off: int = 0) -> int:
    return 0xE1D000B0 | (rn << 16) | (rd << 12) | (((off >> 8) & 0xF) << 8) | (off & 0xF)


def ins_strh(rd: int, rn: int, off: int = 0) -> int:
    return 0xE1C000B0 | (rn << 16) | (rd << 12) | (((off >> 8) & 0xF) << 8) | (off & 0xF)


def ins_ldr(rd: int, rn: int, off: int = 0) -> int:
    return 0xE5900000 | (rn << 16) | (rd << 12) | (off & 0xFFF)


def ins_str(rd: int, rn: int, off: int = 0) -> int:
    return 0xE5800000 | (rn << 16) | (rd << 12) | (off & 0xFFF)


class Asm:
    def __init__(self) -> None:
        self.words: List[int] = []
        self.labels: Dict[str, int] = {}
        self.fixups: List[Tuple[int, str, int]] = []

    def word(self, value: int) -> None:
        self.words.append(value & 0xFFFFFFFF)

    def label(self, name: str) -> None:
        if name in self.labels:
            raise ValueError("duplicate label " + name)
        self.labels[name] = len(self.words)

    def bne(self, name: str) -> None:
        self.fixups.append((len(self.words), name, 0x1))
        self.word(0)

    def patch(self) -> None:
        for index, name, cond in self.fixups:
            if name not in self.labels:
                raise ValueError("unresolved label " + name)
            # ARM branch PC is address of this instruction + 8, i.e. index+2.
            delta = self.labels[name] - (index + 2)
            if not -(1 << 23) <= delta < (1 << 23):
                raise ValueError("branch out of range")
            self.words[index] = (cond << 28) | 0x0A000000 | (delta & 0xFFFFFF)

    def bytes(self) -> bytes:
        self.patch()
        return struct.pack("<%dI" % len(self.words), *self.words)


# ---------------------------------------------------------------------------
# Guest program construction


def load_imm(a: Asm, reg: int, value: int) -> None:
    a.word(movw(reg, value & 0xFFFF))
    a.word(movt(reg, (value >> 16) & 0xFFFF))


def set_address(a: Asm, page: int, col: int = 0) -> None:
    # r6 points at +0x12, so +0/+2/+4 are column, row low, row high.
    a.word(movw(0, col & 0xFFFF))
    a.word(ins_strh(0, 6, 0))
    a.word(movw(0, page & 0xFFFF))
    a.word(ins_strh(0, 6, 2))
    a.word(movw(0, (page >> 16) & 0xFFFF))
    a.word(ins_strh(0, 6, 4))


def command(a: Asm, value: int) -> None:
    a.word(movw(0, value & 0xFFFF))
    a.word(ins_strh(0, 9, 4))


def store_halfword(a: Asm, base_reg: int, offset: int, addr_reg: int = 0) -> None:
    a.word(ins_ldrh(addr_reg, base_reg, offset))
    a.word(ins_str(addr_reg, 10, offset))


def write_stream(a: Asm, src: int, halfwords: int, name: str) -> None:
    load_imm(a, 8, src)
    a.word(movw(2, halfwords))
    a.label(name + "_loop")
    a.word(ins_ldrh(0, 8, 0))
    a.word(ins_strh(0, 3, 0))
    a.word(add_imm(8, 8, 2))
    a.word(subs_imm(2, 2, 1))
    a.bne(name + "_loop")


def read_stream(a: Asm, dst: int, name: str) -> None:
    load_imm(a, 8, dst)
    a.word(movw(2, 260))
    a.label(name + "_loop")
    a.word(ins_ldrh(0, 3, 0))
    a.word(ins_strh(0, 8, 0))
    a.word(add_imm(8, 8, 2))
    a.word(subs_imm(2, 2, 1))
    a.bne(name + "_loop")


def read_page(a: Asm, page: int, dst: int, name: str) -> None:
    set_address(a, page, 0)
    command(a, 0x038E)
    for q in range(4):
        read_stream(a, dst + q * QUARTER, "%s_q%d" % (name, q))
        if q != 3:
            command(a, 0x0700)


def read_status(a: Asm, result_offset: int, error_offset: Optional[int] = None) -> None:
    command(a, 0x8002)
    a.word(ins_ldrh(0, 9, 8))
    a.word(ins_str(0, 10, result_offset))
    if error_offset is not None:
        a.word(ins_ldrh(0, 7, 2))
        a.word(ins_str(0, 10, error_offset))


def program(a: Asm, page: int, src: int, halfwords: int, result_offset: int, name: str) -> None:
    set_address(a, page, 0)
    command(a, 0x0100)
    command(a, 0x680E)
    write_stream(a, src, halfwords, name + "_write")
    command(a, 0x7800)
    read_status(a, result_offset)


def build_stub(readonly: bool = False) -> bytes:
    """Build one guest stub; read-only mode runs the negative write checks."""
    a = Asm()
    load_imm(a, 9, MMIO)       # NAND base
    a.word(add_imm(3, 9, 0x1C))  # data port
    a.word(add_imm(6, 9, 0x12))  # address fields
    a.word(add_imm(7, 9, 0x40))  # error/status base
    load_imm(a, 10, RESULT)     # result metadata base

    command(a, 0x8006)          # READ ID
    a.word(ins_ldrh(0, 9, 8))
    a.word(ins_str(0, 10, META["id"]))
    command(a, 0x8002)          # initial READ STATUS
    a.word(ins_ldrh(0, 9, 8))
    a.word(ins_str(0, 10, META["initial_status"]))

    if readonly:
        # The same guest traffic is intentional: a read-only model must ignore
        # PROGRAM/ERASE while still acknowledging STATUS.
        program(a, 2, SRC_READONLY, 4, META["readonly_program"], "ro_program")
        set_address(a, 65, 0)
        command(a, 0x0182)
        read_status(a, META["readonly_erase"])
        read_page(a, 2, READ_PAGE2, "ro_page2")
        read_page(a, 64, READ_PAGE64, "ro_page64")
    else:
        # Repeated PROGRAMs prove NAND's one-way bit semantics.  The second
        # all-FF write must not restore zeros, and the third write can only
        # clear additional bits.
        program(a, 2, SRC_AND, 1040, META["program_and"], "and1")
        read_page(a, 2, READ_AND, "after_and")
        program(a, 2, SRC_FF, 1040, META["program_ff"], "ff")
        read_page(a, 2, READ_FF, "after_ff")
        program(a, 2, SRC_MASK, 1040, META["program_mask"], "mask")
        read_page(a, 2, READ_PAGE2, "page2")

        # Cross q0 data/OOB and stop 20 bytes into q1.  Every unwritten data,
        # OOB and BCH byte must survive; pmemsave also observes hidden bytes.
        program(a, 3, SRC_PARTIAL, PARTIAL_SIZE // 2, META["partial"], "partial")
        read_page(a, 3, READ_PAGE3, "page3")

        # Abort a half-written page with command 0x100, tested separately with
        # S1_NAND_BOOT=0 and S1_NAND_BOOT=1 by the host driver.
        set_address(a, 4, 0)
        command(a, 0x0100)
        command(a, 0x680E)
        write_stream(a, SRC_RESET, 20, "reset100_write")
        command(a, 0x0100)
        read_status(a, META["reset100"])
        read_page(a, 4, READ_PAGE4, "page4")

        # Page 65 lies in the 64-page erase block 64..127.  The host checks
        # both block boundaries and the preserved factory bad marker.
        set_address(a, 65, 0)
        command(a, 0x0182)
        read_status(a, META["erase"])
        read_page(a, 64, READ_PAGE64, "page64")
        read_page(a, 63, READ_PAGE63, "page63")
        read_page(a, 127, READ_PAGE127, "page127")
        read_page(a, 128, READ_PAGE128, "page128")

        # Both an invalid page and the final truncated erase block are rejected.
        program(a, 500, SRC_OOB, 4, META["oob"], "oob")
        a.word(ins_ldrh(0, 7, 2))
        a.word(ins_str(0, 10, META["oob_error"]))
        read_page(a, 500, READ_PAGE500, "page500")
        set_address(a, 490, 0)  # block 448..511 extends past the 1 MiB image
        command(a, 0x0182)
        read_status(a, META["oob_erase"], META["oob_erase_error"])

    load_imm(a, 0, DONE)
    a.word(ins_str(0, 10, META["done"]))
    # Park the owner CPU; qarm.py pauses externally after this point.
    a.word(0xEAFFFFFE)
    stub = a.bytes()
    if STUB + len(stub) >= 0x26C200:
        raise AssertionError("guest escaped controller physical-row PC window")
    return stub


# ---------------------------------------------------------------------------
# Deterministic fixtures and expected model


def fill_page(image: bytearray, page: int, value: int) -> None:
    base = page * PAGE_SIZE
    image[base:base + PAGE_SIZE] = bytes([value & 0xFF]) * PAGE_SIZE


def make_fixture(path: Path) -> bytes:
    image = bytearray(b"\xff" * FLASH_SIZE)
    # Distinct pages make boundary and tail mistakes visible in both pmemsave
    # and guest data-port readback.
    fill_page(image, 2, 0xFF)
    for i in range(PAGE_SIZE):
        image[3 * PAGE_SIZE + i] = (0x30 + i * 7) & 0xFF
        image[4 * PAGE_SIZE + i] = 0x5A
    for page in range(64, 128):
        fill_page(image, page, (0x70 + page) & 0xFF)
    fill_page(image, 63, 0x3C)
    fill_page(image, 128, 0xC3)
    image[64 * PAGE_SIZE + 512] = 0x00  # factory bad-block marker
    # Non-FF BCH tails on page 2 ensure full/partial PROGRAM never overwrites
    # bytes outside the exposed 4*520-byte stream.
    for q, value in enumerate((0xA2, 0xB3, 0xC4, 0xD5)):
        start = 2 * PAGE_SIZE + QOFF[q] + QUARTER
        end = 2 * PAGE_SIZE + (QOFF[q + 1] if q < 3 else PAGE_SIZE)
        image[start:end] = bytes([value]) * (end - start)
    path.write_bytes(image)
    return bytes(image)


def make_guest_data(path: Path) -> None:
    data = bytearray(0x1AC0)
    # Full pattern 1: each quarter has a different clear mask.
    for q, value in enumerate((0xF0, 0xCC, 0xAA, 0x81)):
        data[q * QUARTER:(q + 1) * QUARTER] = bytes([value]) * QUARTER
    data[0x0820:0x0820 + 2080] = b"\xff" * 2080
    for q, value in enumerate((0x0F, 0x03, 0x55, 0x7F)):
        off = 0x1040 + q * QUARTER
        data[off:off + QUARTER] = bytes([value]) * QUARTER
    data[SRC_PARTIAL - DATA:SRC_PARTIAL - DATA + PARTIAL_SIZE] = bytes(
        (0xE0 + i) & 0xFF for i in range(PARTIAL_SIZE))
    data[SRC_RESET - DATA:SRC_RESET - DATA + 40] = bytes(
        (0x11 + i * 3) & 0xFF for i in range(40))
    data[SRC_OOB - DATA:SRC_OOB - DATA + 8] = bytes([0x00, 0xFF, 0x55, 0xAA, 0x12, 0x34, 0x56, 0x78])
    data[SRC_READONLY - DATA:SRC_READONLY - DATA + 8] = bytes([0x00, 0x00, 0xFF, 0xFF, 0x5A, 0xA5, 0xC3, 0x3C])
    if len(data) != 0x1AC0 or SRC_PARTIAL + PARTIAL_SIZE > SRC_RESET:
        raise AssertionError("guest data stream lengths overlap")
    path.write_bytes(data)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expected_flash(original: bytes, writable: bool, stage: str = "final") -> bytearray:
    out = bytearray(original)
    if not writable:
        return out
    if len(original) != FLASH_SIZE or stage not in ("and", "ff", "final"):
        raise AssertionError("unexpected fixture size or expectation stage")

    def program(page: int, src: bytes, count: int) -> None:
        base = page * PAGE_SIZE
        for pos in range(min(count, 2080)):
            q, i = divmod(pos, QUARTER)
            # The model's commit stream lands only in qoff[]; it never maps
            # bytes to BCH tails.
            out[base + QOFF[q] + i] &= src[pos]

    and_src = b"".join(bytes([v]) * QUARTER for v in (0xF0, 0xCC, 0xAA, 0x81))
    ff_src = b"\xff" * 2080
    mask_src = b"".join(bytes([v]) * QUARTER for v in (0x0F, 0x03, 0x55, 0x7F))
    partial = bytes((0xE0 + i) & 0xFF for i in range(PARTIAL_SIZE))
    program(2, and_src, 2080)
    if stage == "and":
        return out
    program(2, ff_src, 2080)
    if stage == "ff":
        return out
    program(2, mask_src, 2080)
    program(3, partial, PARTIAL_SIZE)
    # reset100 intentionally has no commit
    base = 64 * PAGE_SIZE
    marker = out[base + 512]
    out[base:base + 64 * PAGE_SIZE] = b"\xff" * (64 * PAGE_SIZE)
    if marker == 0:
        out[base + 512] = 0
    # OOB PROGRAM is rejected before touching the image.
    return out


def port_page(image: bytes, page: int) -> bytes:
    out = bytearray()
    base = page * PAGE_SIZE
    for q, off in enumerate(QOFF):
        if base + off + 512 > len(image):
            data = b"\xff" * 512
            spare = b"\xff" * 8
        else:
            data = image[base + off:base + off + 512]
            spare = bytearray(image[base + off + 512:base + off + 520])
            if q != 0:
                spare[7] = 0xFF  # controller hides q1..q3 BCH-adjacent byte
            spare = bytes(spare)
        out += data + spare
    return bytes(out)


# ---------------------------------------------------------------------------
# One QEMU run and result checking


def clear_s1_env() -> None:
    for key in list(os.environ):
        if key.startswith("S1_"):
            os.environ.pop(key, None)


def park_other_cpus(emu: QemuArm, base: int, stub: bytes) -> int:
    cpus = emu.qmp.cmd("query-cpus-fast")
    park = base + len(stub) - 4
    if stub[-4:] != bytes.fromhex("feffffea"):
        raise AssertionError("stub park instruction missing")
    for cpu in range(1, len(cpus)):
        emu.select_thread(cpu)
        emu.write_reg("cpsr", 0x1D3)
        emu.write_reg("pc", park)
    emu.select_thread(0)
    return len(cpus)


def pmemsave(emu: QemuArm, path: Path) -> None:
    """Snapshot model RAM; direct QMP first, HMP compatibility fallback."""
    path = path.resolve()
    try:
        # This is the form used by the S1 QEMU build's QMP command surface.
        emu.qmp.cmd("pmemsave", {
            "val": FLASH_BASE,
            "size": FLASH_SIZE,
            "filename": str(path),
        })
    except Exception:
        # Older QEMU releases expose pmemsave only through HMP.  Keep the
        # direct QMP call above as the normative path, then use a quoted HMP
        # fallback so spaces/hyphens in --out cannot be parsed as arguments.
        emu.qmp.cmd("human-monitor-command", {
            "command-line": "pmemsave 0x%x 0x%x \"%s\"" %
                            (FLASH_BASE, FLASH_SIZE, str(path)),
        })
    if not path.exists() or path.stat().st_size != FLASH_SIZE:
        raise RuntimeError("pmemsave did not produce a 1 MiB flash dump")


def read_guest(emu: QemuArm, address: int, size: int) -> bytes:
    return emu.read_mem(address, size)


def run_one(
    qemu: str,
    out: Path,
    mode: str,
    boot: int,
    machine: str,
    ram: str,
    seconds: float,
    original: bytes,
    image_path: Path,
    vectors_path: Path,
    guest_data_path: Path,
) -> Dict[str, object]:
    writable = mode == "writable"
    run_dir = out / ("%s-boot%d" % (mode, boot))
    run_dir.mkdir(parents=True, exist_ok=False)
    stub_path = run_dir / "guest-stub.bin"
    stub = build_stub(readonly=not writable)
    stub_path.write_bytes(stub)

    clear_s1_env()
    os.environ.update({
        "S1_NAND": "1",
        "S1_NAND_MB": "1",
        "S1_NAND_ID": "98aa",
        "S1_NAND_IMAGE": str(image_path.resolve()),
        "S1_NAND_TRACE": "1",
        "S1_NAND_BOOT": "1" if boot else "0",
    })
    if writable:
        os.environ["S1_NAND_ALLOW_WRITE"] = "1"

    record: Dict[str, object] = {
        "mode": mode,
        "boot": boot,
        "machine": machine,
        "writable": writable,
        "qemu": qemu,
        "run_dir": str(run_dir),
        "checks": {},
    }
    before_hash = sha256(image_path)
    input_hashes = {str(p): sha256(p) for p in (image_path, vectors_path, guest_data_path)}
    record["s1_environment"] = {k: v for k, v in os.environ.items() if k.startswith("S1_")}
    record["input_hashes_before"] = input_hashes
    try:
        loads = [(vectors_path, 0), (stub_path, STUB), (guest_data_path, DATA)]
        with QemuArm(qemu, run_dir, machine=machine, ram=ram,
                     cpu="cortex-a7", smp=1, loads=loads) as emu:
            cpu_count = park_other_cpus(emu, STUB, stub)
            record["cpu_count"] = cpu_count
            for reg in range(16):
                emu.write_reg(reg, 0)
            emu.write_reg("cpsr", 0x1D3)
            emu.write_reg("sp", 0x00200000)
            emu.write_reg("pc", STUB)
            record["qemu_pid"] = emu.proc.pid
            emu.resume()
            time.sleep(seconds)
            if not emu.pause():
                raise RuntimeError("private VM did not pause")
            record["guest_final_pc"] = emu.read_reg("pc")
            metadata = read_guest(emu, RESULT, 64)
            addresses = {"page2": READ_PAGE2, "page64": READ_PAGE64}
            if writable:
                addresses.update({
                    "page3": READ_PAGE3, "page4": READ_PAGE4,
                    "page500": READ_PAGE500, "after_and": READ_AND,
                    "after_ff": READ_FF, "page63": READ_PAGE63,
                    "page127": READ_PAGE127, "page128": READ_PAGE128,
                })
            actual_reads = {name: read_guest(emu, addr, 4 * QUARTER)
                            for name, addr in addresses.items()}
            dump = run_dir / "flash-pmemsave.bin"
            pmemsave(emu, dump)
        # qarm terminates only its own child.  Reap it before starting another VM.
        record["qemu_exitcode"] = emu.proc.wait(timeout=5)
        after_flash = dump.read_bytes()
        (run_dir / "guest-metadata.bin").write_bytes(metadata)
        for name, data in actual_reads.items():
            (run_dir / ("guest-" + name + ".bin")).write_bytes(data)
        actual_meta = {name: struct.unpack_from("<I", metadata, off)[0]
                       for name, off in META.items()}
        expected = expected_flash(original, writable)
        (run_dir / "flash-expected.bin").write_bytes(expected)
        expected_reads = {name: port_page(expected, int(name[4:]))
                          for name in actual_reads if name.startswith("page")}
        if writable:
            expected_reads["after_and"] = port_page(expected_flash(original, True, "and"), 2)
            expected_reads["after_ff"] = port_page(expected_flash(original, True, "ff"), 2)
        for name, data in expected_reads.items():
            (run_dir / ("expected-" + name + ".bin")).write_bytes(data)

        def page_bytes(image: bytes, page: int) -> bytes:
            return image[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]

        def bch_bytes(image: bytes, page: int) -> bytes:
            raw = page_bytes(image, page)
            return b"".join(raw[off + QUARTER:(QOFF[q + 1] if q < 3 else PAGE_SIZE)]
                            for q, off in enumerate(QOFF))

        quarter_checks = {
            name: [actual_reads[name][q * QUARTER:(q + 1) * QUARTER] ==
                   expected_reads[name][q * QUARTER:(q + 1) * QUARTER]
                   for q in range(4)] for name in actual_reads
        }
        checks: Dict[str, bool] = {}
        checks["guest_completed"] = (actual_meta["done"] == DONE and
                                      record["guest_final_pc"] == STUB + len(stub) - 4)
        checks["guest_id"] = (actual_meta["id"] & 0xFFFF) == 0xAA98
        checks["initial_status"] = (actual_meta["initial_status"] & 0xFF) == 0xC0
        checks["pmemsave_size"] = len(after_flash) == FLASH_SIZE
        checks["pmemsave_expected"] = after_flash == bytes(expected)
        checks["input_image_unchanged"] = (sha256(image_path) == before_hash ==
                                             hashlib.sha256(original).hexdigest())
        checks["all_input_hashes_unchanged"] = all(sha256(Path(p)) == h for p, h in input_hashes.items())
        checks["guest_readback_each_quarter"] = all(all(v) for v in quarter_checks.values())
        if writable:
            checks["program_status"] = all((actual_meta[k] & 0xFF) == 0xC0
                                            for k in ("program_and", "program_ff", "program_mask", "partial", "reset100", "erase"))
            checks["oob_status_fail"] = ((actual_meta["oob"] & 0xFF) == 0xC1 and
                                          actual_meta["oob_error"] == 0x100)
            checks["oob_erase_status_fail"] = ((actual_meta["oob_erase"] & 0xFF) == 0xC1 and
                                                actual_meta["oob_erase_error"] == 0x100)
            checks["first_program_all_quarters"] = all(quarter_checks["after_and"])
            checks["program_ff_never_restores_zero"] = (all(quarter_checks["after_ff"]) and
                                                        actual_reads["after_ff"] == actual_reads["after_and"])
            checks["repeated_program_bitwise_and"] = all(quarter_checks["page2"])
            checks["partial_preserves_tail_oob"] = (all(quarter_checks["page3"]) and
                page_bytes(after_flash, 3) == page_bytes(expected, 3))
            checks["bch_tails_preserved"] = all(bch_bytes(after_flash, p) == bch_bytes(original, p)
                                               for p in (2, 3, 4))
            checks["reset100_aborts_half_write"] = (all(quarter_checks["page4"]) and
                page_bytes(after_flash, 4) == page_bytes(original, 4))
            block_start, block_end = 64 * PAGE_SIZE, 128 * PAGE_SIZE
            checks["erase64_entire_block_and_marker"] = (
                after_flash[block_start:block_end] == expected[block_start:block_end] and
                all(quarter_checks["page64"]) and all(quarter_checks["page127"]))
            checks["erase64_neighbor_isolation"] = all(
                page_bytes(after_flash, p) == page_bytes(original, p) and all(quarter_checks["page%d" % p])
                for p in (63, 128))
            checks["out_of_range_operations_no_corruption"] = (
                after_flash[129 * PAGE_SIZE:] == original[129 * PAGE_SIZE:] and
                all(quarter_checks["page500"]))
        else:
            checks["readonly_program_status"] = (actual_meta["readonly_program"] & 0xFF) == 0xC0
            checks["readonly_erase_status"] = (actual_meta["readonly_erase"] & 0xFF) == 0xC0
            checks["readonly_content"] = after_flash == original and checks["guest_readback_each_quarter"]
        record["guest_quarter_checks"] = quarter_checks
        record["guest_readback_sha256"] = {name: hashlib.sha256(data).hexdigest()
                                            for name, data in actual_reads.items()}
        record["flash_mismatch_count"] = sum(a != b for a, b in zip(after_flash, expected))
        record["flash_first_mismatches"] = [i for i, (a, b) in enumerate(zip(after_flash, expected)) if a != b][:32]
        record["metadata"] = actual_meta
        record["flash_sha256"] = hashlib.sha256(after_flash).hexdigest()
        record["expected_flash_sha256"] = hashlib.sha256(bytes(expected)).hexdigest()
        record["input_sha256_before"] = before_hash
        record["input_sha256_after"] = sha256(image_path)
        record["checks"] = checks
        record["ok"] = all(checks.values())
    except Exception as exc:
        record["ok"] = False
        record["error"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        record["input_hashes_after"] = {p: sha256(Path(p)) for p in input_hashes}
        if record["input_hashes_after"] != input_hashes:
            record["ok"] = False
            record["input_corruption"] = True
        clear_s1_env()
    (run_dir / "result.json").write_text(json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
    return record


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--qemu", default=os.environ.get("S1_QEMU"),
                    help="qemu-system-arm path (defaults to S1_QEMU)")
    ap.add_argument("--out", type=Path,
                    default=Path("_scratch/qemu-nand-fidelity-20261203/program-tests"),
                    help="new output directory; never uses an old suite directory")
    ap.add_argument("--machine", default="s5-rtos",
                    choices=("s5-rtos", "s1-rtos", "s1-linux"))
    ap.add_argument("--ram", default="64M")
    ap.add_argument("--seconds", type=float, default=1.5)
    args = ap.parse_args(argv)
    if not args.qemu:
        ap.error("--qemu or S1_QEMU is required")
    qemu = str(Path(args.qemu).resolve())
    if not Path(qemu).is_file():
        ap.error("QEMU binary does not exist: %s" % qemu)
    if args.seconds <= 0:
        ap.error("--seconds must be positive")
    vector_src = SCRATCH / "s1_plain" / "02_loader3.bin"
    if not vector_src.is_file() or vector_src.stat().st_size < 0xC00:
        ap.error("missing or short ARM vector fixture: %s" % vector_src)
    qemu_hash = sha256(Path(qemu))
    source_hash = sha256(HERE)
    vector_hash = sha256(vector_src)
    clear_s1_env()

    out = args.out.resolve()
    if out.exists():
        existing = sorted(p.name for p in out.iterdir()) if out.is_dir() else ["<not a directory>"]
        ap.error("refusing to overwrite existing suite directory %s; entries=%s" % (out, existing[:20]))
    out.mkdir(parents=True, exist_ok=False)
    image_path = out / "fixture-input.bin"
    guest_data_path = out / "guest-data.bin"
    vectors_path = out / "vectors.bin"
    original = make_fixture(image_path)
    if len(original) != FLASH_SIZE:
        raise AssertionError("fixture must be exactly 1 MiB")
    make_guest_data(guest_data_path)
    vectors_path.write_bytes(vector_src.read_bytes()[:0xC00])

    runs: List[Dict[str, object]] = []
    for boot in (0, 1):
        runs.append(run_one(qemu, out, "writable", boot, args.machine, args.ram,
                            args.seconds, original, image_path, vectors_path,
                            guest_data_path))
    # Read-only is run once; boot-loader compatibility is orthogonal because no
    # write is accepted in this mode.
    runs.append(run_one(qemu, out, "readonly", 0, args.machine, args.ram,
                        args.seconds, original, image_path, vectors_path,
                        guest_data_path))
    report = {
        "schema": "s1nand-program-mmio-regression/v2",
        "scope": "existing QEMU s1-nand MMIO model; not physical NAND ECC/timing/endurance",
        "qemu": qemu,
        "qemu_sha256_before": qemu_hash,
        "qemu_sha256_after": sha256(Path(qemu)),
        "test_source_sha256": source_hash,
        "test_source_unchanged": sha256(HERE) == source_hash,
        "vector_source_unchanged": sha256(vector_src) == vector_hash,
        "guest_stub_address": hex(STUB),
        "guest_read_mode": "physical-row PC window in both boot modes",
        "command": [sys.executable, str(HERE)] + list(sys.argv[1:] if argv is None else argv),
        "out": str(out.resolve()),
        "fixture_sha256": sha256(image_path),
        "fixture_bytes": len(original),
        "runs": runs,
        "ok": (all(bool(r.get("ok")) for r in runs) and sha256(Path(qemu)) == qemu_hash and
               sha256(HERE) == source_hash and sha256(vector_src) == vector_hash),
    }
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    for result in runs:
        print("%-17s boot=%d %s" %
              (result["mode"], result["boot"], "PASS" if result.get("ok") else "FAIL"))
        if result.get("error"):
            print("  error: %s" % result["error"])
        for name, value in sorted(dict(result.get("checks", {})).items()):
            print("  %-36s %s" % (name, "PASS" if value else "FAIL"))
    print("REPORT: %s" % (out / "report.json"))
    print("RESULT: %s" % ("PASS" if report["ok"] else "FAIL"))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
