"""Monitor Control feature: display layout, info, and DDC/CI picture controls.

Layers inside this package: core (pure) -> backend (system calls) -> ui (GTK).
``FEATURE`` is the single entry point the registry reads.
"""

from ...shared.ui.feature import Feature
from .ui.page import MonitorControlPage

FEATURE = Feature(
    id="monitor",
    title="Monitor Control",
    icon="video-display-symbolic",
    order=10,
    build_page=MonitorControlPage,
)
