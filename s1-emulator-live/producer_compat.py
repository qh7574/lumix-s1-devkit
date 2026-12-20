#!/usr/bin/env python3
"""Offline analysis of the GPU051 pair-20 producer witness.

This tool does not change a QEMU acceptance path.  It records the narrowest
compatibility predicate supported by the current evidence: producer fields
must be structurally related to the live command registers, and the command
spans and payloads must still match the authenticated pair-20 identity.  A
structurally valid but different cursor is deliberately rejected.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Any

LOW = 0x08CBE800
HIGH = 0x88CBE800
WINDOW = 0x01700000
BASES = (0x09B64800, 0x09BE4800)
PIN_DMA = (0x09BBC580, 0x09BF7BC0)
PIN_BYTES = (704, 3200)
PIN_PAYLOAD_SHA = (
    "11883d73734519fea563225899ad923788c38e7b517dd4aa58b4b1809818f941",
    "24d3d803642bbc0878c57c2fdc48d8b51b01f21c2da16f9f7303b562bf19bcef",
)
FIXED_FIELDS = {
    0: 0x00000000, 4: 0x00020000,
    36: 0x00004000, 40: 0x00004000, 44: 0x00000100,
    48: 0x00010000, 80: 0x00004000, 84: 0x00004000,
    88: 0x00000000, 92: 0x00000000,
}


@dataclass
class Witness:
    fields: dict[int, int]
    commands: tuple[dict[str, int], dict[str, int]]
    payload_sha: tuple[str | None, str | None]
    source: str


def parse_trace(path: Path) -> Witness:
    lines = path.read_text(errors="replace").splitlines()
    witness_at = [i for i, line in enumerate(lines)
                   if "S1_GPU producer-witness pair=20" in line]
    if not witness_at:
        raise ValueError(f"pair20 witness not found: {path}")
    at = witness_at[-1]
    declared_sha = re.search(r"sha=([0-9a-f]{64}) bytes=96$", lines[at])
    if declared_sha is None:
        raise ValueError(f"invalid producer witness header: {path}")
    fields: dict[int, int] = {}
    for line in lines[at + 1:]:
        m = re.search(r"producer-field pair=20 offset=(\d+) value=([0-9a-f]{8})$", line)
        if m:
            offset = int(m[1])
            if offset in fields:
                raise ValueError(f"duplicate producer field at offset {offset}")
            fields[offset] = int(m[2], 16)
            continue
        break
    if set(fields) != set(range(0, 96, 4)):
        raise ValueError(f"incomplete pair20 fields in {path}: {sorted(fields)}")
    raw = b"".join(fields[offset].to_bytes(4, "little") for offset in range(0, 96, 4))
    if hashlib.sha256(raw).hexdigest() != declared_sha[1]:
        raise ValueError(f"producer field SHA differs from witness header: {path}")

    commands: list[dict[str, int]] = []
    for line in reversed(lines[max(0, at - 12):at]):
        m = re.search(
            r"S1_GPU lane=(\d+) dma=([0-9a-f]+) n=(\d+) "
            r"producer=([0-9a-f]+) va=([0-9a-f]+)", line)
        if m:
            commands.append({
                "lane": int(m[1]), "dma": int(m[2], 16), "bytes": int(m[3]),
                "producer": int(m[4], 16), "va": int(m[5], 16),
            })
    commands.sort(key=lambda row: row["lane"])
    if len(commands) != 2 or [row["lane"] for row in commands] != [0, 1]:
        raise ValueError(f"pair20 command records not found near witness in {path}")

    payload: list[str | None] = [None, None]
    # Never borrow hashes from a later submit or after a rejected prepare.
    # This is log correlation, not proof of payload provenance or generation.
    for line in lines[at + 1:]:
        pair = re.search(r"S1_GPU diag28 .* pair=(\d+)", line)
        if ("S1_GPU fault " in line or "S1_GPU guard line=" in line or
                "S1_GPU G low=" in line or "S1_GPU producer-witness" in line or
                (pair is not None and int(pair[1]) != 20)):
            break
        m = re.search(r"S1_GPU input([01])=([0-9a-f]{64})$", line)
        if m and payload[int(m[1])] is None:
            payload[int(m[1])] = m[2]
        if all(value is not None for value in payload):
            break
    return Witness(fields, (commands[0], commands[1]),
                   (payload[0], payload[1]), str(path))


def check(witness: Witness) -> dict[str, Any]:
    f = witness.fields
    errors: list[str] = []
    structural: list[str] = []
    for offset, expected in FIXED_FIELDS.items():
        if f[offset] != expected:
            errors.append(f"field+{offset:#x}: got {f[offset]:#x}, expected {expected:#x}")
        else:
            structural.append(f"field+{offset:#x}=fixed")

    command_ok = True
    spans: list[tuple[int, int]] = []
    for lane, command in enumerate(witness.commands):
        base = BASES[lane]
        field = 8 + lane * 44
        expected_va = HIGH + base - LOW
        cursor_words = (command["dma"] - base) // 4
        length_words = command["bytes"] // 4
        end_words = cursor_words + length_words
        lane_errors: list[str] = []
        if f[field] != base:
            lane_errors.append(f"base field {f[field]:#x} != {base:#x}")
        if f[field + 4] != expected_va:
            lane_errors.append(f"VA field {f[field + 4]:#x} != {expected_va:#x}")
        if command["producer"] != base or command["va"] != expected_va:
            lane_errors.append("command producer to VA mapping differs")
        if command["dma"] < LOW or command["dma"] + command["bytes"] > LOW + WINDOW:
            lane_errors.append("DMA span outside authenticated low RAM window")
        if command["dma"] < base or (command["dma"] - base) % 4:
            lane_errors.append("DMA cursor is not a word aligned forward span")
        if not 0 < command["bytes"] <= 131072 or command["bytes"] % 8:
            lane_errors.append("command byte length is not a bounded nonzero DMP pair span")
        if f[field + 8] != cursor_words:
            lane_errors.append(f"cursor field {f[field + 8]:#x} != DMA delta words {cursor_words:#x}")
        if f[field + 12] != end_words:
            lane_errors.append(f"end field {f[field + 12]:#x} != cursor+length {end_words:#x}")
        if f[field + 16] != end_words or f[field + 20] != end_words:
            lane_errors.append("duplicated end fields do not match")
        if not (f[field + 24] < end_words and f[field + 24] >= cursor_words):
            lane_errors.append("last cursor is outside the live command span")
        spans.append((command["dma"], command["dma"] + command["bytes"]))
        if lane_errors:
            command_ok = False
            errors.extend(f"lane{lane}: {item}" for item in lane_errors)
        else:
            structural.append(f"lane{lane}: source/VA/cursor/end math")

    if spans[0][0] < spans[1][1] and spans[1][0] < spans[0][1]:
        command_ok = False
        errors.append("lane command spans overlap")
    if sum(command["bytes"] for command in witness.commands) > 131072:
        command_ok = False
        errors.append("combined command bytes exceed the existing 131072-byte budget")
    pin_identity = all(
        command["dma"] == PIN_DMA[lane] and command["bytes"] == PIN_BYTES[lane]
        for lane, command in enumerate(witness.commands)
    )
    if not pin_identity:
        errors.append("live command DMA/length is not the authenticated pair20 identity")

    payload_identity = all(
        value == PIN_PAYLOAD_SHA[lane]
        for lane, value in enumerate(witness.payload_sha)
    )
    payload_available = all(value is not None for value in witness.payload_sha)
    if not payload_available:
        errors.append("pair20 payload SHA is unavailable for this witness")
    elif not payload_identity:
        errors.append("live command payload SHA is not the authenticated pair20 identity")

    # This is the deliberately narrow decision. Structural validity alone is
    # insufficient: the runtime consumer reads command bytes and authenticates
    # their contents after prepare. There is no dynamic compatibility proof in
    # the available evidence, so a changed cursor cannot be accepted.
    structural_valid = all(f[offset] == expected for offset, expected in FIXED_FIELDS.items()) and command_ok
    compatible = structural_valid and pin_identity and payload_identity
    return {
        "source": witness.source,
        "fields_sha256": hashlib.sha256(
            b"".join(f[offset].to_bytes(4, "little") for offset in range(0, 96, 4))
        ).hexdigest(),
        "payload_sha": list(witness.payload_sha),
        "structural_valid": structural_valid,
        "command_identity": pin_identity,
        "payload_identity": payload_identity,
        "payload_available": payload_available,
        "compatible": compatible,
        "errors": errors,
        "checks": structural,
    }


def negative_controls(success: Witness, reject: Witness) -> dict[str, Any]:
    mutated = Witness(dict(success.fields), success.commands, success.payload_sha,
                      success.source + "#mutated")
    mutated.fields[20] ^= 4
    return {
        "reject_witness": check(reject),
        "mutated_success": check(mutated),
        "negative_controls_pass": (
            not check(reject)["compatible"] and
            not check(mutated)["structural_valid"]
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--success", type=Path, required=True)
    parser.add_argument("--reject", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    success = parse_trace(args.success)
    reject = parse_trace(args.reject)
    report = {
        "schema": "s1-live-pair20-compat-analysis-v1",
        "meaning": "offline analysis; no runtime acceptance change",
        "positive": check(success),
        "negative": negative_controls(success, reject),
        "missing_conditions": [
            "A rejected witness needs independently authenticated command payload bytes.",
            "The command decoder/semantic identity for the dynamic cursor must be established.",
            "The producer generation and ownership relation must be observed across the submit/read boundary.",
        ],
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({
        "output": str(args.output),
        "positive_compatible": report["positive"]["compatible"],
        "negative_controls_pass": report["negative"]["negative_controls_pass"],
        "positive_errors": report["positive"]["errors"],
        "reject_errors": report["negative"]["reject_witness"]["errors"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
