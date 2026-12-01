"""DDC/CI picture controls: sliders plus gamma/color preset dropdowns."""

from __future__ import annotations

from gi.repository import Adw, GLib, Gtk

from ....shared.ui.async_ import background
from ..backend import ddc, presets
from .layout_canvas import MIN_LAYOUT_W


class PictureControls(Gtk.Box):
    """Header + one Adw.PreferencesGroup of DDC controls. Values and
    capabilities are read from a selected monitor off the main loop."""

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        # Header and group share one clamp so they align with the layout card.
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        # Clamp sizes its child by natural width: match the layout card's floor.
        body.set_size_request(int(MIN_LAYOUT_W), -1)

        self._displays: dict[str, int] | None = None
        self._selected_connector: str | None = None
        self._ddc_display: int | None = None
        # Bumped on every selection; async results tagged with an older
        # generation are dropped, so a slow read never fills the wrong monitor.
        self._ddc_generation = 0
        # True while code sets slider/dropdown values, so their change
        # handlers do not echo the value back to the monitor.
        self._ddc_loading = False
        self._ddc_timers: dict[str, int] = {}
        self._ddc_rows: dict[str, Adw.ActionRow] = {}
        self._ddc_adjs: dict[str, Gtk.Adjustment] = {}

        title = Gtk.Label(label="Picture Controls", xalign=0)
        title.add_css_class("heading")
        title.add_css_class("h4")
        body.append(title)

        self._picture_group = Adw.PreferencesGroup(
            description="Detecting monitors with ddcutil…"
        )
        for feat in ddc.FEATURES:
            row = Adw.ActionRow(title=feat.label)
            row.set_activatable(False)
            row.set_sensitive(False)
            # Range is set from the monitor's own max value once read.
            adj = Gtk.Adjustment(
                lower=0, upper=100, step_increment=1, page_increment=10
            )
            scale = Gtk.Scale(
                orientation=Gtk.Orientation.HORIZONTAL, adjustment=adj, draw_value=False
            )
            scale.set_size_request(260, -1)
            scale.set_valign(Gtk.Align.CENTER)
            spin = Gtk.SpinButton(adjustment=adj, digits=0)
            spin.set_valign(Gtk.Align.CENTER)
            box = Gtk.Box(spacing=12)
            box.append(scale)
            box.append(spin)
            row.add_suffix(box)
            adj.connect("value-changed", self._on_ddc_changed, feat)
            self._ddc_rows[feat.code] = row
            self._ddc_adjs[feat.code] = adj
            self._picture_group.add(row)

        self._gamma_values: list[int] = []
        self._gamma_row = Adw.ComboRow(title="Gamma")
        self._gamma_row.set_model(Gtk.StringList())
        self._gamma_row.set_sensitive(False)
        self._gamma_row.connect("notify::selected", self._on_gamma_selected)
        self._picture_group.add(self._gamma_row)

        self._color_values: list[tuple[int, str]] = []
        self._color_row = Adw.ComboRow(title="Color Temperature")
        self._color_row.set_model(Gtk.StringList())
        self._color_row.set_sensitive(False)
        self._color_row.connect("notify::selected", self._on_color_selected)
        self._picture_group.add(self._color_row)

        body.append(self._picture_group)
        clamp = Adw.Clamp(maximum_size=1400, tightening_threshold=0)
        clamp.set_child(body)
        self.append(clamp)

    def set_displays(self, displays: dict[str, int]) -> None:
        """Store the connector→display map; (re)load the selection."""
        self._displays = displays
        if self._selected_connector is not None:
            self.select(self._selected_connector)
        else:
            self._picture_group.set_description("Select a monitor in the layout above.")

    def select(self, connector: str) -> None:
        """Point the controls at one connector and read its values."""
        self._selected_connector = connector
        self._ddc_generation += 1
        generation = self._ddc_generation
        for timer in self._ddc_timers.values():
            GLib.source_remove(timer)
        self._ddc_timers.clear()
        self._ddc_display = None
        for row in self._ddc_rows.values():
            row.set_sensitive(False)
        self._gamma_row.set_sensitive(False)
        self._color_row.set_sensitive(False)
        if self._displays is None:
            self._picture_group.set_description("Detecting monitors with ddcutil…")
            return
        display = self._displays.get(connector)
        if display is None:
            self._picture_group.set_description(
                f"No DDC/CI display found for {connector}."
            )
            return
        self._ddc_display = display
        self._picture_group.set_description(f"DDC/CI display {display} ({connector}).")
        # Kill any straggler from the previous monitor (e.g. a hung
        # capabilities dump) so it cannot block these reads.
        ddc.cancel()

        def work() -> dict[str, tuple[int, int] | None]:
            """Worker thread: read (current, max) for every slider feature."""
            return {f.code: ddc.get_value(display, f.code) for f in ddc.FEATURES}

        background(work, lambda values: self._on_ddc_values(generation, values))

    def _on_ddc_values(
        self, generation: int, values: dict[str, tuple[int, int] | None]
    ) -> None:
        """Apply (current, max) read from the monitor; ignore stale results.

        Sliders are ready now; the slow capabilities dump (gamma/color
        presets) runs afterwards so it never delays them.
        """
        if generation != self._ddc_generation:
            return
        for code, reading in values.items():
            row = self._ddc_rows[code]
            if reading is None:
                row.set_sensitive(False)
                continue
            current, maximum = reading
            adj = self._ddc_adjs[code]
            self._ddc_loading = True
            adj.set_upper(maximum)
            adj.set_value(current)
            self._ddc_loading = False
            row.set_sensitive(True)

        display = self._ddc_display
        if display is None:
            return

        def read_presets() -> tuple:
            """Worker thread: current gamma/color values plus cached presets."""
            gamma_cur = ddc.get_gamma(display)
            color_cur = ddc.get_color_preset(display)
            gamma_presets, color_presets = presets.get(display)
            return (gamma_cur, color_cur, gamma_presets, color_presets)

        background(read_presets, lambda r: self._on_presets(generation, *r))

    def _on_presets(
        self,
        generation: int,
        gamma_cur: int | None,
        color_cur: int | None,
        gamma_presets: list[int],
        color_presets: list[tuple[int, str]],
    ) -> None:
        """Hand the single capabilities read's presets to the dropdowns."""
        if generation != self._ddc_generation:
            return
        self._on_gamma_values(generation, gamma_presets, gamma_cur)
        self._on_color_values(generation, color_presets, color_cur)

    def _on_gamma_values(
        self, generation: int, presets: list[int], current: int | None
    ) -> None:
        """Fill the gamma dropdown with the monitor's presets 1..N and
        select the current one. Disabled when presets or value are missing."""
        if generation != self._ddc_generation:
            return
        if not presets or current is None or current not in presets:
            self._gamma_row.set_sensitive(False)
            return
        self._gamma_values = presets
        model = Gtk.StringList()
        for i in range(len(presets)):
            model.append(str(i + 1))
        self._ddc_loading = True
        self._gamma_row.set_model(model)
        self._gamma_row.set_selected(presets.index(current))
        self._ddc_loading = False
        self._gamma_row.set_sensitive(True)

    def _on_gamma_selected(self, row: Adw.ComboRow, _pspec) -> None:
        """Dropdown choice changed: write the preset SL byte (debounced)."""
        if self._ddc_loading or self._ddc_display is None:
            return
        index = row.get_selected()
        if index >= len(self._gamma_values):
            return
        old = self._ddc_timers.pop(ddc.GAMMA_CODE, None)
        if old is not None:
            GLib.source_remove(old)
        self._ddc_timers[ddc.GAMMA_CODE] = GLib.timeout_add(
            300, self._apply_ddc, ddc.GAMMA_CODE, self._gamma_values[index]
        )

    def _on_color_values(
        self, generation: int, presets: list[tuple[int, str]], current: int | None
    ) -> None:
        """Fill the color-temperature dropdown with the monitor's presets
        (minus "user" entries) and select the current one. Disabled when
        presets or the current value are missing."""
        if generation != self._ddc_generation:
            return
        codes = [code for code, _label in presets]
        if not presets or current is None or current not in codes:
            self._color_row.set_sensitive(False)
            return
        self._color_values = presets
        model = Gtk.StringList()
        for _code, label in presets:
            model.append(label)
        self._ddc_loading = True
        self._color_row.set_model(model)
        self._color_row.set_selected(codes.index(current))
        self._ddc_loading = False
        self._color_row.set_sensitive(True)

    def _on_color_selected(self, row: Adw.ComboRow, _pspec) -> None:
        """Dropdown choice changed: write the preset SL byte (debounced)."""
        if self._ddc_loading or self._ddc_display is None:
            return
        index = row.get_selected()
        if index >= len(self._color_values):
            return
        old = self._ddc_timers.pop(ddc.COLOR_PRESET_CODE, None)
        if old is not None:
            GLib.source_remove(old)
        self._ddc_timers[ddc.COLOR_PRESET_CODE] = GLib.timeout_add(
            300, self._apply_ddc, ddc.COLOR_PRESET_CODE, self._color_values[index][0]
        )

    def _on_ddc_changed(self, adj: Gtk.Adjustment, feat: ddc.Feature) -> None:
        """Slider or spin changed: debounce, then write to the monitor."""
        if self._ddc_loading or self._ddc_display is None:
            return
        old = self._ddc_timers.pop(feat.code, None)
        if old is not None:
            GLib.source_remove(old)
        value = int(round(adj.get_value()))
        self._ddc_timers[feat.code] = GLib.timeout_add(
            300, self._apply_ddc, feat.code, value
        )

    def _apply_ddc(self, code: str, value: int) -> bool:
        """Debounce timer fired: write one VCP value off the main loop."""
        self._ddc_timers.pop(code, None)
        display = self._ddc_display
        if display is None:
            return GLib.SOURCE_REMOVE
        background(
            lambda: ddc.set_value(display, code, value),
            lambda ok: self._on_ddc_written(code, ok),
        )
        return GLib.SOURCE_REMOVE

    def _on_ddc_written(self, code: str, ok: bool) -> None:
        """Report a failed write in the section description."""
        if not ok:
            names = {f.code: f.label for f in ddc.FEATURES}
            names[ddc.GAMMA_CODE] = "Gamma"
            names[ddc.COLOR_PRESET_CODE] = "Color Temperature"
            self._picture_group.set_description(
                f"Writing {names.get(code, code)} failed (ddcutil setvcp)."
            )
