"""Build small custom ARM diagnostics using the existing WSL ARM toolchain."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

if __package__:
    from .backend import SOURCE_ROOT, DEFAULT_DISTRO, to_wsl_path
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.s1_qemu_gui.backend import SOURCE_ROOT, DEFAULT_DISTRO, to_wsl_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--distro', default=DEFAULT_DISTRO)
    parser.add_argument('--demo', choices=('all', 'marker', 'frame'), default='all')
    args = parser.parse_args()
    cases = [('marker', 's1_qemu_diagnostic.S', 'diagnostic', 'diagnostic', 0xc, 0x53315145),
             ('frame', 's1_qemu_frame_demo.S', 'frame-demo', 'firmware', 0x60, 0x53314642)]
    for kind, name, folder, stem, park, marker in cases:
        if args.demo not in ('all', kind):
            continue
        source = SOURCE_ROOT / 'tools' / name
        out = SOURCE_ROOT / '_scratch/s1-qemu-gui' / folder
        out.mkdir(parents=True, exist_ok=True)
        obj, elf, binary = (out / (stem + suffix) for suffix in ('.o', '.elf', '.bin'))
        def run(tool, *arguments):
            subprocess.run(['wsl.exe', '-d', args.distro, '-u', 'root', '--exec', '/usr/bin/arm-none-eabi-' + tool, *arguments], check=True)
        run('as', '-march=armv7-a', '-o', to_wsl_path(obj), to_wsl_path(source))
        run('ld', '-Ttext=0', '-e', '_start', '-o', to_wsl_path(elf), to_wsl_path(obj))
        run('objcopy', '-O', 'binary', to_wsl_path(elf), to_wsl_path(binary))
        data = binary.read_bytes()
        expected_size = 24 if kind == 'marker' else 108
        if len(data) != expected_size:
            raise RuntimeError('unexpected diagnostic layout; inspect source/toolchain')
        manifest = {'entry': 0, 'park_pc': park, 'marker_address': 0x70028000,
                    'marker_value': marker, 'bytes': len(data),
                    'sha256': hashlib.sha256(data).hexdigest(), 'source': str(source),
                    'camera_boot_or_display_ABI': False}
        if kind == 'frame':
            manifest['framebuffer'] = {'address': 0x01000000, 'width': 320, 'height': 180,
                                       'stride': 640, 'pixel_format': 'RGB565LE'}
        (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + chr(10), encoding='utf-8')
        print(str(binary))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
