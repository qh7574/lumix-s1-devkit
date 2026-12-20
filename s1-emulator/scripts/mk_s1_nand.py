#!/usr/bin/env python3
"""Synthesize a physical S1 NAND image from the official UPD container.

This is the S1 equivalent of Luminol's qemu/mk_flash_from_upd.py.  It builds
the *layout* from the UPD table (0x2EC, 0x5C-byte entries: 2048-byte-aligned
flash offset, size, encryption class), which matches the Venus Engine
constants:

    loader1  off 0x00000000  (page 0)
    loader2  off 0x00001000  (page 2)
    loader3  off 0x0000A800  (page 21)
    program  off 0x00080000  (page 256, same as S5 PROGRAM_PAGE)
    postboot1/storage off 0x01240000 (block 146, same as S5 RES base)

**Payload provenance (verified 2026-12-01).**  The UPD is an encrypted delivery
package: every ``enc=3`` payload has byte entropy ~7.98 (e.g. loader1 begins
74 0b b5 94), and every ``enc=2`` payload is a blank placeholder (all 0x00 or
all 0xff: history / fileinfo / ninsho_db / avchd_info / wifi_info / menu_save,
plus ``storage`` with size 0).  So the plaintext content is taken from the
decrypted partition set in ``_scratch/s1_plain/`` (loader1 there begins
11 00 00 ea, an ARM branch); the UPD only fixes where each blob lands.

Output: 65536 pages x 2112 B, 4 x (512 data + 8 spare) like the S5 image.
Spare bytes default to 0xff; --oob s5 writes the Venus-Engine markers
(boot 0xC9, program 0x59, resource 0xDD) for experiments.

    python3 _scratch/qemu_harness/mk_s1_nand.py \
        _scratch/S1___V25_ALL_PATCHED.bin /tmp/s1-nand.bin --oob s5
"""
import argparse
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PARTS = ROOT / '_scratch/s1_plain'
TABLE_BASE, ENTRY, DATA_BASE = 0x2EC, 0x5C, 0x200
PAGE_DATA, PAGE_PHYS, PAGES = 2048, 2112, 65536


