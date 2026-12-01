"""The contract every feature module fulfils to appear in the app."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from gi.repository import Gtk


@dataclass(frozen=True)
class Feature:
    """One sidebar entry plus the page it opens.

    id:         unique key; also the view-stack page name.
    title:      label shown in the sidebar.
    icon:       icon name shown in the sidebar.
    order:      sidebar position, lower first.
    build_page: called once at window creation; returns the page widget.
    """

    id: str
    title: str
    icon: str
    order: int
    build_page: Callable[[], Gtk.Widget]
