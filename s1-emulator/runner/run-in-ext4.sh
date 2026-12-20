#!/bin/bash
# Legacy absolute paths are private aliases. Run trusted commands only.
set -euo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
if (( EUID != 0 || $# == 0 )); then
    echo "Usage: sudo bash tools/s1_baseline/run-in-ext4.sh [--as-user] COMMAND [ARG...]" >&2
    exit 2
fi
root=$(cd -- "$(dirname -- "$0")/../.." && pwd -P)
[[ "$root" == /home/qh7574/projects/S1 && -d "$root/.git" ]]
[[ $(stat -f -c %T "$root") == ext2/ext3 ]]
# Clean the inherited Windows PATH and host-specific Python, Git and WSL overrides.
exec env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LANG=C.UTF-8 \
    WSL_DISTRO_NAME="${WSL_DISTRO_NAME:-}" GIT_OPTIONAL_LOCKS=0 \
    PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    unshare --mount --propagation private bash --noprofile --norc -euc '
    root=$1
    shift
    cd /
    mount -t tmpfs -o mode=755,size=2m,nodev,nosuid tmpfs /mnt
    mount -t tmpfs -o mode=700,size=16m,nodev,nosuid tmpfs /root
    if [[ -d /usr/lib/wsl/drivers ]]; then
        mount -t tmpfs -o ro,nodev,nosuid,size=1m tmpfs /usr/lib/wsl/drivers
    fi
    alias_root=/mnt/e/Project/S1
    mkdir -p "$alias_root" /root/s1
    mount --bind "$root" "$alias_root"
    if [[ -d "$root/_scratch/wsl-local/legacy" ]]; then
        mount --bind "$root/_scratch/wsl-local/legacy" /root/s1
    fi
    if [[ "$1" == --as-user ]]; then
        shift
        (( $# > 0 )) || set -- /bin/bash --noprofile --norc
        cd "$root"
        exec setpriv --reuid=qh7574 --regid=qh7574 --init-groups \
            env HOME=/home/qh7574 USER=qh7574 LOGNAME=qh7574 \
            PATH=/home/qh7574/.local/bin:"$PATH" "$@"
    fi
    cd "$alias_root"
    test . -ef "$root"
    git config --global --add safe.directory "$alias_root"
    git config --global --add safe.directory "$root"
    exec "$@"
' s1 "$root" "$@"