def parse_upd(path):
    raw = path.read_bytes()
    rows = []
    first_payload = struct.unpack_from('<I', raw, TABLE_BASE + 0x0C)[0] + DATA_BASE
    for i in range((first_payload - TABLE_BASE) // ENTRY):
        o = TABLE_BASE + i * ENTRY
        name = raw[o:o + 12].split(b'\x00')[0].decode('ascii', 'replace')
        if not name or not all(32 <= ord(c) < 127 for c in name):
            break
        rel, size, unk, enc = struct.unpack_from('<IIII', raw, o + 0x0C)
        rows.append({'idx': i, 'name': name, 'off': rel + DATA_BASE,
                     'size': size, 'flash': unk, 'enc': enc})
    return raw, rows


def find_part(idx, name):
    for p in PARTS.glob('%02d_*.bin' % idx):
        if p.stat().st_size and p.name.startswith('%02d_' % idx):
            return p
    return None


BLOCK0_SPARE, BLOCK_SPARE = 22, 14


def encode_page(data2k, spare0, spare_n=None):
    """Same physical packing as Luminol's S5 builder: 512+22, 3x(512+14)."""
    if len(data2k) < PAGE_DATA:
        data2k = data2k + b'\xff' * (PAGE_DATA - len(data2k))
    out = bytearray(b'\xff' * PAGE_PHYS)
    pos = 0
    out[pos:pos + 512] = data2k[0:512]
    pos += 512
    sp0 = (spare0 + b'\xff' * BLOCK0_SPARE)[:BLOCK0_SPARE]
    out[pos:pos + BLOCK0_SPARE] = sp0
    pos += BLOCK0_SPARE
    for q in range(1, 4):
        out[pos:pos + 512] = data2k[q * 512:(q + 1) * 512]
        pos += 512
        spn = (spare_n + b'\xff' * BLOCK_SPARE)[:BLOCK_SPARE] if spare_n else \
            b'\xff' * BLOCK_SPARE
        out[pos:pos + BLOCK_SPARE] = spn
        pos += BLOCK_SPARE
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('upd')
    ap.add_argument('out')
    ap.add_argument('--oob', choices=('none', 's5', 's5all', 's5style'),
                    default='none',
                    help='s5style = Luminol S5 zero-dump spare convention '
                         '(C9 FF 40 00 00 02 for loader1, C9 FF 92 00 FF 02 '
                         'for loader2/3, 59 FF 00 00 for program)')
    ap.add_argument('--boot-chain', action='store_true',
                    help='stamp the loader chain descriptor discovered from '
                         'loader1: spare[0]=0xC9, spare[2..3]=next stage page')
    ap.add_argument('--limit-pages', type=int, default=None)
    args = ap.parse_args()

    raw, rows = parse_upd(Path(args.upd))
    img = bytearray(b'\xff' * (PAGES * PAGE_PHYS))
    placed = []
    first = {}
    for r in rows:
        if r['size'] == 0:
            print('skip %-12s size=0 (blank placeholder, nothing to place)'
                  % r['name'])
            continue
        part = find_part(r['idx'], r['name'])
        if not part:
            print('MISS %-12s idx=%d size=%d' % (r['name'], r['idx'], r['size']))
            continue
        data = part.read_bytes()
        if data[:8] == raw[r['off']:r['off'] + 8]:
            print('WARN %-12s plaintext file equals the UPD ciphertext bytes; '
                  'check the provenance of _scratch/s1_plain/' % r['name'])
        if len(data) != r['size']:
            print('note %-12s file=%d table=%d' % (r['name'], len(data), r['size']))
        page0 = r['flash'] // PAGE_DATA
        assert page0 * PAGE_DATA == r['flash'], 'unaligned flash offset'
        pages = (len(data) + PAGE_DATA - 1) // PAGE_DATA
        for n in range(pages):
            chunk = data[n * PAGE_DATA:(n + 1) * PAGE_DATA]
            spare = b'\xff'
            spare_n = None
            boot = r['name'] in ('loader1', 'loader2', 'loader3')
            if args.oob == 's5style' and boot:
                spare = (bytes([0xC9, 0xFF, 0x40, 0x00, 0x00, 0x02])
                         if r['name'] == 'loader1'
                         else bytes([0xC9, 0xFF, 0x92, 0x00, 0xFF, 0x02]))
            elif args.oob == 's5style' and r['name'] == 'program':
                spare = bytes([0x59, 0xFF, 0x00, 0x00])
            elif args.oob in ('s5', 's5all') and boot:
                spare = b'\xc9'
            elif args.oob in ('s5', 's5all') and r['name'] == 'program':
                spare = b'\x59'
            elif args.oob in ('s5', 's5all') and r['flash'] >= 0x01240000:
                spare = b'\xdd'
            if args.oob == 's5all' and boot:
                spare_n = b'\xc9'
            img[(page0 + n) * PAGE_PHYS:(page0 + n + 1) * PAGE_PHYS] = \
                encode_page(chunk, spare, spare_n)
        placed.append((r['name'], r['flash'], pages))
        first[r['name']] = (page0, pages)
        print('%-12s enc=%d flash=0x%08x page=%5d pages=%5d file=%d'
              % (r['name'], r['enc'], r['flash'], page0, pages, len(data)))
    blanks = [r['name'] for r in rows if r['enc'] == 2]
    if blanks:
        print('enc=2 blank placeholders in the package (image keeps 0xff): %s'
              % ', '.join(blanks))
    if args.boot_chain:
        chain = [('loader1', 'loader2'), ('loader2', 'loader3'),
                 ('loader3', 'program')]
        for src, dst in chain:
            if src not in first or dst not in first:
                print('BOOTCHAIN missing %s -> %s' % (src, dst))
                continue
            p0, n = first[src]
            nxt = first[dst][0]
            for k in range(n):
                base = (p0 + k) * PAGE_PHYS
                img[base + 512] = 0xc9
                img[base + 514:base + 516] = struct.pack('<H', nxt)
            print('boot-chain %-8s page %d..%d -> next page %d'
                  % (src, p0, p0 + n - 1, nxt))
    if args.limit_pages:        img = img[:args.limit_pages * PAGE_PHYS]
    Path(args.out).write_bytes(img)
    print('wrote %s (%d bytes, %d pages) oob=%s'
          % (args.out, len(img), len(img) // PAGE_PHYS, args.oob))
    print('crc32=%08x' % (zlib.crc32(img) & 0xffffffff))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
