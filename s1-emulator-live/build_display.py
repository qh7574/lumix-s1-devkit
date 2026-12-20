#!/usr/bin/env python3
"""Build an isolated GPU051 display observer; never run a VM or alter a parent.

Run from any directory: python3 -B tools/s1_live/build_display.py
The default output is _scratch/s1-live/build-001, which must not exist.
All compiler/linker outputs, temporary files, patch and receipts stay there.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "_scratch/s1-explore/device-build-001/gpu-051/build.json"
PARENT_SHA = "7d171e434a6c19e1f12cc28cc41203657a3f1f5c9186744bf1ca1e2a4afc18b7"
BINARY_SHA = "6a0aefc29f5f2cf076548917100a519d7c17bc1b66e3699ab75738271abd52a3"
GPU_SOURCE = ROOT / "_scratch/s1-explore/device-build-001/gpu-051-sources/s1_gpu.c"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def check(path: Path, expected: str) -> None:
    if digest(path) != expected:
        raise RuntimeError(f"SHA256 mismatch: {path}")


def rooted(path: str) -> Path:
    result = (ROOT / path).resolve(strict=True)
    if not result.is_relative_to(ROOT):
        raise RuntimeError(f"input outside workspace: {result}")
    return result


def authenticated_input(path: str) -> Path:
    """Resolve a receipt input, including explicitly pinned system libraries."""
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    return candidate.resolve(strict=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path,
                        default=ROOT / "_scratch/s1-live/build-001")
    parser.add_argument("--input-trace", action="store_true",
                        help="build isolated read-only scan/filter/router observer")
    parser.add_argument('--dynamic-commands', action='store_true',
                        help='require one-shot natural-submit command leases for alternate pair20')
    args = parser.parse_args()
    if args.dynamic_commands and not args.input_trace:
        raise RuntimeError('--dynamic-commands requires --input-trace')
    build = args.build_dir.resolve()
    if not build.is_relative_to(ROOT / "_scratch/s1-live"):
        raise RuntimeError("build directory must be below _scratch/s1-live")
    if build.exists():
        raise RuntimeError(f"refusing to overwrite existing build: {build}")

    check(PARENT, PARENT_SHA)
    parent = json.loads(PARENT.read_text())
    binary = rooted(parent["binary"])
    if parent["sha256"] != BINARY_SHA:
        raise RuntimeError("parent binary receipt pin differs")
    check(binary, BINARY_SHA)
    cwd = rooted(parent["cwd"])
    commands = parent["commands"]
    if len(commands) != 4 or commands[1][commands[1].index("-c") + 1] != str(GPU_SOURCE):
        raise RuntimeError("unexpected parent compile recipe")

    # Only current production sources are staged, never historical nested trees.
    sources = {}
    for entry in parent["production_sources"].values():
        path = rooted(entry["destination"])
        relative = str(path.relative_to(ROOT))
        expected = parent["sources"][relative]
        check(path, expected)
        sources[str(path)] = expected
    # Authenticate the complete reused-link inventory before executing anything.
    reused = parent["reused_link_inputs_sha256"].copy()
    for path, expected in reused.items():
        check(authenticated_input(path), expected)
    parent_dir = binary.parent
    # board.o must be rebuilt from the staged s5-rtos.c so the isolated
    # CENTER witness is present in the linked QEMU.  vin.o remains a
    # byte-authenticated reused parent object.
    for name in ("vin.o",):
        path = parent_dir / name
        reused[str(path)] = digest(path)

    build.mkdir(parents=True)
    staged = build / "sources"
    staged.mkdir()
    for path in sources:
        src = Path(path)
        rel = src.relative_to(GPU_SOURCE.parent) if src.is_relative_to(GPU_SOURCE.parent) else Path(src.name)
        dest = staged / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    shutil.copyfile(Path(__file__), build / "build_display.py")
    shutil.copyfile(Path(__file__).with_name("display_export.h"), staged / "display_export.h")
    shutil.copyfile(PARENT, build / "parent-build.json")

    # Add a read-only CENTER sampling witness to the isolated machine copy.
    # The QOM level is only a host-side field; this counter is incremented by
    # the Guest's actual MMIO read path and therefore distinguishes readback
    # from firmware sampling without writing Guest RAM or input state.
    center_source = staged / "s5-rtos.c"
    if not center_source.is_file():
        raise RuntimeError("production source s5-rtos.c is required for CENTER witness")
    center_original = center_source.read_text()
    center_state = """
