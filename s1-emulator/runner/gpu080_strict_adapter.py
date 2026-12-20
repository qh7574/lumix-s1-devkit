#!/usr/bin/env python3
"""GPU080 strict-owner adapter for one bounded same-VM diagnostic.

The adapter owns no second QEMU.  It composes the existing strict startup
controller, adds the pinned GPU080 TCG plugin before the first guest
instruction, and appends a read-only UI seam to the same owner request after
G2.  It deliberately records an INCONCLUSIVE result until the UI state machine
and the strict G2 receipt are both present in the same case.

This file is executable under the private ext4 launcher.  ``--check-inputs``
and ``--negative`` never start a VM.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[2]
SCRATCH = ROOT / "_scratch"
HARNESS = SCRATCH / "qemu_harness"
STRICT = HARNESS / "s1_strict_startup.py"
BASELINE_RUNNER = HARNESS / "s1_baseline_runner.py"
GPU080_ROOT = SCRATCH / "s1-explore/device-build-001/gpu-080"
GPU080_QEMU = GPU080_ROOT / "qemu-system-arm"
GPU080_PLUGIN = GPU080_ROOT / "s1_gpu_events.so"
GPU080_RECEIPT = GPU080_ROOT / "build.json"
GPU080_QEMU_SHA256 = "e620660ee9abab57dac408be4fd01913c87208ff6a8b3f4b3dc2ae49b3e580f6"
GPU080_RECEIPT_SHA256 = "5a6a6a106af6abe736d9725fe6d1643fb510eef9a04fdc2eb47557bb854c537e"
G2_QEMU = SCRATCH / "boot-baseline-20261206-cpu-vfp-v4/candidate-build-001/artifacts/qemu-system-arm"
G2_QEMU_SHA256 = "4232f214fda596b26c5c109dfed905add0b81a4d6fa599255fffd1b90610152b"
# This is the stock seed already used by the strict G2 contract.  The caller
# may provide another pinned seed only for an isolated diagnostic manifest.
DEFAULT_SEED = SCRATCH / "boot-baseline-20261212-g3-task294-command05-v20/case-actual43-next01/nvme.raw"
DEFAULT_SEED_SHA256 = "ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b"
ADAPTER_VERSION = "s1-gpu080-strict-owner-adapter-v15"


class AdapterError(RuntimeError):
    pass


def digest(path: Path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path: Path):
    return json.loads(Path(path).read_bytes())


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, default=str)
        stream.write("\n")


def require_file(path: Path, expected: str, label: str) -> Path:
    path = Path(path).resolve()
    if path.is_symlink() or not path.is_file():
        raise AdapterError(f"{label} missing or symlinked: {path}")
    actual = digest(path)
    if actual != expected:
        raise AdapterError(f"{label} SHA256 mismatch: {actual} != {expected}")
    return path


def validate_gpu080_inputs() -> dict:
    qemu = require_file(GPU080_QEMU, GPU080_QEMU_SHA256, "GPU080 QEMU")
    plugin = GPU080_PLUGIN.resolve()
    if plugin.is_symlink() or not plugin.is_file():
        raise AdapterError(f"GPU080 plugin missing or symlinked: {plugin}")
    receipt = require_file(GPU080_RECEIPT, GPU080_RECEIPT_SHA256, "GPU080 receipt")
    value = load(receipt)
    if value.get("variant") != "GPU080-GPU078-finite-3MiB-object-read-budget":
        raise AdapterError("GPU080 receipt variant is not the pinned 3 MiB/menu-return build")
    if value.get("binary") != str(qemu) or value.get("sha256") != GPU080_QEMU_SHA256:
        raise AdapterError("GPU080 receipt does not bind its QEMU binary")
    staged = value.get("staged_inputs_sha256", {})
    plugin_sha = staged.get(str(plugin))
    if not isinstance(plugin_sha, str) or digest(plugin) != plugin_sha:
        raise AdapterError("GPU080 receipt does not bind the plugin bytes")
    limits = value.get("limits", {})
    expected_limits = {"object_history_bytes": 3 * 1024 * 1024,
                       "object_slots": 4095, "object_event_cap": 4096,
                       "events": 1024, "seconds": 600}
    if any(limits.get(key) != val for key, val in expected_limits.items()):
        raise AdapterError("GPU080 receipt changed a fixed lifecycle bound")
    return {"qemu": qemu, "qemu_sha256": GPU080_QEMU_SHA256,
            "plugin": plugin, "plugin_sha256": digest(plugin),
            "receipt": receipt, "receipt_sha256": GPU080_RECEIPT_SHA256,
            "variant": value.get("variant"), "limits": limits}


def select_qemu(profile: str, pins: dict) -> tuple[Path, str]:
    if profile == "gpu080":
        return pins["qemu"], pins["qemu_sha256"]
    if profile != "g2":
        raise AdapterError(f"unknown QEMU profile: {profile}")
    qemu = require_file(G2_QEMU, G2_QEMU_SHA256, "G2 strict QEMU")
    symbols = subprocess.check_output(["nm", "-D", str(qemu)], text=True)
    if not re.search(r"\\bs1_gpu_natural_event$", symbols, re.MULTILINE):
        raise AdapterError("G2 QEMU does not export the GPU080 plugin event ABI")
    return qemu, G2_QEMU_SHA256


def validate_seed(seed: Path, expected: str | None) -> dict:
    seed = Path(seed).resolve()
    if seed.is_symlink() or not seed.is_file():
        raise AdapterError(f"seed missing or symlinked: {seed}")
    actual = digest(seed)
    if expected is not None and actual != expected:
        raise AdapterError(f"seed SHA256 mismatch: {actual} != {expected}")
    return {"path": str(seed), "sha256": actual, "size_bytes": seed.stat().st_size}


def make_fresh_media(case: Path, seed: dict) -> dict:
    if case.exists() or case.is_symlink():
        raise AdapterError(f"case already exists: {case}")
    case.parent.mkdir(parents=True, exist_ok=True)
    case.mkdir()
    disk = case / "nvme.raw"
    with Path(seed["path"]).open("rb") as source, disk.open("xb") as target:
        shutil.copyfileobj(source, target, length=1024 * 1024)
    before = digest(disk)
    if before != seed["sha256"] or disk.samefile(seed["path"]):
        raise AdapterError("fresh workdisk is not an independent seed-identical file")
    return {"case_id": case.name, "path": str(disk), "fresh": True,
            "source_seed_sha256": seed["sha256"], "before_sha256": before,
            "size_bytes": disk.stat().st_size}


def _ui_code() -> str:
    """Return a guest-side host controller snippet; no guest memory writes."""
    return r'''
# GPU080 strict-owner adapter: this executes in the existing controller globals.
import hashlib as _gpu080_hashlib
import json as _gpu080_json
import time as _gpu080_time
_gpu080_rpc = strict_trace.save()
_gpu080_report = {
    "schema": "s1-gpu080-strict-owner-ui-seam-v3",
    "adapter": "s1-gpu080-strict-owner-adapter-v15",
    "case_id": out.parent.name,
    "owner_pid": os.getpid(),
    "qemu_pid": emu.proc.pid,
    "same_rsp_runner": True,
    "same_qmp_owner": True,
    "g2_observation_present": (out / 'startup-evidence.json').is_file(),
    "g2_strict_outcome": _gpu080_rpc.get('outcome'),
    "g2_endpoint_hit": _gpu080_rpc.get('endpoint_hit'),
    "status": "INCONCLUSIVE",
    "input_edges": [], "scan_samples": [], "errors": [],
}
def _gpu080_save():
    (out / 'gpu080-ui-adapter.json').write_text(_gpu080_json.dumps(_gpu080_report, indent=2) + '\n')
def _gpu080_word(address, size=4):
    return int.from_bytes(emu.read_mem(address, size), 'little')
def _gpu080_state():
    route = _gpu080_word(0x26c6abc, 4)
    scene = emu.read_mem(0x26c6a8c, 12)
    selector = int.from_bytes(scene[:4], 'little')
    handler = _gpu080_word(0x7c9c9c + 12 * route + 4)
    gate = dict(mode=_gpu080_word(0x26d17a0), state=_gpu080_word(0x26d5cd0),
                flag_d5=_gpu080_word(0x29009d5, 1),
                flag_d6=_gpu080_word(0x29009d6, 1),
                owner=_gpu080_word(0x26d222c), phase=_gpu080_word(0x26d2228),
                masks=[_gpu080_word(0x2918040 + 4 * i) for i in range(5)])
    gate['allows_input'] = (
        gate['mode'] in (0, 1) and
        (gate['state'] == 0 or (gate['flag_d5'] != 0 and gate['flag_d6'] == 0)) and
        gate['owner'] == 0xff and gate['phase'] in (0, 1) and not any(gate['masks']))
    return {
        'event': len(strict_trace.events),
        'tick': _gpu080_word(0x26d6e2c),
        'route': route, 'route_handler': handler, 'selector': selector,
        'modal': int.from_bytes(scene[8:], 'little'),
        'gpio': _gpu080_word(0x7f082814),
        'raw': _gpu080_word(0x2a6ab50),
        'logical': _gpu080_word(0x28e8f74),
        'clock_valid': emu.read_mem(0x165c08, 2).hex(),
        'route_input_gate': gate,
        'transaction_busy': [_gpu080_word(0x26d1da4 + 4 * i) for i in range(2)],
        'region_index': _gpu080_word(0x2903502, 2),
        'region_pair': emu.read_mem(0x2905156, 2).hex(),
        'region_pair_mirror': emu.read_mem(0x16082a, 2).hex(),
        'region_backups': [emu.read_mem(0x2905154, 2).hex(),
                           emu.read_mem(0x160828, 2).hex()],
        'date_buffer': emu.read_mem(0x28ff950, 7).hex(),
        'date_saved': _gpu080_word(0x26c6be4, 1),
        'edit_gate': _gpu080_word(0x28ff9a4),
    }
_gpu080_parked = None

def _gpu080_scan():
    global _gpu080_parked
    if _gpu080_parked is not None:
        if emu.select_thread(_gpu080_parked) != 'OK':
            raise RuntimeError('cannot resume parked original scan CPU')
        emu.step()
        emu.select_thread(0)
        _gpu080_parked = None
    _gpu080_rows = strict_trace.run_until([0x2e35e4], 10)
    _gpu080_hits = [(index, row) for index, row in enumerate(_gpu080_rows)
                    if row.get('pc') == 0x2e35e4]
    if len(_gpu080_hits) != 1:
        raise RuntimeError('original scan stop missing or ambiguous')
    _gpu080_cpu, _gpu080_regs = _gpu080_hits[0]
    if _gpu080_cpu not in (0, 1, 2) or _gpu080_regs.get('cpsr', 0) & 0x3f != 0x33:
        raise RuntimeError('original scan stop has invalid CPU or mode')
    _gpu080_parked = _gpu080_cpu
    return _gpu080_cpu, _gpu080_regs

def _gpu080_scan_many(count):
    return [_gpu080_state() for _ in range(count)
            if _gpu080_scan() is not None]

def _gpu080_wait_state(label, predicate, limit=16):
    _gpu080_rows = []
    _gpu080_report.setdefault('transition_waits', {})[label] = _gpu080_rows
    for _gpu080_index in range(limit):
        _gpu080_scan()
        _gpu080_sample = _gpu080_state()
        _gpu080_rows.append(_gpu080_sample)
        if predicate(_gpu080_sample):
            return _gpu080_sample
    raise RuntimeError(label + ' state transition wait exhausted')

def _gpu080_validate_post_sample(sample):
    if ((sample['route'], sample['route_handler'], sample['selector'], sample['modal']) !=
            (1, 0x58b7d7, 0x1001, 0) or sample['clock_valid'] != '0100' or
            not (sample['gpio'] & 16) or sample['raw'] or sample['logical']):
        raise RuntimeError('post-return scan lost released valid-clock HUD state')

def _gpu080_set(path, prop, value, phase):
    args = {'path': path, 'property': prop}
    emu.qmp.cmd('qom-set', dict(args, value=value))
    readback = emu.qmp.cmd('qom-get', args)
    _gpu080_report['input_edges'].append({
        'path': path, 'property': prop, 'value': value, 'readback': readback,
        'phase': phase, 'event': len(strict_trace.events)})
    if readback != value:
        raise RuntimeError('QOM input readback mismatch: ' + prop)
    return readback
try:
    _gpu080_save()
    # Associate the formal target by transaction identity.  The later op29 is
    # retained in the ledger and can block formal G2 without blocking this
    # target-bound UI observation.
    _gpu080_target = [row for row in _gpu080_rpc.get('transactions', [])
                      if tuple(row.get('context', ())) == (293, 141)
                      and row.get('command') == 41]
    _gpu080_followups = [row for row in _gpu080_rpc.get('transactions', [])
                         if row not in _gpu080_target]
    _gpu080_target_ok = (len(_gpu080_target) == 1
                         and _gpu080_target[0].get('status') == 0)
    _gpu080_report['g2_request_association'] = {
        'target_context': [293, 141],
        'target_transactions': len(_gpu080_target),
        'target_status': (_gpu080_target[0].get('status') if _gpu080_target else None),
        'target_verdict': 'PASS' if _gpu080_target_ok else 'INCOMPLETE',
        'followups': [{'id': row.get('id'), 'context': row.get('context'),
                       'status': row.get('status'),
                       'classification': ('REAL_SERVICE_BUSY_FAILURE'
                                          if row.get('status') == 0xA007
                                          else 'OBSERVED_FOLLOWUP_STATUS')}
                      for row in _gpu080_followups],
    }
    if not _gpu080_target_ok or not _gpu080_report['g2_observation_present']:
        _gpu080_report['status'] = 'UI_NOT_ADMITTED_TARGET_G2_MISSING'
        _gpu080_report['errors'].append('target G2 transaction was not admitted; no UI inputs sent')
        raise RuntimeError('GPU080 UI blocked by missing target G2 transaction')
    _gpu080_report['initial'] = _gpu080_state()
    _gpu080_props = (('/machine', 's1-input-gpio-7f081c4c-bit4', 1),
                     ('/machine', 's1-input-gpio-7f08103c-bit4', 0),
                     ('/machine/rtc-peer', 'lens-release-input-high', True))
    _gpu080_read = {}
    for _path, _prop, _expected in _gpu080_props:
        try:
            _gpu080_value = emu.qmp.cmd('qom-get', {'path': _path, 'property': _prop})
            _gpu080_read[_prop] = {'path': _path, 'expected': _expected,
                                   'readback': _gpu080_value}
        except Exception as _error:
            _gpu080_read[_prop] = {'path': _path,
                                   'error': type(_error).__name__ + ': ' + str(_error)}
    _gpu080_report['startup_qom'] = _gpu080_read
    _gpu080_report['pre_ui_state'] = _gpu080_state()
    if any(_value.get('readback') != _value.get('expected') for _value in _gpu080_read.values()):
        _gpu080_report['errors'].append('reviewed GPU080 QOM input value mismatch')
        raise RuntimeError('reviewed GPU080 QOM input value mismatch')

    # The stock startup leaves the owner at the first released HUD boundary.
    # Record one original scan before each electrical edge and keep every edge
    # in this same controller/QMP owner.
    _gpu080_set('/machine', 's1-input-gpio-7f081c4c-bit4', 0, 'menu-release-baseline')
    _gpu080_scan()
    _gpu080_report['hud'] = {'state': _gpu080_state(), 'cpu': _gpu080_parked,
                             'pc': 0x2e35e4}

    # The stock startup opens on the original timezone confirmation modal.
    # Consume that real CENTER edge before sending the reviewed region ADC2
    # edge; otherwise the CENTER edge would confirm timezone and skip date
    # prompt admission for the intended region flow.
    _gpu080_report['timezone'] = {'before': _gpu080_state()}
    if _gpu080_report['timezone']['before']['modal'] == 575:
        _gpu080_set('/machine', 's1-center-key-released', False,
                    'timezone-confirm-down')
        _gpu080_report['timezone']['held_scans'] = _gpu080_scan_many(3)
        _gpu080_set('/machine', 's1-center-key-released', True,
                    'timezone-confirm-up')
        _gpu080_report['timezone']['released_scans'] = _gpu080_scan_many(4)
        _gpu080_report['timezone']['after'] = _gpu080_wait_state(
            'timezone confirmation',
            lambda _s: (_s['route'], _s['selector'], _s['modal'],
                        _s['gpio'], _s['raw'], _s['logical']) ==
            (32, 0x70db, 0, 16, 0, 0), 16)
    elif _gpu080_report['timezone']['before']['modal'] != 0:
        raise RuntimeError('unexpected initial UI modal before timezone confirmation')
    else:
        _gpu080_report['timezone']['skipped'] = 'initial modal already clear'

    # Advance region selection through the stock scan cadence.  Each QOM edge
    # stays at a real original scan boundary and remains read back in the log.
    _gpu080_report['region'] = {'property': 's1-direction-adc2-sample',
                                'before': _gpu080_state()}
    _gpu080_set('/machine', 's1-direction-adc2-sample', 602, 'region-next')
    _gpu080_report['region']['held_scans'] = _gpu080_scan_many(3)
    _gpu080_set('/machine', 's1-direction-adc2-sample', 4095, 'region-release')
    _gpu080_report['region']['released_scans'] = _gpu080_scan_many(4)
    _gpu080_report['region']['selected'] = _gpu080_state()
    _gpu080_report['region']['selection_transition'] = {
        'from': _gpu080_report['region']['before'],
        'to': _gpu080_report['region']['selected'],
    }

    # The original region consumer requires four distinct released scans with
    # the route gates clear before CENTER is admitted.  Keep this as passive
    # state observation at the same stock scan stop.
    _gpu080_ready = []
    _gpu080_seen_ready_ticks = set()
    for _gpu080_ready_index in range(16):
        _gpu080_scan()
        _gpu080_ready_sample = _gpu080_state()
        if ((_gpu080_ready_sample['route'], _gpu080_ready_sample['selector'],
             _gpu080_ready_sample['modal'], _gpu080_ready_sample['gpio'],
             _gpu080_ready_sample['raw'], _gpu080_ready_sample['logical']) ==
                (32, 0x70db, 0, 16, 0, 0)
                and _gpu080_ready_sample['route_input_gate']['allows_input']
                and not any(_gpu080_ready_sample['transaction_busy'])
                and _gpu080_ready_sample['tick'] not in _gpu080_seen_ready_ticks):
            _gpu080_ready.append(_gpu080_ready_sample)
            _gpu080_seen_ready_ticks.add(_gpu080_ready_sample['tick'])
            if len(_gpu080_ready) == 4:
                break
    _gpu080_report['region']['ready_scans'] = _gpu080_ready
    if len(_gpu080_ready) != 4:
        raise RuntimeError('region confirmation requires four distinct released ready scans')

    # CENTER actions are held across original scans and released at a scan
    # boundary. State transitions below are checked against the stock route,
    # modal and clock fields before the next action is admitted.
    _gpu080_report['region']['confirm'] = {'before': _gpu080_state()}
    _gpu080_set('/machine', 's1-center-key-released', False, 'region-confirm-down')
    _gpu080_report['region']['confirm']['held_scans'] = []
    for _gpu080_confirm_index in range(8):
        _gpu080_scan()
        _gpu080_confirm_sample = _gpu080_state()
        _gpu080_report['region']['confirm']['held_scans'].append(
            _gpu080_confirm_sample)
        if (_gpu080_confirm_sample['route'] == 32 and
                _gpu080_confirm_sample['logical'] & 16):
            break
    else:
        raise RuntimeError('region CENTER logical down edge not observed')
    _gpu080_set('/machine', 's1-center-key-released', True, 'region-confirm-up')
    _gpu080_report['region']['confirm']['released_scans'] = _gpu080_scan_many(4)
    _gpu080_report['region']['confirmed'] = _gpu080_state()

    # Date setup must be admitted by the original prompt modal. Preserve an
    # explicit wait record when firmware does not enter that state.
    _gpu080_report['date'] = {'before': _gpu080_state()}
    _gpu080_report['date']['prompt'] = _gpu080_wait_state(
        'date prompt', lambda _s: _s['modal'] == 14, 16)
    _gpu080_set('/machine', 's1-center-key-released', False, 'date-open-down')
    _gpu080_report['date']['open_held_scans'] = _gpu080_scan_many(3)
    _gpu080_set('/machine', 's1-center-key-released', True, 'date-open-up')
    _gpu080_report['date']['edit_state'] = _gpu080_wait_state(
        'date edit', lambda _s: _s['modal'] == 0 and _s['route'] == 31, 16)
    _gpu080_set('/machine', 's1-direction-adc2-sample', 0, 'date-key5')
    _gpu080_report['date']['edit_held_scans'] = _gpu080_scan_many(3)
    _gpu080_set('/machine', 's1-direction-adc2-sample', 4095, 'date-key5-release')
    _gpu080_report['date']['edit_released_scans'] = _gpu080_scan_many(4)
    _gpu080_report['date']['edited_state'] = _gpu080_state()
    _gpu080_set('/machine', 's1-center-key-released', False, 'date-submit-down')
    _gpu080_report['date']['submit_held_scans'] = _gpu080_scan_many(3)
    _gpu080_set('/machine', 's1-center-key-released', True, 'date-submit-up')
    _gpu080_report['date']['saved_state'] = _gpu080_wait_state(
        'date saved', lambda _s: _s['modal'] == 0x9c and _s['clock_valid'] == '0100', 16)
    _gpu080_date_ready = []
    _gpu080_date_ready_ticks = set()
    for _gpu080_date_ready_index in range(16):
        _gpu080_scan()
        _gpu080_date_ready_sample = _gpu080_state()
        if (_gpu080_date_ready_sample['route'] == 31 and
                _gpu080_date_ready_sample['modal'] == 0x9c and
                _gpu080_date_ready_sample['gpio'] & 16 and
                _gpu080_date_ready_sample['raw'] == 0 and
                _gpu080_date_ready_sample['logical'] == 0 and
                _gpu080_date_ready_sample['route_input_gate']['allows_input'] and
                not any(_gpu080_date_ready_sample['transaction_busy']) and
                _gpu080_date_ready_sample['tick'] not in _gpu080_date_ready_ticks):
            _gpu080_date_ready.append(_gpu080_date_ready_sample)
            _gpu080_date_ready_ticks.add(_gpu080_date_ready_sample['tick'])
            if len(_gpu080_date_ready) == 4:
                break
    _gpu080_report['date']['confirm_release_ready_scans'] = _gpu080_date_ready
    if len(_gpu080_date_ready) != 4:
        raise RuntimeError('date confirmation requires four distinct released ready scans')
    _gpu080_set('/machine', 's1-center-key-released', False, 'date-confirm-down')
    _gpu080_report['date']['confirm_held_scans'] = _gpu080_scan_many(3)
    _gpu080_set('/machine', 's1-center-key-released', True, 'date-confirm-up')
    _gpu080_report['date']['confirm_released_scans'] = _gpu080_scan_many(4)
    _gpu080_report['date']['after'] = _gpu080_wait_state(
        'date confirmation return', lambda _s:
        (_s['route'], _s['route_handler'], _s['selector'], _s['modal']) ==
        (1, 0x58b7d7, 0x1001, 0) and _s['clock_valid'] == '0100' and
        _s['gpio'] & 16 and _s['raw'] == 0 and _s['logical'] == 0, 192)

    # MENU open must be visible in the route/modal state before HALF is used
    # to return through the original handler.
    _gpu080_set('/machine', 's1-input-gpio-7f081c4c-bit4', 1, 'menu-press')
    _gpu080_report['menu_return'] = {'before': _gpu080_state()}
    _gpu080_report['menu_open'] = _gpu080_wait_state(
        'MENU open', lambda _s: (_s['route'], _s['selector'], _s['modal']) ==
        (2, 0x1002, 0), 16)
    _gpu080_set('/machine', 's1-input-gpio-7f081c4c-bit4', 0, 'menu-release')
    _gpu080_set('/machine', 's1-input-gpio-7f08103c-bit4', 1, 'menu-half-down')
    _gpu080_report['menu_return']['half_held_scans'] = _gpu080_scan_many(4)
    _gpu080_set('/machine', 's1-input-gpio-7f08103c-bit4', 0, 'menu-half-up')
    _gpu080_report['menu_return']['state'] = _gpu080_wait_state(
        'MENU return to HUD', lambda _s: (_s['route'], _s['route_handler'],
        _s['selector'], _s['modal']) == (1, 0x58b7d7, 0x1001, 0), 16)
    _gpu080_report['menu_return']['cpu'] = _gpu080_parked
    _gpu080_report['menu_return']['pc'] = 0x2e35e4

    _gpu080_post = []
    _gpu080_seen_ticks = set()
    _gpu080_scan_calls = 0
    _gpu080_scan_call_limit = 4096
    for _gpu080_index in range(128):
        _gpu080_cpu, _gpu080_regs = _gpu080_scan()
        _gpu080_sample = _gpu080_state()
        _gpu080_validate_post_sample(_gpu080_sample)
        _gpu080_post.append(_gpu080_sample)
        _gpu080_seen_ticks.add(_gpu080_sample['tick'])
        _gpu080_scan_calls += 1
    while (len(_gpu080_seen_ticks) < 128 and
           _gpu080_scan_calls < _gpu080_scan_call_limit):
        _gpu080_cpu, _gpu080_regs = _gpu080_scan()
        _gpu080_sample = _gpu080_state()
        _gpu080_validate_post_sample(_gpu080_sample)
        _gpu080_post.append(_gpu080_sample)
        _gpu080_seen_ticks.add(_gpu080_sample['tick'])
        _gpu080_scan_calls += 1
    _gpu080_report['scan_samples'] = _gpu080_post
    _gpu080_report['scan_window'] = {
        'count': len(_gpu080_seen_ticks),
        'scan_calls': _gpu080_scan_calls,
        'first_event': _gpu080_post[0]['event'],
        'last_event': _gpu080_post[-1]['event'],
        'distinct_ticks_required': 128,
        'scan_call_limit': _gpu080_scan_call_limit,
    }
    if _gpu080_report['scan_window']['count'] < 128:
        raise RuntimeError('post-return scan window lacks 128 distinct ticks')
    _gpu080_report['status'] = 'OBSERVED_UI_FLOW_SAME_OWNER'
except Exception as _error:
    _gpu080_report['errors'].append(type(_error).__name__ + ': ' + str(_error))
finally:
    _gpu080_save()
'''


def configure_gpu080_startup(source: str) -> str:
    machine = ("s1-rtos,adc11-sample=936,spi-open-bus-mask=65,s1-center-key-released=on,"
               "s1-pcie-phy-status=1,s1-key-inputs-idle=on,s1-aux-detect-released=on")
    required_machine = machine + ",s1-input-gpio-7f08103c-bit4=0,s1-input-gpio-7f081c4c-bit4=1"
    old_machine = f"machine={machine!r}"
    if source.count(old_machine) != 1:
        raise AdapterError("sealed launcher machine profile changed; startup inputs not installed")
    source = source.replace(old_machine, f"machine={required_machine!r}", 1)
    marker = "    print('LIVE_READY'"
    if source.count(marker) != 1:
        raise AdapterError("sealed launcher LIVE_READY seam changed; startup preload refused")
    preload = '''    _gpu080_startup_inputs = {
        "schema": "s1-gpu080-startup-input-preload-v1",
        "guest_instruction_started": False,
        "machine_inputs": {},
        "rtc_input": {},
    }
    _gpu080_startup_status = emu.qmp.cmd("query-status")
    if _gpu080_startup_status.get("running") is not False:
        raise RuntimeError("GPU080 startup preload requires a paused guest")
    _gpu080_startup_inputs["qemu_status"] = _gpu080_startup_status
    for _gpu080_prop, _gpu080_expected in (
            ("s1-input-gpio-7f081c4c-bit4", 1),
            ("s1-input-gpio-7f08103c-bit4", 0)):
        _gpu080_value = emu.qmp.cmd("qom-get", {
            "path": "/machine", "property": _gpu080_prop})
        if _gpu080_value != _gpu080_expected:
            raise RuntimeError("GPU080 startup machine input readback mismatch: " + _gpu080_prop)
        _gpu080_startup_inputs["machine_inputs"][_gpu080_prop] = {
            "expected": _gpu080_expected, "readback": _gpu080_value}
    _gpu080_rtc_path = "/machine/rtc-peer"
    _gpu080_rtc_prop = "lens-release-input-high"
    _gpu080_before = emu.qmp.cmd("qom-get", {
        "path": _gpu080_rtc_path, "property": _gpu080_rtc_prop})
    if _gpu080_before is not False:
        raise RuntimeError("GPU080 RTC lens input did not start low")
    emu.qmp.cmd("qom-set", {
        "path": _gpu080_rtc_path, "property": _gpu080_rtc_prop, "value": True})
    _gpu080_after = emu.qmp.cmd("qom-get", {
        "path": _gpu080_rtc_path, "property": _gpu080_rtc_prop})
    if _gpu080_after is not True:
        raise RuntimeError("GPU080 RTC lens input preload readback mismatch")
    _gpu080_startup_inputs["rtc_input"] = {
        "path": _gpu080_rtc_path, "property": _gpu080_rtc_prop,
        "before": _gpu080_before, "write": True, "readback": _gpu080_after,
        "guest_instruction_started": False}
    (out / "startup-input-preload.json").write_text(
        json.dumps(_gpu080_startup_inputs, indent=2) + "\\n")
'''
    qemuarm_marker = "with QemuArm("
    if source.count(qemuarm_marker) != 1:
        raise AdapterError("sealed launcher QemuArm seam changed; QMP exit evidence refused")
    qmp_exit_patch = r'''# GPU080 adapter: observe the existing QemuArm QMP quit response.
_gpu080_qmp_ack_path = out / "qmp-quit-ack.json"
_gpu080_original_qarm_exit = QemuArm.__exit__
def _gpu080_qarm_exit(self, *_gpu080_exit_args):
    _gpu080_ack = {"qmp_quit_command_sent": False,
                   "qmp_quit_acknowledged": False}
    if getattr(self, "qmp", None) is not None:
        _gpu080_original_cmd = self.qmp.cmd
        def _gpu080_cmd(name, args=None):
            _gpu080_reply = _gpu080_original_cmd(name, args)
            if name == "quit":
                _gpu080_ack["qmp_quit_command_sent"] = True
                _gpu080_ack["qmp_quit_acknowledged"] = True
            return _gpu080_reply
        self.qmp.cmd = _gpu080_cmd
    try:
        return _gpu080_original_qarm_exit(self, *_gpu080_exit_args)
    finally:
        _gpu080_qmp_ack_path.write_text(
            json.dumps(_gpu080_ack, indent=2) + "\n")
QemuArm.__exit__ = _gpu080_qarm_exit
'''
    source = source.replace(qemuarm_marker, qmp_exit_patch + "\n" + qemuarm_marker, 1)
    return source.replace(marker, preload + marker, 1)


def is_owner_snapshot_request(code: str) -> bool:
    return ("strict-paused-state.json" in code and
            "strict_trace.save()" in code and "query-status" in code)


def _join_cleanup_thread(thread: threading.Thread, result: dict,
                         timeout: float = 35.0) -> None:
    try:
        thread.join(timeout=timeout)
        if thread.is_alive():
            result["wait_error"] = "cleanup monitor join timed out"
    except BaseException as error:
        result["wait_error"] = f"{type(error).__name__}: {error}"


def _cleanup_target(out: Path) -> dict | None:
    scene = out / "guest"
    try:
        strict_result = load(scene / "strict-result.json")
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None
    state_path = scene / "strict-paused-state.json"
    if state_path.is_file():
        try:
            state = load(state_path)
        except (json.JSONDecodeError, OSError):
            return None
        if (strict_result.get("last_sequence") is not None and
                strict_result.get("qemu_pid") == state.get("qemu_pid") and
                strict_result.get("controller_pid") == state.get("controller_pid") and
                strict_result.get("outcome") == state.get("rpc", {}).get("outcome")):
            return {"strict_result": strict_result, "snapshot": state,
                    "snapshot_present": True}
    if strict_result.get("harness_error"):
        controller_pid = strict_result.get("controller_pid")
        qemu_pid = _owned_qemu_pid(controller_pid, out) if controller_pid else None
        if qemu_pid:
            return {"strict_result": strict_result, "snapshot": None,
                    "snapshot_present": False, "qemu_pid": qemu_pid}
    return None


def _owned_qemu_pid(controller_pid: int, out: Path) -> int | None:
    disk = str(out / "nvme.raw")
    for entry in Path('/proc').iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            stat = (entry / 'stat').read_text().rsplit(') ', 1)[1].split()
            argv = [part.decode(errors='replace') for part in
                    (entry / 'cmdline').read_bytes().split(b'\\0') if part]
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        if (int(stat[1]) == int(controller_pid) and argv and
                Path(argv[0]).name.startswith('qemu-system-') and
                any(disk in arg for arg in argv)):
            return int(entry.name)
    return None


def _watch_owner_and_quit(out: Path, stop: threading.Event, result: dict) -> None:
    deadline = time.monotonic() + 900
    target = None
    while time.monotonic() < deadline and not stop.is_set():
        target = _cleanup_target(out)
        if target is not None:
            break
        time.sleep(0.2)
    if target is None:
        result["error"] = "strict owner did not publish a matching result/snapshot boundary"
        return
    try:
        strict_result = target["strict_result"]
        state = target["snapshot"]
        controller_pid = int(strict_result["controller_pid"])
        qemu_pid = int(state["qemu_pid"] if state else target["qemu_pid"])
        result.update({"strict_result_read": True,
                       "strict_result_outcome": strict_result.get("outcome"),
                       "snapshot_present": target["snapshot_present"],
                       "snapshot_matches_result": bool(state),
                       "qmp_acknowledged": "unknown"})
        sys.path.insert(0, str(HARNESS))
        from s1_baseline_runner import next_sequence, submit_request
        result["quit"] = submit_request(
            out / "guest", {"op": "quit"}, timeout=30,
            alive=lambda: _proc_exists(controller_pid) and _proc_exists(qemu_pid),
            processes_gone=lambda: not _proc_exists(controller_pid) and
                                   not _proc_exists(qemu_pid),
            expected_sequence=next_sequence(out / "guest"))
        result["owner_pids"] = {"controller": controller_pid, "qemu": qemu_pid}
        ack_path = out / "guest/qmp-quit-ack.json"
        try:
            ack = load(ack_path)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            ack = None
        if isinstance(ack, dict):
            result["qmp_quit_ack"] = ack
            result["qmp_acknowledged"] = (
                ack.get("qmp_quit_acknowledged") is True)
        result["status"] = "owner_quit_accepted_processes_gone"
    except BaseException as error:
        result["error"] = f"{type(error).__name__}: {error}"
        result["status"] = "owner_retained_for_inspection"
    try:
        save(out / "adapter-cleanup.json", result)
    except FileExistsError:
        result["error"] = result.get("error", "cleanup receipt already exists")


def compose_dfs_install(source_factory) -> str:
    """Append passive service-state capture to the pinned DFS observer install."""
    source = source_factory()
    marker = "dfs_trace=DfsTrace(strict_trace,scratch/'s1_plain/30_rootfs1.bin')"
    if source.count(marker) != 1:
        raise AdapterError("strict DFS install source changed; state observer not inserted")
    hook = r'''
from s1_dfs_trace import elf_bytes as _gpu080_elf_bytes
_gpu080_dispatch_pc = 0x1c9e8
_gpu080_dispatch_marker = 'op29_dispatch_prepare'
dfs_trace.POINTS[_gpu080_dispatch_pc] = _gpu080_dispatch_marker
dfs_trace.expected[_gpu080_dispatch_pc] = _gpu080_elf_bytes(
    dfs_trace.stock, _gpu080_dispatch_pc, 32)
dfs_trace.startup.POINTS = dfs_trace.startup.POINTS | {_gpu080_dispatch_pc}
_gpu080_original_dfs_observe = dfs_trace.observe
def _gpu080_dfs_observe(cpu, registers):
    _gpu080_entry = registers.get('pc') == 0x16cf8
    _gpu080_prepare = registers.get('pc') == _gpu080_dispatch_pc
    _gpu080_state = None
    _gpu080_count_before = len(dfs_trace.events)
    if _gpu080_entry:
        _gpu080_index = registers.get('r1')
        if type(_gpu080_index) is int and 0 <= _gpu080_index <= 0xffff:
            _gpu080_status_address = 0x8e51c + 0xbc * _gpu080_index + 0xb4
            try:
                _gpu080_state = {
                    'record_index': _gpu080_index,
                    'status_address': _gpu080_status_address,
                    'status_before': int.from_bytes(
                        emu.read_mem(_gpu080_status_address, 1), 'little'),
                    'arg_r2': registers.get('r2'),
                    'arg_r3': registers.get('r3'),
                    'frame_pointer': registers.get('r11'),
                    'frame_bytes': emu.read_mem(registers['r11'], 64).hex(),
                }
            except (RuntimeError, KeyError, TypeError) as _gpu080_error:
                _gpu080_state = {
                    'record_index': _gpu080_index,
                    'status_address': _gpu080_status_address,
                    'read_error': type(_gpu080_error).__name__ + ': ' + str(_gpu080_error),
                }
        else:
            _gpu080_state = {'read_error': 'invalid_record_index'}
    _gpu080_original_dfs_observe(cpu, registers)
    if (_gpu080_prepare and len(dfs_trace.events) == _gpu080_count_before + 1):
        _gpu080_event = dfs_trace.events[-1]
        try:
            _gpu080_event['dispatcher_request'] = {
                'address': registers['r4'],
                'bytes': emu.read_mem(registers['r4'], 112).hex(),
            }
            _gpu080_event['dispatcher_stack'] = emu.read_mem(
                registers['sp'], 128).hex()
        except (RuntimeError, KeyError, TypeError) as _gpu080_error:
            _gpu080_event['dispatcher_read_error'] = (
                type(_gpu080_error).__name__ + ': ' + str(_gpu080_error))
        dfs_trace.save()
    if _gpu080_entry and len(dfs_trace.events) == _gpu080_count_before + 1:
        dfs_trace.events[-1]['service_record_before'] = _gpu080_state
        dfs_trace.save()
dfs_trace.startup.extra_observers[_gpu080_dispatch_pc] = _gpu080_dfs_observe
dfs_trace.startup.extra_observers[0x16cf8] = _gpu080_dfs_observe
'''
    return source.replace(marker, marker + "\n" + hook, 1)


def compose_observation(source: str, ui_seconds: float) -> str:
    marker = "strict_end_tick=word(0x26d6e2c)"
    deadline = re.findall(r"strict_deadline=time\.monotonic\(\)\+([0-9]+(?:\.[0-9]+)?)", source)
    if source.count(marker) != 1:
        raise AdapterError("strict observation source changed; UI seam not inserted")
    if len(deadline) != 1 or float(deadline[0]) != float(ui_seconds):
        raise AdapterError("strict observation deadline does not match --observe-seconds")
    return source.replace(marker, _ui_code() + "\n" + marker, 1)


def _private_alias(path: Path) -> str:
    """Use the trusted historical alias only for the injected strict process."""
    path = Path(path).resolve()
    project = ROOT.resolve()
    if not path.is_relative_to(project):
        raise AdapterError(f"path escapes project: {path}")
    return str(Path('/mnt/e/Project/S1') / path.relative_to(project))


def vm_conflicts() -> list[dict]:
    conflicts = []
    self_pid = os.getpid()
    for entry in Path('/proc').iterdir():
        if not entry.name.isdecimal() or int(entry.name) == self_pid:
            continue
        try:
            argv = [part.decode(errors='replace') for part in
                    (entry / 'cmdline').read_bytes().split(b'\\0') if part]
            stat = (entry / 'stat').read_bytes().rsplit(b') ', 1)[1].split()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        if stat[0] == b'Z' or not argv:
            continue
        executable = Path(argv[0]).name
        if (executable.startswith('qemu-system-') or
                any(Path(arg).name in ('s1_strict_startup.py', 's1_baseline_runner.py')
                    for arg in argv[1:])):
            conflicts.append({'pid': int(entry.name), 'argv': argv})
    return conflicts


@contextmanager
def vm_lock():
    lock_path = SCRATCH / "s1-coordination/vm.lock"
    with lock_path.open("a+b") as stream:
        try:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise AdapterError(f"another VM owner holds {lock_path}") from error
        yield


def serialized_vm_case(function):
    def wrapped(*args, **kwargs):
        with vm_lock():
            conflicts = vm_conflicts()
            if conflicts:
                raise AdapterError(f"another VM owner is live: {conflicts}")
            return function(*args, **kwargs)
    return wrapped


def _proc_exists(pid: int) -> bool:
    try:
        stat = Path('/proc') / str(pid) / 'stat'
        fields = stat.read_text().rsplit(') ', 1)[1].split()
        return fields[0] != 'Z'
    except (FileNotFoundError, ProcessLookupError):
        return False


@serialized_vm_case
def run_case(case: Path, seed: Path = DEFAULT_SEED, seed_sha256: str | None = DEFAULT_SEED_SHA256,
             ui_seconds: float = 45.0, qemu_profile: str = "gpu080") -> dict:
    if not re.fullmatch(r"case-\d{3}", case.name) or case.parent.resolve() != (SCRATCH / "s1-baseline-gpu080").resolve():
        raise AdapterError("case must be a new case-NNN below _scratch/s1-baseline-gpu080")
    pins = validate_gpu080_inputs()
    qemu, qemu_sha256 = select_qemu(qemu_profile, pins)
    seed_identity = validate_seed(seed, seed_sha256)
    media = make_fresh_media(case, seed_identity)
    manifest = {
        "schema": "s1-gpu080-strict-owner-adapter-manifest-v1",
        "adapter": ADAPTER_VERSION, "case_id": case.name,
              "startup_input_contract": {
                  "machine": {"s1-input-gpio-7f081c4c-bit4": 1,
                              "s1-input-gpio-7f08103c-bit4": 0},
                  "rtc_peer": {"lens-release-input-high": True,
                               "pre_guest_instruction": True}},
              "qemu_profile": qemu_profile,
        "runtime_qemu": str(qemu), "runtime_qemu_sha256": qemu_sha256,
        "seed": seed_identity, "media": media,
        "ui_seconds": ui_seconds, "g2_runner": str(BASELINE_RUNNER),
        "formal_pass_count": 0, "status": "DIAGNOSTIC_NOT_FORMAL",
    }
    save(case / "adapter-manifest.json", manifest)
    import importlib.util
    spec = importlib.util.spec_from_file_location("s1_strict_startup_adapter", STRICT)
    strict = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(strict)
    original_dfs_install = strict.dfs_install_code
    strict.dfs_install_code = lambda: compose_dfs_install(original_dfs_install)
    original_configure = strict.configure_launcher
    def configure_with_gpu080_inputs(*args, **kwargs):
        return configure_gpu080_startup(original_configure(*args, **kwargs))
    strict.configure_launcher = configure_with_gpu080_inputs
    original_submit = strict.submit
    observed = {"inserted": False, "cleanup": {}}

    def submit(out, process, code, sequence, timeout=1200):
        if "strict_deadline=time.monotonic()+" in code and "strict_end_tick=word(0x26d6e2c)" in code:
            code = compose_observation(code, ui_seconds)
            observed["inserted"] = True
        if is_owner_snapshot_request(code):
            observed["snapshot_request_sequence"] = sequence
        result = original_submit(out, process, code, sequence, timeout)
        return result

    strict.submit = submit
    stop_cleanup = threading.Event()
    cleanup_thread = threading.Thread(
        target=_watch_owner_and_quit,
        args=(case, stop_cleanup, observed["cleanup"]),
        name=f"gpu080-cleanup-{case.name}", daemon=True)
    cleanup_thread.start()
    qemu = qemu
    plugin = pins["plugin"]
    disk = media["path"]
    out = case / "guest"
    sys.argv = [str(STRICT), "--out", _private_alias(out), "--qemu", _private_alias(qemu),
                "--qemu-sha256", qemu_sha256, "--enable-pcie", "--pcie-cfg-window",
                "--native-init-timeout", "600", "--dfs-trace-after", "3",
                "--observe-seconds", str(ui_seconds), "--observe-scan-ticks", "20000",
                # GPU080's TCG plugin contract requires argc == 0; keep it last
                # in the original explorer argv and pass it as an opaque pair.
                "--extra-arg=-drive",
                f"--extra-arg=file={_private_alias(disk)},format=raw,if=none,id=s1strict",
                "--extra-arg=-device",
                "--extra-arg=nvme,drive=s1strict,serial=s1-original-axi-24,bus=dw-pcie,addr=0,x-msi=on",
                "--extra-arg=-plugin", "--extra-arg=" + _private_alias(plugin)]
    try:
        strict.main()
    except SystemExit as exit_status:
        if exit_status.code not in (0, 1, 2):
            raise AdapterError(f"strict owner exited with unexpected status {exit_status.code}")
    finally:
        stop_cleanup.set()
        _join_cleanup_thread(cleanup_thread, observed["cleanup"])
        strict.submit = original_submit
        strict.configure_launcher = original_configure
    if not observed["inserted"]:
        raise AdapterError("strict owner did not reach its G2→UI observation seam")
    result = {"case_id": case.name, "adapter": ADAPTER_VERSION,
              "guest": str(out), "same_owner_ui_code_inserted": True,
              "qemu_profile": qemu_profile, "qemu": str(qemu),
              "qemu_sha256": qemu_sha256, "qemu_plugin": str(plugin),
              "snapshot_request_sequence": observed.get("snapshot_request_sequence"),
              "startup_input_preload": (out / "startup-input-preload.json").is_file(),
              "cleanup": observed["cleanup"],
              "status": "DIAGNOSTIC_RAW_CAPTURED",
              "owner_exit": {"quit_accepted": bool(observed["cleanup"].get("quit", {}).get("quit_accepted")),
                             "processes_gone": bool(observed["cleanup"].get("quit", {}).get("processes_gone")),
                             "qmp_acknowledged": observed["cleanup"].get("qmp_acknowledged", "unknown"),
                             "formal_exit_gate": False,
                             "owner_pids": observed["cleanup"].get("owner_pids")}}
    save(case / "adapter-result.json", result)
    return result


def adjudicate_dispatcher_requests(events: list[dict]) -> dict:
    """Classify dispatcher snapshots without inferring their upstream producer."""
    rows = []
    for event in events:
        snapshot = event.get("dispatcher_request")
        if not isinstance(snapshot, dict):
            continue
        try:
            raw = bytes.fromhex(snapshot["bytes"])
            address = snapshot["address"]
            registers = event.get("registers", {})
            if len(raw) != 112 or type(address) is not int:
                raise ValueError
            rows.append({"address": address, "bytes": raw,
                         "context": (int.from_bytes(raw[16:20], "little"),
                                     int.from_bytes(raw[20:24], "little")),
                         "command": int.from_bytes(raw[24:28], "little"),
                         "payload_word0": int.from_bytes(raw[32:36], "little"),
                         "lr": registers.get("lr")})
        except (KeyError, TypeError, ValueError):
            return {"verdict": "INCONCLUSIVE", "reason": "dispatcher_snapshot_invalid",
                    "producer": "unknown"}
    if len(rows) != 2:
        return {"verdict": "INCONCLUSIVE", "reason": "requires_exactly_two_dispatcher_snapshots",
                "producer": "unknown", "snapshots": len(rows)}
    first, second = rows[:2]
    same_address = first["address"] == second["address"]
    changed = first["bytes"] != second["bytes"]
    identity_changed = (first["command"], first["context"]) != (
        second["command"], second["context"])
    return {"verdict": ("SAME_BUFFER_REUSED_AND_REWRITTEN" if same_address and changed
                         and identity_changed else "INCONCLUSIVE"),
            "guest_address": first["address"] if same_address else None,
            "first": {key: first[key] for key in ("payload_word0", "command", "context", "lr")},
            "second": {key: second[key] for key in ("payload_word0", "command", "context", "lr")},
            "same_address": same_address, "snapshot_bytes_changed": changed,
            "transaction_identity_changed": identity_changed, "producer": "unknown"}


def adjudicate_request_cause(events: list[dict], startup_evidence: dict,
                              ui: dict, controller_log: str = "") -> dict:
    """Classify the observed second op29 without changing its strict verdict.

    The ordering checks deliberately use the existing controller log and DFS
    trace.  They do not infer an upstream producer from a return address and
    do not treat the adapter's UI gate as a request source.
    """
    dispatch = adjudicate_dispatcher_requests(events)
    entries = [event for event in events
               if event.get("kind") == "op29_function_entry"]
    returns = [event for event in events
               if event.get("kind") == "op29_dispatch_return"]
    prepares = [event for event in events
                if event.get("kind") == "op29_dispatch_prepare"]
    first_return = next((event for event in returns
                         if event.get("registers", {}).get("r0") == 0), None)
    second_return = next((event for event in returns
                          if event.get("registers", {}).get("r0") == 0xA007), None)
    first_prepare = prepares[0] if prepares else None
    second_prepare = prepares[1] if len(prepares) > 1 else None
    first_entry = entries[0] if entries else None
    second_entry = entries[1] if len(entries) > 1 else None

    def position(kind, needle):
        rows = [line for line in controller_log.splitlines() if needle in line]
        return rows[0] if rows else None

    first_dispatch_line = position("dispatch", "STOCK_DFS_TRACE 0x1c9e8 op29_dispatch_prepare")
    first_return_line = position("return", "STOCK_DFS_TRACE 0x1c9fc op29_dispatch_return 0x0")
    log_lines = controller_log.splitlines()
    dispatch_positions = [index for index, line in enumerate(log_lines)
                          if "STOCK_DFS_TRACE 0x1c9e8 op29_dispatch_prepare" in line]
    response_positions = [index for index, line in enumerate(log_lines)
                          if "PAIRED_RESPONSE" in line and "0x29" in line and "True" in line]
    dispatch_lines = [log_lines[index] for index in dispatch_positions]
    response_lines = [log_lines[index] for index in response_positions]
    first_response_line = response_lines[0] if response_lines else None
    second_dispatch_line = dispatch_lines[1] if len(dispatch_lines) > 1 else None
    second_response_line = response_lines[1] if len(response_lines) > 1 else None

    response_transactions = [event.get("transaction") for event in
                             startup_evidence.get("events", [])
                             if event.get("kind") == "response"]
    first_service_return_before_second = (
        bool(first_return and second_prepare)
        and events.index(first_return) < events.index(second_prepare))
    first_response_before_second_dispatch = bool(
        response_positions and len(dispatch_positions) > 1
        and response_positions[0] < dispatch_positions[1])
    strict_response_order = response_transactions[:2] == [1, 2]
    second_status = None
    if second_entry:
        second_status = (second_entry.get("service_record_before") or {}).get("status_before")
    second_r0 = ((second_return or {}).get("registers") or {}).get("r0")
    same_dispatcher = bool(
        first_entry and second_entry
        and first_entry.get("registers", {}).get("lr") == 0x1C9FC
        and second_entry.get("registers", {}).get("lr") == 0x1C9FC)
    service_status_path = (second_status == 5 and second_r0 == 0xA007)
    ui_blocked = (ui.get("status") == "UI_NOT_ADMITTED_G2_INCOMPLETE"
                  and ui.get("input_edges") == [])
    completion_observed = (first_service_return_before_second
                           and first_response_before_second_dispatch
                           and strict_response_order)
    if (dispatch.get("verdict") == "SAME_BUFFER_REUSED_AND_REWRITTEN"
            and same_dispatcher and service_status_path and completion_observed):
        classification = "GUEST_REENTRY_AFTER_COMPLETION_SERVICE_STATUS_5"
    else:
        classification = "INCONCLUSIVE_CAUSAL_CHAIN"
    return {
        "classification": classification,
        "second_request_upstream": "unknown",
        "same_buffer_reused_and_rewritten": dispatch.get("verdict") == "SAME_BUFFER_REUSED_AND_REWRITTEN",
        "same_original_dispatcher_reentered": same_dispatcher,
        "second_service_status_before": second_status,
        "second_op29_return": second_r0,
        "service_status_path": ("status_gt_2_returns_A007" if service_status_path else "unproven"),
        "completion_notification": {
            "first_op29_return_before_second_dispatch": first_service_return_before_second,
            "first_strict_response_before_second_dispatch": first_response_before_second_dispatch,
            "strict_response_transactions_in_order": strict_response_order,
            "observed": completion_observed,
        },
        "strict_ui_gate_triggered_second_request": False if ui_blocked else "unproven",
        "ui_gate_result": "blocked_before_input" if ui_blocked else "unproven",
        "observer_request_source": "not_observed",
        "evidence": {
            "dispatcher_snapshots": 2,
            "dispatcher_address": dispatch.get("guest_address"),
            "first_dispatch_log": bool(first_dispatch_line),
            "first_return_log": bool(first_return_line),
            "second_dispatch_log": bool(second_dispatch_line),
            "second_response_log": bool(second_response_line),
        },
    }

def replay_strict_rpc(rpc: dict) -> dict:
    """Replay the established ledger, including exact response transaction IDs."""
    import importlib.util
    path = require_file(HARNESS / "s1_boot_evidence.py",
                        "3ecceb4e755de73bbf1a55eb7f1442cd12dfdda031d4d03f115ee500c60076f5",
                        "strict ledger")
    spec = importlib.util.spec_from_file_location("gpu080_readonly_ledger", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    ledger = module.StartupEvidence()
    try:
        rows = rpc["transactions"]
        by_id = {row["id"]: row for row in rows}
        if len(by_id) != len(rows):
            raise ValueError("duplicate transaction")
        begun = set()
        for event in rpc["events"]:
            kind = event["kind"]
            if kind == "request":
                row = by_id[event["transaction"]]
                if row["id"] in begun:
                    raise ValueError("repeated request")
                identity = {key: row[key] for key in ("packet", "group", "command", "context")}
                if ledger.begin(**identity) != row["id"]:
                    raise ValueError("request identity/order mismatch")
                begun.add(row["id"])
            elif kind in ("response", "unmatched_response"):
                packet, group, command, context = event["identity"]
                ledger.respond(packet=packet, group=group, command=command,
                               context=context, status=event["status"])
                actual = ledger.events[-1]
                if (actual["kind"] != kind
                        or actual["transaction"] != event.get("transaction")):
                    raise ValueError("response transaction mismatch")
            elif kind != "unrelated_request":
                raise ValueError("unknown ledger event")
        if len(begun) != len(rows):
            raise ValueError("missing request")
        for actual, claimed in zip(ledger.transactions, rows):
            expected = dict(claimed)
            if expected.get("status") == ledger.PENDING:
                expected["status"] = None
            if actual != expected:
                raise ValueError("transaction status/identity mismatch")
        result = ledger.outcome(endpoint_hit=rpc["endpoint_hit"], guest_error=rpc.get("guest_error"))
        if any(result[key] != rpc.get(key) for key in ("outcome", "reason")):
            raise ValueError("claimed RPC outcome disagrees with replay")
        return result
    except (KeyError, TypeError, ValueError, IndexError) as error:
        raise AdapterError("rpc_pairing_or_schema_invalid: " + str(error)) from error


def adjudicate_g2(strict_result: dict, startup_evidence: dict) -> dict:
    """Bind the target G2 request separately from later guest follow-ups.

    The target transaction is the command-29 request carrying context (293,141).
    A later command-29 with a different context remains an observed follow-up;
    its service-busy result is preserved and keeps the overall G2 result
    incomplete.  No transaction is dropped or rewritten.
    """
    try:
        rpc = replay_strict_rpc(startup_evidence)
    except (AdapterError, TypeError, AttributeError) as error:
        return {"verdict": "INCOMPLETE", "reason": "rpc_pairing_or_schema_invalid",
                "detail": str(error)}
    if (not isinstance(rpc, dict) or not isinstance(strict_result, dict)
            or rpc.get("endpoint_hit") is not True
            or strict_result.get("outcome") != rpc.get("outcome")
            or strict_result.get("reason") != rpc.get("reason")
            or strict_result.get("last_sequence") is None):
        return {"verdict": "INCOMPLETE", "reason": "strict_closeout_unbound"}
    transactions = rpc.get("transactions")
    if not isinstance(transactions, list) or not transactions:
        return {"verdict": "INCOMPLETE", "reason": "strict_transactions_missing"}
    if any(not isinstance(row, dict) or type(row.get("status")) is not int
           for row in transactions):
        return {"verdict": "INCOMPLETE", "reason": "strict_status_unclassified"}

    target_context = (293, 141)
    target = [row for row in transactions
              if tuple(row.get("context", ())) == target_context
              and row.get("command") == 41]
    followups = [row for row in transactions if row not in target]
    if len(target) != 1:
        return {"verdict": "INCOMPLETE", "reason": "target_transaction_association_invalid",
                "transactions": len(transactions), "target_transactions": len(target)}
    target_row = target[0]
    target_result = {
        "context": list(target_context), "transaction": target_row["id"],
        "status": target_row["status"],
        "verdict": "PASS" if target_row["status"] == 0 else "INCOMPLETE",
    }
    followup_result = []
    for row in followups:
        item = {"transaction": row["id"], "context": list(row.get("context", ())),
                "command": row.get("command"), "status": row["status"]}
        if row["status"] == 0xA007:
            item["classification"] = "REAL_SERVICE_BUSY_FAILURE"
        else:
            item["classification"] = "OBSERVED_FOLLOWUP_STATUS"
        followup_result.append(item)
    association = {"target": target_result, "followups": followup_result,
                   "target_request_passed": target_row["status"] == 0,
                   "followup_service_busy": any(
                       item.get("classification") == "REAL_SERVICE_BUSY_FAILURE"
                       for item in followup_result)}
    if target_row["status"] != 0:
        return {"verdict": "INCOMPLETE", "reason": "target_transaction_nonzero_status",
                "transactions": len(transactions), "request_association": association}
    if followups:
        reason = ("followup_service_busy_failure" if association["followup_service_busy"]
                  else "followup_transaction_observed")
        return {"verdict": "INCOMPLETE", "reason": reason,
                "transactions": len(transactions), "request_association": association}
    if rpc.get("outcome") == "completed_success":
        return {"verdict": "INCOMPLETE", "reason": "full_storage_chain_not_adjudicated",
                "rpc_verdict": "completed_success", "transactions": len(transactions),
                "request_association": association}
    return {"verdict": "INCOMPLETE", "reason": rpc.get("reason") or "strict_outcome_not_success",
            "transactions": len(transactions), "request_association": association}


def adjudicate_saved_case(case: Path) -> dict:
    """Read-only diagnostic projection; never rewrites or admits historical cases."""
    case = Path(case).absolute()
    base = SCRATCH / "s1-baseline-gpu080"
    if (case.parent != base or not re.fullmatch(r"case-\d{3,}", case.name)
            or any(part.is_symlink() for part in (case, *case.parents))):
        raise AdapterError("adjudication requires a native non-symlinked GPU080 case")
    names = ("adapter-manifest.json", "adapter-cleanup.json", "guest/strict-result.json",
             "guest/startup-evidence.json", "guest/strict-paused-state.json",
             "guest/dfs-service-trace.json", "guest/gpu080-ui-adapter.json")
    values, hashes = {}, {}
    for name in names:
        path = case / name
        if any(part.is_symlink() for part in (path, *path.parents)):
            raise AdapterError("unsafe evidence path: " + name)
        raw = path.read_bytes()
        values[name] = json.loads(raw)
        hashes[name] = hashlib.sha256(raw).hexdigest()
    manifest = values["adapter-manifest.json"]
    strict = values["guest/strict-result.json"]
    rpc = values["guest/startup-evidence.json"]
    snapshot = values["guest/strict-paused-state.json"]
    cleanup = values["adapter-cleanup.json"]
    ui = values["guest/gpu080-ui-adapter.json"]
    bound = (manifest.get("case_id") == case.name == ui.get("case_id")
             and all(type(strict.get(key)) is int and strict[key] == snapshot.get(key)
                     for key in ("controller_pid", "qemu_pid"))
             and snapshot.get("rpc") == rpc
             and snapshot.get("status", {}).get("running") is False
             and cleanup.get("owner_pids", {}).get("controller") == strict.get("controller_pid")
             and cleanup.get("owner_pids", {}).get("qemu") == strict.get("qemu_pid"))
    g2 = adjudicate_g2(strict, rpc) if bound else {
        "verdict": "INCOMPLETE", "reason": "same_case_snapshot_owner_binding_missing"}
    owner = dict(cleanup.get("quit", {}), qmp_acknowledged=cleanup.get("qmp_acknowledged"))
    controller_log_path = case / "guest/controller.log"
    controller_log = controller_log_path.read_text(errors="replace") if controller_log_path.is_file() else ""
    request_cause = adjudicate_request_cause(
        values["guest/dfs-service-trace.json"].get("events", []),
        rpc, ui, controller_log)
    return {"scope": "read-only diagnostic necessary checks; not formal admission",
            "case_id": case.name, "verdict": "INCOMPLETE", "formal_pass_count": 0,
            "artifact_sha256": hashes, "snapshot_owner_bound": bound,
            "request_buffer": adjudicate_dispatcher_requests(
                values["guest/dfs-service-trace.json"].get("events", [])),
            "request_cause": request_cause,
            "g2": g2, "owner_exit": _adjudicate_exit(owner),
            "ui": {"status": ui.get("status"), "input_edges": ui.get("input_edges")}}


def negative_controls() -> dict:
    controls = {}
    try:
        validate_gpu080_inputs()
        controls["gpu080_pins"] = "accepted"
    except AdapterError as error:
        controls["gpu080_pins"] = str(error)
    controls["missing_g2"] = _adjudicate_case({"case_id": "case-001"},
                                               {"case_id": "case-001"}, require_g2=True)
    controls["cross_case_ui"] = _adjudicate_case(
        {"case_id": "case-002", "ui_state": {"case_id": "case-001"}},
        {"case_id": "case-002"}, require_g2=False)
    controls["missing_quit_ack"] = _adjudicate_exit(
        {"quit_accepted": True, "qmp_acknowledged": "unknown",
         "processes_gone": True, "owner_process_returncode": 0})
    controls["single_owner"] = "admit only when owner pid/controller pid/qemu pid are a proved parent chain"
    return controls


def _adjudicate_case(record: dict, manifest: dict, require_g2: bool) -> str:
    if record.get("case_id") != manifest.get("case_id"):
        return "INCONCLUSIVE:case_identity_mismatch"
    if record.get("ui_state", {}).get("case_id") not in (None, record.get("case_id")):
        return "INCONCLUSIVE:cross_case_ui_artifact"
    if require_g2 and record.get("strict_rpc") is None:
        return "INCONCLUSIVE:G2_missing_ui_not_admitted"
    return "INCONCLUSIVE:formal_fields_missing"


def _adjudicate_exit(exit_record: dict) -> str:
    if exit_record.get("quit_accepted") is not True:
        return "INCONCLUSIVE:qmp_quit_not_accepted"
    if exit_record.get("qmp_acknowledged") is not True:
        return "INCONCLUSIVE:qmp_quit_ack_missing"
    if exit_record.get("processes_gone") is not True:
        return "INCONCLUSIVE:owned_processes_not_gone"
    return "accepted"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-inputs", action="store_true")
    parser.add_argument("--negative", action="store_true")
    parser.add_argument("--run-case")
    parser.add_argument("--adjudicate-case", type=Path,
                        help="read-only necessary G2/identity/exit checks of a saved diagnostic")
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument("--seed-sha256", default=DEFAULT_SEED_SHA256)
    parser.add_argument("--ui-seconds", type=float, default=45.0)
    parser.add_argument("--qemu-profile", choices=("gpu080", "g2"), default="gpu080")
    args = parser.parse_args(argv)
    try:
        if args.adjudicate_case:
            if args.run_case or args.negative or args.check_inputs:
                parser.error("--adjudicate-case cannot be combined with other modes")
            result = adjudicate_saved_case(args.adjudicate_case)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 2  # This necessary-check diagnostic is deliberately not an admission path.
        if args.negative:
            print(json.dumps(negative_controls(), indent=2, ensure_ascii=False))
            return 0
        pins = validate_gpu080_inputs()
        if args.check_inputs:
            print(json.dumps({"adapter": ADAPTER_VERSION, "gpu080": pins}, indent=2,
                             ensure_ascii=False, default=str))
            return 0
        if not args.run_case:
            parser.error("--run-case is required unless --check-inputs or --negative is used")
        result = run_case((SCRATCH / "s1-baseline-gpu080" / args.run_case).resolve(),
                          args.seed, args.seed_sha256, args.ui_seconds, args.qemu_profile)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (AdapterError, OSError, ValueError, TypeError) as error:
        print(f"GPU080 strict adapter refused: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
