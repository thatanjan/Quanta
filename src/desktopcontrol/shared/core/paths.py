"""Locate data files shipped with the app."""

from __future__ import annotations

import sys
from pathlib import Path


def data_dir() -> Path:
    """Return the directory holding data files.

    In a source checkout this is ``<repo>/data``; when installed via pip it
    falls back to ``<prefix>/share/desktop-control``.
    """
    # shared/core/paths.py sits at <repo>/src/desktopcontrol/shared/core/paths.py,
    # so the repo root is four parents up.
    source_data = Path(__file__).resolve().parents[4] / "data"
    if source_data.is_dir():
        return source_data

    installed = Path(sys.prefix) / "share" / "desktop-control"
    if installed.is_dir():
        return installed

    raise FileNotFoundError("Could not locate the desktop-control data directory")