static char *s1_center_state_json(Object *obj, Error **errp)
{
    S5RTOSMachineState *s = S5_RTOS_MACHINE(obj);
    return g_strdup_printf(
        "{\\\"read_count\\\":%" PRIu64
        ",\\\"read_count_while_pressed\\\":%" PRIu64
        ",\\\"set_epoch\\\":%" PRIu64
        ",\\\"last_read_monotonic_ns\\\":%" PRIu64 "}",
        s->s1_center_read_count, s->s1_center_read_count_while_pressed,
        s->s1_center_set_epoch, s->s1_center_last_read_monotonic_ns);
}
"""
    center_original_count = center_original.count("bool s1_center_key_released;")
    if center_original_count != 1:
        raise RuntimeError("CENTER state field anchor differs")
    center_modified = center_original.replace(
        "bool s1_center_key_released; /* [S1 research harness] CENTER input state */",
        "bool s1_center_key_released; /* [S1 research harness] CENTER input state */\n"
        "    uint64_t s1_center_read_count;\n"
        "    uint64_t s1_center_read_count_while_pressed;\n"
        "    uint64_t s1_center_set_epoch;\n"
        "    uint64_t s1_center_last_read_monotonic_ns;", 1)
    center_modified = center_modified.replace(
        "static void s1_set_center_released(Object *obj, bool value, Error **errp)\n{\n    S5_RTOS_MACHINE(obj)->s1_center_key_released = value;\n}",
        "static void s1_set_center_released(Object *obj, bool value, Error **errp)\n{\n"
        "    S5RTOSMachineState *s = S5_RTOS_MACHINE(obj);\n"
        "    s->s1_center_key_released = value;\n"
        "    s->s1_center_set_epoch++;\n"
        "}\n\n" + center_state, 1)
    center_modified = center_modified.replace(
        "if (offset >= 0x0f082814 && offset + size <= 0x0f082818) {\n        return ((s->s1_center_key_released ? UINT64_C(16) : 0) >>",
        "if (offset >= 0x0f082814 && offset + size <= 0x0f082818) {\n"
        "        struct timespec center_now;\n"
        "        if (!clock_gettime(CLOCK_MONOTONIC, &center_now)) {\n"
        "            s->s1_center_read_count++;\n"
        "            if (!s->s1_center_key_released)\n"
        "                s->s1_center_read_count_while_pressed++;\n"
        "            s->s1_center_last_read_monotonic_ns =\n"
        "                (uint64_t)center_now.tv_sec * UINT64_C(1000000000) +\n"
        "                (uint64_t)center_now.tv_nsec;\n"
        "        }\n"
        "        return ((s->s1_center_key_released ? UINT64_C(16) : 0) >>", 1)
    center_modified = center_modified.replace(
        "object_class_property_add_bool(oc, \"s1-center-key-released\",\n                                   s1_get_center_released, s1_set_center_released);",
        "object_class_property_add_bool(oc, \"s1-center-key-released\",\n"
        "                                   s1_get_center_released, s1_set_center_released);\n"
        "     object_class_property_add_str(oc, \"s1-center-state-json\",\n"
        "                                   s1_center_state_json, NULL);", 1)
    if center_modified == center_original:
        raise RuntimeError("CENTER witness patch made no changes")
    center_source.write_text(center_modified)

    original = GPU_SOURCE.read_text()
    include = '#include "s1_gpu.h"\n'
    hook = "stats->pixels_written - d->writes, hash);\n    return true;\n}"
    if original.count(include) != 1 or original.count(hook) != 1:
        raise RuntimeError("GPU051 full-frame publication anchor differs")
    modified = original.replace(include, include + '#include "display_export.h"\n', 1)
    modified = modified.replace(hook,
        "stats->pixels_written - d->writes, hash);\n"
        "    s1_live_export_frame(d->verify, d->dest, d->pair.pairs + 1, hash);\n"
        "    return true;\n}", 1)
    plugin_cmd = None
    if args.input_trace:
        shutil.copyfile(Path(__file__).with_name('input_trace.h'), staged / 'input_trace.h')
        bridge = '    qemu_mutex_lock(&d->mutex);\n    unsigned before = d->objects.event_count;'
        if modified.count(bridge) != 1:
            raise RuntimeError('GPU051 natural event bridge differs')
        modified = modified.replace(include, include + '#include "input_trace.h"\n', 1)
        modified = modified.replace(bridge,
            '    qemu_mutex_lock(&d->mutex);\n'
            '    if (event >= 100 && event <= 102) {\n'
            '        s1_live_input_event(current_cpu, d->high, d->low, event);\n'
            '        qemu_mutex_unlock(&d->mutex);\n'
            '        return;\n'
            '    }\n    unsigned before = d->objects.event_count;', 1)
        plugin_source = staged / 's1_gpu_events.c'
        plugin_original = plugin_source.read_text()
        plugin_hook = '        switch (pc) {\n'
        if plugin_original.count(plugin_hook) != 1:
            raise RuntimeError('GPU051 plugin instruction hook differs')
        plugin_source.write_text(plugin_original.replace(plugin_hook, plugin_hook +
            '        case UINT64_C(0x002e35e4): event = 100; break;\n'
            '        case UINT64_C(0x002e1b1a): event = 101; break;\n'
            '        case UINT64_C(0x0049be76): event = 102; break;\n', 1))
        plugin_cmd = parent['plugin']['parent_build_argv'].copy()
        for i, token in enumerate(plugin_cmd):
            if token.endswith('/s1_gpu_events.c'):
                plugin_cmd[i] = str(plugin_source)
        plugin_cmd[plugin_cmd.index('-o') + 1] = str(build / 's1_gpu_events.so')

    # Capture the live pair-20 producer fields immediately before its existing
    # full-object SHA guard.  This is diagnostic only: it does not alter the
    # bytes, expected digest, or acceptance decision.
    producer_anchor = (
        '    if (d->pin->batch == 20) {\n'
        '            g_autofree char *hash = g_compute_checksum_for_data(G_CHECKSUM_SHA256, prod, sizeof prod);\n'
        '            CHECK(!strcmp(hash, "7e662981965a5b08ddf80022e181ac9adc3b293c5797de541635b50272a1bffc"));')
    producer_witness = (
        '    if (d->pin->batch == 20) {\n'
        '            g_autofree char *hash = g_compute_checksum_for_data(G_CHECKSUM_SHA256, prod, sizeof prod);\n'
        '            TRACE("producer-witness pair=20 sha=%s bytes=96\\n", hash);\n'
        '            for (unsigned field = 0; field < sizeof prod / 4; field++) {\n'
        '                TRACE("producer-field pair=20 offset=%u value=%08x\\n",\n'
        '                      field * 4, ldl_le_p(prod + field * 4));\n'
        '            }\n'
        '            for (unsigned lane = 0; lane < 2; lane++) {\n'
        '                const uint8_t *raw = prod + (lane ? 0x30 : 4);\n'
        '                TRACE("producer-lane pair=20 lane=%u offset=%u start=%08x va=%08x "\n'
        '                      "count=%u stride=%u tail=%08x\\n", lane, lane ? 0x30 : 4,\n'
        '                      ldl_le_p(raw + 4), ldl_le_p(raw + 8), ldl_le_p(raw + 12),\n'
        '                      ldl_le_p(raw + 16), ldl_le_p(raw + 20));\n'
        '            }\n'
        '            CHECK(!strcmp(hash, "7e662981965a5b08ddf80022e181ac9adc3b293c5797de541635b50272a1bffc"));')
    if args.input_trace:
        if modified.count(producer_anchor) != 1:
            raise RuntimeError('pair-20 producer guard anchor differs')
        modified = modified.replace(producer_anchor, producer_witness, 1)
        shutil.copyfile(Path(__file__).with_name('payload_witness.h'), staged / 'payload_witness.h')
        prepare_anchor = '#define CHECK(c) do { if (!(c)) { TRACE("guard line=%d\\n", __LINE__); return false; } } while (0)'
        if modified.count(prepare_anchor) != 1:
            raise RuntimeError('GPU prepare insertion anchor differs')
        modified = modified.replace(prepare_anchor, '#include "payload_witness.h"\n\n' + prepare_anchor, 1)
        witness_anchor = '            TRACE("producer-witness pair=20 sha=%s bytes=96\\n", hash);'
        modified = modified.replace(witness_anchor,
            '            s1_live_pair20_payload(d, prod);\n' + witness_anchor, 1)
    if args.dynamic_commands:
        for name in ('command_lease.h', 'command_lease_impl.h', 'command_structure.h'):
            shutil.copyfile(Path(__file__).with_name(name), staged / name)
        modified = modified.replace('#include "s1_gpu_objects.h"',
            '#include "s1_gpu_objects.h"\n#include "command_lease.h"', 1)
        modified = modified.replace('    S1GPUObjects objects;',
            '    S1GPUObjects objects;\n    S1LiveCommandLease live_commands;', 1)
        decl = 'static S1GPU *gpu_natural_device;'
        modified = modified.replace(decl,
            'static void s1_live_command_capture(S1GPU *d);\n' + decl, 1)
        modified = modified.replace('    if (event >= 100 && event <= 102) {',
            '    if (event == 103) {\n'
            '        s1_live_command_capture(d);\n'
            '        qemu_mutex_unlock(&d->mutex);\n        return;\n    }\n'
            '    if (event >= 100 && event <= 102) {', 1)
        modified = modified.replace('#include "payload_witness.h"',
            '#include "payload_witness.h"\n#include "command_lease_impl.h"', 1)
        guard = '            CHECK(!strcmp(hash, "7e662981965a5b08ddf80022e181ac9adc3b293c5797de541635b50272a1bffc"));'
        if modified.count(guard) != 1:
            raise RuntimeError('seed pair20 guard differs')
        modified = modified.replace(guard,
            '            bool seed_identity = !strcmp(hash, "7e662981965a5b08ddf80022e181ac9adc3b293c5797de541635b50272a1bffc");\n'
            '            CHECK(seed_identity || s1_live_command_claim(d, prod));\n'
            '            if (!seed_identity) {\n'
            '                TRACE("command-profile pair=20 profile=live_D source=natural_submit seed_profile=not_applicable\\n");\n'
            '                d->pin = NULL;\n'
            '            }', 1)
        modified = modified.replace('    d->empty_prepared = false;\n    d->small = NULL;',
            '    d->live_commands.active = false;\n'
            '    d->empty_prepared = false;\n    d->small = NULL;', 1)
        load = '            g_autofree char *hash = g_compute_checksum_for_data(G_CHECKSUM_SHA256, dst, n);\n            TRACE("input%u=%s\\n", i, hash);'
        if modified.count(load) != 1:
            raise RuntimeError('command load hook differs')
        modified = modified.replace(load,
            '            if (d->live_commands.active) {\n'
            '                S1LiveCommandLease *lease = &d->live_commands;\n'
            '                uint8_t live_prod[96];\n'
            '                if (lease->epoch != lease->consumed ||\n'
            '                    lease->lane[i].dma != a || lease->lane[i].bytes != n ||\n'
            '                    memcmp(dst, lease->payload + (i ? lease->lane[0].bytes : 0), n) ||\n'
            '                    !gpu_object(d, lease->producer, live_prod, sizeof live_prod) ||\n'
            '                    memcmp(live_prod, lease->prod, sizeof live_prod)) return false;\n'
            '            }\n' + load, 1)
        plugin_source.write_text(plugin_source.read_text().replace(
            '        switch (pc) {\n',
            '        switch (pc) {\n        case UINT64_C(0x003d2f4e): event = 103; break;\n', 1))
    (staged / "s1_gpu.c").write_text(modified)
    patch = "".join(difflib.unified_diff(original.splitlines(keepends=True),
                                       modified.splitlines(keepends=True),
                                       fromfile="a/s1_gpu.c", tofile="b/s1_gpu.c"))
    (build / "gpu051-display.patch").write_text(patch)

    board_cmd = commands[0].copy()
    board_cmd[board_cmd.index("-c") + 1] = str(staged / "s5-rtos.c")
    board_cmd[board_cmd.index("-o") + 1] = str(build / "board.o")
    for i, token in enumerate(board_cmd):
        if token == "-iquote" and board_cmd[i + 1] == str(GPU_SOURCE.parent):
            board_cmd[i + 1] = str(staged)

    compile_cmd = commands[1].copy()
    compile_cmd[compile_cmd.index("-c") + 1] = str(staged / "s1_gpu.c")
    compile_cmd[compile_cmd.index("-o") + 1] = str(build / "gpu.o")
    for i, token in enumerate(compile_cmd):
        if token == "-iquote" and compile_cmd[i + 1] == str(GPU_SOURCE.parent):
            compile_cmd[i + 1] = str(staged)
    link_cmd = commands[3].copy()
    link_cmd[link_cmd.index("-o") + 1] = str(build / "qemu-system-arm")
    link_cmd = [str(build / "board.o") if arg == str(parent_dir / "board.o") else
                str(build / "gpu.o") if arg == str(parent_dir / "gpu.o") else arg
                for arg in link_cmd]
    # Relative inputs remain relative to the authenticated parent cwd (read only).
    # Compiler temps use the isolated output directory; avoid inherited build hooks.
    env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
           "TMPDIR": str(build)}
    receipt = {
        "variant": "GPU051-live-input-002" if args.input_trace else "GPU051-live-display-001",
        "vm_started": False,
        "dynamic_commands": args.dynamic_commands,
        "parent_receipt": str(PARENT), "parent_receipt_sha256": PARENT_SHA,
        "parent_binary": str(binary), "parent_binary_sha256": BINARY_SHA,
        "production_sources_sha256": sources,
        "reused_link_inputs_sha256": reused,
        "cwd": str(cwd), "environment": env,
        "commands": [board_cmd, compile_cmd, link_cmd] + ([plugin_cmd] if plugin_cmd else []),
        "binary": str(build / "qemu-system-arm"),
        "patch": str(build / "gpu051-display.patch"),
        "abi": {"magic": "S1LIVE01", "version": 1, "header_bytes": 256,
                "frame_bytes": 7680000, "file_bytes": 7680256,
                "seq_offset": 48, "reserved_offset": 136,
                "pixel_format": "RGBA8 raw verify bytes (no flip)", "max_fps": 5},
        "executed_commands": [],
    }
    if args.input_trace:
        receipt['input_trace'] = dict(
            plugin=str(build / 's1_gpu_events.so'),
            events={'100': '0x002e35e4', '101': '0x002e1b1a', '102': '0x0049be76'},
            meaning='read-only pre-instruction boundaries; dispatch acceptance unproven',
            guest_writes=False)
    for path in staged.rglob("*"):
        if path.is_file():
            receipt.setdefault("staged_sources_sha256", {})[str(path)] = digest(path)
    receipt["build_script_sha256"] = digest(build / "build_display.py")
    receipt["patch_sha256"] = digest(build / "gpu051-display.patch")
    receipt_path = build / "build.json"

    def save() -> None:
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")

    save()
    for index, command in enumerate(receipt['commands']):
        with (build / f"command-{index}.log").open("wb") as log:
            result = subprocess.run(command, cwd=cwd, env=env, stdout=log,
                                    stderr=subprocess.STDOUT, check=False)
        receipt["executed_commands"].append({"index": index, "returncode": result.returncode})
        save()
        if result.returncode:
            raise RuntimeError(f"command {index} failed; see {build / f'command-{index}.log'}")
    # Reused frozen objects, sources and receipt remain byte-identical after link.
    check(PARENT, PARENT_SHA)
    check(binary, BINARY_SHA)
    for path, expected in {**sources, **reused}.items():
        check(authenticated_input(path), expected)
    receipt["sha256"] = digest(build / "qemu-system-arm")
    receipt["board_object_sha256"] = digest(build / "board.o")
    receipt["gpu_object_sha256"] = digest(build / "gpu.o")
    if args.input_trace:
        receipt['input_trace']['plugin_sha256'] = digest(build / 's1_gpu_events.so')
    receipt["inputs_unchanged_after_build"] = True
    save()
    print(json.dumps({"binary": receipt["binary"], "sha256": receipt["sha256"],
                      "receipt": str(receipt_path)}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, KeyError, ValueError) as exc:
        print(f"build_display: {exc}", file=sys.stderr)
        raise SystemExit(1)
