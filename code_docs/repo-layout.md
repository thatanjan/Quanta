# Repository layout

Every tracked folder and file, and what it is for. Paths are relative to
the repo root.

```
display-mon/
├── src/desktopcontrol/       the app package (see below)
├── tests/                    pytest tests
├── tools/                    one-off developer scripts (not run by the app)
├── data/                     runtime data: app icon, VCP reference JSON
├── code_docs/                this documentation
├── .githooks/                git hooks (versioned; enabled with `make hooks`)
├── pyproject.toml            project metadata, dependencies, tool config
├── uv.lock                   locked dependency versions (uv)
├── Makefile                  short commands: format, check, test, hooks
├── run.sh                    first-time setup + launch
├── dev.sh                    auto-restart on file changes
├── README.md                 user-facing quick start
├── filedoc.md                older file-by-file notes
└── skills-lock.json          lock file for agent skills (not used by the app)
```

## Top-level files

| File | Task |
|---|---|
| `pyproject.toml` | Package name, Python version, dependencies (none from PyPI at runtime), `dev` extras (pytest, ruff), the `desktop-control` console script, and `[tool.ruff]` formatter settings. |
| `uv.lock` | Exact versions resolved by `uv lock`. Commit it so installs are reproducible. |
| `Makefile` | `make format` (ruff format), `make check` (fails if formatting differs), `make test` (pytest), `make hooks` (enable `.githooks`). |
| `run.sh` | Creates `.venv` with `uv` (with system site-packages, which PyGObject needs), installs the project in editable mode, then starts the app. |
| `dev.sh` | Starts the app and restarts it whenever `src/`, `data/`, `tests/` or `pyproject.toml` change. Needs `inotify-tools`. |
| `.githooks/pre-push` | Blocks a push when `ruff format --check` fails or tests fail. |
| `.gitignore` | Ignores `.venv`, `__pycache__`, egg-info and similar build output. |
| `README.md` | User-facing install and run instructions, plus a short development note. |
| `filedoc.md` | Older per-file notes. Partly out of date; this folder is the current reference. |
| `skills-lock.json` | Lock for the agent skill files under `.agents/`. Not part of the app. |

## `src/desktopcontrol/`: the app

The package follows the layers in [architecture.md](architecture.md#layers).

### Shell (entry and window)

| File | Task |
|---|---|
| `__init__.py` | Calls `gi.require_version("Gtk", "4.0")` and `("Adw", "1")` before anything imports GTK. Holds `__version__`. |
| `__main__.py` | Lets you run `python -m desktopcontrol`. Calls `main()`. |
| `main.py` | Command-line parsing (`--version`, `--app-id`). Builds `DesktopControlApp` and runs it. Holds `APP_ID`. Unknown flags go to GTK. |
| `app.py` | `DesktopControlApp(Adw.Application)`. Registers `app.quit` (Ctrl+Q) and `app.about` (Ctrl+?), adds the icon search path, shows the About dialog. |

### `core/`: pure helpers

No GTK, no subprocess.

| File | Task |
|---|---|
| `__init__.py` | Package marker with a one-line docstring. |
| `util.py` | `data_dir()` finds the `data/` folder in a checkout, or the installed share dir. `aspect_ratio(w, h)` formats `16:9`-style strings. |

### `backend/`: hardware access

No widgets. Subprocess and `Gio` only.

| File | Task |
|---|---|
| `__init__.py` | Package marker. |
| `ddc.py` | Wraps the `ddcutil` CLI. `find_displays()` maps connectors to display numbers. `get_value`, `get_gamma`, `get_color_preset` read values. `set_value` writes. `capabilities()` returns the raw dump. `cancel()` kills the in-flight call. `FEATURES` lists the sliders (brightness, contrast, sharpness). |
| `presets.py` | `get(display)` parses gamma and color presets from the capabilities dump and caches them per display. Empty dumps are not cached. |
| `wlr.py` | `Output` and `Mode` dataclasses. `parse_json` (used by the app) and `parse` (text, used by tests) turn wlr-randr output into `Output`s. `fetch_outputs_async` runs `wlr-randr --json` without blocking. `read_edid` and `_parse_edid` read maker, manufacture date and HDR modes from `/sys/class/drm`. |

### `ui/`: GTK widgets

| File | Task |
|---|---|
| `__init__.py` | Package marker. |
| `_async.py` | `background(work, done)`: runs `work()` on a thread, then `done(result)` on the GTK main loop. |
| `window.py` | `MainWindow(Adw.ApplicationWindow)`: collapsible sidebar (`Adw.OverlaySplitView`), page stack (`Adw.ViewStack`), header bars, app menu. Each sidebar row names the page it shows. |
| `monitor_page.py` | `MonitorControlPage`: the Monitor Control page. Stacks three cards (layout, info, picture controls), wires them together, starts the wlr and ddcutil fetches. |
| `layout_canvas.py` | `LayoutCanvas(Gtk.DrawingArea)`: draws output rectangles scaled to the real desktop. Handles zoom (Ctrl+scroll, buttons), click-to-select, and emits `output-selected`. Holds `MIN_LAYOUT_W`. |
| `info_panel.py` | `InfoPanel`: the "Monitor Information" card. Two columns of read-only `Adw.ActionRow`s filled from the selected output and its EDID. Row list is `_INFO_ROWS`. |
| `picture_controls.py` | `PictureControls`: the "Picture Controls" card. Sliders for `ddc.FEATURES`, plus gamma and color-temperature dropdowns. Reads on selection, writes with a 300 ms debounce, and drops results from older selections. |

## `tests/`

| File | Task |
|---|---|
| `test_smoke.py` | Imports every module, checks that `data_dir()` finds the icons, checks `APP_ID` shape, and checks that the old `data/ui` XML folder stays deleted. |
| `test_wlr.py` | Tests `wlr.parse`, `wlr.parse_json` (including missing `adaptive_sync`), and EDID parsing with a synthetic EDID blob. |

Tests need no display and no monitor. Hardware code is not tested here.

## `tools/`

| File | Task |
|---|---|
| `gen_vcp_catalog.py` | Run by hand on a machine with a monitor. Writes `data/vcp_catalog.json` (every VCP code from `ddcutil vcpinfo`) and `data/vcp_monitors.json` (per-monitor values from `ddcutil getvcp all`). The app does not read these files at runtime. |

## `data/`

| File | Task |
|---|---|
| `icons/hicolor/scalable/apps/io.github.desktopcontrol.svg` | App icon. Found through the icon search path set in `app.py`. |
| `vcp_catalog.json` | Generated by `tools/gen_vcp_catalog.py`. Reference data, not read at runtime. |
| `vcp_monitors.json` | Generated by `tools/gen_vcp_catalog.py`. Snapshot of one machine's monitors. |
| `vcp_codes.json` | Hand-made map `"0x10": "name"`. Not read by any code. |
| `vcp_names.json` | The reverse of `vcp_codes.json`. Not read by any code. |
| `vcp_codes_copy.json` | Duplicate of `vcp_codes.json`. Not read by any code. Safe to delete after checking. |

## Generated and local-only folders (not in git)

- `.venv/`: the virtual environment (`run.sh` or `uv venv`).
- `__pycache__/`, `.pytest_cache/`, `*.egg-info/`: build and test caches.
