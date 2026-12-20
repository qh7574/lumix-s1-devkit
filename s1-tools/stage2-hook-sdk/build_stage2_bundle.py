#!/usr/bin/env python3
"""Build DC-S1 V2.40 Stage-2 Core (S1_DK.BIN) + .s1p Card Plugins & FAT32 NVMe Bundle.

ZERO NAND changes required: reuses the frozen Stage-1 candidate_stage1.bin and
only writes card files onto an independent FAT32 NVMe disk:
  - A:\\S1_DK.BIN    (Stage-2 Core: Dynamic Hook Engine + .s1p Plugin Manager)
  - A:\\S1_PLUG.LST  (Plugin startup order list)
  - A:\\KEYMON.S1P   (Slot 0 @ 0x00E50000: Inline + BL hooks + key ring telemetry)
  - A:\\CHAIN.S1P    (Slot 1 @ 0x00E60000: Chained inline hook + UI state tracker)
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
STAGE1_DIR = ROOT / "s1-tools/stage1-bootloader"
STAGE2_DIR = ROOT / "s1-tools/stage2-hook-sdk"
OUT_DIR = ROOT / "_scratch/s1-stage2-proto"
SEED_NVME = ROOT / "_scratch/boot-baseline-20261212-g3-task294-command05-v20/case-actual43-next01/nvme.raw"

S1_DK_HDR_MAGIC = 0x4B443153
S1_PLUGIN_HDR_MAGIC = 0x4C503153
S1_MOD_LOAD_VA = 0x00E00000
S1_MOD_MAX_SIZE = 0x00040000
S1_PLUGIN_ARENA_VA = 0x00E50000
S1_PLUGIN_SLOT_SIZE = 0x00010000

GCC = "arm-none-eabi-gcc"
OBJCOPY = "arm-none-eabi-objcopy"
OBJDUMP = "arm-none-eabi-objdump"
NM = "arm-none-eabi-nm"

CFLAGS = [
    "-mcpu=cortex-a7",
    "-mthumb",
    "-mfloat-abi=soft",
    "-Os",
    "-ffreestanding",
    "-fno-builtin",
    "-fno-common",
    "-fno-stack-protector",
    "-fno-pic",
    "-fno-pie",
    "-ffunction-sections",
    "-fdata-sections",
    "-Wall",
    "-Wextra",
    "-Werror",
]

FPU_INSN_RE = re.compile(
    r"\t(vmov|vldr|vstr|vpush|vpop|vadd|vsub|vmul|vdiv|vcvt|vcmp|vmrs|vmsr|vmla|vmls|vabs|vneg|vsqrt)\b"
)


def run(cmd: list[str]) -> str:
    res = subprocess.run(cmd, check=True, text=True, capture_output=True)
    return res.stdout


def assert_zero_fpu(elf_path: Path) -> None:
    dis = run([OBJDUMP, "-d", str(elf_path)])
    hits = [ln.strip() for ln in dis.splitlines() if FPU_INSN_RE.search(ln)]
    if hits:
        raise RuntimeError(f"Zero-FPU violation in {elf_path.name}: {hits[:5]}")


def get_symbol_va(elf_path: Path, sym: str) -> int:
    for ln in run([NM, "-n", str(elf_path)]).splitlines():
        parts = ln.split()
        if len(parts) >= 3 and parts[2] == sym:
            return int(parts[0], 16)
    raise RuntimeError(f"Symbol {sym} not found in {elf_path}")


def get_bss_span(elf_path: Path, base_va: int, payload_len: int) -> int:
    """Return total zero-init span from payload end through end of .bss (includes any alignment gap!)."""
    out = run(["arm-none-eabi-size", "-A", str(elf_path)])
    for ln in out.splitlines():
        parts = ln.split()
        if len(parts) >= 3 and parts[0] == ".bss":
            bss_sz = int(parts[1])
            bss_vma = int(parts[2])
            if bss_sz == 0:
                return 0
            payload_end = base_va + payload_len
            bss_end = bss_vma + bss_sz
            if bss_vma < payload_end:
                raise RuntimeError(f"{elf_path.name}: .bss VMA {bss_vma:#x} overlaps payload end {payload_end:#x}")
            return bss_end - payload_end
    return 0


def build_blob(
    name: str,
    sources: list[Path],
    base_va: int,
    max_size: int,
    entry_section: str,
    entry_sym: str,
    hdr_magic: int,
) -> Path:
    ld_path = OUT_DIR / f"{name}.ld"
    elf_path = OUT_DIR / f"{name}.elf"
    raw_path = OUT_DIR / f"{name}.raw"
    out_path = OUT_DIR / f"{name}.bin"

    ld_path.write_text(
        f"""ENTRY({entry_sym})
