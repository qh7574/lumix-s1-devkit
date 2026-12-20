#!/usr/bin/env python3
"""End-to-end GPU080 QEMU verification of Hardened Safe-Updater Gate v2 + 512 KiB BACKUP.S1P v2."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "s1-emulator-live"))
sys.path.insert(0, str(ROOT / "s1-tools/stage2-hook-sdk"))

from gpu080_session import GPU080LiveSession
from verify_stage2_qemu import read_telemetry

PROTO_DIR = ROOT / "_scratch/s1-updater-proto"
SAFE_NAND = PROTO_DIR / "candidate_stage1_safe.bin"
BACKUP_NVME = PROTO_DIR / "nvme_stage2_backup.raw"


def extract_fat32_root_file(disk_path: Path, short_name_83: str) -> bytes | None:
    base, _, ext = short_name_83.upper().partition(".")
    want = (base.ljust(8) + ext.ljust(3)).encode("ascii")
    with disk_path.open("rb") as f:
        bpb = f.read(512)
        bps = struct.unpack_from("<H", bpb, 11)[0]
        spc = bpb[13]
        rsvd = struct.unpack_from("<H", bpb, 14)[0]
        nfats = bpb[16]
        fatsz = struct.unpack_from("<I", bpb, 36)[0]
        root_clus = struct.unpack_from("<I", bpb, 44)[0]
        clus_bytes = bps * spc
        fat0_off = rsvd * bps
        data_off = (rsvd + nfats * fatsz) * bps

        f.seek(fat0_off)
        fat = f.read(fatsz * bps)

        def next_clus(c: int) -> int:
            return struct.unpack_from("<I", fat, c * 4)[0] & 0x0FFFFFFF

        c = root_clus
        first_cl = None
        fsize = 0
        while 2 <= c < 0x0FFFFFF8:
            f.seek(data_off + (c - 2) * clus_bytes)
            blk = f.read(clus_bytes)
            for off in range(0, clus_bytes, 32):
                if blk[off : off + 11] == want:
                    hi = struct.unpack_from("<H", blk, off + 20)[0]
                    lo = struct.unpack_from("<H", blk, off + 26)[0]
                    first_cl = (hi << 16) | lo
                    fsize = struct.unpack_from("<I", blk, off + 28)[0]
                    break
            if first_cl is not None:
                break
            c = next_clus(c)

        if first_cl is None:
            return None

        out = bytearray()
        c = first_cl
        while 2 <= c < 0x0FFFFFF8 and len(out) < fsize:
            f.seek(data_off + (c - 2) * clus_bytes)
            out.extend(f.read(clus_bytes))
            c = next_clus(c)
        return bytes(out[:fsize])


def main() -> None:
    sess = GPU080LiveSession(max_seconds=100, nand_image=SAFE_NAND, seed_disk=BACKUP_NVME)
    work_disk: Path | None = None
    try:
        sess.start()
        t0 = time.monotonic()
        while time.monotonic() - t0 < 55:
            st = sess.status()
            batch = st["frame"]["batch"] if st.get("frame") else 0
            if batch >= 30 and st["storage_stats"]["rd_bytes"] >= 100_000:
                time.sleep(2.5)
                break
            time.sleep(0.5)
        else:
            raise TimeoutError("Timed out waiting for NVMe mount")

        work_disk = sess.output / "nvme.raw"
        st0 = sess.status()
        sha0 = st0["frame"]["sha256"]

        # Trigger Stage-1 v2 -> Stage-2 v2 -> KEYMON + CHAIN + BACKUP.S1P (writes 512 KiB A:\S1_BAK.BIN!)
        sess.key("enter", hold_ms=550)
        t_wait = time.monotonic()
        while time.monotonic() - t_wait < 30:
            tel = read_telemetry(sess)
            if tel["env"]["loaded"] == 1:
                break
            time.sleep(0.5)

        # Now that Stage-2 + BACKUP.S1P finished loading, send UI keys to verify hooks & UI advance
        for k in ("right", "enter"):
            sess.key(k, hold_ms=550)
            time.sleep(1.8)

        st1 = sess.status()
        tel = read_telemetry(sess)
        tel["sha_changed"] = st1["frame"]["sha256"] != sha0
        tel["storage_stats"] = st1["storage_stats"]
        print(json.dumps(tel, indent=2), flush=True)

        c = tel["core"]
        assert c["plugins_loaded"] == 3 and c["plugins_failed"] == 0, f"Expected 3 plugins: {c}"
        assert "BAK_OK" in c["log"], f"BACKUP.S1P did not log BAK_OK: {c['log']}"
        assert c["keymon_disp_calls"] > 0 and c["chain_disp_calls"] == c["keymon_disp_calls"]
        assert tel["sha_changed"], "UI did not advance!"
    finally:
        sess.close()

    assert work_disk is not None and work_disk.is_file()
    bak = extract_fat32_root_file(work_disk, "S1_BAK.BIN")
    assert bak is not None, f"S1_BAK.BIN not found on {work_disk}!"
    assert len(bak) == 524288 + 64, f"Unexpected S1_BAK.BIN length: {len(bak)}"
    payload = bak[:524288]
    magic, ver, ecdsa_hw, menu_ver_hw, ver_hw, g0, g1, cal_va, cal_sz, pay_crc, env_crc, pay_sha = struct.unpack_from(
        "<IHHHHHHIIII32s", bak, 524288
    )
    calc_crc = zlib.crc32(payload) & 0xFFFFFFFF
    calc_sha = hashlib.sha256(payload).digest()
    bak_info = {
        "file": str(work_disk),
        "extracted_bytes": len(bak),
        "magic": f"{magic:#010x}",
        "version": ver,
        "ecdsa_0x5916be": f"{ecdsa_hw:#06x}",
        "menu_ver_0x21d2f4": f"{menu_ver_hw:#06x}",
        "ver_check_0x3bd932": f"{ver_hw:#06x}",
        "gate_insns": f"{g0:04x} {g1:04x}",
        "cal_va": f"{cal_va:#010x}",
        "cal_size": cal_sz,
        "payload_crc32_match": pay_crc == calc_crc,
        "payload_sha256_match": pay_sha == calc_sha,
        "payload_sha256": calc_sha.hex(),
    }
    print("\n=== Extracted 512 KiB A:\\S1_BAK.BIN written by DC-S1 in QEMU ===", flush=True)
    print(json.dumps(bak_info, indent=2), flush=True)

    assert magic == 0x4B423153 and ver == 2
    assert ecdsa_hw == 0xE023 and menu_ver_hw == 0xBF00 and ver_hw == 0xBF00
    assert (g0, g1) == (0xF066, 0x9B8C)
    assert cal_va == 0x00150000 and cal_sz == 0x80000
    assert pay_crc == calc_crc and pay_sha == calc_sha

    out_report = PROTO_DIR / "verify_safe_updater_qemu_report.json"
    out_report.write_text(json.dumps({"telemetry": tel, "backup_file": bak_info}, indent=2), encoding="utf-8")
    print(f"\n[ALL HARDENED SAFE-UPDATER GATE v2 + 512 KiB BACKUP.S1P CHECKS PASSED] Report: {out_report}", flush=True)


if __name__ == "__main__":
    main()
