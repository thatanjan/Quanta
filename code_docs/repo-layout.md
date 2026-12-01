# Repository layout

A map of the repo at folder level. Each feature has its own file-by-file
doc under `code_docs/<feature>/`.

```
display-mon/
├── src/desktopcontrol/    the app package
│   ├── app.py, main.py    shell: application and command line
│   ├── shared/            code used by more than one feature
│   └── features/          one folder per sidebar feature
│       ├── registry.py    the list of features the app shows
│       └── monitor/       Monitor Control
├── tests/                 pytest tests, mirror the package layout
├── tools/                 developer scripts, not run by the app
├── data/                  runtime assets (app icon)
├── code_docs/             this documentation
├── .githooks/             git hooks (enabled with `make hooks`)
├── pyproject.toml         project metadata, dependencies, tool config
├── uv.lock                locked dependency versions
├── Makefile               format, check, test, hooks
├── run.sh                 first-time setup + launch
└── dev.sh                 relaunch on file changes
```

## Top level

| Path | Task |
|---|---|
| `src/desktopcontrol/` | The app. Split into shell, `shared/`, and `features/`. |
| `tests/` | Tests. Need no display and no hardware. |
| `tools/` | Developer scripts. The app never imports them. |
| `data/` | Runtime assets. Currently only the icon. |
| `code_docs/` | Developer documentation (this folder). |
| `.githooks/` | Versioned git hooks. Enabled once per clone with `make hooks`. |
| `pyproject.toml` | Package name, Python version, dependencies, `dev` extras, the `desktop-control` script, ruff and pytest settings. |
| `uv.lock` | Exact dependency versions. Commit it. |
| `Makefile` | Short commands. See [development.md](development.md#4-test-and-format). |
| `run.sh` | Creates `.venv` (with system site packages, which PyGObject needs), installs in editable mode, starts the app. |
| `dev.sh` | Restarts the app on changes in `src/`, `data/`, `tests/`, `pyproject.toml`. Needs `inotify-tools`. |
| `README.md` | User-facing install and run instructions. |
| `filedoc.md` | Older per-file notes. Partly out of date; `code_docs/` is the reference. |

## Package layout

```
src/desktopcontrol/
├── __init__.py, __main__.py, main.py, app.py    shell
├── shared/
│   ├── core/        paths.py, util.py           pure helpers
│   └── ui/          window.py, feature.py, async_.py
└── features/
    ├── registry.py                              FEATURES list
    └── monitor/
        ├── __init__.py                          FEATURE object
        ├── core/                                pure logic
        ├── backend/                             hardware access
        └── ui/                                  GTK widgets
```

### Shell

Entry points and the application object. Wiring only.

- `__init__.py`: pins GTK 4 and libadwaita 1 before any import.
- `main.py`: command-line options and `APP_ID`.
- `app.py`: `Adw.Application`, actions, shortcuts, About dialog, and the
  call that builds the window from `FEATURES`.

### `shared/`

Code that more than one feature uses. Nothing here knows a specific
feature.

- `shared/core/`: `paths.py` (locates `data/`), `util.py` (formatting).
- `shared/ui/`: `window.py` (sidebar, page stack, header bars),
  `feature.py` (the `Feature` contract), `async_.py` (run work off the GTK
  thread).

Rule: a widget or helper moves to `shared/` only when a second feature
needs it.

### `features/`

- `registry.py`: the only place that lists features. The window reads it.
- `features/<name>/`: one feature. Inside, the layers are `core/` (pure),
  `backend/` (hardware), `ui/` (GTK). The package `__init__.py` exports
  `FEATURE`.

Current features:

| Feature | Doc |
|---|---|
| Monitor Control (`features/monitor/`) | [monitor/code-structure.md](monitor/code-structure.md) |

### Tests

`tests/test_smoke.py` checks imports, the icon path, and the app ID.
Feature tests go under `tests/features/<name>/`, for example
`tests/features/monitor/test_wlr.py`.

### Tools

`tools/gen_vcp_catalog.py` is a hand-run script that queries `ddcutil` on a
real machine and writes JSON into `data/`. The app does not read that
output.

## Layers

The layer rules (core, backend, ui, shell) and why they exist are in
[architecture.md](architecture.md#layers).
