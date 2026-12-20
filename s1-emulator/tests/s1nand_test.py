"""s1nand_test.py - prove the s1-nand model answers READ ID and READ PAGE.

Guest (ARM, loaded at 0x100000 on the s5-rtos machine) follows the register
sequence recovered from 03_program:

    +0x10 = 0x90, +0x00 |= 0x20, +0x04 = 0x102
    +0x04 = 0x8006  ->  +0x08/+0x09 = chip ID
    +0x04 = 0x8002  ->  +0x08      = read-status byte
    +0x12/14/16 = 0 -> +0x04 = 0x38e -> drain 520 bytes from +0x1c

Results are written to 0x100200 so the host can read them over gdbstub.

    S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm \\
        python3 _scratch/qemu_harness/s1nand_test.py
"""
import os
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path("_scratch").resolve()))
import rtos_patchboot as RP
from qarm import QemuArm

STUB = 0x00100000
# The stub is ~0x2d0 bytes long, so the result page must live ABOVE it:
# at 0x00100200 the guest used to overwrite its own code while storing results.
RESULT = 0x00103000
BUF = 0x00100400
LOADER3 = Path("_scratch/s1_plain/02_loader3.bin")
NAND_ID = 0x98aa
SPARE = bytes([0xC9, 0xA5, 0x5A, 0x3C, 0x11, 0x22, 0x33, 0x44])


def movw(rd, imm):
    return 0xE3000000 | ((imm >> 12) << 16) | (rd << 12) | (imm & 0xFFF)


def movt(rd, imm):
    return 0xE3400000 | ((imm >> 12) << 16) | (rd << 12) | (imm & 0xFFF)


def ins_ldrh(rd, rn, off):
    return (0xE1D000B0 | (rn << 16) | (rd << 12) |
            (((off >> 8) & 0xF) << 8) | (off & 0xF))


def ins_strh(rd, rn, off):
    return (0xE1C000B0 | (rn << 16) | (rd << 12) |
            (((off >> 8) & 0xF) << 8) | (off & 0xF))


def ins_ldr(rd, rn, off):
    return 0xE5900000 | (rn << 16) | (rd << 12) | (off & 0xFFC)


def ins_str(rd, rn, off):
    return 0xE5800000 | (rn << 16) | (rd << 12) | (off & 0xFFC)


def orr_imm(rd, rn, imm):
    return 0xE3800000 | (rn << 16) | (rd << 12) | imm


def add_imm(rd, rn, imm):
    return 0xE2800000 | (rn << 16) | (rd << 12) | imm


def subs_imm(rd, rn, imm):
    return 0xE2500000 | (rn << 16) | (rd << 12) | imm


