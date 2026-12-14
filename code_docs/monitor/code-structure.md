> **Note:** These docs are mostly AI-generated.

# Monitor Control: code structure

The Monitor Control feature: a layout canvas of connected outputs, an info
card, and DDC/CI picture controls (brightness, contrast, sharpness, gamma,
color preset). Code lives in `src/quanta/features/monitor/`.

Read [../architecture.md](../architecture.md) first for the layers and the
threading model.

## File map

```
features/monitor/
├── __init__.py              FEATURE object for the registry
├── core/                    pure logic, no I/O
│   ├── outputs.py           Mode, Output, parse(), parse_json()
│   └── edid.py              _parse_edid()
├── backend/                 system calls
│   ├── wlr.py               read_edid(), fetch_outputs_async()
│   ├── ddc.py               ddcutil wrapper, cancel(), FEATURES
│   └── presets.py           gamma and color presets, cached per display
└── ui/                      GTK widgets
    ├── page.py              MonitorControlPage (the page)
    ├── layout_canvas.py     LayoutCanvas (drawing, zoom, selection)
    ├── info_panel.py        InfoPanel (Monitor Information card)
    └── picture_controls.py  PictureControls (Picture Controls card)
```

### `__init__.py`

- `FEATURE = Feature(id="monitor", title="Monitor Control",
  icon="video-display-symbolic", order=10, build_page=MonitorControlPage)`.
- The registry imports only `FEATURE`.

### `core/outputs.py`

| Symbol | Task |
|---|---|
| `Mode` | One video mode: width, height, refresh (Hz). |
| `Output` | One connector: name, make, model, enabled, modes, current and preferred mode, position, transform, scale, physical size, adaptive sync. `display_name` and `max_refresh` are properties. |
| `parse(text)` | Parses `wlr-randr` text output. Used only by tests. |
| `parse_json(text)` | Parses `wlr-randr --json`. Used by the app. |

### `core/edid.py`

| Symbol | Task |
|---|---|
| `_parse_edid(data)` | Takes raw EDID bytes. Returns `{"mfg", "date", "hdr"}`. Reads the PNP maker ID, the manufacture date, and HDR EOTFs from CEA-861 extension blocks (tag 6). |

### `backend/wlr.py`

| Symbol | Task |
|---|---|
| `read_edid(connector)` | Reads `/sys/class/drm/card*-<connector>/edid` and parses it. Returns `None` if missing or unreadable. |
| `fetch_outputs_async(callback)` | Runs `wlr-randr --json` through `Gio.Subprocess`. Calls `callback(outputs, error)` on the main loop. No thread. |

### `backend/ddc.py`

| Symbol | Task |
|---|---|
| `Feature` | Frozen dataclass: `code` (VCP hex), `label`. |
| `FEATURES` | The sliders: brightness `0x10`, contrast `0x12`, sharpness `0x87`. |
| `GAMMA_CODE`, `COLOR_PRESET_CODE` | `0x72` and `0x14`. |
| `find_displays()` | Maps connector name to ddcutil display number, via `ddcutil detect`. |
| `get_value(display, code)` | `(current, max)` for a continuous feature. |
| `get_gamma(display)`, `get_color_preset(display)` | Current SL byte of the feature, or `None`. |
| `capabilities(display)` | Raw `ddcutil capabilities` text. |
| `set_value(display, code, value)` | Writes one value. Gamma is sent as `x00SS`; color preset as `xSS`. |
| `cancel()` | Kills the in-flight ddcutil process. |
| `_popen`, `_run` | Process helpers. Store the running process in `_proc`. |

### `backend/presets.py`

| Symbol | Task |
|---|---|
| `get(display)` | Returns `(gamma_values, color_presets)` for a display. Parses `capabilities` once and caches only non-empty results. |
| `_gamma_presets(caps)` | Reads feature `0x72` values from the dump. |
| `_color_presets(caps)` | Reads feature `0x14` values. Skips labels containing "user". |

### `ui/page.py`

| Symbol | Task |
|---|---|
| `MonitorControlPage` | Builds three cards: Display Layout (with zoom buttons), `InfoPanel`, `PictureControls`. Starts the wlr fetch and the ddcutil display detection. Connects `output-selected` to both the info panel and the picture controls. |
| `_on_outputs` | Handles the wlr result. Shows the error text on the canvas when the fetch fails. |
| `_on_output_selected` | Forwards the selected output to `InfoPanel.set_output` and `PictureControls.select`. |

### `ui/layout_canvas.py`

| Symbol | Task |
|---|---|
| `LayoutCanvas(Gtk.DrawingArea)` | Draws each enabled output as a rectangle at its real position and scale. Emits `output-selected`. |
| `set_outputs`, `select`, `set_error` | Load outputs (only enabled, with a current mode; leftmost is selected by default), select one, show a message. |
| `zoom_in`, `zoom_out`, `zoom_fit` | Zoom buttons. `_set_zoom` clamps to `_MIN_ZOOM`..`_MAX_ZOOM`. |
| `_bbox`, `_recalc` | Bounding box of all outputs (swaps width and height for rotated outputs), then zoom and size. |
| `do_measure` | Returns the four measure values. Width is at least `MIN_LAYOUT_W`. |
| `_on_scroll`, `_on_click` | Ctrl+scroll zooms. A click selects the rectangle under the pointer through `_hit_rects`. |
| `_draw` | Paints rectangles. Colors come from the theme (see below). |
| Constants | `_PAD`, `_GAP` (gap between rectangles), `_MIN_ZOOM`, `_MAX_ZOOM`, `MIN_LAYOUT_W` (1360). |

