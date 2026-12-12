> **Note:** These docs are mostly AI-generated.

# How to change things

Generic changes are here. Changes inside one feature are in that feature's
doc, for example [monitor/code-structure.md](monitor/code-structure.md#if-you-want-to-change).
Read [architecture.md](architecture.md) first if you are new to the layers.

## Features

### Add a new feature (for example, Wi-Fi)

1. Create `src/quanta/features/wifi/` with `core/`, `backend/`,
   `ui/` subfolders (each with an empty `__init__.py`).
2. Write the widgets in `ui/`, hardware calls in `backend/`, parsing in
   `core/`. Follow the layer rules.
3. In `features/wifi/__init__.py`, define:
   ```python
   from ...shared.ui.feature import Feature
   from .ui.page import WifiPage

   FEATURE = Feature(
       id="wifi",
       title="Wi-Fi",
       icon="network-wireless-symbolic",
       order=20,
       build_page=WifiPage,
   )
   ```
4. In `features/registry.py`, import it and add it to `FEATURES`.
5. Add tests under `tests/features/wifi/` that need no hardware.
6. Add `code_docs/wifi/code-structure.md`, following the monitor doc.
7. **Check:** launch the app. The new row appears in the sidebar, sorted by
   `order`, and selecting it shows the page. Collapse the window; the
   sidebar still hides on selection.

Nothing in `shell/` or `shared/` changes.

### Change the sidebar order or icon

- **Where:** the `order` and `icon` fields in that feature's `FEATURE`.
- **Check:** lower `order` shows higher in the sidebar.

### Remove a feature

1. Delete its line from `features/registry.py`.
2. Delete `features/<name>/` and `tests/features/<name>/`.
3. Delete its doc folder under `code_docs/`.

## Shared code

### Add a shared helper

- Pure formatting or path logic: `shared/core/`.
- A GTK widget or window piece: `shared/ui/`.
- Subprocess code used by two features: create `shared/backend/`, and keep
  it free of widgets.
- **Rule:** move code here only when a second feature needs it. Do not
  import `features/` from `shared/`.

### Change the window frame (sidebar, header bars, menu)

- **Where:** `MainWindow.__init__` and `_build_menu()` in
  `shared/ui/window.py`. The sidebar is an `Adw.OverlaySplitView`.
- **Check:** the sidebar still lists every feature from `FEATURES`.

### Change how a feature's page is opened

- **Where:** `_on_row_selected` in `shared/ui/window.py`. It switches the
  stack to the row name, which equals `Feature.id`. Do not rename one
  without the other.

### Change background work

- **Where:** `background()` in `shared/ui/async_.py`. It runs `work()` on a
  daemon thread and calls `done(result)` on the GTK loop.
- **Rule:** calls that take more than a few milliseconds go through this
  helper.

## Application shell

### Change the app ID

- **Where:** `APP_ID` in `main.py`. The `--app-id` flag overrides it for a
  dev instance.
- **Also:** the icon file must match the ID
  (`data/icons/.../io.github.quanta.svg`). `app._on_about` calls
  `set_application_icon("io.github.quanta")`. Update that call too.
- **Test:** `tests/test_smoke.py::test_app_id_shape`.

### Change the version

- **Where:** `__version__` in `src/quanta/__init__.py`.
- **Also:** `app._on_about` has its own `set_version("0.1.0")`. Update both,
  or use `__version__` there (a small cleanup).

### Add a keyboard shortcut or menu action

1. Create an action in `QuantaApp._setup_actions()` in `app.py`.
2. Bind an accelerator in `__init__` with `set_accels_for_action`.
3. For a menu entry, add it to `_build_menu()` in `shared/ui/window.py` with
   the `app.<name>` target.

### Load custom CSS

- **Status:** no CSS file exists yet. `README.md` mentions `data/style.css`.
- **Recipe:** in `QuantaApp.do_startup()`, create a
  `Gtk.CssProvider`, call `load_from_path()` on the file in `data/`, and
  call `Gtk.StyleContext.add_provider_for_display()`.

### Move files and fix the data path

- **Where:** `data_dir()` in `shared/core/paths.py` finds the repo root with
  `Path(__file__).resolve().parents[4]`. If you move `paths.py`, change the
  number of parents.
- **Check:** `tests/test_smoke.py::test_util_data_dir`.

## Tooling

### Change formatting rules

- **Where:** `[tool.ruff]` and `[tool.ruff.format]` in `pyproject.toml`
  (line length 88, double quotes).
- **Check:** `make check`, then `make format` to apply.

### Add a test

- **Where:** `tests/test_<name>.py`, or `tests/features/<feature>/` for
  feature tests. `pytest` collects everything under `tests/`.
- **Rule:** tests must run without a display or a monitor. Use synthetic
  data, as `tests/features/monitor/test_wlr.py` does.
