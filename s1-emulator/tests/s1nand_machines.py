"""s1nand_machines.py - the s1-nand device answers READ ID / READ PAGE on
both S1 machines (s1-linux and s5-rtos).

Each machine starts paused (-S) with S1_NAND=1; a tiny ARM stub is loaded
into its RAM over the gdbstub and runs the same register sequence as the
vendor driver (READ ID, READ STATUS, READ PAGE 0).

    S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm \\
        python3 _scratch/qemu_harness/s1nand_machines.py
"""
import os
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path("_scratch").resolve()))
import rtos_patchboot as RP
import s1nand_test as T
from qarm import QemuArm

SPARE = T.SPARE
OUT = Path(os.environ.get('S1_NAND_MACHINES_OUT', '_scratch/qemu-rtos/nand/machines'))


def run_guest(machine, ram, base, result):
    out = OUT / machine
    out.mkdir(parents=True, exist_ok=True)
    # buf must leave room for the four 520-byte quarter buffers that the stub
    # drains at buf+0x1000 .. buf+0x1C00 (the result page stays clear at +0)
    stub = T.build_stub(result=result, buf=result + 0x1000)
    with QemuArm(RP.QEMU, out, machine=machine, ram=ram,
                 cpu="cortex-a7", smp=1) as emu:
        emu.write_mem(base, stub)
        reply = emu.rsp.req('qfThreadInfo')
        while reply.startswith('m'):
            reply = emu.rsp.req('qsThreadInfo')
        assert reply == 'l'
        cpus = emu.qmp.cmd('query-cpus-fast')
        assert len(cpus) == (4 if machine == 's5-rtos' else 1)
        # s5-rtos requires four CPUs even though QemuArm(smp=1) omits -smp.
        # This synthetic controller test has one owner: park other test CPUs
        # at the stub's native final loop, before any CPU is resumed.
        park = base + len(stub) - 4
        assert stub[-4:] == bytes.fromhex('feffffea')
        for cpu in range(1, len(cpus)):
            emu.select_thread(cpu)
            emu.write_reg('cpsr', 0x1D3)
            emu.write_reg('pc', park)
        emu.select_thread(0)
        for i in range(16):
            emu.write_reg(i, 0)
        emu.write_reg("cpsr", 0x1D3)      # SVC, IRQ+FIQ masked
        emu.write_reg("sp", base + 0x00F00000 if machine == "s1-linux"
                      else 0x00200000)
        emu.write_reg("pc", base)
        emu.resume()
        time.sleep(0.6)
        emu.pause()
        core_pcs = []
        for cpu in range(len(cpus)):
            emu.select_thread(cpu)
            core_pcs.append(emu.read_reg('pc'))
        emu.select_thread(0)
        res = emu.read_mem(result, 0x28)
    log = (out / "qemu-stderr.log").read_text(errors="replace")
    id_count = log.count('READ ID -> 0x98 0xaa')
    (out / 'cpu-isolation.txt').write_text(
        'cpus=%d park=%08x pcs=%s read_id_count=%d' %
        (len(cpus), park, ','.join('%08x' % pc for pc in core_pcs), id_count))
    id_word, status, err, d0, d1, d2, d3, sp0, sp1 = struct.unpack(
        "<9I", res[:36])
    data16 = b"".join(struct.pack("<I", x) for x in (d0, d1, d2, d3))
    spare = struct.pack("<II", sp0, sp1)
    ok = ((id_word & 0xFF) == 0x98 and ((id_word >> 8) & 0xFF) == 0xAA and
          (status & 0xFF) == 0xC0 and (err & 0xFFFF) == 0 and
          data16 == bytes(range(16)) and spare == SPARE and
          id_count == 1 and all(pc == park for pc in core_pcs) and
          "READ PAGE page=0 col=0 quarter=0" in log)
    print("%-9s id=%02x %02x status=%02x data=%s spare=%s cpus=%d read_ids=%d parked=%s  %s"
          % (machine, id_word & 0xFF, (id_word >> 8) & 0xFF, status & 0xFF,
             data16[:8].hex(), spare.hex(), len(cpus), id_count,
             all(pc == park for pc in core_pcs), "PASS" if ok else "FAIL"))
    return ok


def main():
    out = OUT
    out.mkdir(parents=True, exist_ok=True)
    flash = out / "test-flash.bin"
    T.make_flash(flash)
    os.environ["S1_NAND"] = "1"
    os.environ["S1_NAND_MB"] = "1"
    os.environ["S1_NAND_ID"] = "98aa"
    os.environ["S1_NAND_IMAGE"] = str(flash.resolve())
    os.environ.pop("S1_NAND_ALLOW_WRITE", None)
    # result + 0x1000 sits clear of both the ~0x2d0-byte stub and the quarter
    # buffers the stub writes at buf+0x1000 .. buf+0x1C00
    ok = run_guest("s1-linux", "32M", 0x82000000, 0x82101000)
    ok &= run_guest("s5-rtos", "64M", 0x00100000, 0x00101000)
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