### `ui/info_panel.py`

| Symbol | Task |
|---|---|
| `InfoPanel(Gtk.Box)` | "Monitor Information" card. Two columns of `Adw.ActionRow`. |
| `_INFO_ROWS` | Ordered `(key, title)` pairs. Each key is one row. |
| `set_output(output)` | Fills the rows from the output and its EDID. |
| `_set_row(key, value, dim)` | Sets one row. `dim=True` marks unknown values. |
| `_edid_cache` | EDID per connector, for the app session. |

### `ui/picture_controls.py`

| Symbol | Task |
|---|---|
| `PictureControls(Gtk.Box)` | "Picture Controls" card. One slider per `ddc.FEATURES` entry, plus gamma and color-temperature dropdowns. |
| `set_displays(map)` | Stores the connector-to-display map from `find_displays`. |
| `select(connector)` | Starts a new selection: cancels old ddcutil work, bumps the generation, reads values in the background. |
| `_on_ddc_values`, `_on_presets`, `_on_gamma_values`, `_on_color_values` | Fill sliders and dropdowns. Drop results from older generations. |
| `_on_ddc_changed`, `_on_gamma_selected`, `_on_color_selected` | Debounce user changes (300 ms). |
| `_apply_ddc(code, value)` | Writes one value in the background. |
| `_on_ddc_written(code, ok)` | Shows an error in the group description on failure. |

## Colors

The canvas takes colors from the theme. It defines no hex colors.

| Element | Theme color |
|---|---|
| Rectangle fill | `accent_bg_color`, alpha 0.85 |
| Unselected outline | `accent_bg_color` |
| Selected outline | `window_fg_color` |
| Label inside rectangle | `accent_fg_color` |
| Label under rectangle | `window_fg_color` |

## Data flow

### Startup

```
MonitorControlPage
 ├─ wlr.fetch_outputs_async(_on_outputs)     (Gio, no thread)
 │    └─ LayoutCanvas.set_outputs(outputs)
 │         └─ emits "output-selected" (leftmost output)
 │              ├─ InfoPanel.set_output(output)
 │              └─ PictureControls.select(connector)
 └─ background(ddc.find_displays, PictureControls.set_displays)
```

### Selecting a monitor

```
select(connector)
 ├─ bump _ddc_generation, ddc.cancel()          # kill straggler
 └─ background(read VCP 0x10, 0x12, 0x87)        # sliders first
      └─ _on_ddc_values
           ├─ sliders get (current, max) from the monitor
           └─ background(read gamma, color, presets)
                └─ _on_presets → gamma and color dropdowns
```

`presets.get(display)` runs `ddcutil capabilities` once per display and
caches the parsed result. Only a non-empty dump is cached, so a canceled
call is retried next time.

### Changing a value

```
slider / dropdown changed
 └─ _on_ddc_changed / _on_*_selected   (ignored while _ddc_loading)
      └─ GLib timeout 300 ms           (debounce: last value wins)
           └─ background(ddc.set_value)
                └─ _on_ddc_written     (error shown in group description)
```

## DDC safety

- **Global lock.** `ddcutil` serializes all instances. A hung call on
  monitor A blocks monitor B.
- **Cancel.** `ddc.cancel()` kills the running process. `select()` calls it
  after its early returns. Do not move it above those returns, or the
  initial detect could be killed.
- **Generation.** `_ddc_generation` is bumped on every selection. A result
  whose generation is stale is dropped, so monitor A's slow read never
  fills monitor B's sliders.
- **Timeouts.** `detect` and `capabilities` use 30 s. Reads and writes use
  20 s. A timeout kills only that call.

## Card widths

- `MIN_LAYOUT_W` (1360 px) in `ui/layout_canvas.py` is the minimum width of
  the layout card. The other cards reuse it.
- Each card wraps its content in `Adw.Clamp(maximum_size=1400,
  tightening_threshold=0)`.
- `info_panel.py` and `picture_controls.py` set the body's minimum width to
  `MIN_LAYOUT_W`.
- **Why:** `Adw.Clamp` gives its child its natural width, capped at the
  maximum. Without the minimum, a card shrinks to its content and no longer
  lines up with the layout card.
- **Check:** the headers and card edges share a left edge in the GUI.

## State

| State | Owner | Lifetime |
|---|---|---|
| Outputs, selected output | `LayoutCanvas` | Until the next `set_outputs` |
| Info panel values | `InfoPanel` | Rebuilt per selection |
| EDID per connector | `InfoPanel._edid_cache` | App session |
| Connector to display map | `PictureControls._displays` | App session |
| Parsed presets per display | `backend/presets._cache` | Process |
| Running ddcutil process | `backend/ddc._proc` | One call |

