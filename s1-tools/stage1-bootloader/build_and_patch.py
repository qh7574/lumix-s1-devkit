#!/usr/bin/env python3
"""Build DC-S1 V2.40 Stage-1 loader, Stage-2 test payloads, patched NAND, and FAT32 NVMe disks.

All artifacts are written into _scratch/s1-stage1-proto/ so stock inputs remain 100% untouched.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import struct
import subprocess
import zlib

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "_scratch/s1-stage1-proto"
STOCK_PROG = ROOT / "_scratch/s1_plain/03_program.bin"
STOCK_NAND = ROOT / "_scratch/qemu-rtos/nand/analysis-phy-full53-image-20261203-01/candidate.bin"
STOCK_NVME = ROOT / "_scratch/boot-baseline-20261212-g3-task294-command05-v20/case-actual43-next01/nvme.raw"

S1_PROG_BASE = 0x00130000
S1_LOADER_VA = 0x00DFA000
S1_MOD_LOAD_VA = 0x00E00000
S1_DK_HDR_MAGIC = 0x4B443153  # "S1DK"
S1_FW_UI_KEY_DISP = 0x00400F52
S1_SITES = (0x00403D68, 0x00404506)

NAND_PROG_START_PAGE = 256
NAND_PAGE_BYTES = 2112
NAND_SECTOR_OFFS = (0, 534, 1060, 1586)


def make_thumb_bl(pc: int, target: int) -> bytes:
    diff = (target & ~1) - (pc + 4)
    if not (-16777216 <= diff <= 16777214) or (diff & 1):
        raise ValueError(f"BL out of range: {pc:#x} -> {target:#x} (diff={diff})")
    S = (diff >> 24) & 1
    I1 = (diff >> 23) & 1
    I2 = (diff >> 22) & 1
    imm10 = (diff >> 12) & 0x3FF
    imm11 = (diff >> 1) & 0x7FF
    J1 = ((~I1) ^ S) & 1
    J2 = ((~I2) ^ S) & 1
    hw1 = 0xF000 | (S << 10) | imm10
    hw2 = 0xD000 | (J1 << 13) | (J2 << 11) | imm11
    return struct.pack("<HH", hw1, hw2)


def write_ld(path: Path, base_va: int, entry_sec: str, max_bytes: int) -> None:
    path.write_text(f"""
