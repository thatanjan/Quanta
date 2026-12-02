"""Static "Monitor Information" card, filled from one selected output."""

from __future__ import annotations

import math

from gi.repository import Adw, Gtk, Pango

from ....shared.core.util import aspect_ratio
from ..backend.wlr import read_edid
from ..core.outputs import Output
from .layout_canvas import MIN_LAYOUT_W

_INFO_ROWS = (
    ("connection", "Connection"),
    ("manufacturer", "Manufacturer"),
    ("model", "Model"),
    ("resolution", "Resolution"),
    ("refresh", "Refresh Rate"),
    ("scale", "Scale"),
    ("transform", "Transform"),
    ("panel", "Panel Size"),
    ("adaptive_sync", "Adaptive Sync"),
    ("hdr", "HDR"),
)


class InfoPanel(Gtk.Box):
    """Two equal columns of Adw.ActionRow, filled from one Output."""

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        # connector -> parsed EDID (or None); sysfs is read once per connector.
        self._edid_cache: dict[str, dict | None] = {}
        # Header and columns share one clamp so they align with the layout card.
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        # Clamp sizes its child by natural width: match the layout card's floor.
        body.set_size_request(int(MIN_LAYOUT_W), -1)

        title = Gtk.Label(label="Monitor Information", xalign=0)
        title.add_css_class("heading")
        title.add_css_class("h4")
        desc = Gtk.Label(xalign=0)
        desc.set_label(
            "Static panel details from wlr-randr and EDID (not changeable via DDC)."
        )
        desc.set_wrap(True)
        desc.add_css_class("body")
        desc.add_css_class("dimmed")
        body.append(title)
        body.append(desc)

        # AdwPreferencesGroup columns-maximum needs libadwaita 1.8; we are
        # on 1.10 typelib without it, so split rows into two plain groups.
        half = (len(_INFO_ROWS) + 1) // 2
        columns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        columns.set_homogeneous(True)
        self._rows: dict[str, tuple[Adw.ActionRow, Gtk.Label]] = {}
        for chunk in (_INFO_ROWS[:half], _INFO_ROWS[half:]):
            col_group = Adw.PreferencesGroup()
            for key, title in chunk:
                row = Adw.ActionRow(title=title)
                row.set_activatable(False)
                value = Gtk.Label(label="—")
                value.set_ellipsize(Pango.EllipsizeMode.END)
                value.set_max_width_chars(22)
                value.set_valign(Gtk.Align.CENTER)
                row.add_suffix(value)
                self._rows[key] = (row, value)
                col_group.add(row)
            columns.append(col_group)
        body.append(columns)
        clamp = Adw.Clamp(maximum_size=1400, tightening_threshold=0)
        clamp.set_child(body)
        self.append(clamp)

    def set_output(self, output: Output) -> None:
        """Fill every row from the selected output (EDID cached per
        connector)."""
        self._set_row("connection", output.name)
        self._set_row("manufacturer", output.make or "—")
        self._set_row("model", output.model or "—")

        cur = output.current
        self._set_row("resolution", f"{cur.width}×{cur.height}")
        self._set_row("refresh", f"{cur.refresh:.2f} Hz")
        self._set_row("scale", f"{output.scale:g}×")
        self._set_row("transform", output.transform)

        if output.physical_size:
            pw, ph = output.physical_size
            diag = math.hypot(pw, ph) / 25.4
            self._set_row(
                "panel",
                f'{pw}×{ph} mm · {diag:.1f}" · {aspect_ratio(cur.width, cur.height)}',
            )
        else:
            self._set_row("panel", "Unknown", dim=True)

        if output.adaptive_sync is None:
            self._set_row("adaptive_sync", "Unavailable", dim=True)
        else:
            self._set_row("adaptive_sync", "On" if output.adaptive_sync else "Off")

        if output.name not in self._edid_cache:
            self._edid_cache[output.name] = read_edid(output.name)
        edid = self._edid_cache[output.name]
        if edid is None:
            self._set_row("hdr", "Unknown", dim=True)
        else:
            self._set_row("hdr", ", ".join(edid["hdr"]) if edid["hdr"] else "None")

    def _set_row(self, key: str, value: str, dim: bool = False) -> None:
        """Update an info row's value; dim it when unavailable."""
        _row, label = self._rows[key]
        label.set_text(value)
        if dim:
            label.add_css_class("dim-label")
        else:
            label.remove_css_class("dim-label")
