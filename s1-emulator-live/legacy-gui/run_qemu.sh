#!/bin/sh
# Run one owned QEMU process, retaining its Linux PID for failure cleanup.
set -eu
pid_file=$1
shift
printf '%s\n' "$$" > "$pid_file"
exec "$@"
