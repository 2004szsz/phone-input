from __future__ import annotations

import os
import sys
from pathlib import Path


def _resource_root() -> Path:
    """Bundled read-only assets (web/) live here when frozen."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def _runtime_root() -> Path:
    """Writable runtime dir (next to exe, or project root in dev)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _data_root() -> Path:
    """App data dir — keeps received images off the desktop / next to the exe."""
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if base:
        return Path(base) / "PhoneInput"
    return _runtime_root() / ".phoneinput"


PROJECT_ROOT = _runtime_root()
RESOURCE_ROOT = _resource_root()
DATA_ROOT = _data_root()
RECEIVED_DIR = DATA_ROOT / "received"
WEB_DIR = RESOURCE_ROOT / "web"

HOST = "0.0.0.0"
PORT = 8765
MAX_IMAGE_BYTES = 2 * 1024 * 1024
HISTORY_LIMIT = 200
