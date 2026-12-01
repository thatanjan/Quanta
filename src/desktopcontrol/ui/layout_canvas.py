"""The display-layout canvas: draw outputs as selectable rectangles."""

from __future__ import annotations

import math

import gi

from ..backend import wlr

gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GObject, Gtk, Pango, PangoCairo  # noqa: E402

_PAD = 28.0
# Screen-px gap between monitor rectangles (not scaled by zoom).
_GAP = 8.0
_MIN_ZOOM = 0.02
_MAX_ZOOM = 2.0
# AdwClamp only caps, never stretches: the canvas must request a wide
# natural size itself, else the card shrinks to fit the (small) layout.
MIN_LAYOUT_W = 1360.0


def _rgba(cr, r, g, b, a=1.0):
    """Set the cairo source color with alpha."""
    cr.set_source_rgba(r, g, b, a)
    return None


class LayoutCanvas(Gtk.DrawingArea):
    """Draws enabled outputs as rectangles, positioned and sized like the
    real desktop. Zoom is a px-per-screen-px factor; fit computes it from
    the allocation. Clicking a rectangle selects it (emits
    "output-selected" with the wlr.Output)."""

    __gsignals__ = {
        "output-selected": (
            GObject.SignalFlags.RUN_FIRST,
            None,
            (GObject.TYPE_PYOBJECT,),
        ),
    }

    def __init__(self) -> None:
        """Set up drawing state, the Ctrl+scroll zoom controller and the
        click-to-select gesture."""
        super().__init__()
        self._outputs: list[wlr.Output] = []
        self._zoom = 0.12
        self._needs_fit = True
        self._error: str | None = None
        self._content_w = 900.0
        self._content_h = 200.0
        self._selected: wlr.Output | None = None
        self._hit_rects: list[tuple[wlr.Output, float, float, float, float]] = []
        self._user_zoomed = False  # manual zoom disables auto-refit on resize
        # Canvas width at the last auto-fit; a resize past 2 px triggers a refit.
        self._fit_width = 0.0
        self.set_draw_func(self._draw)

        ctrl = Gtk.EventControllerScroll.new(
            Gtk.EventControllerScrollFlags.VERTICAL,
        )
        ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        ctrl.connect("scroll", self._on_scroll)
        self.add_controller(ctrl)

        click = Gtk.GestureClick.new()
        click.connect("pressed", self._on_click)
        self.add_controller(click)

    # --- public API -----------------------------------------------------

    def set_outputs(self, outputs: list[wlr.Output]) -> None:
        """Replace the outputs to draw, re-fit, select the leftmost one
        and emit "output-selected"."""
        self._outputs = [o for o in outputs if o.enabled and o.current]
        self._error = None
        self._needs_fit = True
        # Default selection: leftmost (topmost on tie), like reading order.
        self._selected = min(
            self._outputs,
            key=lambda o: (o.position[0], o.position[1]),
            default=None,
        )
        self._recalc()
        if self._selected is not None:
            self.emit("output-selected", self._selected)

    def select(self, output: wlr.Output) -> None:
        """Select an output (no-op if already selected) and emit the signal."""
        if output is self._selected:
            return
        self._selected = output
        self.queue_draw()
        self.emit("output-selected", output)

    def set_error(self, message: str) -> None:
        """Clear outputs and show a plain-text error message instead."""
        self._outputs = []
        self._error = message
        self._recalc()

    def zoom_in(self, *_a) -> None:
        """Scale the layout up by 25%."""
        self._set_zoom(self._zoom * 1.25)

    def zoom_out(self, *_a) -> None:
        """Scale the layout down by 25%."""
        self._set_zoom(self._zoom / 1.25)

    def zoom_fit(self, *_a) -> None:
        """Recompute the zoom so the whole layout fits the allocation."""
        self._user_zoomed = False
        self._needs_fit = True
        self.queue_draw()

    # --- internals ------------------------------------------------------

    def _set_zoom(self, zoom: float, user: bool = True) -> None:
        """Apply a zoom factor clamped to [_MIN_ZOOM, _MAX_ZOOM]."""
        self._zoom = min(_MAX_ZOOM, max(_MIN_ZOOM, zoom))
        self._user_zoomed = user
        self._recalc()

    def _bbox(self) -> tuple[float, float, float, float] | None:
        """Bounding box (minx, miny, w, h) in screen px, transform-aware."""
        if not self._outputs:
            return None
        rects = []
        for o in self._outputs:
            x, y = o.position
            w, h = o.current.width, o.current.height
            if o.transform in (
                "90",
                "270",
                "left",
                "right",
                "flipped-90",
                "flipped-270",
            ):
                w, h = h, w
            rects.append((x, y, w, h))
        minx = min(r[0] for r in rects)
        miny = min(r[1] for r in rects)
        maxx = max(r[0] + r[2] for r in rects)
        maxy = max(r[1] + r[3] for r in rects)
        return minx, miny, maxx - minx, maxy - miny

    def _recalc(self) -> None:
        """Recompute the natural content size from bbox and zoom, then
        ask GTK to resize and repaint."""
        box = self._bbox()
        if box:
            self._content_w = box[2] * self._zoom + 2 * _PAD
            self._content_h = box[3] * self._zoom + 2 * _PAD
        else:
            self._content_w = 300.0
            self._content_h = 120.0
        self.queue_resize()
        self.queue_draw()

    def do_measure(self, orientation, baseline=False):
        """GTK vfunc: report minimum and natural size from content dims.
        Must return four ints (baselines included) or PyGObject segfaults."""
        if orientation == Gtk.Orientation.HORIZONTAL:
            natural = max(self._content_w, MIN_LAYOUT_W)
        else:
            natural = self._content_h
        minimum = min(natural, 200.0)
        return int(minimum), int(natural), -1, -1

    def _on_scroll(self, _ctrl, _dx, dy) -> bool:
        """Ctrl+scroll zooms around the pointer; plain scroll pans."""
        mods = _ctrl.get_current_event_state()
        if not (mods & Gdk.ModifierType.CONTROL_MASK):
            return False  # let the ScrolledWindow pan normally
        self._set_zoom(self._zoom * math.exp(-dy * 0.004))
        return True

    def _on_click(self, _gesture, _n_press, x, y) -> None:
        """Hit-test the click point against the last-drawn rectangles."""
        # Later-drawn (smaller/overlapping) rects win: iterate in reverse.
        for output, rx, ry, rw, rh in reversed(self._hit_rects):
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                self.select(output)
                return

    def _draw(self, _area, cr, width, height) -> None:
        """Paint theme colors, fit if requested, then every output
        rectangle with its labels; refreshes the hit-test rects."""
        ctx = self.get_style_context()
        ok, accent = ctx.lookup_color("accent_bg_color")
        if not ok:
            accent = Gdk.RGBA()
            accent.parse("#3584e4")
        ok, fg = ctx.lookup_color("window_fg_color")
        if not ok:
            fg = Gdk.RGBA()
            fg.parse("#000000")
        ok, accent_fg = ctx.lookup_color("accent_fg_color")
        if not ok:
            accent_fg = Gdk.RGBA()
            accent_fg.parse("#ffffff")

        box = self._bbox()
        if box is None:
            self._draw_message(
                cr, width, height, self._error or "No monitors detected.", fg
            )
            return

        if self._needs_fit or (
            not self._user_zoomed and abs(width - self._fit_width) > 2.0
        ):
            avail_w = max(width, 1.0) - 2 * _PAD
            avail_h = max(height, 1.0) - 2 * _PAD
            if avail_w > 0 and avail_h > 0:
                self._zoom = min(
                    _MAX_ZOOM, max(_MIN_ZOOM, min(avail_w / box[2], avail_h / box[3]))
                )
                self._fit_width = width
            self._needs_fit = False
            self._recalc()

        minx, miny, bw, bh = box
        ox = max(_PAD, (width - bw * self._zoom) / 2.0)
        oy = max(_PAD, (height - bh * self._zoom) / 2.0)

        layout = PangoCairo.create_layout(cr)
        self._hit_rects = []

        for o in self._outputs:
            x = ox + (o.position[0] - minx) * self._zoom
            y = oy + (o.position[1] - miny) * self._zoom
            w = o.current.width * self._zoom
            h = o.current.height * self._zoom
            # Inset by half the gap per side so neighbours sit _GAP px apart.
            x += _GAP / 2.0
            y += _GAP / 2.0
            w -= _GAP
            h -= _GAP
            self._hit_rects.append((o, x, y, w, h))

            # rectangle
            cr.set_line_width(4.0 if o is self._selected else 2.0)
            _rgba(cr, accent.red, accent.green, accent.blue, 0.85)
            cr.rectangle(x, y, w, h)
            cr.fill_preserve()
            if o is self._selected:
                _rgba(cr, fg.red, fg.green, fg.blue, 1.0)
            else:
                _rgba(cr, accent.red, accent.green, accent.blue, 1.0)
            cr.stroke()

            # labels: model / connector / res @ hz
            lines = [
                (o.display_name, "Sans 10"),
                (o.name, "Sans 8"),
                (
                    f"{o.current.width}×{o.current.height} @ {o.current.refresh:.0f} Hz",
                    "Sans 8",
                ),
            ]
            widths, heights = [], []
            for text, font in lines:
                layout.set_font_description(Pango.FontDescription(font))
                layout.set_text(text, -1)
                widths.append(layout.get_pixel_size()[0])
                heights.append(layout.get_pixel_size()[1])
            block_h = sum(heights)
            block_w = max(widths) if widths else 0

            # Full label block fits inside the rectangle; otherwise only the
            # connector name is drawn, below it.
            if block_w <= w - 12 and block_h <= h - 12:
                tx, ty = x + (w - block_w) / 2.0, y + (h - block_h) / 2.0
                _rgba(cr, accent_fg.red, accent_fg.green, accent_fg.blue, 1.0)
            else:  # too small: connector under the rectangle
                lines = [(o.name, "Sans 8")]
                layout.set_font_description(Pango.FontDescription("Sans 8"))
                layout.set_text(o.name, -1)
                widths = [layout.get_pixel_size()[0]]
                heights = [layout.get_pixel_size()[1]]
                block_h = heights[0]
                tx, ty = x + (w - widths[0]) / 2.0, y + h + 6
                _rgba(cr, fg.red, fg.green, fg.blue, 1.0)

            for (text, font), line_h in zip(lines, heights):
                layout.set_font_description(Pango.FontDescription(font))
                layout.set_text(text, -1)
                lw = layout.get_pixel_size()[0]
                # Center each line within the widest line of the block.
                cr.move_to(tx + (block_w - lw) / 2.0 if block_w >= lw else tx, ty)
                PangoCairo.show_layout(cr, layout)
                ty += line_h

    def _draw_message(self, cr, width, height, message, fg) -> None:
        """Center a plain text message (error or empty state)."""
        layout = PangoCairo.create_layout(cr)
        layout.set_font_description(Pango.FontDescription("Sans 11"))
        layout.set_text(message, -1)
        tw, th = layout.get_pixel_size()
        _rgba(cr, fg.red, fg.green, fg.blue, 0.8)
        cr.move_to(max(10.0, (width - tw) / 2.0), max(10.0, (height - th) / 2.0))
        PangoCairo.show_layout(cr, layout)
