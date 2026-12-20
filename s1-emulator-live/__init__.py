"""Cross-platform local web controller for the live S1 firmware VM."""
from pathlib import Path
import sys

_LIVE_DIR = str(Path(__file__).resolve().parent)
if _LIVE_DIR not in sys.path:
    sys.path.insert(0, _LIVE_DIR)

from session import LiveSession, SessionState

__all__ = ["LiveSession", "SessionState"]
