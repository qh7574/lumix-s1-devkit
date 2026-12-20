#!/bin/bash
# Build the S1 research QEMU inside WSL/Linux.
#
#   bash s1-emulator/scripts/build.sh
#
# Re-running is safe: patches are idempotent and an existing build tree is
# reused.  Pass "reconfigure" as $1 to force a fresh configure.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SRC=${S1_QEMU_SRC:-$ROOT/s1-emulator/qemu-src}
PREFIX=${S1_QEMU_PREFIX:-/root/s1/qemu-install}
UP=${S1_UPSTREAM_QEMU:-$ROOT/_scratch/upstream/s5-emulator/qemu}
HARNESS=${S1_HARNESS_DIR:-$ROOT/_scratch/qemu_harness}
JOBS=$(nproc)

echo "== SP804 S5 extensions =="
python3 "$UP/apply_qemu_patches.py" "$SRC"

echo "== S1 research patches + machine models =="
python3 "$HARNESS/patch_qemu.py" "$SRC" --upstream "$UP"

cd "$SRC"
if [ ! -f build/build.ninja ] || [ "${1:-}" = "reconfigure" ]; then
    echo "== configure =="
    ./configure \
        --target-list=arm-softmmu \
        --prefix="$PREFIX" \
        --without-default-features \
        --disable-werror \
        --disable-docs \
        --disable-tools \
        --disable-guest-agent \
        --disable-slirp \
        --disable-vhost-user \
        --disable-tcg-interpreter
fi

echo "== compile (-j$JOBS) =="
ninja -C build -j"$JOBS"

echo "== install =="
ninja -C build install

"$PREFIX/bin/qemu-system-arm" -version
echo "== machines =="
"$PREFIX/bin/qemu-system-arm" -M help | grep -E 's1-linux|s5-rtos|s5-linux' || true
