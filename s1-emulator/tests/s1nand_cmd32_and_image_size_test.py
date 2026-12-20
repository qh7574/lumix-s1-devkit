#!/usr/bin/env python3
"""Regression test for s1-nand 32-bit +0x02 command writes, strict S1_NAND_IMAGE size checks,
and quarter-aligned column program / strict write-overflow handling.
"""
from __future__ import annotations

import os
from pathlib import Path
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
SCRATCH = ROOT / "_scratch"
sys.path.insert(0, str(ROOT / "s1-emulator/runner"))
from qarm import QemuArm

QEMU = Path(os.environ.get("S1_QEMU", str(ROOT / "s1-emulator/bin/qemu-system-arm")))
OUT = SCRATCH / "s1-nand-fix-verify/test-cmd32-imgsize"
LOADER3 = SCRATCH / "s1_plain/02_loader3.bin"
FLASH_SIZE = 1 << 20
STUB = 0x00100000
RESULT = 0x00103000
BUF = 0x00100800
DONE = 0x33324F4B  # "KO23" / marker


def movw(rd: int, imm: int) -> int:
    return 0xE3000000 | ((imm >> 12) << 16) | (rd << 12) | (imm & 0xFFF)


def movt(rd: int, imm: int) -> int:
    return 0xE3400000 | ((imm >> 12) << 16) | (rd << 12) | (imm & 0xFFF)


def ins_ldrh(rd: int, rn: int, off: int) -> int:
    return 0xE1D000B0 | (rn << 16) | (rd << 12) | (((off >> 4) & 0xF) << 8) | (off & 0xF)


def ins_strh(rd: int, rn: int, off: int) -> int:
    return 0xE1C000B0 | (rn << 16) | (rd << 12) | (((off >> 4) & 0xF) << 8) | (off & 0xF)


def ins_ldr(rd: int, rn: int, off: int) -> int:
    return 0xE5900000 | (rn << 16) | (rd << 12) | (off & 0xFFF)


def ins_str(rd: int, rn: int, off: int) -> int:
    return 0xE5800000 | (rn << 16) | (rd << 12) | (off & 0xFFF)


def add_imm(rd: int, rn: int, imm: int) -> int:
    return 0xE2800000 | (rn << 16) | (rd << 12) | imm


def subs_imm(rd: int, rn: int, imm: int) -> int:
    return 0xE2500000 | (rn << 16) | (rd << 12) | imm


