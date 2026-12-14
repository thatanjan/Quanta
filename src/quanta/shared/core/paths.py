"""Locate data files shipped with the app."""

from __future__ import annotations

import sys
from pathlib import Path


def data_dir() -> Path:
    """Return the directory holding data files.

    The assets live inside the package (``quanta/data``), so this works for
    source checkouts and wheel installs alike. Package-manager installs that
    place icons under ``<prefix>/share/quanta`` are still supported.
    """
    # shared/core/paths.py sits at <repo>/src/quanta/shared/core/paths.py,
    # so the package directory is three parents up.
    package_data = Path(__file__).resolve().parents[2] / "data"
    if package_data.is_dir():
        return package_data

    installed = Path(sys.prefix) / "share" / "quanta"
    if installed.is_dir():
        return installed

    raise FileNotFoundError("Could not locate the quanta data directory")
