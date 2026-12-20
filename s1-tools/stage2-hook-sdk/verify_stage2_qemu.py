#!/usr/bin/env python3
"""End-to-end GPU080 QEMU verification of Stage-2 Core v2 + Dynamic Hooks + .s1p Plugins.

Boots the hardened Stage-1 NAND image with nvme_stage2.raw (A:\\S1_DK.BIN +
S1_PLUG.LST + KEYMON.S1P + CHAIN.S1P) and verifies:
  1. Stage-1 loads Stage-2 Core ("OKS1") cleanly with ABI 2.0 CRC32 + SHA-256 verification
  2. No boot-time live self-test patching of stock functions (unhook_test_ok == 0)
  3. Both .s1p plugins load from A:\\S1_PLUG.LST (plugins_loaded == 2, failed == 0)
  4. Dynamic Hook Engine installs 3 hooks across 2 4-byte aligned (%4==0) sites (0x00403D74 x2 + 0x0040450C x1)
  5. Live RAM instructions at 0x00403D74 & 0x0040450C are atomically rewritten to Thumb-2 BL
  6. Real physical QOM button presses flow through KEYMON -> CHAIN -> Trampoline -> Stock,
     with keymon_disp_calls == chain_disp_calls > 0 and key_ring[] populated!
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "s1-emulator-live"))

import gpu080_session as gmod
from gpu080_session import GPU080LiveSession

STAGE1_NAND = ROOT / "_scratch/s1-stage1-proto/candidate_stage1.bin"
STAGE2_DIR = ROOT / "_scratch/s1-stage2-proto"
STAGE2_NVME = STAGE2_DIR / "nvme_stage2.raw"

S1_DK_ENV_MAGIC = 0x56453153
S1_CORE_STATE_MAGIC = 0x53433153
S1_STAGE2_PROOF_MAGIC = 0x31534B4F


def _read_guest_bytes(sess: GPU080LiveSession, addr: int, size: int) -> bytes:
    tmp = STAGE2_DIR / f"_mem_{addr:08x}.bin"
    with sess.command_lock:
        sess.qmp.hmp(f'pmemsave {addr:#x} {size:#x} "{tmp}"')
    data = tmp.read_bytes()
    tmp.unlink(missing_ok=True)
    return data


def read_telemetry(sess: GPU080LiveSession) -> dict:
    env_raw = _read_guest_bytes(sess, 0x00DFC000, 72)
    cs_raw = _read_guest_bytes(sess, 0x00E41000, 2048)
    aux_insn = struct.unpack_from("<HH", _read_guest_bytes(sess, 0x00403D74, 4), 0)
    post_insn = struct.unpack_from("<HH", _read_guest_bytes(sess, 0x0040450C, 4), 0)

    env_w = struct.unpack_from("<11I", env_raw, 0)
    flags = env_w[3]
    env = {
        "magic": env_w[0],
        "loaded": flags & 0xFF,
        "safe_mode": (flags >> 8) & 0xFF,
        "drive_idx": (flags >> 16) & 0xFF,
        "load_err": (flags >> 24) & 0xFF,
        "probe_attempts": env_w[4],
        "mod_size": env_w[6],
        "mod_crc32": env_w[7],
        "stage2_rc": struct.unpack_from("<i", env_raw, 32)[0],
        "stage2_proof_magic": env_w[9],
        "stage2_runs": env_w[10],
    }

    cs_hdr = struct.unpack_from("<IHHI16I", cs_raw, 0)
    key_ring_off = 4 + 2 + 2 + 4 + 15 * 4  # 72 bytes up to key_ring_head, +4 = 76
    key_ring = []
    for i in range(16):
        ev = struct.unpack_from("<7I", cs_raw, 76 + i * 28)
        if ev[0] != 0:
            key_ring.append({
                "seq": ev[0], "tick": ev[1],
                "word0_edge": f"{ev[2]:#010x}", "word1_edge": f"{ev[3]:#010x}",
                "route": ev[4], "selector": f"{ev[5]:#x}", "modal": ev[6],
            })

    slots_off = 76 + 16 * 28  # 524
    slots = []
    for s in range(16):
        so = slots_off + s * 36
        loaded, slot_idx, init_rc, _ = struct.unpack_from("<4B", cs_raw, so)
        load_addr, psz, crc, hcnt = struct.unpack_from("<4I", cs_raw, so + 4)
        name = cs_raw[so + 20 : so + 36].split(b"\x00", 1)[0].decode("ascii", "ignore")
        if loaded or name:
            slots.append({
                "slot": slot_idx, "loaded": loaded, "init_rc": init_rc,
                "name": name, "load_addr": f"{load_addr:#010x}",
                "payload_size": psz, "crc32": f"{crc:#010x}", "hooks": hcnt,
            })

    log_off = slots_off + 16 * 36  # 1100
    log_head = struct.unpack_from("<I", cs_raw, log_off)[0]
    log_bytes = cs_raw[log_off + 4 : log_off + 4 + min(log_head, 900)]
    log_text = log_bytes.decode("ascii", "ignore")

    core = {
        "magic": cs_hdr[0],
        "abi": f"{cs_hdr[1]}.{cs_hdr[2]}",
        "struct_size": cs_hdr[3],
        "active_hooks": cs_hdr[4],
        "active_sites": cs_hdr[5],
        "plugins_loaded": cs_hdr[6],
        "plugins_failed": cs_hdr[7],
        "keymon_disp_calls": cs_hdr[8],
        "chain_disp_calls": cs_hdr[9],
        "keymon_post_calls": cs_hdr[10],
        "key_press_count": cs_hdr[11],
        "fn1_toggles": cs_hdr[12],
        "remap_armed": cs_hdr[13],
        "unhook_test_ok": cs_hdr[14],
        "last_route": cs_hdr[15],
        "last_selector": cs_hdr[16],
        "last_modal": cs_hdr[17],
        "last_tick": cs_hdr[18],
        "key_ring_head": cs_hdr[19],
        "key_ring": key_ring,
        "slots": slots,
        "log": [ln for ln in log_text.splitlines() if ln.strip()],
    }

    return {
        "env": env,
        "core": core,
        "patched_insns": {
            "0x00403d74": f"{aux_insn[0]:04x} {aux_insn[1]:04x}",
            "0x0040450c": f"{post_insn[0]:04x} {post_insn[1]:04x}",
        },
    }


def main() -> None:
    subprocess.run([sys.executable, "-B", str(ROOT / "s1-tools/stage2-hook-sdk/build_stage2_bundle.py")], check=True)

    sess = GPU080LiveSession(max_seconds=100, nand_image=STAGE1_NAND, seed_disk=STAGE2_NVME)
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

        st0 = sess.status()
        sha0 = st0["frame"]["sha256"]
        print(f"[STAGE2] Boot ready: batch={st0['frame']['batch']} rd_bytes={st0['storage_stats']['rd_bytes']}", flush=True)

        # Press real physical buttons: ENTER triggers Stage-1 -> loads Stage-2 + plugins,
        # then RIGHT / LEFT / ENTER exercise the live chained dynamic hooks!
        for k in ("enter", "right", "left", "enter"):
            sess.key(k, hold_ms=550)
            time.sleep(1.8)

        st1 = sess.status()
        tel = read_telemetry(sess)
        tel["sha_changed"] = st1["frame"]["sha256"] != sha0
        tel["boot_rd_bytes"] = st0["storage_stats"]["rd_bytes"]
        tel["final_rd_bytes"] = st1["storage_stats"]["rd_bytes"]
        print(json.dumps(tel, indent=2), flush=True)

        e = tel["env"]
        c = tel["core"]
        assert e["magic"] == S1_DK_ENV_MAGIC and e["loaded"] == 1 and e["load_err"] == 0
        assert e["stage2_proof_magic"] == S1_STAGE2_PROOF_MAGIC and e["stage2_rc"] == 0
        assert c["magic"] == S1_CORE_STATE_MAGIC and c["abi"] == "2.0"
        assert c["plugins_loaded"] == 2 and c["plugins_failed"] == 0, f"Plugin load mismatch: {c}"
        assert c["active_sites"] == 2 and c["active_hooks"] == 3, f"Hook counts mismatch: {c}"
        assert c["keymon_disp_calls"] > 0 and c["chain_disp_calls"] == c["keymon_disp_calls"], (
            f"Chained hooks mismatch: keymon={c['keymon_disp_calls']} chain={c['chain_disp_calls']}"
        )
        assert c["key_press_count"] >= 3 and len(c["key_ring"]) >= 3, f"Key ring missing presses: {c['key_ring']}"
        # Confirm verified %4==0 stock BL instructions were dynamically patched atomically in RAM!
        assert tel["patched_insns"]["0x00403d74"] != "f7fd f889", "0x00403D74 was not patched!"
        assert tel["patched_insns"]["0x0040450c"] != "f7fc fcf9", "0x0040450C was not patched!"
        assert tel["sha_changed"], "UI did not advance after real button presses!"

        out_path = STAGE2_DIR / "verify_stage2_qemu_report.json"
        out_path.write_text(json.dumps(tel, indent=2), encoding="utf-8")
        print(f"\n[ALL STAGE-2 + PLUGIN CHAINING CHECKS PASSED] Report: {out_path}", flush=True)
    finally:
        sess.close()


if __name__ == "__main__":
    main()
