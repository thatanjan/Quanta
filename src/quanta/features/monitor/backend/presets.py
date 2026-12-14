"""Gamma and color presets parsed from `ddcutil capabilities`, cached.

Capabilities are static per monitor, so the slow dump runs only on the
first selection of each display; later clicks reuse the cache.
"""

from __future__ import annotations

import re

from .ddc import capabilities

# Capabilities lines: "Feature: 14 (...)" starts a block, then either a
# "descriptor:" byte list (gamma) or "NN: label" value rows (color).
_FEATURE_RE = re.compile(r"^\s*Feature:\s*(\S+)")
_DESCRIPTOR_RE = re.compile(r"descriptor:\s*((?:[0-9A-Fa-f]{2}\s*)+)")
_PRESET_VALUE_RE = re.compile(r"^\s+([0-9A-Fa-f]{2}):\s+(.+?)\s*$")

# display number -> parsed (gamma, color) presets, kept for the process lifetime.
_cache: dict[int, tuple[list[int], list[tuple[int, str]]]] = {}


def get(display: int) -> tuple[list[int], list[tuple[int, str]]]:
    """Gamma + color presets for a display, parsed once and cached.

    An empty dump is not cached (it may be a canceled call), so a retry
    still re-fetches.
    """
    cached = _cache.get(display)
    if cached is not None:
        return cached
    caps = capabilities(display)
    result = (_gamma_presets(caps), _color_presets(caps))
    if caps:
        _cache[display] = result
    return result


def _gamma_presets(caps: str) -> list[int]:
    """Gamma preset SL bytes from a capabilities dump, in listed order.

    Read from the feature 72 descriptor. Empty list when absent.
    """
    in_gamma = False
    for line in caps.splitlines():
        m = _FEATURE_RE.match(line)
        if m:
            in_gamma = m.group(1).upper() == "72"
            continue
        if in_gamma:
            d = _DESCRIPTOR_RE.search(line)
            if d:
                return [int(t, 16) for t in d.group(1).split()]
    return []


def _color_presets(caps: str) -> list[tuple[int, str]]:
    """Color preset (SL byte, label) pairs from a capabilities dump,
    minus the "user" entries. Empty list when absent."""
    in_feature = False
    result: list[tuple[int, str]] = []
    for line in caps.splitlines():
        m = _FEATURE_RE.match(line)
        if m:
            in_feature = m.group(1).upper() == "14"
            continue
        if not in_feature:
            continue
        v = _PRESET_VALUE_RE.match(line)
        if v:
            label = v.group(2).strip()
            if "user" not in label.lower():
                result.append((int(v.group(1), 16), label))
    return result
