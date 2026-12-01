# Architecture

## Goals

- Native Wayland look and feel using GTK 4 and libadwaita.
- Show the real desktop layout (position, size, scale) of each output.
- Control monitor settings over DDC/CI without freezing the UI, even when a
  monitor hangs.
- Stay generic: no per-model code paths. Anything a monitor reports
  (ranges, presets) is read from that monitor.

## Layers

The package is split into four layers. A module may import from its own
layer or a layer below it, never above.

```
shell   app.py, main.py, __init__.py, __main__.py, ui/window.py
  │
ui      ui/*.py          GTK widgets (monitor_page, layout_canvas, …)
  │
backend backend/*.py     ddcutil + wlr-randr access, presets cache
  │
core    core/*.py        pure helpers: data_dir(), aspect_ratio()
```

| Layer | Rule | Why |
|---|---|---|
| `core` | No GTK, no subprocess. Only the standard library. | Easy to unit test; reusable from scripts. |
| `backend` | No widgets. Subprocess and `Gio` only. | Hardware logic can change without touching UI. |
| `ui` | GTK widgets. Calls backend, never the reverse. | Widgets are replaceable. |
| `shell` | Creates the `Adw.Application`, window and CLI. | Wiring only. |

`backend/wlr.py` imports `Gio` and `GLib` for its async subprocess call.
It has no widgets, so it stays in `backend`.

## Threading model

Two rules keep the UI responsive:

1. **Blocking work runs off the main loop.** Use
   `ui/_async.background(work, done)`. It starts a daemon thread for
   `work()`, then calls `done(result)` on the GTK main loop through
   `GLib.idle_add`. Never call `ddcutil` directly from a signal handler or
   a `do_*` method.
2. **wlr-randr uses `Gio.Subprocess`.** `wlr.fetch_outputs_async` does
   not block at all, so it needs no thread.

### Why DDC needs special care

`ddcutil` serializes every instance behind one global lock. One monitor
that hangs on `capabilities` blocks reads and writes for all other
monitors. Two mechanisms handle this:

- `ddc.cancel()` kills the in-flight `ddcutil` process. The picture
  controls call it when the selected monitor changes, so a straggler from
  the previous monitor cannot block the new one.
- A generation counter in `PictureControls` (`_ddc_generation`) drops
  results from an older selection. A slow read for monitor A never fills
  the sliders of monitor B.

## Data flow

### Startup

```
MainWindow
 └─ MonitorControlPage
     ├─ wlr.fetch_outputs_async(_on_outputs)     (Gio, no thread)
     │    └─ LayoutCanvas.set_outputs(outputs)
     │         └─ emits "output-selected" (leftmost output)
     │              ├─ InfoPanel.set_output(output)
     │              └─ PictureControls.select(connector)
     └─ background(ddc.find_displays, PictureControls.set_displays)
```

### Selecting a monitor (picture controls)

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
                └─ _on_ddc_written     (shows an error in the group description on failure)
```

## Key decisions

- **Code-built UI, no `.ui` XML.** All widgets are created in Python.
  `data/ui` was removed on purpose.
- **`Adw.ActionRow`, not `Adw.PropertyRow`.** The installed libadwaita
  does not provide `PropertyRow`.
- **Clamp children need a natural width.** `Adw.Clamp` gives its child
  the child's natural width, capped at its maximum. Cards that must fill
  the clamp set a minimum width (`MIN_LAYOUT_W`, 1360 px). See
  [how-to-change.md](how-to-change.md#change-card-widths).
- **Presets are read from the monitor.** Gamma (`0x72`) and color preset
  (`0x14`) dropdowns appear only when the monitor's capabilities list
  them. Continuous sliders read their max from `getvcp`.
- **Gamma is written as SL-only.** `setvcp 72 x00SS` is accepted by the
  tested BenQ monitor. The SH-based form failed with `DDCRC_VERIFY`.
- **Color preset is one byte.** `setvcp 14 xSS`.
- **`Gtk.Window.set_child` is wrong for Adw windows.** Use
  `Adw.ApplicationWindow.set_content`. The other call aborts at runtime.
- **`wlr.parse` (text) is kept for tests only.** The app uses
  `wlr.parse_json` (`wlr-randr --json`).

## Where state lives

| State | Owner | Lifetime |
|---|---|---|
| Outputs, selected output | `LayoutCanvas` | Until the next `set_outputs` |
| Info panel values | `InfoPanel` | Rebuilt per selection |
| EDID per connector | `InfoPanel._edid_cache` | App session |
| Connector → display map | `PictureControls._displays` | App session |
| Parsed presets per display | `backend/presets._cache` | Process |
| Running ddcutil process | `backend/ddc._proc` | One call |