## If you want to change

### The gap between monitor rectangles

- **Where:** `_GAP` in `ui/layout_canvas.py`. Screen pixels, not scaled by
  zoom.
- **Also:** `_draw()` insets each rectangle by half the gap. The hit-test
  list uses the same inset box, so clicks still match.
- **Check:** launch and look at two adjacent monitors.

### The selected-monitor outline color

- **Where:** `_draw()` in `ui/layout_canvas.py`, through
  `get_style_context().lookup_color(...)`.
- **Rule:** do not define new hex colors. Use a theme color name. Add a
  fallback only where the lookup can fail.
- **Check:** switch between light and dark themes. The selected outline
  must stand out from the window background.

### Zoom behavior

- **Where:** `_set_zoom`, `zoom_in`, `zoom_out`, `zoom_fit`, `_on_scroll` in
  `ui/layout_canvas.py`. Limits are `_MIN_ZOOM` and `_MAX_ZOOM`. Ctrl+scroll
  zooms. Plain scroll pans, handled by the scroller in `ui/page.py`.

### Which outputs appear on the canvas

- **Where:** `LayoutCanvas.set_outputs()`. It keeps outputs with `enabled`
  and `current` set. Default selection is the leftmost.
- **Data:** the fields come from `parse_json()` in `core/outputs.py`, fed by
  `fetch_outputs_async()` in `backend/wlr.py`.

### Rotated monitors and scale

- **Where:** `_bbox()` in `ui/layout_canvas.py` swaps width and height for
  rotated transforms. Draw positions come from `Output.position` and the
  zoom.

### Card widths

See [Card widths](#card-widths).

### Add a new card to the Monitor Control page

- **Where:** `MonitorControlPage.__init__` in `ui/page.py`. Build the widget,
  wrap it in the same clamp pattern, and append it in the order you want.
- **Pattern to copy:** `ui/info_panel.py`. The header and content share one
  clamp, and the body has the minimum width.

### Add or rename a row in "Monitor Information"

1. Add `("key", "Title")` to `_INFO_ROWS` in `ui/info_panel.py`.
2. In `InfoPanel.set_output()`, call `self._set_row("key", value)`. Use
   `dim=True` when the value is unknown.
3. **Check:** select a monitor and confirm the row fills in. A missing
   `_set_row` call leaves the placeholder `—`.

### How EDID is read (manufacturer, date, HDR)

- **Where:** `read_edid()` in `backend/wlr.py` reads sysfs.
  `_parse_edid()` in `core/edid.py` parses the bytes. The HDR EOTF bits are
  in the `tag == 6` branch.
- **Test:** `tests/features/monitor/test_wlr.py` builds a synthetic EDID with
  `_edid_with_hdr()`. Extend that helper for new cases.
- **Note:** EDID is cached per connector in `InfoPanel._edid_cache`.

### Aspect-ratio formatting

- **Where:** `aspect_ratio()` in `shared/core/util.py`. Odd modes fall back
  to a decimal ratio (the `21` and `12` limits).

### Add a new slider, such as Volume (`0x62`)

1. Add `Feature("0x62", "Volume")` to `FEATURES` in `backend/ddc.py`.
2. **Nothing else is needed for the UI.** `PictureControls` builds one row
   per entry, reads the range from the monitor, and writes through
   `ddc.set_value`.
3. **Check:** run `ddcutil --display N getvcp 0x62` first. The feature must
   be continuous (it reports `current value` and `max value`). A
   non-continuous feature needs its own control type.

### Debounce delay for writes

- **Where:** the `300` in `GLib.timeout_add(...)` calls in
  `ui/picture_controls.py`.
- **Why:** dragging a slider sends many values. The timer sends only the
  last one.

### A ddcutil timeout

- **Where:** `_run(args, timeout=20)` and `_popen(args, timeout)` in
  `backend/ddc.py`. Callers pass `30` for `detect` and `capabilities`, `20`
  for reads and writes.
- **Note:** a timeout kills only that call. Other monitors still wait
  behind the ddcutil lock.

### How gamma or color presets are read

- **Where:** `_gamma_presets()` (feature `0x72`) and `_color_presets()`
  (feature `0x14`) in `backend/presets.py`. Color presets skip labels
  containing "user".
- **Caching:** `presets.get()` caches per display. Only a non-empty dump is
  cached.
- **Readback:** `get_gamma()` and `get_color_preset()` in `backend/ddc.py`.
  Their regexes handle both `(0x05)` and `sl=0x06` forms.

### How gamma or color values are written

- **Where:** `set_value()` in `backend/ddc.py`. Gamma is sent as `x00SS`
  (SL only, SH = 0). Color preset is sent as `xSS` (one byte).
- **Warning:** the SH-based gamma form failed on the BenQ GW2490 with
  `DDCRC_VERIFY`. Test any change on real hardware. The sandbox has no
  `/dev/i2c`.

### Stop a hung value from blocking other monitors

- **Where:** `cancel()` in `backend/ddc.py`, called from
  `PictureControls.select()`. See [DDC safety](#ddc-safety).
