#!/usr/bin/env python3
"""Build & verify DC-S1 V2.40 Hardened Safe-Updater Gate v2 (0x00DF8000) + Stage-1 v2 (0x00DFA000) + BACKUP.S1P v2.

Applies ALL fixes from both independent bare-metal hardware-safety audits:
  - Locks ALL 52 non-program partitions' SHA-256 in both PC validator and On-Camera Gate
  - Patches 0x005916BE (0xD021 -> 0xE023, forces [sp+0xF4]==1 SHA-256!)
  - Patches 0x0021D2F4 (0xD100 -> 0xBF00, guarded by 0x0021D2F2==0x2901) for menu recovery
  - Patches 0x003BD932 (0xDA0B -> 0xBF00) for underlying version unlock
  - Patches 0x005918E4 -> exact B.W 0x00DF8000 (0x9B8CF066) with non-0xFF cave check
  - Pre-zeros Stage-1 spinlock S1_LOADER_LOCK_VA (0x00DFC100) in patched 03_program.bin
  - Uses PC-relative B.W exits in s1_safe_gate.ld (s1_gate_resume_va / s1_gate_reject_va)
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
UPD_DIR = ROOT / "s1-tools/updater-safe-gate"
STAGE1_DIR = ROOT / "s1-tools/stage1-bootloader"
STAGE2_DIR = ROOT / "s1-tools/stage2-hook-sdk"
for _p in (UPD_DIR, STAGE1_DIR, STAGE2_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_and_patch import (
    NAND_PAGE_BYTES,
    NAND_PROG_START_PAGE,
    NAND_SECTOR_OFFS,
    STOCK_NAND as NAND_STOCK,
    make_thumb_bl as encode_thumb_bl,
)
from build_stage2_bundle import (
    S1_PLUGIN_ARENA_VA,
    S1_PLUGIN_HDR_MAGIC,
    S1_PLUGIN_SLOT_SIZE,
    SEED_NVME,
    build_blob,
    inject_fat32_root_files,
)
from s1_upd_tool import (
    DATA_BASE,
    DEFAULT_STOCK_UPD,
    EXACT_GATE_BW_BYTES,
    PROG_BASE_VA,
    PROTECTED_PROGRAM_REGIONS,
    RUNTIME_MAGICS,
    STOCK_GATE_BYTES,
    STOCK_HDR_A_28B,
    STOCK_HDR_B_32B,
    VA_ECDSA_SKIP,
    VA_GATE_CAVE,
    VA_GATE_SITE,
    VA_MENU_VER_CHECK,
    VA_MENU_VER_GUARD,
    VA_VER_CHECK,
    aes5_decrypt,
    pack_upd,
    parse_entries,
    verify_upd,
)

PROTO_DIR = ROOT / "_scratch/s1-updater-proto"
STAGE1_PROTO = ROOT / "_scratch/s1-stage1-proto"
STAGE2_PROTO = ROOT / "_scratch/s1-stage2-proto"

GCC = "arm-none-eabi-gcc"
OBJCOPY = "arm-none-eabi-objcopy"
OBJDUMP = "arm-none-eabi-objdump"
CFLAGS = [
    "-mcpu=cortex-a7", "-mthumb", "-mfloat-abi=soft", "-Os",
    "-ffreestanding", "-fno-builtin", "-fno-common", "-fno-stack-protector",
    "-fno-pic", "-fno-pie", "-ffunction-sections", "-fdata-sections",
    "-Wall", "-Wextra", "-Werror",
]
FPU_RE = re.compile(
    r"\t(vmov|vldr|vstr|vpush|vpop|vadd|vsub|vmul|vdiv|vcvt|vcmp|vmrs|vmsr|vmla|vmls|vabs|vneg|vsqrt)\b"
)


def patch_program_into_nand(stock_nand: Path, new_prog: bytes, out_nand: Path) -> None:
    shutil.copyfile(stock_nand, out_nand)
    n_sectors = len(new_prog) // 512
    assert len(new_prog) == n_sectors * 512
    with out_nand.open("r+b") as f:
        for s in range(n_sectors):
            page = NAND_PROG_START_PAGE + (s // 4)
            sec_in_page = s % 4
            f.seek(page * NAND_PAGE_BYTES + NAND_SECTOR_OFFS[sec_in_page])
            f.write(new_prog[s * 512 : (s + 1) * 512])


def encode_thumb_bw(pc: int, target: int) -> bytes:
    diff = (target & ~1) - (pc + 4)
    if diff < -16777216 or diff > 16777214 or (diff & 1):
        raise ValueError(f"B.W out of range: {pc:#x} -> {target:#x}")
    s = (diff >> 24) & 1
    i1 = (diff >> 23) & 1
    i2 = (diff >> 22) & 1
    j1 = ((~i1) ^ s) & 1
    j2 = ((~i2) ^ s) & 1
    hw1 = 0xF000 | (s << 10) | ((diff >> 12) & 0x3FF)
    hw2 = 0x9000 | (j1 << 13) | (j2 << 11) | ((diff >> 1) & 0x7FF)
    return struct.pack("<HH", hw1, hw2)


def c_bytes(b: bytes) -> str:
    return "{" + ",".join(f"0x{x:02x}" for x in b) + "}"


def generate_gate_table(stock_upd: Path, out_hdr: Path) -> tuple[bytes, bytes]:
    raw = stock_upd.read_bytes()
    entries = parse_entries(raw)

    dram = bytearray(raw[DATA_BASE:])
    stock_prog = b""
    for e in entries:
        blob = raw[e["file_off"] : e["file_off"] + e["size"]]
        pt = aes5_decrypt(blob, e["iv"]) if (e["enc"] & 1) else blob
        assert hashlib.sha256(pt).hexdigest() == e["sha256"]
        dram[e["rel_off"] : e["rel_off"] + e["size"]] = pt
        if e["idx"] == 3:
            stock_prog = pt

    lines = [
        "/* AUTO-GENERATED from official DC-S1 V2.40 S1___V24.bin — DO NOT EDIT BY HAND. */",
        "#ifndef S1_V24_GATE_TABLE_H",
        "#define S1_V24_GATE_TABLE_H",
        "#include <stdint.h>",
        "",
        f"#define S1_V24_COMP_COUNT        {len(entries)}u",
        f"#define S1_V24_PROG_REL_OFF      0x{entries[3]['rel_off']:08x}u",
        f"#define S1_V24_MAGIC_COUNT       {len(RUNTIME_MAGICS)}u",
        f"#define S1_V24_PROG_REGION_COUNT {len(PROTECTED_PROGRAM_REGIONS)}u",
        "",
        f"static const uint8_t S1_V24_HDR_A_28B[28] = {c_bytes(STOCK_HDR_A_28B)};",
        f"static const uint8_t S1_V24_HDR_B_32B[32] = {c_bytes(STOCK_HDR_B_32B)};",
        "",
        "typedef struct { uint8_t meta28[28]; uint8_t sha256[32]; uint8_t lock_sha; uint8_t pad[3]; } S1GateCompRef;",
        "static const S1GateCompRef S1_V24_COMP_REFS[S1_V24_COMP_COUNT] = {",
    ]
    for e in entries:
        meta28 = raw[e["table_off"] : e["table_off"] + 28]
        sha = bytes.fromhex(e["sha256"])
        # Lock ALL 52 non-program partitions (idx != 3) for 100% PC-Gate parity!
        lock_sha = 0 if e["idx"] == 3 else 1
        lines.append(f"  {{ {c_bytes(meta28)}, {c_bytes(sha)}, {lock_sha}u, {{0,0,0}} }}, /* [{e['idx']:2d}] {e['name']} ({e['lock']}) */")
    lines.append("};")
    lines.append("")
    lines.append("typedef struct { uint32_t rel_off; uint32_t hdr_off; uint32_t len; uint8_t bytes[28]; } S1GateMagicRef;")
    lines.append("static const S1GateMagicRef S1_V24_MAGIC_REFS[S1_V24_MAGIC_COUNT] = {")
    by_name = {e["name"]: e for e in entries}
    for name, (moff, mbytes, _) in RUNTIME_MAGICS.items():
        e = by_name[name]
        padded = mbytes + b"\x00" * (28 - len(mbytes))
        lines.append(f"  {{ 0x{e['rel_off']:08x}u, 0x{moff:02x}u, {len(mbytes)}u, {c_bytes(padded)} }}, /* {name} */")
    lines.append("};")
    lines.append("")
    lines.append("typedef struct { uint32_t off; uint32_t len; uint8_t sha256[32]; } S1GateRegionRef;")
    lines.append("static const S1GateRegionRef S1_V24_PROG_REGIONS[S1_V24_PROG_REGION_COUNT] = {")
    total_prot = 0
    for rname, lo, hi in PROTECTED_PROGRAM_REGIONS:
        off = lo - PROG_BASE_VA
        rlen = hi - lo
        total_prot += rlen
        rsha = hashlib.sha256(stock_prog[off : off + rlen]).digest()
        lines.append(f"  {{ 0x{off:08x}u, 0x{rlen:08x}u, {c_bytes(rsha)} }}, /* {rname} ({rlen} B) */")
    lines.append("};")
    lines.append("#endif /* S1_V24_GATE_TABLE_H */")
    out_hdr.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[OK] Generated {out_hdr.name} (53 components / 52 SHA-locked, 10 magics, {len(PROTECTED_PROGRAM_REGIONS)} regions = {total_prot:,} B)")
    return bytes(dram), stock_prog


def compile_safe_gate() -> bytes:
    ld_path = PROTO_DIR / "s1_safe_gate.ld"
    elf_path = PROTO_DIR / "s1_safe_gate.elf"
    obj_path = PROTO_DIR / "s1_safe_gate.o"
    bin_path = PROTO_DIR / "s1_safe_gate.bin"

    ld_path.write_text(
        f"""ENTRY(s1_safe_gate_entry)