def build_guest_stub() -> bytes:
    w: list[int] = []

    def word(v: int) -> None:
        w.append(v & 0xFFFFFFFF)

    # r9 = 0x70021000 (NAND MMIO), r10 = RESULT
    word(movw(9, 0x1000))
    word(movt(9, 0x7002))
    word(movw(10, RESULT & 0xFFFF))
    word(movt(10, (RESULT >> 16) & 0xFFFF))

    # 1. 32-bit STR at +0x02: low halfword (+0x02) = 0x0208 (xfer len), high halfword (+0x04) = 0x8006 (READ ID)
    word(movw(0, 0x0208))
    word(movt(0, 0x8006))
    word(ins_str(0, 9, 0x02))
    word(ins_ldrh(1, 9, 0x08))   # chip ID -> RESULT+0x00 (want 0xaa98)
    word(ins_str(1, 10, 0x00))
    word(ins_ldrh(2, 9, 0x02))   # preserved +0x02 -> RESULT+0x04 (want 0x0208)
    word(ins_str(2, 10, 0x04))

    # 2. Set page=0, col=0; issue 32-bit STR at +0x02 with (+0x02=0x0208, +0x04=0x038E READ PAGE)
    word(movw(0, 0))
    word(ins_strh(0, 9, 0x12))
    word(ins_strh(0, 9, 0x14))
    word(ins_strh(0, 9, 0x16))
    word(movw(0, 0x0208))
    word(movt(0, 0x038E))
    word(ins_str(0, 9, 0x02))
    # Drain first 8 bytes (4 halfwords) from +0x1c into BUF
    word(movw(3, 0x101C))
    word(movt(3, 0x7002))
    word(movw(8, BUF & 0xFFFF))
    word(movt(8, (BUF >> 16) & 0xFFFF))
    word(movw(2, 4))
    loop = len(w)
    word(ins_ldrh(0, 3, 0))
    word(ins_strh(0, 8, 0))
    word(add_imm(8, 8, 2))
    word(subs_imm(2, 2, 1))
    w.append(0x1A000000 | ((loop - (len(w) + 2)) & 0xFFFFFF))
    word(movw(4, BUF & 0xFFFF))
    word(movt(4, (BUF >> 16) & 0xFFFF))
    word(ins_ldr(0, 4, 0))
    word(ins_str(0, 10, 0x08))   # page0 bytes 0..3 -> RESULT+0x08
    word(ins_ldr(0, 4, 4))
    word(ins_str(0, 10, 0x0C))   # page0 bytes 4..7 -> RESULT+0x0C

    # 3. Quarter-1 program test: page=2, col=534 (q1), write 4 bytes 0x11223344, commit via 32-bit STR at +0x02 (0x8002)
    word(movw(0, 534))
    word(ins_strh(0, 9, 0x12))
    word(movw(0, 2))
    word(ins_strh(0, 9, 0x14))
    word(movw(0, 0))
    word(ins_strh(0, 9, 0x16))
    word(movw(0, 0x0208))
    word(movt(0, 0x683E))
    word(ins_str(0, 9, 0x02))
    word(movw(0, 0x3344))
    word(ins_strh(0, 3, 0))
    word(movw(0, 0x1122))
    word(ins_strh(0, 3, 0))
    word(movw(0, 0x0208))
    word(movt(0, 0x8002))        # commit + READ STATUS via 32-bit STR at +0x02
    word(ins_str(0, 9, 0x02))
    word(ins_ldrh(1, 9, 0x08))
    word(ins_str(1, 10, 0x10))   # status -> RESULT+0x10 (want 0xc0)

    # Read back page=2 col=534 (q1) and page=2 col=0 (q0, must stay 0xFFFFFFFF)
    word(movw(0, 0x0010))
    word(ins_strh(0, 9, 0x30))   # flush FIFO
    word(movw(0, 534))
    word(ins_strh(0, 9, 0x12))
    word(movw(0, 0x0208))
    word(movt(0, 0x038E))
    word(ins_str(0, 9, 0x02))
    word(ins_ldrh(0, 3, 0))
    word(ins_ldrh(1, 3, 0))
    word(ins_str(0, 10, 0x14))   # q1 hw0 -> RESULT+0x14 (want 0x3344)
    word(ins_str(1, 10, 0x18))   # q1 hw1 -> RESULT+0x18 (want 0x1122)

    word(movw(0, 0x0010))
    word(ins_strh(0, 9, 0x30))   # flush FIFO
    word(movw(0, 0))
    word(ins_strh(0, 9, 0x12))
    word(movw(0, 0x0208))
    word(movt(0, 0x038E))
    word(ins_str(0, 9, 0x02))
    word(ins_ldrh(0, 3, 0))
    word(ins_str(0, 10, 0x1C))   # q0 hw0 -> RESULT+0x1C (want 0xffff)

    # Done sentinel
    word(movw(0, DONE & 0xFFFF))
    word(movt(0, (DONE >> 16) & 0xFFFF))
    word(ins_str(0, 10, 0x20))
    word(0xEAFFFFFE)             # park: b .
    return struct.pack(f"<{len(w)}I", *w)


