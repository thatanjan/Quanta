"""Shared pure helpers: data-file lookup and small formatting functions."""

from __future__ import annotations

import math
import sys
from pathlib import Path


def data_dir() -> Path:
    """Return the directory holding data files.

    In a source checkout this is ``<repo>/data``; when installed via pip it
    falls back to ``<prefix>/share/desktop-control``.
    """
    # core/util.py sits at <repo>/src/desktopcontrol/core/util.py, so the
    # repo root is three parents up.
    source_data = Path(__file__).resolve().parents[3] / "data"
    if source_data.is_dir():
        return source_data

    installed = Path(sys.prefix) / "share" / "desktop-control"
    if installed.is_dir():
        return installed

    raise FileNotFoundError("Could not locate the desktop-control data directory")


def aspect_ratio(w: int, h: int) -> str:
    """Aspect ratio string for a w x h mode, e.g. "16:9" or "2.37:1"."""
    # gcd is 0 only for a 0x0 mode; the `or 1` avoids dividing by zero.
    g = math.gcd(w, h) or 1
    aw, ah = w // g, h // g
    if aw > 21 or ah > 12:  # odd mode: fall back to decimal
        return f"{w / h:.2f}:1"
    return f"{aw}:{ah}"