PROVIDE(s1_gate_resume_va = 0x005918E8 | 1);
PROVIDE(s1_gate_reject_va = 0x005918A6 | 1);
SECTIONS {{
  . = {VA_GATE_CAVE:#010x};
  .text : {{ *(.text.s1_safe_gate_entry) *(.text*) *(.rodata*) }}
  .data : {{ *(.data*) }}
  .bss (NOLOAD) : {{ *(.bss*) *(COMMON) }}
  /DISCARD/ : {{ *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.note*) *(.ARM.attributes) }}
}}
""",
        encoding="utf-8",
    )
    subprocess.run([GCC, *CFLAGS, f"-I{UPD_DIR}", "-c", str(UPD_DIR / "s1_safe_gate.c"), "-o", str(obj_path)], check=True)
    subprocess.run([GCC, *CFLAGS, "-nostdlib", "-Wl,--gc-sections", f"-T{ld_path}", str(obj_path), "-o", str(elf_path)], check=True)

    dis = subprocess.check_output([OBJDUMP, "-d", str(elf_path)], text=True)
    hits = [ln.strip() for ln in dis.splitlines() if FPU_RE.search(ln)]
    if hits:
        raise RuntimeError(f"Zero-FPU violation in s1_safe_gate: {hits[:5]}")

    size_out = subprocess.check_output(["arm-none-eabi-size", "-A", str(elf_path)], text=True)
    for ln in size_out.splitlines():
        parts = ln.split()
        if len(parts) >= 2 and parts[0] == ".bss" and int(parts[1]) != 0:
            raise RuntimeError(f"s1_safe_gate must have bss == 0, got {parts[1]}")

    subprocess.run([OBJCOPY, "-O", "binary", str(elf_path), str(bin_path)], check=True)
    blob = bin_path.read_bytes()
    if len(blob) > 0x2000:
        raise RuntimeError(f"s1_safe_gate ({len(blob)} B) exceeds 8 KiB cave!")
    print(f"[OK] Safe-Updater Gate v2 compiled: {len(blob)} B @ {VA_GATE_CAVE:#010x} (Zero-FPU, bss=0, sha256={hashlib.sha256(blob).hexdigest()[:16]}...)")
    return blob


def main() -> None:
    PROTO_DIR.mkdir(parents=True, exist_ok=True)

    # Always rebuild Stage-1 v2 and Stage-2 v2 so blobs match latest hardened headers!
    subprocess.run([sys.executable, "-B", str(STAGE1_DIR / "build_and_patch.py")], check=True)
    subprocess.run([sys.executable, "-B", str(STAGE2_DIR / "build_stage2_bundle.py")], check=True)

    dram_bytes, stock_prog = generate_gate_table(DEFAULT_STOCK_UPD, UPD_DIR / "s1_v24_gate_table.h")
    dram_path = PROTO_DIR / "s1_v24_decrypted_dram.bin"
    dram_path.write_bytes(dram_bytes)

    gate_blob = compile_safe_gate()
    stage1_blob = (STAGE1_PROTO / "s1_stage1_loader.bin").read_bytes()

    prog = bytearray(stock_prog)

    gate_off = VA_GATE_CAVE - PROG_BASE_VA
    stage1_off = 0x00DFA000 - PROG_BASE_VA
    lock_off = 0x00DFC100 - PROG_BASE_VA
    assert all(b == 0xFF for b in prog[gate_off : gate_off + 0x2000]), "Gate cave not pure 0xFF"
    assert all(b == 0xFF for b in prog[stage1_off : stage1_off + 0x2000]), "Stage-1 cave not pure 0xFF"
    assert all(b == 0xFF for b in prog[lock_off : lock_off + 4]), "Lock slot not pure 0xFF"

    prog[gate_off : gate_off + len(gate_blob)] = gate_blob
    prog[stage1_off : stage1_off + len(stage1_blob)] = stage1_blob
    prog[lock_off : lock_off + 4] = b"\x00\x00\x00\x00" # Pre-zero Stage-1 SMP spinlock!

    # Updater switches & exact Gate hook (stock 0x00591700 left untouched!)
    assert struct.unpack_from("<H", prog, VA_ECDSA_SKIP - PROG_BASE_VA)[0] == 0xD021
    struct.pack_into("<H", prog, VA_ECDSA_SKIP - PROG_BASE_VA, 0xE023) # b.n 0x591708, keeps [sp+0xF4]==1!

    assert struct.unpack_from("<H", prog, VA_MENU_VER_GUARD - PROG_BASE_VA)[0] == 0x2901
    assert struct.unpack_from("<H", prog, VA_MENU_VER_CHECK - PROG_BASE_VA)[0] == 0xD100
    struct.pack_into("<H", prog, VA_MENU_VER_CHECK - PROG_BASE_VA, 0xBF00) # Menu/service version unlock!

    assert struct.unpack_from("<H", prog, VA_VER_CHECK - PROG_BASE_VA)[0] == 0xDA0B
    struct.pack_into("<H", prog, VA_VER_CHECK - PROG_BASE_VA, 0xBF00) # Underlying version unlock!

    bw = encode_thumb_bw(VA_GATE_SITE, VA_GATE_CAVE)
    assert bw == EXACT_GATE_BW_BYTES
    assert prog[VA_GATE_SITE - PROG_BASE_VA : VA_GATE_SITE - PROG_BASE_VA + 4] == STOCK_GATE_BYTES
    prog[VA_GATE_SITE - PROG_BASE_VA : VA_GATE_SITE - PROG_BASE_VA + 4] = bw

    # Stage-1 transparent 2 BL callsites
    for site in (0x00403D68, 0x00404506):
        off = site - PROG_BASE_VA
        assert prog[off : off + 4] == encode_thumb_bl(site, 0x00400F52)
        prog[off : off + 4] = encode_thumb_bl(site, 0x00DFA000)

    patched_prog_path = PROTO_DIR / "03_program_stage1_safe.bin"
    patched_prog_path.write_bytes(prog)
    print(f"[OK] Built combined Stage-1 v2 + Safe-Gate v2 03_program.bin (sha256={hashlib.sha256(prog).hexdigest()[:16]}...)")

    # Host Gate v2 unit test (all 12 attack vectors!)
    gate_test_bin = PROTO_DIR / "test_s1_safe_gate_host"
    subprocess.run(
        ["gcc", "-O2", "-Wall", "-Wextra", "-Werror", f"-I{UPD_DIR}",
         str(UPD_DIR / "test_s1_safe_gate_host.c"), "-o", str(gate_test_bin)],
        check=True,
    )
    subprocess.run([str(gate_test_bin), str(dram_path), str(patched_prog_path)], check=True)

    # Pack candidate UPD-v2 & enforce strict PC audit (0 fails, 0 warns!)
    upd_out = PROTO_DIR / "S1___V24_STAGE1_SAFE.bin"
    res = pack_upd(DEFAULT_STOCK_UPD, patched_prog_path, upd_out, version_bcd=0x0241)
    assert res["verdict"] == "SAFE TO FLASH" and not res["fails"] and not res["warns"], f"Audit failed: {res}"
    print(f"[PASS] PC-side strict audit of {upd_out.name}: SAFE TO FLASH (0 fails, 0 warns)!")

    # 1-bit tamper reject test (usbcharge)
    tamper_path = PROTO_DIR / "S1___V24_1BIT_TAMPER.bin"
    tbuf = bytearray(upd_out.read_bytes())
    entries = parse_entries(tbuf)
    tbuf[entries[37]["file_off"]] ^= 0x01
    struct.pack_into("<I", tbuf, 0x40, zlib.crc32(tbuf[0x200:]) & 0xFFFFFFFF)
    tamper_path.write_bytes(tbuf)
    tres = verify_upd(tamper_path, DEFAULT_STOCK_UPD)
    assert tres["verdict"] == "DO NOT FLASH" and any("usbcharge" in f for f in tres["fails"])
    print(f"[PASS] 1-bit usbcharge tamper REJECTED by PC validator: {tres['fails']}")

    # Patch QEMU NAND + compile BACKUP.S1P v2 (full 512 KiB EEPROM + non-destructive guard!)
    nand_out = PROTO_DIR / "candidate_stage1_safe.bin"
    patch_program_into_nand(NAND_STOCK, bytes(prog), nand_out)
    print(f"[OK] Built QEMU-only NAND backing image (OOB/BCH ECC untouched; physical flashing MUST use UPD-v2): {nand_out.name}")

    backup_bin = build_blob(
        name="BACKUP",
        sources=[UPD_DIR / "backup_plugin.c"],
        base_va=S1_PLUGIN_ARENA_VA + 2 * S1_PLUGIN_SLOT_SIZE,
        max_size=S1_PLUGIN_SLOT_SIZE,
        entry_section=".text.plugin_init",
        entry_sym="plugin_init",
        hdr_magic=S1_PLUGIN_HDR_MAGIC,
    )
    plug_lst = b"# DC-S1 V2.40 Card Plugin Startup List (v2)\r\nKEYMON.S1P\r\nCHAIN.S1P\r\nBACKUP.S1P\r\n"
    card_files = [
        ("S1_DK.BIN", (STAGE2_PROTO / "S1_DK.bin").read_bytes()),
        ("S1_PLUG.LST", plug_lst),
        ("KEYMON.S1P", (STAGE2_PROTO / "KEYMON.bin").read_bytes()),
        ("CHAIN.S1P", (STAGE2_PROTO / "CHAIN.bin").read_bytes()),
        ("BACKUP.S1P", backup_bin.read_bytes()),
    ]
    nvme_out = PROTO_DIR / "nvme_stage2_backup.raw"
    shutil.copyfile(SEED_NVME, nvme_out)
    inject_fat32_root_files(nvme_out, card_files)
    print(f"[OK] Prepared FAT32 NVMe backup test disk: {nvme_out.name}")

    # Export clean, real-file (no symlinks) SD/CFexpress deployment directory under s1-tools/firmware/out/sd_card/
    sd_root = ROOT / "s1-tools/firmware/out/sd_card"
    step1_dir = sd_root / "step1_flash_firmware"
    step2_dir = sd_root / "step2_card_plugins"
    step1_dir.mkdir(parents=True, exist_ok=True)
    step2_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(upd_out, step1_dir / "S1___V24.bin")
    for fname, fdata in card_files:
        (step2_dir / fname).write_bytes(fdata)
    sha_lines = []
    for rel in [
        "step1_flash_firmware/S1___V24.bin",
        "step2_card_plugins/S1_DK.BIN",
        "step2_card_plugins/S1_PLUG.LST",
        "step2_card_plugins/KEYMON.S1P",
        "step2_card_plugins/CHAIN.S1P",
        "step2_card_plugins/BACKUP.S1P",
    ]:
        h = hashlib.sha256((sd_root / rel).read_bytes()).hexdigest()
        sha_lines.append(f"{h}  {rel}")
    (sd_root / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    print(f"[OK] Exported clean SD/CFexpress deployment folder: {sd_root}")


if __name__ == "__main__":
    main()
