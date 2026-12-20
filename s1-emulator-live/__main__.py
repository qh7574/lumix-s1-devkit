from pathlib import Path
import sys

_LIVE_DIR = str(Path(__file__).resolve().parent)
if _LIVE_DIR not in sys.path:
    sys.path.insert(0, _LIVE_DIR)

from server import main

if __name__ == "__main__":
    raise SystemExit(main())
