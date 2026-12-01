# How to change things

Each entry says where the behavior lives, what else to touch, and how to
check the change. Names are real symbols in the code. Read
[architecture.md](architecture.md) first if you are new to the layers.

## Monitor layout canvas

### Change the gap between monitor rectangles

- **Where:** `_GAP` in `ui/layout_canvas.py`. Screen pixels, not scaled
  by zoom.
- **Also:** `_draw()` insets each rectangle by half the gap. The hit-test
  list is built from the same inset box, so clicks still match.
- **Check:** `make test`, then launch and look at two adjacent monitors.

### Change the selected-monitor outline color

- **Where:** `_draw()` in `ui/layout_canvas.py`. Colors come from the
  theme through `get_style_context().lookup_color(...)`: `accent_bg_color`
  for fills and unselected outlines, `window_fg_color` for the selected
  outline and text.
- **Rule:** do not define new hex colors. Use a theme color name. Add a
  fallback only where the lookup can fail.
- **Check:** switch between light and dark themes. The selected outline
  must still stand out from the window background.

### Change zoom behavior

- **Where:** `_set_zoom`, `zoom_in`, `zoom_out`, `zoom_fit`, `_on_scroll`
  in `ui/layout_canvas.py`. Limits are `_MIN_ZOOM` and `_MAX_ZOOM`. Ctrl+scroll
  zooms; plain scroll pans (handled by the scroller in `monitor_page.py`).

### Change which outputs appear on the canvas

- **Where:** `LayoutCanvas.set_outputs()`. It keeps only outputs with
  `enabled` and `current` set. Default selection is the leftmost output.
- **Check the data:** the fields come from `wlr.parse_json()` in
  `backend/wlr.py`.

### Change how the layout is positioned (rotated monitors, scale)

- **Where:** `_bbox()` in `ui/layout_canvas.py` swaps width and height for
  rotated transforms. Draw positions come from `o.position` and the zoom.

## Card widths and page layout

### Change card widths

- **Where:**
  - `MIN_LAYOUT_W` (1360 px) in `ui/layout_canvas.py`: the layout's
    minimum width. The other cards reuse it.
  - `Adw.Clamp(maximum_size=1400, tightening_threshold=0)` in
    `ui/monitor_page.py`, `ui/info_panel.py`, `ui/picture_controls.py`.
  - `body.set_size_request(int(MIN_LAYOUT_W), -1)` in `info_panel.py` and
    `picture_controls.py`.
- **Why the minimum width:** `Adw.Clamp` gives its child its natural
  width, capped at `maximum_size`. Without a minimum, a card shrinks to
  its content and does not line up with the layout card.
- **Check:** the headers ("Monitor Information", "Picture Controls") and
  the card edges must share the same left edge in the GUI.

### Add a new card to the Monitor Control page

- **Where:** `MonitorControlPage.__init__` in `ui/monitor_page.py`. Build
  the widget, put it in the same clamp pattern, and `inner.append(...)`
  in the order you want.
- **Pattern to copy:** `ui/info_panel.py`. Header and content share one
  clamp, and the body has the minimum width.

## Sidebar and pages

### Add a new sidebar page (for example, Bluetooth)

1. Put the widgets in a new module under `ui/` (for example
   `ui/bluetooth_page.py`). Keep hardware calls in `backend/`.
2. In `ui/window.py`, add the page to the stack:
   `self._view_stack.add_titled(BluetoothPage(), "bluetooth", "Bluetooth")`.
3. Add a sidebar row with the same name (`row.set_name("bluetooth")`).
   `_on_row_selected` switches the stack to the row's name, so the two
   names must match.
4. **Check:** select the new row in the sidebar; the page should appear.
   Collapse the window; the sidebar should hide on selection.

### Change the sidebar or header bars

- **Where:** `MainWindow.__init__` in `ui/window.py`. The sidebar is an
  `Adw.OverlaySplitView`. The menu comes from `_build_menu()`.

## Info panel

### Add or rename a row in "Monitor Information"

1. Add `("key", "Title")` to `_INFO_ROWS` in `ui/info_panel.py`.
2. In `InfoPanel.set_output()`, call `self._set_row("key", value)`.
   Use `dim=True` when the value is unknown.
3. **Check:** select a monitor and confirm the row fills in. A missing
   `_set_row` call leaves the row showing the placeholder `—`.

### Change how EDID is read (manufacturer, date, HDR)

- **Where:** `read_edid()` and `_parse_edid()` in `backend/wlr.py`. The
  HDR EOTF bits are in the `tag == 6` branch.
- **Test:** `tests/test_wlr.py` builds a synthetic EDID blob with
  `_edid_with_hdr()`. Extend that helper for new cases.
- **Note:** EDID is cached per connector in `InfoPanel._edid_cache`.

### Change the aspect-ratio formatting