def build_stub(result=RESULT, buf=BUF):
    w = []

    def word(v):
        w.append(v & 0xFFFFFFFF)

    # r9 = NAND controller base; r6 = +0x12 (col/page block), r7 = +0x40
    word(movw(9, 0x1000))
    word(movt(9, 0x7002))
    word(add_imm(6, 9, 0x12))
    word(add_imm(7, 9, 0x40))
    word(add_imm(5, 9, 0x10))
    # timing/control words the vendor driver writes before probing
    word(movw(0, 0x0090))
    word(ins_strh(0, 5, 0))
    word(ins_ldrh(0, 9, 0x00))
    word(orr_imm(0, 0, 0x20))
    word(ins_strh(0, 9, 0x00))
    word(movw(0, 0x0102))
    word(ins_strh(0, 9, 0x04))
    # READ ID
    word(movw(0, 0x8006))
    word(ins_strh(0, 9, 0x04))
    word(ins_ldrh(1, 9, 0x08))
    word(movw(10, result & 0xFFFF))
    word(movt(10, (result >> 16) & 0xFFFF))
    word(ins_str(1, 10, 0x00))
    # READ STATUS
    word(movw(0, 0x8002))
    word(ins_strh(0, 9, 0x04))
    word(ins_ldrh(1, 9, 0x08))
    word(ins_str(1, 10, 0x04))
    # READ PAGE 0, column 0
    word(movw(0, 0))
    word(ins_strh(0, 6, 0))
    word(ins_strh(0, 6, 2))
    word(ins_strh(0, 6, 4))
    word(ins_ldrh(0, 9, 0x06))
    word(orr_imm(0, 0, 0x10))
    word(ins_strh(0, 9, 0x06))
    word(movw(0, 0x038E))
    word(ins_strh(0, 9, 0x04))
    # drain 260 halfwords (512 data + 8 spare) into 0x100400
    word(movw(3, 0x101C))
    word(movt(3, 0x7002))
    word(movw(8, buf & 0xFFFF))
    word(movt(8, (buf >> 16) & 0xFFFF))
    word(movw(2, 0x0104))
    loop = len(w)
    word(ins_ldrh(0, 3, 0))
    word(ins_strh(0, 8, 0))
    word(add_imm(8, 8, 2))
    word(subs_imm(2, 2, 1))
    # bne loop
    w.append(0x1A000000 | ((loop - (len(w) + 2)) & 0xFFFFFF))
    # error register (+0x42 = r7 + 2)
    word(ins_ldrh(0, 7, 2))
    word(ins_str(0, 10, 0x08))
    # first 16 data bytes + 8 spare bytes
    word(movw(4, buf & 0xFFFF))
    word(movt(4, (buf >> 16) & 0xFFFF))
    for i in range(4):
        word(ins_ldr(0, 4, i * 4))
        word(ins_str(0, 10, 0x0C + i * 4))
    word(ins_ldr(0, 4, 0x200))
    word(ins_str(0, 10, 0x1C))
    word(ins_ldr(0, 4, 0x204))
    word(ins_str(0, 10, 0x20))
    # --- program attempt: the read-only model must ignore it ---
    word(movw(0, 0))
    word(ins_strh(0, 6, 0))
    word(ins_strh(0, 6, 2))
    word(ins_strh(0, 6, 4))
    word(movw(0, 0x683E))
    word(ins_strh(0, 9, 0x04))
    word(movw(0, 0xADDE))
    word(ins_strh(0, 3, 0))
    word(movw(0, 0xEFBE))
    word(ins_strh(0, 3, 0))
    word(movw(0, 0x7830))
    word(ins_strh(0, 9, 0x04))
    # re-read page 0 quarter 0 into buf+0x800
    word(movw(0, 0x038E))
    word(ins_strh(0, 9, 0x04))
    word(movw(3, 0x101C))
    word(movt(3, 0x7002))
    word(movw(8, (buf + 0x800) & 0xFFFF))
    word(movt(8, ((buf + 0x800) >> 16) & 0xFFFF))
    word(movw(2, 0x0104))
    loop2 = len(w)
    word(ins_ldrh(0, 3, 0))
    word(ins_strh(0, 8, 0))
    word(add_imm(8, 8, 2))
    word(subs_imm(2, 2, 1))
    w.append(0x1A000000 | ((loop2 - (len(w) + 2)) & 0xFFFFFF))
    word(movw(4, (buf + 0x800) & 0xFFFF))
    word(movt(4, ((buf + 0x800) >> 16) & 0xFFFF))
    word(ins_ldr(0, 4, 0))
    word(ins_str(0, 10, 0x24))
    word(ins_ldr(0, 4, 4))
    word(ins_str(0, 10, 0x28))
    # --- read page 1: proves the +0x14..+0x16 page row is honoured ---
    word(movw(0, 1))
    word(ins_strh(0, 6, 2))
    word(movw(0, 0x038E))
    word(ins_strh(0, 9, 0x04))
    word(movw(8, (buf + 0xC00) & 0xFFFF))
    word(movt(8, ((buf + 0xC00) >> 16) & 0xFFFF))
    word(movw(2, 0x0104))
    loop3 = len(w)
    word(ins_ldrh(0, 3, 0))
    word(ins_strh(0, 8, 0))
    word(add_imm(8, 8, 2))
    word(subs_imm(2, 2, 1))
    w.append(0x1A000000 | ((loop3 - (len(w) + 2)) & 0xFFFFFF))
    word(movw(4, (buf + 0xC00) & 0xFFFF))
    word(movt(4, ((buf + 0xC00) >> 16) & 0xFFFF))
    word(ins_ldr(0, 4, 0))
    word(ins_str(0, 10, 0x2C))
    word(ins_ldr(0, 4, 4))
    word(ins_str(0, 10, 0x30))
    word(ins_ldr(0, 4, 0x200))
    word(ins_str(0, 10, 0x34))
    word(ins_ldr(0, 4, 0x204))
    word(ins_str(0, 10, 0x38))
    # --- quarter advance: 0x38e then three 0x700 must walk q0 -> q1 -> q2 -> q3
    # (page 1, column 0; each quarter carries its own pattern and spare[0])
    def drain(dst):
        word(movw(8, dst & 0xFFFF))
        word(movt(8, (dst >> 16) & 0xFFFF))
        word(movw(2, 0x0104))       # 260 halfwords = 512 data + 8 spare
        lp = len(w)
        word(ins_ldrh(0, 3, 0))
        word(ins_strh(0, 8, 0))
        word(add_imm(8, 8, 2))
        word(subs_imm(2, 2, 1))
        w.append(0x1A000000 | ((lp - (len(w) + 2)) & 0xFFFFFF))

    word(movw(3, 0x101C))
    word(movt(3, 0x7002))           # r3 = +0x1c data port
    word(movw(0, 0))
    word(ins_strh(0, 6, 0))         # col = 0
    word(movw(0, 1))
    word(ins_strh(0, 6, 2))         # page row = 1
    word(movw(0, 0x038E))
    word(ins_strh(0, 9, 0x04))
    drain(buf + 0x1000)
    for k in range(3):
        word(movw(0, 0x0700))
        word(ins_strh(0, 9, 0x04))
        drain(buf + 0x1400 + k * 0x400)
    for k in range(4):
        base = buf + 0x1000 + k * 0x400
        word(movw(4, base & 0xFFFF))
        word(movt(4, (base >> 16) & 0xFFFF))
        word(ins_ldr(0, 4, 0))
        word(ins_str(0, 10, 0x3C + k * 8))
        word(ins_ldr(0, 4, 0x200))
        word(ins_str(0, 10, 0x40 + k * 8))
    # park
    word(0xEAFFFFFE)
    return struct.pack("<%dI" % len(w), *w)