SECTIONS {{
  . = {base_va:#010x};
  .text : {{ *({entry_section}) *(.text*) *(.rodata*) }}
  .data : {{ *(.data*) }}
  .bss (NOLOAD) : {{ *(.bss*) *(COMMON) }}
  /DISCARD/ : {{ *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.note*) *(.ARM.attributes) }}
}}
""",
        encoding="utf-8",
    )

    objs = []
    for src in sources:
        obj = OUT_DIR / f"{name}_{src.stem}.o"
        run([GCC, *CFLAGS, f"-I{STAGE1_DIR}", f"-I{STAGE2_DIR}", "-c", str(src), "-o", str(obj)])
        objs.append(str(obj))

    run([GCC, *CFLAGS, "-nostdlib", "-Wl,--gc-sections", f"-T{ld_path}", *objs, "-o", str(elf_path)])
    assert_zero_fpu(elf_path)
    run([OBJCOPY, "-O", "binary", str(elf_path), str(raw_path)])

    payload = raw_path.read_bytes()
    bss_size = get_bss_span(elf_path, base_va, len(payload))
    if not payload or len(payload) + bss_size > max_size:
        raise RuntimeError(f"{name}: size {len(payload)}+{bss_size} exceeds {max_size}")

    entry_va = get_symbol_va(elf_path, entry_sym) | 1
    crc = zlib.crc32(payload) & 0xFFFFFFFF
    sha = hashlib.sha256(payload).digest()
    hdr = struct.pack(
        "<IHHIIIIII32s",
        hdr_magic,
        2,
        0,
        base_va,
        entry_va,
        len(payload),
        bss_size,
        crc,
        0,
        sha,
    )
    assert len(hdr) == 64
    out_path.write_bytes(hdr + payload)
    print(
        f"[OK] Built {name:12s}: {len(hdr)+len(payload):5d} B "
        f"(base={base_va:#010x}, entry={entry_va:#010x}, payload={len(payload)} B, bss={bss_size} B, crc={crc:#010x})"
    )
    return out_path


def inject_fat32_root_files(disk_path: Path, files: list[tuple[str, bytes]]) -> None:
    """Inject multiple 8.3 files into the root directory of a FAT32 superfloppy image."""
    with disk_path.open("r+b") as f:
        bpb = f.read(512)
        bps = struct.unpack_from("<H", bpb, 11)[0]
        spc = bpb[13]
        rsvd = struct.unpack_from("<H", bpb, 14)[0]
        nfats = bpb[16]
        fatsz = struct.unpack_from("<I", bpb, 36)[0]
        root_clus = struct.unpack_from("<I", bpb, 44)[0]
        assert bps == 512 and bpb[82:90] == b"FAT32   ", "Not a FAT32 superfloppy at LBA 0"

        clus_bytes = bps * spc
        fat0_off = rsvd * bps
        data_off = (rsvd + nfats * fatsz) * bps
        root_off = data_off + (root_clus - 2) * clus_bytes

        # Read full FAT0 to allocate free clusters cleanly
        f.seek(fat0_off)
        fat_bytes = bytearray(f.read(fatsz * bps))
        f.seek(root_off)
        root_dir = bytearray(f.read(clus_bytes))

        def fat_get(c: int) -> int:
            return struct.unpack_from("<I", fat_bytes, c * 4)[0] & 0x0FFFFFFF

        def fat_set(c: int, val: int) -> None:
            struct.pack_into("<I", fat_bytes, c * 4, val)

        def alloc_clusters(n: int) -> list[int]:
            out = []
            c = 3
            max_c = len(fat_bytes) // 4
            while len(out) < n and c < max_c:
                if fat_get(c) == 0:
                    out.append(c)
                c += 1
            if len(out) != n:
                raise RuntimeError("No free FAT32 clusters")
            for i, cl in enumerate(out):
                fat_set(cl, out[i + 1] if i + 1 < len(out) else 0x0FFFFFFF)
            return out

        for name83, data in files:
            base, _, ext = name83.upper().partition(".")
            if len(base) > 8 or len(ext) > 3:
                raise ValueError(f"Non-8.3 filename: {name83}")
            short_name = (base.ljust(8) + ext.ljust(3)).encode("ascii")

            n_clus = max(1, (len(data) + clus_bytes - 1) // clus_bytes)
            chain = alloc_clusters(n_clus)

            # Write file clusters
            for i, cl in enumerate(chain):
                chunk = data[i * clus_bytes : (i + 1) * clus_bytes]
                f.seek(data_off + (cl - 2) * clus_bytes)
                f.write(chunk + b"\x00" * (clus_bytes - len(chunk)))

            # Insert or overwrite 32-byte root directory entry
            slot_off = None
            for off in range(0, clus_bytes, 32):
                if root_dir[off : off + 11] == short_name:
                    slot_off = off
                    break
                if root_dir[off] in (0x00, 0xE5) and slot_off is None:
                    slot_off = off
            if slot_off is None:
                raise RuntimeError("Root directory full")

            first_cl = chain[0]
            ent = bytearray(32)
            ent[0:11] = short_name
            ent[11] = 0x20  # Archive
            struct.pack_into("<H", ent, 20, (first_cl >> 16) & 0xFFFF)
            struct.pack_into("<H", ent, 26, first_cl & 0xFFFF)
            struct.pack_into("<I", ent, 28, len(data))
            root_dir[slot_off : slot_off + 32] = ent

        # Flush FAT copies & root directory
        for i in range(nfats):
            f.seek(fat0_off + i * fatsz * bps)
            f.write(fat_bytes)
        f.seek(root_off)
        f.write(root_dir)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Build Stage-2 Core (A:\S1_DK.BIN @ 0x00E00000)
    core_bin = build_blob(
        name="S1_DK",
        sources=[STAGE2_DIR / "s1_core_main.c", STAGE2_DIR / "s1_hook.c"],
        base_va=S1_MOD_LOAD_VA,
        max_size=S1_MOD_MAX_SIZE,
        entry_section=".text.s1_core_main",
        entry_sym="s1_core_main",
        hdr_magic=S1_DK_HDR_MAGIC,
    )

    # 2. Build Slot 0 Plugin: KEYMON.S1P @ 0x00E50000
    keymon_bin = build_blob(
        name="KEYMON",
        sources=[STAGE2_DIR / "plugins/keymon_plugin.c"],
        base_va=S1_PLUGIN_ARENA_VA + 0 * S1_PLUGIN_SLOT_SIZE,
        max_size=S1_PLUGIN_SLOT_SIZE,
        entry_section=".text.plugin_init",
        entry_sym="plugin_init",
        hdr_magic=S1_PLUGIN_HDR_MAGIC,
    )

    # 3. Build Slot 1 Plugin: CHAIN.S1P @ 0x00E60000
    chain_bin = build_blob(
        name="CHAIN",
        sources=[STAGE2_DIR / "plugins/chain_plugin.c"],
        base_va=S1_PLUGIN_ARENA_VA + 1 * S1_PLUGIN_SLOT_SIZE,
        max_size=S1_PLUGIN_SLOT_SIZE,
        entry_section=".text.plugin_init",
        entry_sym="plugin_init",
        hdr_magic=S1_PLUGIN_HDR_MAGIC,
    )

    plug_lst = b"# DC-S1 V2.40 Card Plugin Startup List\r\nKEYMON.S1P\r\nCHAIN.S1P\r\n"
    (OUT_DIR / "S1_PLUG.LST").write_bytes(plug_lst)

    # 4. Prepare independent FAT32 NVMe card image containing Stage-2 + both plugins
    nvme_stage2 = OUT_DIR / "nvme_stage2.raw"
    shutil.copyfile(SEED_NVME, nvme_stage2)
    inject_fat32_root_files(
        nvme_stage2,
        [
            ("S1_DK.BIN", core_bin.read_bytes()),
            ("S1_PLUG.LST", plug_lst),
            ("KEYMON.S1P", keymon_bin.read_bytes()),
            ("CHAIN.S1P", chain_bin.read_bytes()),
        ],
    )
    print(f"[OK] Prepared FAT32 NVMe card bundle: {nvme_stage2}")

    # Also ensure Stage-1 candidate_stage1.bin exists (without modifying it if already built)
    stage1_nand = ROOT / "_scratch/s1-stage1-proto/candidate_stage1.bin"
    if not stage1_nand.is_file():
        subprocess.run([sys.executable, "-B", str(STAGE1_DIR / "build_and_patch.py")], check=True)


if __name__ == "__main__":
    main()