def test_image_size_rejection() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    short_img = OUT / "short.bin"
    long_img = OUT / "long.bin"
    missing_img = OUT / "does-not-exist.bin"
    short_img.write_bytes(b"\xff" * (FLASH_SIZE - 1))
    long_img.write_bytes(b"\xff" * (FLASH_SIZE + 1))
    if missing_img.exists():
        missing_img.unlink()

    cases = [
        ("missing", missing_img, "cannot read S1_NAND_IMAGE"),
        ("truncated", short_img, "!= expected flash size"),
        ("oversized", long_img, "!= expected flash size"),
    ]
    for label, path, expect_substr in cases:
        env = os.environ.copy()
        env.update({
            "S1_NAND": "1",
            "S1_NAND_MB": "1",
            "S1_NAND_IMAGE": str(path),
        })
        res = subprocess.run(
            [str(QEMU), "-M", "s5-rtos", "-cpu", "cortex-a7", "-m", "64M", "-nographic", "-S"],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert res.returncode != 0, f"{label}: QEMU unexpectedly succeeded!"
        assert expect_substr in res.stderr, f"{label}: missing '{expect_substr}' in stderr:\n{res.stderr}"
        print(f"[PASS] S1_NAND_IMAGE {label} rejected cleanly (rc={res.returncode}): {res.stderr.strip().splitlines()[-1]}")


def test_cmd32_and_col_program() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    img = bytearray(b"\xff" * FLASH_SIZE)
    img[0:8] = bytes([0x10, 0x32, 0x54, 0x76, 0x98, 0xBA, 0xDC, 0xFE])
    flash = OUT / "exact-1m.bin"
    flash.write_bytes(img)
    (OUT / "stub.bin").write_bytes(build_guest_stub())
    (OUT / "vectors.bin").write_bytes(LOADER3.read_bytes()[:0xC00])

    os.environ["S1_NAND"] = "1"
    os.environ["S1_NAND_MB"] = "1"
    os.environ["S1_NAND_ID"] = "98aa"
    os.environ["S1_NAND_IMAGE"] = str(flash.resolve())
    os.environ["S1_NAND_ALLOW_WRITE"] = "1"
    os.environ["S1_NAND_STRICT"] = "1"
    os.environ["S1_NAND_TRACE"] = "1"

    loads = [(OUT / "vectors.bin", 0), (OUT / "stub.bin", STUB)]
    with QemuArm(QEMU, OUT, machine="s5-rtos", ram="64M", cpu="cortex-a7", smp=1, loads=loads) as emu:
        emu.select_thread(0)
        for i in range(16):
            emu.write_reg(i, 0)
        emu.write_reg("cpsr", 0x13)
        emu.write_reg("sp", 0x00200000)
        emu.write_reg("pc", STUB)
        emu.resume()
        time.sleep(0.5)
        emu.pause()
        res = emu.read_mem(RESULT, 0x24)

    vals = struct.unpack("<9I", res)
    id_w, xfer_w, p0_lo, p0_hi, status, q1_0, q1_1, q0_0, done = vals
    print(f"[INFO] id={id_w:#06x} xfer={xfer_w:#06x} p0={p0_lo:#010x},{p0_hi:#010x} "
          f"status={status:#04x} q1={q1_0:#06x},{q1_1:#06x} q0={q0_0:#06x} done={done:#010x}")
    assert done == DONE, f"Guest stub did not finish: done={done:#x}"
    assert (id_w & 0xFFFF) == 0xAA98, f"32-bit +0x02 READ ID failed: {id_w:#x}"
    assert (xfer_w & 0xFFFF) == 0x0208, f"32-bit +0x02 did not preserve +0x02/+0x03: {xfer_w:#x}"
    assert p0_lo == 0x76543210 and p0_hi == 0xFEDCBA98, f"32-bit +0x02 READ PAGE failed: {p0_lo:#x} {p0_hi:#x}"
    assert (status & 0xFF) == 0xC0, f"Quarter-1 program status failed: {status:#x}"
    assert (q1_0 & 0xFFFF) == 0x3344 and (q1_1 & 0xFFFF) == 0x1122, f"Quarter-1 data mismatch: {q1_0:#x} {q1_1:#x}"
    assert (q0_0 & 0xFFFF) == 0xFFFF, f"Quarter-0 was clobbered by col=534 program: {q0_0:#x}"
    print("[PASS] 32-bit STR at +0x02 (READ ID, READ PAGE, +0x02/+0x03 preservation, PROGRAM/STATUS) & col=534 quarter program PASSED!")


def main() -> None:
    test_image_size_rejection()
    test_cmd32_and_col_program()
    print("[ALL S1-NAND FIX VERIFICATION TESTS PASSED]")


if __name__ == "__main__":
    main()