def make_flash(path):
    size = 1 << 20
    img = bytearray(b"\xff" * size)
    for i in range(512):
        img[i] = i & 0xFF
    img[512:520] = SPARE
    page1 = 2112
    for i in range(512):
        img[page1 + i] = (0x40 + i) & 0xFF
    img[page1 + 512:page1 + 520] = bytes([0xDE, 0xAD, 0xBE, 0xEF,
                                          1, 2, 3, 4])
    # quarters 1..3 of page 1 get their own pattern + spare[0], so the
    # 0x700 "next quarter" path can be told apart from a repeat of quarter 0
    for q, (base, fill, sp0) in enumerate(((534, 0x80, 0x11),
                                           (1060, 0xC0, 0x22),
                                           (1586, 0xA0, 0x33)), start=1):
        for i in range(512):
            img[page1 + base + i] = (fill + i) & 0xFF
        img[page1 + base + 512] = sp0
        img[page1 + base + 513:page1 + base + 520] = bytes([0xFF] * 7)
    path.write_bytes(img)


def main(seconds=1.0):
    out = Path("_scratch/qemu-rtos/nand/test")
    out.mkdir(parents=True, exist_ok=True)
    flash = out / "test-flash.bin"
    make_flash(flash)
    (out / "stub.bin").write_bytes(build_stub())
    (out / "vectors.bin").write_bytes(LOADER3.read_bytes()[:0xC00])

    os.environ["S1_NAND"] = "1"
    os.environ["S1_NAND_IMAGE"] = str(flash.resolve())
    os.environ["S1_NAND_MB"] = "1"
    os.environ["S1_NAND_ID"] = "98aa"
    os.environ["S1_NAND_TRACE"] = "1"
    os.environ.pop("S1_NAND_ALLOW_WRITE", None)

    loads = [(out / "vectors.bin", 0), (out / "stub.bin", STUB)]
    with QemuArm(RP.QEMU, out, machine="s5-rtos", ram="64M",
                 cpu="cortex-a7", smp=1, loads=loads) as emu:
        emu.select_thread(0)
        for i in range(16):
            emu.write_reg(i, 0)
        emu.write_reg("cpsr", 0x13)
        emu.write_reg("sp", 0x00200000)
        emu.write_reg("pc", STUB)
        emu.resume()
        time.sleep(seconds)
        emu.pause()
        res = emu.read_mem(RESULT, 0x60)

    vals = struct.unpack("<15I", res[:60])
    (id_word, status, err, d0, d1, d2, d3, sp0, sp1, r0, r1,
     p1a, p1b, p1s0, p1s1) = vals
    quads = struct.unpack("<8I", res[0x3C:0x5C])
    q_data = list(quads[0::2])
    q_spare = list(quads[1::2])
    data16 = b"".join(struct.pack("<I", x) for x in (d0, d1, d2, d3))
    spare = struct.pack("<II", sp0, sp1)
    reread = struct.pack("<II", r0, r1)
    page1 = struct.pack("<II", p1a, p1b)
    page1_spare = struct.pack("<II", p1s0, p1s1)

    log = (out / "qemu-stderr.log").read_text(errors="replace")
    print("== s1-nand model test ==")
    for ln in log.splitlines():
        if ln.startswith("s1nand:"):
            print("  " + ln)
    print("ID bytes     = 0x%02x 0x%02x (want 0x98 0xaa)"
          % (id_word & 0xFF, (id_word >> 8) & 0xFF))
    print("status byte  = 0x%02x (want 0xc0)" % (status & 0xFF))
    print("error reg    = 0x%04x (want 0)" % (err & 0xFFFF))
    print("data[0:16]   = %s" % data16.hex())
    print("spare[0:8]   = %s" % spare.hex())
    print("re-read[0:8] = %s (program must be ignored)" % reread.hex())
    print("page1[0:8]   = %s (want 4041424344454647)" % page1.hex())
    print("page1 spare  = %s (want deadbeef01020304)" % page1_spare.hex())
    print("quarter walk = %s (dwords) / spare0 %s (want 43424140 83828180 "
          "c3c2c1c0 a3a2a1a0 / 11 22 33)"
          % (" ".join("%08x" % v for v in q_data),
             " ".join("%02x" % (v & 0xFF) for v in q_spare)))

    want_data = [0x43424140, 0x83828180, 0xC3C2C1C0, 0xA3A2A1A0]
    want_spare0 = [0xDE, 0x11, 0x22, 0x33]
    quarter_ok = (q_data == want_data and
                  [v & 0xFF for v in q_spare] == want_spare0)

    ok = True
    ok &= (id_word & 0xFF) == 0x98 and ((id_word >> 8) & 0xFF) == 0xAA
    ok &= (status & 0xFF) == 0xC0
    ok &= (err & 0xFFFF) == 0
    ok &= data16 == bytes(range(16))
    ok &= spare == SPARE
    ok &= reread == bytes(range(8))
    ok &= page1 == bytes(range(0x40, 0x48))
    ok &= page1_spare == bytes([0xDE, 0xAD, 0xBE, 0xEF, 1, 2, 3, 4])
    ok &= "PROGRAM page=0 ignored" in log
    ok &= "READ ID -> 0x98 0xaa" in log
    ok &= "READ PAGE page=0 col=0 quarter=0" in log
    ok &= "READ PAGE page=1 col=0 quarter=0" in log
    ok &= quarter_ok
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(float(sys.argv[1]) if len(sys.argv) > 1 else 1.0))
