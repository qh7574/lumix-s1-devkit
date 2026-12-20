"""s1_doctor.py - sub-second preflight for the S1 QEMU research harness.

Checks (all read-only):
  * QEMU binary exists, runs, and reports a version
  * -M help contains s1-linux and s5-rtos
  * the s1-nand device really instantiates on s1-linux (S1_NAND=1)
  * the research source tree is patched (s5-rtos.c / meson.build)
  * the NAND image (if configured) has the expected size and a known page 0
  * optional tooling (arm-none-eabi-objdump)

    S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm \
        python3 _scratch/qemu_harness/s1_doctor.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QEMU = os.environ.get('S1_QEMU', str(ROOT / 's1-emulator/bin/qemu-system-arm'))
SRC = Path(os.environ.get('S1_QEMU_SRC', str(ROOT / 's1-emulator/qemu-src')))
NAND_SIZE = 65536 * 2112
RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append((name, ok, detail))
    print('%-34s %s  %s' % (name, 'PASS' if ok else 'FAIL', detail))


def run(cmd, env=None, timeout=10):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                          env={**os.environ, **(env or {})})


def main():
    q = Path(QEMU)
    check('qemu binary exists', q.is_file(), str(q))
    if q.is_file():
        try:
            v = run([str(q), '-version']).stdout.splitlines()[0]
            check('qemu runs', True, v.strip())
        except Exception as exc:
            check('qemu runs', False, repr(exc))
            return finish()
        try:
            help_txt = run([str(q), '-M', 'help']).stdout
            for m in ('s1-linux', 's5-rtos'):
                check('machine %s' % m, m in help_txt)
        except Exception as exc:
            check('-M help', False, repr(exc))
        # device instantiation: boot paused and look for the model banner
        try:
            tbl = ROOT / '_scratch/qemu-rtos/nand/doctor'
            tbl.mkdir(parents=True, exist_ok=True)
            p = subprocess.Popen(
                [str(q), '-M', 's1-linux', '-cpu', 'cortex-a7', '-m', '32M',
                 '-S', '-display', 'none', '-monitor', 'none', '-nodefaults',
                 '-no-user-config', '-serial', 'none'],
                stdout=subprocess.DEVNULL,
                stderr=(tbl / 'stderr.log').open('wb'),
                env={**os.environ, 'S1_NAND': '1', 'S1_NAND_MB': '1'})
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            err = (tbl / 'stderr.log').read_text(errors='replace')
            check('s1-nand instantiates', 'model at 0x70021000' in err)
        except Exception as exc:
            check('s1-nand instantiates', False, repr(exc))

    # source tree patched
    s5 = SRC / 'hw' / 'arm' / 's5-rtos.c'
    meson = SRC / 'hw' / 'arm' / 'meson.build'
    check('s5-rtos.c patched', s5.is_file() and 'qdev_new("s1-nand")' in
          s5.read_text(errors='replace'))
    check('meson has s1_nand.c', meson.is_file() and
          "files('s1_nand.c')" in meson.read_text(errors='replace'))
    check('s1_nand.c installed', (SRC / 'hw' / 'arm' / 's1_nand.c').is_file())

    # NAND image
    img = os.environ.get('S1_NAND_IMAGE') or \
        str(ROOT / '_scratch/qemu-rtos/nand/s1-nand.bin')
    ip = Path(img)
    if ip.is_file():
        size = ip.stat().st_size
        head = ip.open('rb').read(2112)
        check('nand image size', size == NAND_SIZE, '%d bytes' % size)
        l1 = (ROOT / '_scratch/s1_plain/00_loader1.bin').read_bytes()
        page0 = head[0:512] + head[534:1046] + head[1060:1572] + \
            head[1586:2098]
        check('nand page0 == loader1', page0 == l1[:2048])
        check('nand spare0 marker', head[512] in (0xc9, 0xff),
              '0x%02x' % head[512])
    else:
        check('nand image present', False, str(ip) + ' (optional)')

    # tools
    try:
        r = run(['arm-none-eabi-objdump', '--version'])
        check('arm-none-eabi-objdump', r.returncode == 0)
    except Exception:
        check('arm-none-eabi-objdump', False, 'optional')
    return finish()


def finish():
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print('\n%d/%d checks passed' % (passed, total))
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
