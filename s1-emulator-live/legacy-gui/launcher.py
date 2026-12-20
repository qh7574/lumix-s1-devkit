#!/usr/bin/env python3
"""Windows-friendly direct launcher for the S1 QEMU host GUI.

Run from the repository root:

    py tools/s1_qemu_gui/launcher.py

The launcher changes no working files and does not start QEMU until the user
presses the GUI start button.  For module execution use
``python -m tools.s1_qemu_gui``.
"""
from __future__ import annotations

import sys
from pathlib import Path

# A direct script has no package parent on sys.path; add the repository root,
# then import the package normally.  No third-party dependency is required.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.s1_qemu_gui.gui import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
