# Architecture

## Goals

- Native Wayland look and feel using GTK 4 and libadwaita.
- One sidebar page per feature. A feature is self-contained: its own core,
  backend and UI. New features (Wi-Fi, Bluetooth, theme) plug in without
  changing the shell.
- Control hardware without freezing the UI, even when a device hangs.
- Stay generic: no per-model code paths. Anything a device reports (ranges,
  presets) is read from that device.

## Two axes: features and layers

The code is organized two ways at once.

**Features** are the sidebar pages. Each lives in `features/<name>/` and
exposes one `FEATURE` object. The registry lists them. See
[repo-layout.md](repo-layout.md#features) and the per-feature docs (for
example [monitor/code-structure.md](monitor/code-structure.md)).

**Layers** apply inside each feature and to shared code:

```
shell     app.py, main.py, __init__.py, __main__.py
  │
ui        <feature>/ui/*.py, shared/ui/*.py      GTK widgets
  │
backend   <feature>/backend/*.py                 subprocess, Gio, sysfs
  │
core      <feature>/core/*.py, shared/core/*.py  pure logic, stdlib only
```

| Layer | Rule | Why |
|---|---|---|
| `core` | No GTK, no subprocess. Only the standard library. | Easy to unit test; reusable from scripts. |
| `backend` | No widgets. Subprocess and `Gio` only. | Hardware logic can change without touching UI. |
| `ui` | GTK widgets. Calls backend, never the reverse. | Widgets are replaceable. |
| `shell` | Creates the `Adw.Application`, window and CLI. | Wiring only. |

Two import rules sit on top of the layer rule:

1. **Features never import each other.** Shared code goes in `shared/`.
2. **`shared/` never imports `features/`.** The window receives the feature
   list as an argument, so the shared window stays generic.

`features/monitor/backend/wlr.py` imports `Gio` and `GLib` for its async
subprocess call. It has no widgets, so it stays in `backend`.

## Shared code

| Package | Holds |
|---|---|
| `shared/core/` | `paths.data_dir()`, `util.aspect_ratio()` |
| `shared/ui/` | `window.MainWindow`, `feature.Feature`, `async_.background()` |

There is no `shared/backend/` yet. Add it when a second feature needs
common subprocess code.

## Threading model

Two rules keep the UI responsive:

1. **Blocking work runs off the main loop.** Use
   `shared/ui/async_.background(work, done)`. It starts a daemon thread for
   `work()`, then calls `done(result)` on the GTK main loop through
   `GLib.idle_add`. Never call a subprocess directly from a signal handler
   or a `do_*` method.
2. **wlr-randr uses `Gio.Subprocess`.** `wlr.fetch_outputs_async` does not
   block at all, so it needs no thread.

### Why DDC needs special care

`ddcutil` serializes every instance behind one global lock. One monitor
that hangs on `capabilities` blocks reads and writes for all other
monitors. Two mechanisms handle this (details in
[monitor/code-structure.md](monitor/code-structure.md#ddc-safety)):

- `ddc.cancel()` kills the in-flight `ddcutil` process when the selected
  monitor changes.
- A generation counter in `PictureControls` drops results from an older
  selection.

## Startup flow

```
app.py  do_activate
 └─ MainWindow(FEATURES)                            shared/ui/window.py
     ├─ for each Feature (sorted by order):
     │    ├─ feature.build_page()   → added to Adw.ViewStack
     │    └─ sidebar row named feature.id
     └─ select first row → stack shows that page
```

Each feature's page then starts its own loading. For Monitor Control:

```
MonitorControlPage
 ├─ wlr.fetch_outputs_async(_on_outputs)     (Gio, no thread)
 │    └─ LayoutCanvas.set_outputs(outputs)
 │         └─ emits "output-selected" (leftmost output)
 │              ├─ InfoPanel.set_output(output)
 │              └─ PictureControls.select(connector)
 └─ background(ddc.find_displays, PictureControls.set_displays)
```

## Key decisions

- **Feature folders with a registry.** `features/registry.py` is the only
  list the app reads. Adding a feature is one folder plus one line.
- **Feature contract.** `Feature(id, title, icon, order, build_page)` in
  `shared/ui/feature.py`. `id` is also the view-stack page name.
- **Code-built UI, no `.ui` XML.** All widgets are created in Python.
  `data/ui` was removed on purpose.
- **`Adw.ActionRow`, not `Adw.PropertyRow`.** The installed libadwaita
  does not provide `PropertyRow`.
- **Clamp children need a natural width.** `Adw.Clamp` gives its child the
  child's natural width, capped at its maximum. Cards that must fill the
  clamp set a minimum width. See
  [monitor/code-structure.md](monitor/code-structure.md#card-widths).
- **`Gtk.Window.set_child` is wrong for Adw windows.** Use
  `Adw.ApplicationWindow.set_content`. The other call aborts at runtime.
- **Generic over specific.** No model names in code. Monitor presets come
  from each monitor's capabilities.

## Where state lives

Per-feature state is listed in each feature's doc. Shell-level state:

| State | Owner | Lifetime |
|---|---|---|
| Feature list | `features/registry.FEATURES` | Process |
| Open window and its pages | `MainWindow` | Until the window closes |
