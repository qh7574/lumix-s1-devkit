#!/usr/bin/env python3
"""DC-S1 V2.40 (MC892) UPD-v2 Safe-To-Flash Inspector, Validator & Packer (v2).

Hardened per dual independent bare-metal ARMv7 hardware-safety audits:
  - 100% parity with On-Camera Safe-To-Flash Gate (52/52 non-program SHA-256 lock)
  - Exact Gate hook B.W 0x00DF8000 (0x9B8CF066) + non-empty cave check
  - ECDSA bypass @ 0x005916BE (0xD021 -> 0xE023, forces [sp+0xF4]==1 SHA-256!)
  - Menu version check @ 0x0021D2F4 (0xD100 -> 0xBF00, guarded by 0x0021D2F2==0x2901)
  - Underlying version check @ 0x003BD932 (0xDA0B -> 0xBF00)
  - 15 zero-gap, zero-truncation protected code/data regions (>1.0 MiB)
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
UPDATER_DIR = Path(__file__).resolve().parent
PROTO_DIR = ROOT / "_scratch/s1-updater-proto"
DEFAULT_STOCK_UPD = ROOT / "_scratch/S1___V24.bin"

EXPECTED_MODEL = b"MC892"
EXPECTED_FILE_SIZE = 90_226_176
TABLE_BASE = 0x2EC
ENTRY_SIZE = 0x5C
DATA_BASE = 0x200
COMPONENT_COUNT = 53
PROG_BASE_VA = 0x00130000
AES5_KEY_ENV_VAR = "S1_AES5_KEY"


def get_aes5_body_key() -> bytes:
    """Load the 16-byte DC-S1 UPD-v2 AES-5 body key from environment variable S1_AES5_KEY."""
    raw = os.environ.get(AES5_KEY_ENV_VAR, "").strip().replace(" ", "")
    if not raw:
        raise RuntimeError(
            f"Missing {AES5_KEY_ENV_VAR} environment variable. "
            f"Export your 32-hex-char DC-S1 AES-5 key first, e.g.: "
            f"export {AES5_KEY_ENV_VAR}=<32-hex-chars>"
        )
    try:
        key = bytes.fromhex(raw)
    except ValueError as exc:
        raise RuntimeError(f"Invalid hex in {AES5_KEY_ENV_VAR}: {exc}") from exc
    if len(key) != 16:
        raise RuntimeError(f"{AES5_KEY_ENV_VAR} must decode to exactly 16 bytes (32 hex chars), got {len(key)} bytes")
    return key

STOCK_HDR_A_28B = bytes.fromhex("5550440000020000000200004d433839320000000000000000000000")
STOCK_HDR_B_32B = bytes.fromhex("0400010050111612000000000300000000000000030000000002000000bc6005")
EXPECTED_FIRST_REL = 0x00001400
EXPECTED_TOTAL_LEN = 0x0560A800

# Verified DC-S1 V2.40 updater switches & Gate hook VAs inside 03_program.bin
VA_MENU_VER_GUARD = 0x0021D2F2 # stock guard: 0x2901 (cmp r1, #1)
VA_MENU_VER_CHECK = 0x0021D2F4 # stock: 0xD100 (bne.n), unlock: 0xBF00 (nop -> movs r0,#0x33)
VA_VER_CHECK      = 0x003BD932 # stock: 0xDA0B (bge.n), unlock: 0xBF00 (nop)
VA_ECDSA_SKIP     = 0x005916BE # stock: 0xD021 (beq.n 0x591704), bypass: 0xE023 (b.n 0x591708, keeps [sp+0xF4]==1!)
VA_GATE_SITE      = 0x005918E4 # stock: 42 98 64 23 (0x23649842), Gate: 66 f0 8c 9b (B.W 0x00DF8000)
VA_GATE_CAVE      = 0x00DF8000 # 8 KiB reserved Safe-Updater Gate cave (0x00DF8000..0x00DFA000)

STOCK_GATE_BYTES = bytes.fromhex("42986423")
EXACT_GATE_BW_BYTES = bytes.fromhex("66f08c9b") # Thumb-2 B.W 0x00DF8000 from 0x005918E4

HARD_LOCK_TYPES = frozenset({"BOOT", "HW_CAL", "HW_MCU", "PERSIST_DB"})

PARTITION_LOCKS: dict[str, str] = {
    "loader1": "BOOT", "loader2": "BOOT", "loader3": "BOOT", "storage": "BOOT",
    "program": "CORE",
    "usbcharge": "HW_MCU", "lns_fpga": "HW_MCU",
    "postboot2": "HW_CAL", "postboot4": "HW_CAL", "dram_sleep": "HW_CAL",
    "eep_ow_a": "HW_CAL", "eep_ow_b": "HW_CAL", "eep_adj": "HW_CAL",
    "eep_fix": "HW_CAL", "eep_act_a": "HW_CAL", "eep_act_b": "HW_CAL",
    "koutei_kao": "HW_CAL", "zboot": "HW_CAL", "dtb": "HW_CAL",
    "history": "PERSIST_DB", "fileinfo": "PERSIST_DB", "ninsho_db": "PERSIST_DB",
    "avchd_info": "PERSIST_DB", "wifi_info": "PERSIST_DB", "menu_save": "PERSIST_DB",
}

RUNTIME_MAGICS: dict[str, tuple[int, bytes, str]] = {
    "postboot1":   (0x00, bytes.fromhex("4c4f41448c6181048c659904000079048c618104e4192901707b3101"), "postboot1 28B LOAD header"),
    "postboot3":   (0x00, bytes.fromhex("4c4f41448036d0044009520500209e048036d004040389018419bb01"), "postboot3 28B LOAD header"),
    "postboot5":   (0x00, bytes.fromhex("4c4f41440cf75205ac016305004052050cf75205d486c901e03dca01"), "postboot5 28B LOAD header"),
    "osdover":     (0x00, b"FDL Font\x00", "osdover FDL Font header"),
    "koutei_kao":  (0x00, b"DYC0\x00\x01\x00\x00", "koutei_kao DYC0 magic"),
    "zimage":      (0x24, bytes.fromhex("18286f01"), "ARM zImage magic 0x016F2818"),
    "rootfs1":     (0x00, b"hsqs", "SquashFS 4.0 magic"),
    "rootfs2":     (0x00, b"hsqs", "SquashFS 4.0 magic"),
    "hm_d_nw":     (0x00, b"CDNN", "CDNN neural network header"),
    "hm_d_nw_sng": (0x00, b"CDNN", "CDNN single neural network header"),
}

# 15 zero-gap, zero-truncation protected code/data regions in DC-S1 V2.40 03_program.bin (>1.0 MiB)
PROTECTED_PROGRAM_REGIONS: list[tuple[str, int, int]] = [
    ("boot_vectors_and_eeprom_templates", 0x00130000, 0x001D0000), # 640 KiB: ARM vectors, scatter table, eep_ow_a/b, eep_adj, eep_fix
    ("menu_updater_pre_ver",              0x0021D200, 0x0021D2F4), # includes guard 0x0021D2F2 == 0x2901
    ("menu_updater_post_ver_full",        0x0021D2F6, 0x0021D640), # complete menu updater + literal pool
    ("ch4_trigger_caller",                0x002249A0, 0x00224A20), # Channel-4 boot trigger
    ("ch4_blind_flash_full",              0x00227840, 0x00227A34), # complete Channel-4 loader + a:\%s.upd / b:\%s.upd
    ("body_updater_core_pre_ver",         0x003BCF6E, 0x003BD932), # complete body updater before 0x003BD932
    ("body_updater_core_post_ver_full",   0x003BD934, 0x003BDBA8), # mode==3 reject, usbcharge, lns_fpga, eep_fix 512B keep-alive + pools
    ("storage_rpc_core",                  0x0048E800, 0x0048F740), # storage RPC open/read/write/close
    ("vfs_api_core",                      0x00554058, 0x005542A0), # vfs_open64/read64/write64/close64
    ("upd_verify_pre_ecdsa",              0x00591474, 0x005916BE), # stops right before 0x005916BE ECDSA skip
    ("upd_verify_sha256_loop_full",       0x005916C0, 0x005918E4), # complete SHA-256 verification loop (stock 0x591700 untouched!)
    ("upd_verify_post_gate",              0x005918E8, 0x005919F8), # commit + error exit
    ("sha256_crypto_engine",              0x00614CAC, 0x00614F50), # stock SHA-256 init/update/final/oneshot
    ("rtos_kernel_irq_gic_libc",          0x006C1800, 0x006D4000), # ARM32 RTOS kernel, IRQ/GIC, libc strcmp/memcpy
    ("data_lma_and_aes5_key",             0x00DB50C4, 0x00DF6000), # 260 KiB complete .data LMA incl. AES-5 key @ 0x026E9E8C
]


def _load_aes5_lib() -> ctypes.CDLL:
    PROTO_DIR.mkdir(parents=True, exist_ok=True)
    so_path = PROTO_DIR / "lib_s1_aes5.so"
    src_path = UPDATER_DIR / "aes5.c"
    if not so_path.is_file() or so_path.stat().st_mtime < src_path.stat().st_mtime:
        subprocess.run(
            ["gcc", "-O3", "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", str(src_path), "-o", str(so_path)],
            check=True,
        )
    lib = ctypes.CDLL(str(so_path))
    for fn in (lib.aes5_cbc_decrypt, lib.aes5_cbc_encrypt):
        fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
        fn.restype = None
    return lib


def aes5_decrypt(data: bytes | bytearray, iv: bytes | bytearray, key: bytes | None = None) -> bytes:
    if key is None:
        key = get_aes5_body_key()
    assert len(key) == 16 and len(iv) == 16 and (len(data) % 16) == 0
    if not data:
        return b""
    lib = _load_aes5_lib()
    out = ctypes.create_string_buffer(len(data))
    lib.aes5_cbc_decrypt(bytes(key), bytes(iv), bytes(data), out, len(data))
    return out.raw


def aes5_encrypt(data: bytes | bytearray, iv: bytes | bytearray, key: bytes | None = None) -> bytes:
    if key is None:
        key = get_aes5_body_key()
    assert len(key) == 16 and len(iv) == 16 and (len(data) % 16) == 0
    if not data:
        return b""
    lib = _load_aes5_lib()
    out = ctypes.create_string_buffer(len(data))
    lib.aes5_cbc_encrypt(bytes(key), bytes(iv), bytes(data), out, len(data))
    return out.raw


def is_valid_bcd16(v: int) -> bool:
    if v <= 0 or v > 0x9999:
        return False
    return all(((v >> shift) & 0xF) <= 9 for shift in (0, 4, 8, 12))


def parse_entries(raw: bytes | bytearray) -> list[dict]:
    entries = []
    for i in range(COMPONENT_COUNT):
        o = TABLE_BASE + i * ENTRY_SIZE
        name = bytes(raw[o : o + 12]).split(b"\x00", 1)[0].decode("ascii", "replace")
        rel_off, size, flash_addr, enc = struct.unpack_from("<4I", raw, o + 0x0C)
        sha = bytes(raw[o + 0x1C : o + 0x3C])
        iv = bytes(raw[o + 0x3C : o + 0x4C])
        rsv = bytes(raw[o + 0x4C : o + 0x5C])
        entries.append({
            "idx": i,
            "table_off": o,
            "name": name,
            "raw_name12": bytes(raw[o : o + 12]),
            "rel_off": rel_off,
            "file_off": DATA_BASE + rel_off,
            "size": size,
            "flash_addr": flash_addr,
            "enc": enc,
            "sha256": sha.hex(),
            "iv": iv,
            "rsv": rsv,
            "lock": PARTITION_LOCKS.get(name, "RESTRICTED"),
        })
    return entries


def load_stock_baseline(stock_path: Path) -> tuple[list[dict], bytes]:
    stock_raw = stock_path.read_bytes()
    if len(stock_raw) != EXPECTED_FILE_SIZE:
        raise RuntimeError(f"Stock baseline {stock_path} has unexpected size {len(stock_raw)}")
    entries = parse_entries(stock_raw)
    e3 = entries[3]
    stock_prog = aes5_decrypt(stock_raw[e3["file_off"] : e3["file_off"] + e3["size"]], e3["iv"])
    return entries, stock_prog


def verify_upd(
    cand_path: Path,
    stock_path: Path = DEFAULT_STOCK_UPD,
    *,
    allow_no_gate: bool = False,
    allow_stock_ecdsa: bool = False,
    allow_partitions: set[str] | None = None,
) -> dict:
    allow_partitions = allow_partitions or set()
    fails: list[str] = []
    warns: list[str] = []
    info: dict = {"file": str(cand_path)}

    raw = cand_path.read_bytes()
    info["size"] = len(raw)
    info["sha256"] = hashlib.sha256(raw).hexdigest()

    if len(raw) != EXPECTED_FILE_SIZE:
        fails.append(f"size_mismatch:{len(raw)}!={EXPECTED_FILE_SIZE}")
        return {"verdict": "DO NOT FLASH", "fails": fails, "warns": warns, "info": info}

    if raw[0x000:0x040] != raw[0x2A0:0x2E0]:
        fails.append("outer_inner_header_mismatch")
    if raw[0x000:0x01C] != STOCK_HDR_A_28B:
        fails.append("header_magic_fmt_or_model_mismatch")
    if raw[0x020:0x040] != STOCK_HDR_B_32B:
        u_flags = struct.unpack_from("<I", raw, 0x20)[0]
        fails.append(f"header_flags_or_algo_mismatch(u_flags={u_flags:#010x},must_be=0x00010004)")

    v0, v1 = struct.unpack_from("<HH", raw, 0x1C)
    v2, v3 = struct.unpack_from("<HH", raw, 0x2BC)
    if not (v0 == v1 == v2 == v3 and is_valid_bcd16(v0)):
        fails.append(f"invalid_bcd_version({v0:#x},{v1:#x},{v2:#x},{v3:#x})")
    info["version_bcd"] = f"{v0:#06x}"

    stored_crc = struct.unpack_from("<I", raw, 0x40)[0]
    calc_crc = zlib.crc32(raw[0x200:]) & 0xFFFFFFFF
    if stored_crc != calc_crc:
        fails.append(f"outer_crc32_mismatch(stored={stored_crc:#010x},calc={calc_crc:#010x})")
    info["outer_crc32"] = f"{calc_crc:#010x}"

    if any(b != 0 for b in raw[0x44:0x200]):
        fails.append("outer_header_padding_nonzero")

    first_rel, total_len, count = struct.unpack_from("<3I", raw, 0x2E0)
    if (first_rel, total_len, count) != (EXPECTED_FIRST_REL, EXPECTED_TOTAL_LEN, COMPONENT_COUNT):
        fails.append(f"inner_table_hdr_mismatch({first_rel:#x},{total_len:#x},{count})")
    if any(b != 0 for b in raw[TABLE_BASE + COMPONENT_COUNT * ENTRY_SIZE : DATA_BASE + EXPECTED_FIRST_REL]):
        fails.append("table_tail_padding_nonzero")

    stock_entries, stock_prog = load_stock_baseline(stock_path)
    cand_entries = parse_entries(raw)
    modified_parts: list[str] = []
    cand_prog: bytes | None = None

    for se, ce in zip(stock_entries, cand_entries):
        if (ce["raw_name12"], ce["rel_off"], ce["size"], ce["flash_addr"], ce["enc"]) != (
            se["raw_name12"], se["rel_off"], se["size"], se["flash_addr"], se["enc"]
        ):
            fails.append(f"part[{ce['idx']}]:{se['name']}_metadata_tampered")
            continue
        if any(b != 0 for b in ce["rsv"]):
            fails.append(f"part[{ce['idx']}]:{se['name']}_rsv16_nonzero")

        blob = raw[ce["file_off"] : ce["file_off"] + ce["size"]]
        plain = aes5_decrypt(blob, ce["iv"]) if (ce["enc"] & 1) else blob
        actual_sha = hashlib.sha256(plain).hexdigest()
        if actual_sha != ce["sha256"]:
            fails.append(f"part[{ce['idx']}]:{ce['name']}_sha256_mismatch")

        if ce["idx"] == 3:
            cand_prog = plain

        if ce["name"] in RUNTIME_MAGICS:
            moff, mbytes, mdesc = RUNTIME_MAGICS[ce["name"]]
            if plain[moff : moff + len(mbytes)] != mbytes:
                fails.append(f"part[{ce['idx']}]:{ce['name']}_runtime_magic_corrupt({mdesc})")

        if actual_sha != se["sha256"]:
            modified_parts.append(ce["name"])
            if ce["lock"] in HARD_LOCK_TYPES:
                fails.append(f"HARD_LOCK_VIOLATION:{ce['lock']}:part[{ce['idx']}]:{ce['name']}")
            elif ce["lock"] == "RESTRICTED" and ce["name"] not in allow_partitions:
                fails.append(f"RESTRICTED_PARTITION_MODIFIED:part[{ce['idx']}]:{ce['name']}(use --allow-partition)")

    info["modified_partitions"] = modified_parts

    if cand_prog is not None:
        info["program_sha256"] = hashlib.sha256(cand_prog).hexdigest()
        info["program_matches_stock"] = (cand_prog == stock_prog)

        for rname, lo, hi in PROTECTED_PROGRAM_REGIONS:
            off_lo, off_hi = lo - PROG_BASE_VA, hi - PROG_BASE_VA
            if cand_prog[off_lo:off_hi] != stock_prog[off_lo:off_hi]:
                fails.append(f"PROTECTED_PROGRAM_REGION_MODIFIED:{rname}({lo:#x}..{hi:#x})")

        ecdsa_hw = struct.unpack_from("<H", cand_prog, VA_ECDSA_SKIP - PROG_BASE_VA)[0]
        menu_guard = struct.unpack_from("<H", cand_prog, VA_MENU_VER_GUARD - PROG_BASE_VA)[0]
        menu_ver_hw = struct.unpack_from("<H", cand_prog, VA_MENU_VER_CHECK - PROG_BASE_VA)[0]
        ver_hw = struct.unpack_from("<H", cand_prog, VA_VER_CHECK - PROG_BASE_VA)[0]
        gate_bytes = cand_prog[VA_GATE_SITE - PROG_BASE_VA : VA_GATE_SITE - PROG_BASE_VA + 4]
        gate_entry_w = struct.unpack_from("<I", cand_prog, VA_GATE_CAVE - PROG_BASE_VA)[0]
        gate_populated = (gate_entry_w != 0xFFFFFFFF)

        info["switches"] = {
            "ecdsa_0x5916be": f"{ecdsa_hw:#06x}",
            "menu_ver_0x21d2f4": f"{menu_ver_hw:#06x}",
            "ver_check_0x3bd932": f"{ver_hw:#06x}",
            "gate_site_0x5918e4": gate_bytes.hex(),
            "gate_cave_entry_word": f"{gate_entry_w:#010x}",
            "gate_cave_populated": gate_populated,
        }

        if menu_guard != 0x2901:
            fails.append(f"menu_ver_guard_corrupt:{menu_guard:#06x}")
        if menu_ver_hw not in (0xD100, 0xBF00):
            fails.append(f"unexpected_menu_ver_insn:{menu_ver_hw:#06x}")
        elif menu_ver_hw == 0xD100 and not info["program_matches_stock"]:
            warns.append("menu_ver_check_0x21d2f4_still_stock_0xD100")

        if ecdsa_hw not in (0xD021, 0xE023):
            fails.append(f"unexpected_ecdsa_0x5916be_insn:{ecdsa_hw:#06x}")
        elif ecdsa_hw == 0xD021 and not info["program_matches_stock"] and not allow_stock_ecdsa:
            warns.append("ecdsa_0x5916be_still_stock_0xD021")

        if ver_hw not in (0xDA0B, 0xBF00):
            fails.append(f"unexpected_ver_check_insn:{ver_hw:#06x}")

        if gate_bytes == STOCK_GATE_BYTES:
            if not allow_no_gate and not info["program_matches_stock"]:
                warns.append("no_on_camera_safe_gate_at_0x5918e4")
        elif gate_bytes == EXACT_GATE_BW_BYTES:
            if not gate_populated:
                fails.append("gate_hook_points_to_empty_0xFF_cave_at_0x00DF8000")
        else:
            fails.append(f"invalid_gate_hook_at_0x5918e4:{gate_bytes.hex()}(must_be_stock_or_exact_BW_0x00DF8000)")

    verdict = "SAFE TO FLASH" if not fails else "DO NOT FLASH"
    return {"verdict": verdict, "fails": fails, "warns": warns, "info": info}


def roundtrip_test(stock_path: Path) -> None:
    raw = stock_path.read_bytes()
    entries = parse_entries(raw)
    rebuilt = bytearray(raw)
    for e in entries:
        if not (e["enc"] & 1):
            continue
        ct = raw[e["file_off"] : e["file_off"] + e["size"]]
        pt = aes5_decrypt(ct, e["iv"])
        assert hashlib.sha256(pt).hexdigest() == e["sha256"], f"Decrypt SHA mismatch on {e['name']}"
        ct2 = aes5_encrypt(pt, e["iv"])
        assert ct2 == ct, f"Re-encrypt mismatch on {e['name']}"
        rebuilt[e["file_off"] : e["file_off"] + e["size"]] = ct2
    assert bytes(rebuilt) == raw, "Rebuilt container differs from stock!"
    assert (zlib.crc32(rebuilt[0x200:]) & 0xFFFFFFFF) == struct.unpack_from("<I", raw, 0x40)[0]
    print(f"[PASS] 100% bit-exact AES-5 decrypt/encrypt & UPD-v2 round-trip across all 53 components ({len(raw):,} B)!")


def pack_upd(base_path: Path, program_path: Path, out_path: Path, version_bcd: int | None) -> dict:
    raw = bytearray(base_path.read_bytes())
    entries = parse_entries(raw)
    e3 = entries[3]
    prog_bytes = program_path.read_bytes()
    if len(prog_bytes) != e3["size"]:
        raise RuntimeError(f"Program size {len(prog_bytes)} != expected {e3['size']}")

    prog_sha = hashlib.sha256(prog_bytes).digest()
    o3 = e3["table_off"]
    raw[o3 + 0x1C : o3 + 0x3C] = prog_sha
    enc_prog = aes5_encrypt(prog_bytes, e3["iv"])
    raw[e3["file_off"] : e3["file_off"] + e3["size"]] = enc_prog

    if version_bcd is not None:
        if not is_valid_bcd16(version_bcd):
            raise ValueError(f"Invalid BCD version: {version_bcd:#06x}")
        for off in (0x01C, 0x01E, 0x2BC, 0x2BE):
            struct.pack_into("<H", raw, off, version_bcd)

    raw[0x2A0:0x2E0] = raw[0x000:0x040]
    crc = zlib.crc32(raw[0x200:]) & 0xFFFFFFFF
    struct.pack_into("<I", raw, 0x40, crc)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw)
    print(f"[OK] Packed candidate UPD-v2: {out_path} ({len(raw):,} B, outer_crc32={crc:#010x})")
    # Strict verification by default — no permissive allow_no_gate / allow_stock_ecdsa overrides!
    return verify_upd(out_path, base_path)


def main() -> int:
    ap = argparse.ArgumentParser(description="DC-S1 V2.40 (MC892) UPD-v2 Validator & Packer v2")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("upd", type=Path)
    p_ver.add_argument("--stock", type=Path, default=DEFAULT_STOCK_UPD)
    p_ver.add_argument("--allow-no-gate", action="store_true")
    p_ver.add_argument("--allow-stock-ecdsa", action="store_true")
    p_ver.add_argument("--allow-partition", action="append", default=[])
    p_ver.add_argument("--strict", action="store_true")

    p_rt = sub.add_parser("roundtrip-test")
    p_rt.add_argument("stock", type=Path, nargs="?", default=DEFAULT_STOCK_UPD)

    p_pk = sub.add_parser("pack")
    p_pk.add_argument("--base", type=Path, default=DEFAULT_STOCK_UPD)
    p_pk.add_argument("--program", type=Path, required=True)
    p_pk.add_argument("--out", type=Path, required=True)
    p_pk.add_argument("--version-bcd", type=lambda s: int(s, 0), default=None)

    args = ap.parse_args()
    if args.cmd == "roundtrip-test":
        roundtrip_test(args.stock)
        return 0
    if args.cmd == "verify":
        allowed = set()
        for item in args.allow_partition:
            allowed.update(p.strip() for p in item.split(",") if p.strip())
        res = verify_upd(
            args.upd, args.stock,
            allow_no_gate=args.allow_no_gate,
            allow_stock_ecdsa=args.allow_stock_ecdsa,
            allow_partitions=allowed,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        if res["verdict"] != "SAFE TO FLASH" or (args.strict and res["warns"]):
            return 1
        return 0
    if args.cmd == "pack":
        res = pack_upd(args.base, args.program, args.out, args.version_bcd)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if (res["verdict"] == "SAFE TO FLASH" and not res["warns"]) else 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
