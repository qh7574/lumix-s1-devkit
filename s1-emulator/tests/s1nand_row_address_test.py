#!/usr/bin/env python3
"""Characterize S1 NAND row-bit handling with real ARM guest MMIO.

Each case runs the same ARM instruction stream at one of two guest addresses.
The only deliberate difference is whether S1_NAND_BOOT's legacy PC window is
active, or whether S1_NAND_FORCE_PHYSICAL_ROWS explicitly requests literal
24-bit row semantics. This probe characterizes the current research model; it
is not a claim about the silicon plane mapping.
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
from typing import Dict, List, Optional, Sequence

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
SCRATCH = ROOT / "_scratch"
sys.path.insert(0, str(SCRATCH))
sys.path.insert(0, str(HERE.parent))
from qarm import QemuArm  # noqa: E402
import s1nand_program_test as nand  # noqa: E402

PAGE_SIZE = 2112
QUARTER = 520
READ_SIZE = 4 * QUARTER
ROWS = (0, 63, 64, 65, 127)
STUB_OUTSIDE = 0x00100000
STUB_PHYSICAL = 0x00264000  # current observed physical-row PC window
RESULT = 0x00110000
DONE_ADDR = RESULT + 0x6000
DONE_VALUE = 0x524F5753
FLASH_SIZE = 1 << 20


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_image(path: Path) -> bytes:
    image = bytearray(b"\xff" * FLASH_SIZE)
    # Give the source rows and their bit-6-cleared aliases distinct data.
    for page in (0, 1, 63, 64, 65, 127):
        base = page * PAGE_SIZE
        for q, off in enumerate(nand.QOFF):
            image[base + off:base + off + QUARTER] = bytes(
                (page * 13 + q * 41 + i * 7) & 0xff for i in range(QUARTER)
            )
        # Non-FF gaps make an accidental page alias visible in host pmemsave too.
        for q, off in enumerate(nand.QOFF):
            end = nand.QOFF[q + 1] if q < 3 else PAGE_SIZE
            gap_start = off + QUARTER
            if gap_start < end:
                image[base + gap_start:base + end] = bytes([0x90 + q]) * (end - gap_start)
    path.write_bytes(image)
    return bytes(image)


def build_probe() -> bytes:
    a = nand.Asm()
    nand.load_imm(a, 9, nand.MMIO)
    a.word(nand.add_imm(3, 9, 0x1c))
    a.word(nand.add_imm(6, 9, 0x12))
    a.word(nand.add_imm(7, 9, 0x40))
    nand.load_imm(a, 10, RESULT)
    for i, page in enumerate(ROWS):
        nand.read_page(a, page, RESULT + i * 0x1000, "row_%d" % page)
    nand.load_imm(a, 0, DONE_VALUE)
    nand.load_imm(a, 11, DONE_ADDR)
    a.word(nand.ins_str(0, 11, 0))
    a.word(0xEAFFFFFE)
    return a.bytes()


def clear_s1_env() -> None:
    for key in list(os.environ):
        if key.startswith("S1_"):
            os.environ.pop(key, None)


def run_case(qemu: str, out: Path, label: str, boot: int, stub_addr: int,
             force_physical: bool, seconds: float, original: bytes,
             image_path: Path, vector_path: Path) -> Dict[str, object]:
    case_dir = out / label
    case_dir.mkdir(parents=True, exist_ok=False)
    stub = build_probe()
    stub_path = case_dir / "guest-stub.bin"
    stub_path.write_bytes(stub)
    before_hash = sha256(image_path)
    clear_s1_env()
    os.environ.update({
        "S1_NAND": "1",
        "S1_NAND_MB": "1",
        "S1_NAND_ID": "98aa",
        "S1_NAND_IMAGE": str(image_path.resolve()),
        "S1_NAND_TRACE": "1",
        "S1_NAND_BOOT": str(boot),
    })
    if force_physical:
        os.environ["S1_NAND_FORCE_PHYSICAL_ROWS"] = "1"
    record: Dict[str, object] = {
        "label": label, "boot": boot, "stub_address": hex(stub_addr),
        "force_physical_rows": force_physical,
        "expected_selection": "physical rows" if (not boot or force_physical or stub_addr == STUB_PHYSICAL)
                              else "row bit 6 cleared",
        "input_sha256_before": before_hash,
        "guest_stub_sha256": hashlib.sha256(stub).hexdigest(),
        "qemu": qemu,
        "run_dir": str(case_dir),
    }
    record["s1_environment"] = {k: v for k, v in os.environ.items() if k.startswith("S1_")}
    try:
        with QemuArm(qemu, case_dir, machine="s5-rtos", ram="64M",
                     cpu="cortex-a7", smp=1,
                     loads=[(vector_path, 0), (stub_path, stub_addr)]) as emu:
            nand.park_other_cpus(emu, stub_addr, stub)
            for reg in range(16):
                emu.write_reg(reg, 0)
            emu.write_reg("cpsr", 0x1D3)
            emu.write_reg("sp", 0x00200000)
            emu.write_reg("pc", stub_addr)
            record["qemu_pid"] = emu.proc.pid
            emu.resume()
            time.sleep(seconds)
            if not emu.pause():
                raise RuntimeError("private QEMU did not pause")
            record["guest_final_pc"] = emu.read_reg("pc")
            done = emu.read_mem(DONE_ADDR, 4)
            reads = {}
            for i, page in enumerate(ROWS):
                reads[page] = emu.read_mem(RESULT + i * 0x1000, READ_SIZE)
            dump_path = case_dir / "flash-pmemsave.bin"
            nand.pmemsave(emu, dump_path)
        record["qemu_exitcode"] = emu.proc.wait(timeout=5)
        record["guest_done"] = struct.unpack("<I", done)[0] == DONE_VALUE
        (case_dir / "guest-metadata.bin").write_bytes(done)
        actual_map = {}
        quarter_checks = {}
        expected_map = {}
        for page, data in reads.items():
            (case_dir / ("guest-row-%d.bin" % page)).write_bytes(data)
            selected = page
            if boot and not force_physical and stub_addr != STUB_PHYSICAL:
                selected &= ~0x40
            expected = nand.port_page(original, selected)
            (case_dir / ("expected-row-%d.bin" % page)).write_bytes(expected)
            actual_map[str(page)] = selected if data == expected else None
            quarter_checks[str(page)] = [
                data[q * QUARTER:(q + 1) * QUARTER] == expected[q * QUARTER:(q + 1) * QUARTER]
                for q in range(4)
            ]
            expected_map[str(page)] = selected
        flash_dump = dump_path.read_bytes()
        record["expected_row_map"] = expected_map
        record["observed_row_map"] = actual_map
        record["quarter_checks"] = quarter_checks
        record["guest_readback_sha256"] = {
            str(page): hashlib.sha256(data).hexdigest() for page, data in reads.items()
        }
        record["pmemsave_unchanged"] = flash_dump == original
        record["input_unchanged"] = sha256(image_path) == before_hash == hashlib.sha256(original).hexdigest()
        record["checks"] = {
            "guest_completed": bool(record["guest_done"]),
            "all_rows_guest_readback": all(all(qs) for qs in quarter_checks.values()),
            "pmemsave_unchanged": record["pmemsave_unchanged"],
            "input_unchanged": record["input_unchanged"],
        }
        record["ok"] = all(record["checks"].values())
    except Exception as exc:
        record["ok"] = False
        record["error"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        clear_s1_env()
    (case_dir / "result.json").write_text(json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
    return record


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--qemu", default=os.environ.get("S1_QEMU"), help="QEMU path or S1_QEMU")
    ap.add_argument("--out", type=Path, required=True, help="new scratch output directory; never overwritten")
    ap.add_argument("--seconds", type=float, default=1.5)
    args = ap.parse_args(argv)
    if not args.qemu:
        ap.error("--qemu or S1_QEMU is required")
    qemu = str(Path(args.qemu).resolve())
    if not Path(qemu).is_file():
        ap.error("QEMU binary not found: %s" % qemu)
    if args.seconds <= 0:
        ap.error("--seconds must be positive")
    vector_path = SCRATCH / "s1_plain" / "02_loader3.bin"
    if not vector_path.is_file() or vector_path.stat().st_size < 0xC00:
        ap.error("missing loader vector fixture: %s" % vector_path)
    out = args.out.resolve()
    if out.exists():
        ap.error("refusing to overwrite existing directory: %s" % out)
    out.mkdir(parents=True, exist_ok=False)
    image_path = out / "fixture-input.bin"
    original = make_image(image_path)
    qemu_hash = sha256(Path(qemu))
    source_hash = sha256(HERE)
    vector_hash = sha256(vector_path)
    image_hash = sha256(image_path)
    cases = [
        ("boot0-outside", 0, STUB_OUTSIDE, False),
        ("boot1-inside-default", 1, STUB_PHYSICAL, False),
        ("boot1-outside-default", 1, STUB_OUTSIDE, False),
        ("boot1-outside-force-physical", 1, STUB_OUTSIDE, True),
    ]
    runs = [run_case(qemu, out, label, boot, pc, force, args.seconds,
                     original, image_path, vector_path)
            for label, boot, pc, force in cases]
    report = {
        "schema": "s1nand-row-address-characterization/v1",
        "scope": "real ARM guest MMIO against current QEMU model; not a silicon-plane semantic claim",
        "qemu": qemu,
        "qemu_sha256_before": qemu_hash,
        "qemu_sha256_after": sha256(Path(qemu)),
        "test_source_sha256": source_hash,
        "test_source_unchanged": sha256(HERE) == source_hash,
        "vector_source_sha256": vector_hash,
        "vector_source_unchanged": sha256(vector_path) == vector_hash,
        "fixture_sha256": image_hash,
        "input_unchanged": sha256(image_path) == image_hash,
        "guest_stub_sha256s": {str(r["label"]): r["guest_stub_sha256"] for r in runs},
        "same_guest_stub_bytes": len({r["guest_stub_sha256"] for r in runs}) == 1,
        "command": [sys.executable, str(HERE)] + list(sys.argv[1:] if argv is None else argv),
        "physical_row_pc_window": ["0x59d2..0x5f57", "0x263fd0..0x26c1ff"],
        "rows_tested": list(ROWS),
        "runs": runs,
        "ok": (all(bool(r.get("ok")) for r in runs) and
               sha256(Path(qemu)) == qemu_hash and sha256(HERE) == source_hash and
               sha256(vector_path) == vector_hash and
               len({r["guest_stub_sha256"] for r in runs}) == 1),
    }
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    for r in runs:
        print("%-32s %s %s" % (r["label"], "PASS" if r.get("ok") else "FAIL", r.get("observed_row_map")))
    print("REPORT: %s" % (out / "report.json"))
    print("RESULT: %s" % ("PASS" if report["ok"] else "FAIL"))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
