"""Shared pure formatting helpers (no I/O, no GTK)."""

from __future__ import annotations

import math


def aspect_ratio(w: int, h: int) -> str:
    """Aspect ratio string for a w x h mode, e.g. "16:9" or "2.37:1"."""
    # gcd is 0 only for a 0x0 mode; the `or 1` avoids dividing by zero.
    g = math.gcd(w, h) or 1
    aw, ah = w // g, h // g
    if aw > 21 or ah > 12:  # odd mode: fall back to decimal
        return f"{w / h:.2f}:1"
    return f"{aw}:{ah}"