MEMORY {{
  CAVE (rwx) : ORIGIN = {base_va:#x}, LENGTH = {max_bytes:#x}
}}
SECTIONS {{
  .text : {{
    KEEP(*({entry_sec}))
    *(.text .text.*)
    *(.rodata .rodata.*)
    . = ALIGN(4);
  }} > CAVE
  .data : {{
    *(.data .data.*)
    . = ALIGN(4);
  }} > CAVE
  .bss (NOLOAD) : {{
    __bss_start = .;
    *(.bss .bss.* COMMON)
    . = ALIGN(4);
    __bss_end = .;
  }} > CAVE
  /DISCARD/ : {{ *(.ARM.*) *(.comment) *(.note.*) }}
}}
""".strip() + "\n", encoding="utf-8")


def compile_blob(src: Path, base_va: int, entry_sym: str, entry_sec: str,
                 max_bytes: int, extra_cflags: list[str] | None = None,
                 tag: str = "") -> tuple[bytes, int, int]:
    name = src.stem + (f"_{tag}" if tag else "")
    ld = OUT / f"{name}.ld"
    elf = OUT / f"{name}.elf"
    raw = OUT / f"{name}.bin"
    write_ld(ld, base_va, entry_sec, max_bytes)
    cmd = [
        "arm-none-eabi-gcc",
        "-mcpu=cortex-a7", "-mthumb", "-mfloat-abi=soft", "-Os",
        "-ffreestanding", "-fno-builtin", "-fno-exceptions", "-fno-unwind-tables",
        "-Wall", "-Wextra", "-Werror",
        "-I", str(HERE),
        "-T", str(ld), "-nostdlib", "-Wl,--gc-sections",
        f"-Wl,-u,{entry_sym}",
        *(extra_cflags or []),
        str(src), "-o", str(elf),
    ]
    subprocess.run(cmd, check=True)
    subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", str(elf), str(raw)], check=True)

    # Check Zero-FPU (no v* floating-point instructions) and get exact entry VA & .bss size
    dis = subprocess.run(["arm-none-eabi-objdump", "-d", str(elf)], capture_output=True, text=True, check=True).stdout
    for line in dis.splitlines():
        parts = line.split("\t")
        if len(parts) >= 3:
            mnem = parts[2].strip().split()[0] if parts[2].strip() else ""
            if mnem.startswith(("vldr", "vstr", "vpush", "vpop", "vmov", "vadd", "vmul", "vcvt")):
                raise RuntimeError(f"FPU instruction forbidden in {name}: {line}")

    nm = subprocess.run(["arm-none-eabi-nm", str(elf)], capture_output=True, text=True, check=True).stdout
    syms = {}
    for line in nm.splitlines():
        toks = line.split()
        if len(toks) == 3:
            syms[toks[2]] = int(toks[0], 16)
    entry_va = syms[entry_sym] | 1
    bss_size = syms["__bss_end"] - syms["__bss_start"]
    payload = raw.read_bytes()
    return payload, bss_size, entry_va


def pack_s1dk(payload: bytes, bss_size: int, entry_va: int, *, corrupt_crc: bool = False) -> bytes:
    crc = zlib.crc32(payload) & 0xFFFFFFFF
    sha = bytearray(hashlib.sha256(payload).digest())
    if corrupt_crc:
        crc ^= 0x12345678
        sha[0] ^= 0x01
    hdr = struct.pack(
        "<IHHIIIIII32s",
        S1_DK_HDR_MAGIC, 2, 0,
        S1_MOD_LOAD_VA, entry_va,
        len(payload), bss_size, crc, 0, bytes(sha),
    )
    assert len(hdr) == 64
    return hdr + payload


def patch_nand_program(nand_out: Path, prog_patches: dict[int, bytes]) -> str:
    """Apply byte-exact patches ONLY inside 03_program.bin pages of candidate.bin."""
    nand = bytearray(STOCK_NAND.read_bytes())
    stock_prog = STOCK_PROG.read_bytes()

    for va, blob in prog_patches.items():
        off0 = va - S1_PROG_BASE
        assert 0 <= off0 and off0 + len(blob) <= len(stock_prog)
        for i, b in enumerate(blob):
            poff = off0 + i
            pg = poff // 2048
            in_pg = poff % 2048
            sec = in_pg // 512
            in_sec = in_pg % 512
            n_idx = (NAND_PROG_START_PAGE + pg) * NAND_PAGE_BYTES + NAND_SECTOR_OFFS[sec] + in_sec
            nand[n_idx] = b

    nand_out.write_bytes(nand)
    return hashlib.sha256(nand).hexdigest()


def inject_fat32_root_file(nvme_img: Path, short_name_83: str, content: bytes) -> None:
    """Inject an 8.3 short-name file into root directory of a FAT32 superfloppy image."""
    base, ext = (short_name_83.upper().split(".", 1) + [""])[:2]
    assert 1 <= len(base) <= 8 and len(ext) <= 3
    name11 = base.ljust(8).encode("ascii") + ext.ljust(3).encode("ascii")

    with nvme_img.open("r+b") as f:
        bpb = f.read(512)
        bps = struct.unpack_from("<H", bpb, 11)[0]
        spc = bpb[13]
        rsvd = struct.unpack_from("<H", bpb, 14)[0]
        nfats = bpb[16]
        fatsz = struct.unpack_from("<I", bpb, 36)[0]
        root_clus = struct.unpack_from("<I", bpb, 44)[0]
        assert bps == 512 and bpb[82:90] == b"FAT32   "

        fat0_off = rsvd * bps
        data_lba = rsvd + nfats * fatsz
        clus_bytes = spc * bps

        def clus_off(c: int) -> int:
            return (data_lba + (c - 2) * spc) * bps

        # Read FAT0
        f.seek(fat0_off)
        fat = bytearray(f.read(fatsz * bps))

        # Find free contiguous clusters for content
        need_clus = max(1, (len(content) + clus_bytes - 1) // clus_bytes)
        alloc = []
        for c in range(3, len(fat) // 4):
            val = struct.unpack_from("<I", fat, c * 4)[0] & 0x0FFFFFFF
            if val == 0:
                alloc.append(c)
                if len(alloc) == need_clus:
                    break
        assert len(alloc) == need_clus, "FAT32 out of free clusters"

        # Link FAT chain
        for idx, c in enumerate(alloc):
            nxt = alloc[idx + 1] if idx + 1 < len(alloc) else 0x0FFFFFFF
            struct.pack_into("<I", fat, c * 4, nxt)

        # Write file data into allocated clusters
        for idx, c in enumerate(alloc):
            chunk = content[idx * clus_bytes : (idx + 1) * clus_bytes]
            f.seek(clus_off(c))
            f.write(chunk.ljust(clus_bytes, b"\x00"))

        # Insert 32-byte 8.3 directory entry into root_clus
        f.seek(clus_off(root_clus))
        root_dir = bytearray(f.read(clus_bytes))
        slot = -1
        for off in range(0, len(root_dir), 32):
            if root_dir[off : off + 11] == name11:
                slot = off
                break
            if root_dir[off] in (0x00, 0xE5):
                slot = off
                break
        assert slot >= 0, "Root directory full"
        c0 = alloc[0]
        entry = struct.pack(
            "<11sBBBHHHHHHHI",
            name11,
            0x20,  # ATTR_ARCHIVE
            0, 0, 0, 0, 0,
            (c0 >> 16) & 0xFFFF,
            0, 0,
            c0 & 0xFFFF,
            len(content),
        )
        root_dir[slot : slot + 32] = entry
        f.seek(clus_off(root_clus))
        f.write(root_dir)

        # Write updated FAT0 and FAT1
        for fi in range(nfats):
            f.seek(fat0_off + fi * fatsz * bps)
            f.write(fat)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. Compile Stage-1 Loader
    ldr_bin, ldr_bss, ldr_entry = compile_blob(
        HERE / "s1_stage1_loader.c", S1_LOADER_VA, "ldr_ui_key_boot",
        ".text.ldr_ui_key_boot", 0x2000,
    )
    assert ldr_bss == 0, f"Stage-1 loader must have bss == 0 (got {ldr_bss})"
    print(f"[OK] Stage-1 Loader: {len(ldr_bin)} B, bss={ldr_bss} B, entry={ldr_entry:#x} (Zero-FPU verified)")

    # 2. Compile Stage-2 payloads (valid, bad-CRC, and fail-boot for fuse test)
    s2_ok_bin, s2_ok_bss, s2_ok_entry = compile_blob(
        HERE / "s1_test_stage2.c", S1_MOD_LOAD_VA, "s1_stage2_entry",
        ".text.s1_stage2_entry", 0x40000, tag="ok",
    )
    s2_fail_bin, s2_fail_bss, s2_fail_entry = compile_blob(
        HERE / "s1_test_stage2.c", S1_MOD_LOAD_VA, "s1_stage2_entry",
        ".text.s1_stage2_entry", 0x40000, extra_cflags=["-DTEST_FAIL_BOOT=1"], tag="fail",
    )
    dk_ok = pack_s1dk(s2_ok_bin, s2_ok_bss, s2_ok_entry)
    dk_badcrc = pack_s1dk(s2_ok_bin, s2_ok_bss, s2_ok_entry, corrupt_crc=True)
    dk_fail = pack_s1dk(s2_fail_bin, s2_fail_bss, s2_fail_entry)
    (OUT / "S1_DK.BIN").write_bytes(dk_ok)
    (OUT / "S1_DK_BADCRC.BIN").write_bytes(dk_badcrc)
    (OUT / "S1_DK_FAIL.BIN").write_bytes(dk_fail)
    print(f"[OK] Stage-2 S1_DK.BIN: {len(dk_ok)} B (entry={s2_ok_entry:#x}, payload={len(s2_ok_bin)} B)")

    # 3. Verify stock bytes at both hook sites and patch candidate.bin copy
    stock_prog = STOCK_PROG.read_bytes()
    # Pre-zero S1_LOADER_LOCK_VA (0x00DFC100) in the patched NAND image to eliminate SMP init race!
    patches: dict[int, bytes] = {
        S1_LOADER_VA: ldr_bin,
        0x00DFC100: b"\x00\x00\x00\x00",
    }
    # Verify target cave is 100% pure 0xFF before patching!
    cave_off = S1_LOADER_VA - S1_PROG_BASE
    assert all(b == 0xFF for b in stock_prog[cave_off : cave_off + len(ldr_bin)]), "Cave not 0xFF!"
    for site in S1_SITES:
        exp = make_thumb_bl(site, S1_FW_UI_KEY_DISP)
        got = stock_prog[site - S1_PROG_BASE : site - S1_PROG_BASE + 4]
        assert got == exp, f"Site {site:#x} mismatch: got {got.hex()} != {exp.hex()}"
        patches[site] = make_thumb_bl(site, ldr_entry & ~1)
        print(f"[OK] Verified BL site {site:#x}: {got.hex()} -> {patches[site].hex()} (target {ldr_entry:#x})")

    patched_nand = OUT / "candidate_stage1.bin"
    nand_sha = patch_nand_program(patched_nand, patches)
    print(f"[OK] Patched QEMU-only NAND backing image (OOB/BCH ECC untouched; use UPD-v2 on physical camera): {patched_nand} (sha256={nand_sha[:16]}...)")

    # 4. Prepare 3 independent sparse 3 GiB FAT32 NVMe test disks (stock untouched, valid S1_DK.BIN, bad-CRC, fail-boot)
    for label, blob in [("ok", dk_ok), ("badcrc", dk_badcrc), ("fail", dk_fail)]:
        img = OUT / f"nvme_{label}.raw"
        subprocess.run(["cp", "--reflink=auto", "--sparse=always", "--", str(STOCK_NVME), str(img)], check=True)
        inject_fat32_root_file(img, "S1_DK.BIN", blob)
        print(f"[OK] Prepared FAT32 NVMe disk: {img.name} with A:\\S1_DK.BIN ({len(blob)} B)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
