"""Monitor Control page: layout card, info card and picture controls."""

from __future__ import annotations

from gi.repository import Adw, Gtk

from ....shared.ui.async_ import background
from ..backend import ddc, wlr
from ..core.outputs import Output
from .info_panel import InfoPanel
from .layout_canvas import LayoutCanvas, MIN_LAYOUT_W
from .picture_controls import PictureControls


class MonitorControlPage(Gtk.Box):
    """Scrollable page: display-layout card (wide clamp) + info card +
    picture controls.

    Not an Adw.PreferencesPage: its internal clamp is fixed at 600 px and
    has no public knob, too narrow for the layout. AdwClamp per card lets
    the layout use up to 1100 px while info rows keep the readable width.
    """

    def __init__(self) -> None:
        """Build the three cards, then fetch monitor data once."""
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        outer_scroll = Gtk.ScrolledWindow(vexpand=True)
        outer_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.append(outer_scroll)

        inner = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=18,
            margin_top=12,
            margin_bottom=24,
            margin_start=24,
            margin_end=24,
        )
        outer_scroll.set_child(inner)

        self._canvas = LayoutCanvas()

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_propagate_natural_width(True)
        scrolled.set_propagate_natural_height(True)
        # Hard floor: the card must not collapse to the canvas's small
        # fitted width; the clamp above caps growth at 1400 px.
        scrolled.set_min_content_width(int(MIN_LAYOUT_W))
        # Tall enough that width is the binding fit constraint for a
        # ~4.5:1 desktop bbox (1440 px virtual height + padding).
        scrolled.set_min_content_height(360)
        scrolled.set_child(self._canvas)

        group = Adw.PreferencesGroup(
            title="Display Layout",
            description="Monitor arrangement from wlr-randr. "
            "Click a monitor to inspect it. Ctrl+scroll to zoom.",
        )

        controls = Gtk.Box(spacing=6)
        for icon, tip, handler in (
            ("zoom-out-symbolic", "Zoom out", self._canvas.zoom_out),
            ("zoom-in-symbolic", "Zoom in", self._canvas.zoom_in),
            ("zoom-fit-best-symbolic", "Fit to window", self._canvas.zoom_fit),
        ):
            btn = Gtk.Button(icon_name=icon, tooltip_text=tip)
            btn.set_valign(Gtk.Align.CENTER)
            btn.connect("clicked", handler)
            controls.append(btn)
        group.set_header_suffix(controls)

        group.add(scrolled)
        layout_clamp = Adw.Clamp(maximum_size=1400, tightening_threshold=0)
        layout_clamp.set_child(group)
        inner.append(layout_clamp)

        self._info = InfoPanel()
        inner.append(self._info)

        self._pictures = PictureControls()
        inner.append(self._pictures)

        self._canvas.connect("output-selected", self._on_output_selected)
        wlr.fetch_outputs_async(self._on_outputs)
        background(ddc.find_displays, self._pictures.set_displays)

    def _on_outputs(self, outputs: list[Output], error: str | None) -> None:
        """Async fetch result: feed the canvas or show the error."""
        if error:
            self._canvas.set_error(error)
        else:
            self._canvas.set_outputs(outputs)

    def _on_output_selected(self, _canvas, output: Output) -> None:
        """Fill the info panel and point the picture controls at the
        selected output."""
        self._info.set_output(output)
        self._pictures.select(output.name)
