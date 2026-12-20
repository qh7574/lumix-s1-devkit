#!/usr/bin/env python3
"""End-to-end GPU080 QEMU verification of the DC-S1 V2.40 Stage-1 Card Bootloader.

Verifies 4 real cold-boot scenarios on the patched candidate_stage1.bin NAND:
  1. NO_FILE_FALLBACK : Stock NVMe (no S1_DK.BIN) -> transparent stock fallback
  2. VALID_CARD_BOOT  : FAT32 NVMe with valid A:\\S1_DK.BIN -> CRC32 verify, SMP
                        I-cache sync, execute @ 0x00E00000, writes "OKS1" proof
  3. BAD_CRC_FALLBACK : FAT32 NVMe with corrupted CRC32 -> rejects (err=4), stock OK
  4. BOOT_GUARD_FUSE  : FAT32 NVMe with failing payload (rc=-1) -> 2-strike fuse
                        trips safe_mode=1 (err=5) and stops further card boots
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "s1-emulator-live"))

import gpu080_session as gmod
from gpu080_session import GPU080LiveSession

PROTO_DIR = ROOT / "_scratch/s1-stage1-proto"
PATCHED_NAND = PROTO_DIR / "candidate_stage1.bin"

S1_DK_ENV_MAGIC = 0x56453153
S1_BOOT_GUARD_MAGIC = 0x47423153
S1_STAGE2_PROOF_MAGIC = 0x31534B4F


def _parse_xp(out: str) -> list[int]:
    vals: list[int] = []
    for line in out.splitlines():
        if ":" in line:
            vals.extend(int(tok, 16) for tok in line.split(":", 1)[1].split())
    return vals


def read_stage1_state(sess: GPU080LiveSession) -> dict:
    with sess.command_lock:
        e = _parse_xp(sess.qmp.hmp("xp /18wx 0x00dfc000"))
        g = _parse_xp(sess.qmp.hmp("xp /5wx 0x00dfc140"))
    flags = e[3]
    s2_rc = e[8] if e[8] < 0x80000000 else e[8] - 0x100000000
    return {
        "env": {
            "magic": e[0],
            "abi": e[1],
            "struct_size": e[2],
            "loaded": flags & 0xFF,
            "safe_mode": (flags >> 8) & 0xFF,
            "drive_idx": (flags >> 16) & 0xFF,
            "load_err": (flags >> 24) & 0xFF,
            "probe_attempts": e[4],
            "last_open_rc": e[5],
            "mod_size": e[6],
            "mod_crc32": e[7],
            "stage2_rc": s2_rc,
            "stage2_proof_magic": e[9],
            "stage2_runs": e[10],
        },
        "boot_guard": {
            "magic": g[0],
            "consecutive_fail": g[1],
            "total_boots": g[2],
            "last_crc32": g[3],
            "last_err": g[4],
        },
    }


def wait_boot_and_nvme_mount(sess: GPU080LiveSession, timeout_s: float = 55.0) -> dict:
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout_s:
        st = sess.status()
        batch = st["frame"]["batch"] if st.get("frame") else 0
        rd = st["storage_stats"]["rd_bytes"]
        if batch >= 30 and rd >= 100_000:
            time.sleep(2.5)
            return sess.status()
        time.sleep(0.5)
    raise TimeoutError(f"Timed out waiting for NVMe mount: {sess.status()}")


def run_scenario(name: str, nvme_seed: Path, keys: list[str]) -> dict:
    orig_seed = gmod.SEED
    gmod.SEED = Path(nvme_seed)
    sess = GPU080LiveSession(max_seconds=90, nand_image=PATCHED_NAND)
    try:
        sess.start()
        st0 = wait_boot_and_nvme_mount(sess)
        pre_state = read_stage1_state(sess)
        sha0 = st0["frame"]["sha256"]

        steps = []
        for k in keys:
            sess.key(k, hold_ms=550)
            time.sleep(1.8)
            st_k = sess.status()
            s1_k = read_stage1_state(sess)
            steps.append({
                "key": k,
                "frames": st_k["frame_count"],
                "sha_changed": st_k["frame"]["sha256"] != sha0,
                "safety_alerts": st_k["safety_alerts"],
                "state": s1_k,
            })
        return {
            "scenario": name,
            "seed": str(nvme_seed),
            "boot_batch": st0["frame"]["batch"],
            "boot_rd_bytes": st0["storage_stats"]["rd_bytes"],
            "pre_key_env_magic": pre_state["env"]["magic"],
            "steps": steps,
            "final": steps[-1]["state"],
            "sha_changed": any(s["sha_changed"] for s in steps),
            "safety_alerts": steps[-1]["safety_alerts"],
        }
    finally:
        sess.close()
        gmod.SEED = orig_seed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--only", choices=["no_file", "valid", "bad_crc", "fuse"], default=None)
    args = ap.parse_args()

    if not args.skip_build:
        subprocess.run([sys.executable, "-B", str(ROOT / "s1-tools/stage1-bootloader/build_and_patch.py")], check=True)

    stock_seed = gmod.SEED
    plan = [
        ("no_file", "NO_FILE_FALLBACK", stock_seed, ["enter"]),
        ("valid", "VALID_CARD_BOOT", PROTO_DIR / "nvme_ok.raw", ["enter"]),
        ("bad_crc", "BAD_CRC_FALLBACK", PROTO_DIR / "nvme_badcrc.raw", ["enter"]),
        ("fuse", "BOOT_GUARD_FUSE", PROTO_DIR / "nvme_fail.raw", ["enter", "right", "down", "left"]),
    ]
    if args.only:
        plan = [p for p in plan if p[0] == args.only]

    results = {}
    for key, name, seed, keys in plan:
        print(f"\n=== Running {name} ({seed.name}) ===", flush=True)
        res = run_scenario(name, seed, keys)
        results[key] = res
        e = res["final"]["env"]
        g = res["final"]["boot_guard"]
        print(
            f"[{name}] boot_rd={res['boot_rd_bytes']} pre_magic={res['pre_key_env_magic']:#010x} "
            f"sha_changed={res['sha_changed']} alerts={res['safety_alerts']}",
            flush=True,
        )
        print(
            f"  env: magic={e['magic']:#010x} loaded={e['loaded']} safe={e['safe_mode']} "
            f"drv={e['drive_idx']} err={e['load_err']} probes={e['probe_attempts']} "
            f"open_rc={e['last_open_rc']:#010x} mod_sz={e['mod_size']} crc={e['mod_crc32']:#010x} "
            f"s2_rc={e['stage2_rc']} proof={e['stage2_proof_magic']:#010x} runs={e['stage2_runs']}",
            flush=True,
        )
        print(
            f"  bg : magic={g['magic']:#010x} fails={g['consecutive_fail']} "
            f"boots={g['total_boots']} last_crc={g['last_crc32']:#010x} last_err={g['last_err']}",
            flush=True,
        )

    def _filter_non_stage1_alerts(alerts: list[str]) -> list[str]:
        # Ignore stock NVMe DMA channel timing (0x7c0150xx) and stock DRAM CPU-probe
        # UNDEF PCs (0x410bdxxx); flag any RTOS UNDEF, eret_fix_t, NAND write, or other MMIO.
        return [
            a for a in alerts
            if not a.startswith("NEW_UNDEF_PC:0x410bd")
            and not a.startswith("NEW_UNMODELED_READ:0x7c0150")
            and not a.startswith("NEW_UNMODELED_WRITE:0x7c0150")
        ]

    # Strict assertions
    if "no_file" in results:
        r = results["no_file"]
        e = r["final"]["env"]
        assert r["pre_key_env_magic"] == 0xFFFFFFFF, "Premature Stage-1 trigger before key press!"
        assert e["magic"] == S1_DK_ENV_MAGIC
        assert e["loaded"] == 0 and e["safe_mode"] == 0 and e["load_err"] == 1, f"Unexpected no_file env: {e}"
        assert r["sha_changed"] and not _filter_non_stage1_alerts(r["safety_alerts"])

    if "valid" in results:
        r = results["valid"]
        e, g = r["final"]["env"], r["final"]["boot_guard"]
        assert r["pre_key_env_magic"] == 0xFFFFFFFF
        assert e["magic"] == S1_DK_ENV_MAGIC
        assert e["loaded"] == 1 and e["safe_mode"] == 0 and e["drive_idx"] == 0 and e["load_err"] == 0
        assert e["stage2_rc"] == 0 and e["stage2_proof_magic"] == S1_STAGE2_PROOF_MAGIC and e["stage2_runs"] == 1
        assert g["magic"] == S1_BOOT_GUARD_MAGIC and g["consecutive_fail"] == 0 and g["total_boots"] == 1
        assert r["sha_changed"] and not _filter_non_stage1_alerts(r["safety_alerts"])

    if "bad_crc" in results:
        r = results["bad_crc"]
        e = r["final"]["env"]
        assert e["magic"] == S1_DK_ENV_MAGIC
        assert e["loaded"] == 0 and e["safe_mode"] == 0 and e["load_err"] == 4
        assert e["stage2_proof_magic"] == 0 and e["stage2_runs"] == 0
        assert r["sha_changed"] and not _filter_non_stage1_alerts(r["safety_alerts"])

    if "fuse" in results:
        r = results["fuse"]
        final = r["final"]
        assert final["env"]["safe_mode"] == 1 and final["env"]["load_err"] == 5
        assert final["env"]["stage2_rc"] == -1 and final["env"]["stage2_runs"] == 2
        assert final["boot_guard"]["magic"] == S1_BOOT_GUARD_MAGIC
        assert final["boot_guard"]["consecutive_fail"] == 2 and final["boot_guard"]["total_boots"] == 2
        assert not _filter_non_stage1_alerts(r["safety_alerts"])

    out_json = PROTO_DIR / "verify_stage1_qemu_report.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n[ALL PASSED] Saved full verification report to {out_json}", flush=True)


if __name__ == "__main__":
    main()
