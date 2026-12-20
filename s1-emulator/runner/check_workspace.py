"""Verify local S1 dependencies without running a guest or opening a Windows mount."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ALIAS = Path("/mnt/e/Project/S1")
D = "_scratch/boot-baseline-20261212-task294-command05-v20"
O = "_scratch/boot-baseline-20261212-g3-task294-command05-v20"


def local(name):
    # Strip the archive namespace lexically, BEFORE any filesystem access.
    path = Path(name)
    if path.is_absolute():
        path = path.relative_to(ALIAS)
    if ".." in path.parts or "\\" in name or ":" in name:
        raise ValueError(f"nonlocal path: {name}")
    target = ROOT / path
    if target.resolve(strict=True) != target or target.stat().st_dev != ROOT.stat().st_dev:
        raise ValueError(f"linked or nonlocal input: {name}")
    return target


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pinned(path, expected):
    raw = local(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"v20 control changed: {path}")
    return json.loads(raw)


def verify(isolated):
    if isolated:
        if ROOT != ALIAS or not ROOT.samefile("/home/qh7574/projects/S1"):
            raise ValueError("expected private project mount")
        if set(Path("/mnt").iterdir()) != {Path("/mnt/e")} or "WSL_INTEROP" in os.environ:
            raise ValueError("host mounts or Windows interop exposed")
        if not Path("/root/s1").samefile(local("_scratch/wsl-local/legacy")):
            raise ValueError("legacy resources not local")
        if any(p.startswith("/mnt/") for p in os.get_exec_path()):
            raise ValueError("unexpected PATH")
    manifest = pinned(O + "/baseline-manifest.json",
                      "2fc4fc319311a42499de727d9443265d23a7ac5d071b00f6946570eff546ac26")
    freeze = pinned(D + "/source-freeze.json",
                    "adb0cc6326bfd07802d024bec15903234bb1b7a20e3fb23fa4844935eeed29ce")
    receipt = pinned(D + "/recovery-receipt.json",
                     "6339086e55759d4ae90286e3f398759441d51184b67d000a69184f5659077949")
    inputs = dict(manifest["expected_inputs"])
    for name in ("plan", "original_launcher", "seed"):
        row = manifest[name]
        if inputs.setdefault(row["path"], row["sha256"]) != row["sha256"]:
            raise ValueError(name)
    dfs = "_scratch/pcie-axi-repair-20261205-01/strict-original-17-init52/stock-dfs.elf"
    inputs[str(ALIAS / dfs)] = receipt["external_inputs"][dfs]
    checked = {}
    for pins, count in ((inputs, 923), (freeze["source_sha256"], 514),
                        (receipt["external_inputs"], 45)):
        if len(pins) != count:
            raise ValueError("unexpected v20 membership")
        for name, expected in pins.items():
            path = local(name)
            if path not in checked:
                checked[path] = digest(path)
            if checked[path] != expected:
                raise ValueError(f"v20 SHA mismatch: {name}")
    qemu = local(manifest["configuration"]["argv_normalized"][0])
    if qemu not in checked:
        raise ValueError("unpinned emulator")
    machines = subprocess.check_output([qemu, "-machine", "help"], text=True)
    if not any(line.startswith("s1-rtos ") for line in machines.splitlines()):
        raise ValueError("missing s1-rtos machine")
    print(f"v20 OK: 923 inputs, 514 sources, 45 archive-external files, "
          f"{len(checked)} distinct local files, s1-rtos available, isolated={isolated}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--isolated", action="store_true")
    verify(parser.parse_args().isolated)
