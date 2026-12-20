#!/usr/bin/env python3
"""Real ARM MMIO regression for S1 NAND byte-offset wraparound.

A constant non-FF 1 MiB backing makes an invalid high-row alias visible.
Expected streams use unbounded host arithmetic and bytewise backing bounds,
including the existing model's q1..q3 final-spare-byte mask. Model-only test:
no claim about physical NAND ECC, timing, endurance or hardware plane rules.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / '_scratch'))
sys.path.insert(0, str(HERE.parent))
from qarm import QemuArm  # noqa: E402
import s1nand_program_test as nand  # noqa: E402

FLASH_SIZE = 1 << 20
PAGE_SIZE = 2112
QUARTER = 520
QOFF = (0, 534, 1060, 1586)
ROWS = (0, 495, 496, 497, 2033602, 2033603, 0xffffff)
RESULT = 0x00110000
DONE_ADDR = RESULT + 0x10000
DONE_VALUE = 0x424e4453
CASES = (('boot0-outside', 0, 0x100000, False),
         ('boot1-inside-default', 1, 0x264000, False),
         ('boot1-outside-force', 1, 0x100000, True))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1 << 20), b''):
            digest.update(data)
    return digest.hexdigest()


def expected_page(row: int) -> bytes:
    """A 0x3C fixture ends exactly at byte 1048576; it never wraps."""
    result = bytearray()
    for quarter, offset in enumerate(QOFF):
        start = row * PAGE_SIZE + offset
        count = max(0, min(QUARTER, FLASH_SIZE - start))
        data = bytearray(b'\x3c' * count + b'\xff' * (QUARTER - count))
        if quarter != 0:
            data[519] = 0xff
        result.extend(data)
    return bytes(result)


def build_stub() -> bytes:
    assembler = nand.Asm()
    nand.load_imm(assembler, 9, 0x70021000)
    assembler.word(nand.add_imm(3, 9, 0x1c))
    assembler.word(nand.add_imm(6, 9, 0x12))
    assembler.word(nand.add_imm(7, 9, 0x40))
    nand.load_imm(assembler, 10, RESULT)
    for index, row in enumerate(ROWS):
        nand.read_page(assembler, row, RESULT + index * 0x1000, f'bounds_{row}')
    nand.load_imm(assembler, 0, DONE_VALUE)
    nand.load_imm(assembler, 11, DONE_ADDR)
    assembler.word(nand.ins_str(0, 11, 0))
    assembler.word(0xeafffffe)
    return assembler.bytes()


def clear_env() -> None:
    for name in list(os.environ):
        if name.startswith('S1_'):
            del os.environ[name]


def run_case(qemu: Path, out: Path, case: tuple, image: Path,
             vector: Path, seconds: float) -> dict:
    label, boot, pc, force = case
    directory = out / label
    directory.mkdir(exist_ok=False)
    stub = build_stub()
    stub_path = directory / 'guest-stub.bin'
    stub_path.write_bytes(stub)
    before_image = sha(image)
    before_stub = sha(stub_path)
    record = {'label': label, 'boot': boot, 'force_physical_rows': force,
              'stub_address': hex(pc), 'guest_stub_sha256': before_stub,
              'run_dir': str(directory), 'checks': {}, 'rows': {}}
    clear_env()
    os.environ.update({'S1_NAND': '1', 'S1_NAND_MB': '1',
                       'S1_NAND_BOOT': str(boot), 'S1_NAND_IMAGE': str(image),
                       'S1_NAND_TRACE': '1', 'S1_NAND_DUMP': '16'})
    if force:
        os.environ['S1_NAND_FORCE_PHYSICAL_ROWS'] = '1'
    record['s1_environment'] = {k: v for k, v in os.environ.items() if k.startswith('S1_')}
    try:
        with QemuArm(str(qemu), directory, machine='s5-rtos', ram='64M',
                     cpu='cortex-a7', smp=1,
                     loads=[(vector, 0), (stub_path, pc)]) as vm:
            nand.park_other_cpus(vm, pc, stub)
            for register in range(16):
                vm.write_reg(register, 0)
            vm.write_reg('cpsr', 0x1d3)
            vm.write_reg('sp', 0x200000)
            vm.write_reg('pc', pc)
            record['qemu_pid'] = vm.proc.pid
            vm.resume()
            time.sleep(seconds)
            if not vm.pause():
                raise RuntimeError('private VM failed to pause')
            final_pc = vm.read_reg('pc')
            marker = vm.read_mem(DONE_ADDR, 4)
            reads = {row: vm.read_mem(RESULT + i * 0x1000, QUARTER * 4)
                     for i, row in enumerate(ROWS)}
            dump = directory / 'flash-pmemsave.bin'
            nand.pmemsave(vm, dump)
        record['qemu_exitcode'] = vm.proc.wait(timeout=5)
        record['guest_final_pc'] = final_pc
        (directory / 'completion.bin').write_bytes(marker)
        for row, actual in reads.items():
            expected = expected_page(row)
            (directory / f'guest-row-{row}.bin').write_bytes(actual)
            (directory / f'expected-row-{row}.bin').write_bytes(expected)
            record['rows'][str(row)] = {
                'mathematical_byte_offset': row * PAGE_SIZE,
                'uint32_byte_offset': (row * PAGE_SIZE) & 0xffffffff,
                'expected_non_ff_bytes': sum(b != 255 for b in expected),
                'actual_non_ff_bytes': sum(b != 255 for b in actual),
                'mismatch_count': sum(a != b for a, b in zip(actual, expected)) + abs(len(actual) - len(expected)),
                'quarter_checks': [actual[q * QUARTER:(q + 1) * QUARTER] ==
                                   expected[q * QUARTER:(q + 1) * QUARTER] for q in range(4)]}
        record['checks'] = {
            'guest_completed': marker == struct.pack('<I', DONE_VALUE),
            'guest_park_pc': final_pc == pc + len(stub) - 4,
            'all_rows_and_quarters': all(all(r['quarter_checks']) for r in record['rows'].values()),
            'backing_unchanged': sha(dump) == before_image,
            'input_and_stub_unchanged': sha(image) == before_image and sha(stub_path) == before_stub}
        record['ok'] = all(record['checks'].values())
    except Exception as error:
        record['ok'] = False
        record['error'] = f'{type(error).__name__}: {error}'
    finally:
        clear_env()
    (directory / 'result.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seconds', type=float, default=1.5)
    args = parser.parse_args()
    qemu = args.qemu.resolve()
    out = args.out.resolve()
    vector = ROOT / '_scratch/s1_plain/02_loader3.bin'
    if not qemu.is_file() or not vector.is_file():
        parser.error('QEMU binary and existing vector fixture must exist')
    if args.seconds <= 0:
        parser.error('--seconds must be positive')
    if out.exists():
        parser.error(f'refusing to overwrite existing output: {out}')
    # Literal checks guard this test's hand-derived byte-boundary expectations.
    assert expected_page(497) == b'\xff' * 2080
    assert expected_page(496)[:520] == b'\x3c' * 520
    assert expected_page(496)[520:1040] == b'\x3c' * 490 + b'\xff' * 30
    out.mkdir(parents=True, exist_ok=False)
    image = out / 'fixture-input.bin'
    image.write_bytes(b'\x3c' * FLASH_SIZE)
    inputs = [qemu, vector, HERE, HERE.parent / 's1nand_program_test.py', ROOT / '_scratch/qarm.py', image]
    before = {str(p): sha(p) for p in inputs}
    runs = [run_case(qemu, out, case, image, vector, args.seconds) for case in CASES]
    after = {str(p): sha(p) for p in inputs}
    report = {'schema': 's1nand-read-bounds/v1',
              'scope': 'ARM guest MMIO of current model; not physical NAND or hardware protocol proof',
              'qemu': str(qemu), 'input_hashes_before': before, 'input_hashes_after': after,
              'inputs_unchanged': before == after, 'rows': list(ROWS), 'runs': runs,
              'same_guest_stub': len({r['guest_stub_sha256'] for r in runs}) == 1,
              'command': [sys.executable, str(HERE)] + sys.argv[1:]}
    report['ok'] = before == after and report['same_guest_stub'] and all(r['ok'] for r in runs)
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for run in runs:
        print(run['label'], 'PASS' if run['ok'] else 'FAIL',
              {row: result['mismatch_count'] for row, result in run['rows'].items()}, run.get('error', ''))
    print('REPORT:', out / 'report.json')
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
