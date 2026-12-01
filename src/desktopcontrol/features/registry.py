"""The list of features the app shows.

To add a feature: create ``features/<name>/`` with a ``FEATURE`` object, then
import it here and append it to ``FEATURES``. Nothing else in the shell changes.
"""

from __future__ import annotations

from ..shared.ui.feature import Feature
from .monitor import FEATURE as MONITOR

# Order here does not matter; the sidebar sorts by Feature.order.
FEATURES: list[Feature] = [
    MONITOR,
]