- **Where:** `aspect_ratio()` in `core/util.py`. Odd modes fall back to
  a decimal ratio (the `21` / `12` limits).

## Picture controls (DDC/CI)

### Add a new slider, such as Volume (`0x62`)

1. Add `Feature("0x62", "Volume")` to `FEATURES` in `backend/ddc.py`.
2. **Nothing else is needed for the UI.** `PictureControls` builds one
   row per entry in `FEATURES`, reads the range from the monitor, and
   writes through `ddc.set_value`.
3. **Check:** run `ddcutil --display N getvcp 0x62` first. The feature
   must be continuous (it reports `current value` and `max value`). A
   non-continuous feature needs its own control type.

### Change the debounce delay for writes

- **Where:** the `300` in `GLib.timeout_add(...)` calls in
  `ui/picture_controls.py` (`_on_ddc_changed`, `_on_gamma_selected`,
  `_on_color_selected`).
- **Why it exists:** dragging a slider sends many values. The timer
  sends only the last one.

### Change a ddcutil timeout

- **Where:** `_run(args, timeout=20)` and `_popen(args, timeout)` in
  `backend/ddc.py`. Callers pass `30` for `detect` and `capabilities`,
  `20` for reads and writes.
- **Note:** a timeout kills only that one call. Other monitors' calls
  still wait behind the ddcutil lock.

### Change how gamma or color presets are read

- **Where:** `_gamma_presets()` (feature `0x72`) and `_color_presets()`
  (feature `0x14`) in `backend/presets.py`. Color presets skip any label
  containing "user".
- **Caching:** `presets.get()` caches the parsed result per display. Only
  a non-empty dump is cached, so a canceled call is retried.
- **Readback:** the current value is read by `get_gamma()` and
  `get_color_preset()` in `backend/ddc.py`. Their regexes handle both
  `(0x05)` and `sl=0x06` forms.

### Change how gamma or color values are written

- **Where:** `set_value()` in `backend/ddc.py`. Gamma is sent as
  `x00SS` (SL only, SH = 0). Color preset is sent as `xSS` (one byte).
- **Warning:** the SH-based gamma form failed on the BenQ GW2490 with
  `DDCRC_VERIFY`. Test any change on real hardware. The sandbox has no
  `/dev/i2c`.

### Make a value stop blocking other monitors

- **Where:** `cancel()` in `backend/ddc.py`, called from
  `PictureControls.select()`. Do not call `cancel()` before the early
  returns in `select()`, or the initial detect could be killed.

## Application shell

### Change the app ID

- **Where:** `APP_ID` in `main.py`. The `--app-id` flag overrides it for
  a dev instance.
- **Also:** the icon file must match the ID
  (`data/icons/.../io.github.desktopcontrol.svg`). `app._on_about` calls
  `set_application_icon("io.github.desktopcontrol")`. Update that call too.
- **Test:** `tests/test_smoke.py::test_app_id_shape` checks the shape.

### Change the version

- **Where:** `__version__` in `src/desktopcontrol/__init__.py`.
- **Also:** `app._on_about` has its own `set_version("0.1.0")`. Update both,
  or use `__version__` there (it is a small cleanup).

### Add a keyboard shortcut or menu action

1. Create an action in `DesktopControlApp._setup_actions()` in `app.py`.
2. Bind an accelerator in `__init__` with `set_accels_for_action`.
3. For a menu entry, add it to `_build_menu()` in `ui/window.py` with the
   `app.<name>` target.

### Load custom CSS

- **Status:** no CSS file exists yet. `README.md` mentions `data/style.css`.
- **Recipe:** in `DesktopControlApp.do_startup()`, create a
  `Gtk.CssProvider`, call `load_from_path()` on the file in `data/`, and
  call `Gtk.StyleContext.add_provider_for_display()`.

### Move files and fix the data path

- **Where:** `data_dir()` in `core/util.py` finds the repo root with
  `Path(__file__).resolve().parents[3]`. If you move `util.py`, change the
  number of parents.
- **Check:** `tests/test_smoke.py::test_util_data_dir`.

## Tooling

### Regenerate the VCP reference data

- **Where:** `tools/gen_vcp_catalog.py`. Run it on the target machine:
  `python tools/gen_vcp_catalog.py`. It writes
  `data/vcp_catalog.json` and `data/vcp_monitors.json`.
- **Note:** the app does not read these files at runtime. Feature
  presets come from each monitor's live capabilities.

### Change formatting rules

- **Where:** `[tool.ruff]` and `[tool.ruff.format]` in `pyproject.toml`
  (line length 88, double quotes).
- **Check:** `make check`. Then `make format` to apply.

### Add a test

- **Where:** a new `tests/test_<name>.py`. `pytest` collects everything
  under `tests/` (set in `[tool.pytest.ini_options]`).
- **Rule:** tests must run without a display or a monitor. Use synthetic
  data, as `test_wlr.py` does.
