> **Note:** These docs are mostly AI-generated.

# Architecture

Quanta has one core. Every feature is a package that plugs into the core
through a registry. The shell never changes when a feature is added.

## Repo tree

```
quanta/
├── src/quanta/
│   ├── __init__.py          pins GTK and libadwaita versions before any import
│   ├── __main__.py          lets `python -m quanta` start the app
│   ├── main.py              parses command-line options and starts the app
│   ├── app.py               creates the application, actions and main window
│   ├── install.py           installs or removes the desktop entry, icon and metainfo
│   ├── shared/              code used by more than one feature
│   │   ├── __init__.py      describes the shared package and its import rule
│   │   ├── core/
│   │   │   ├── __init__.py  describes the shared pure-logic package
│   │   │   ├── paths.py     finds data files shipped with the app
│   │   │   └── util.py      formats values with no I/O or GTK
│   │   └── ui/
│   │       ├── __init__.py  describes the shared GTK package
│   │       ├── feature.py   defines the Feature contract every feature fills
│   │       ├── window.py    builds the sidebar and page stack from the features
│   │       └── async_.py    runs blocking work off the GTK main loop
│   └── features/            one package per feature
│       ├── __init__.py      describes the features package
│       ├── registry.py      lists the features the app shows
│       └── [feature]/       one feature package
│           ├── __init__.py  defines FEATURE, the single entry point
│           ├── core/
│           │   └── __init__.py  describes the feature's pure-logic package
│           ├── backend/
│           │   └── __init__.py  describes the feature's system-access package
│           └── ui/
│               └── __init__.py  describes the feature's GTK widget package
├── tests/                   pytest tests that mirror the package layout
├── tools/                   developer scripts the app never imports
├── data/                    runtime assets such as the app icon
├── code_docs/               developer documentation
├── pyproject.toml           project metadata, dependencies and tool settings
├── Makefile                 format, check, test and hook commands
├── run.sh                   first-time setup and launch
└── dev.sh                   restarts the app when source files change
```

## Layers

Each feature has three layers. Shared code follows the same layers.

| Layer | Holds | Rule |
| --- | --- | --- |
| `core` | Pure logic and data models | Standard library only. No GTK, no subprocess. |
| `backend` | System access: subprocesses, Gio, files | No widgets. |
| `ui` | GTK widgets | Calls the backend. The backend never calls the UI. |

The shell ([`app.py`](../src/quanta/app.py), [`main.py`](../src/quanta/main.py)) only wires things together.

## Rules

1. **Features never import each other.** Shared code goes in [`shared/`](../src/quanta/shared/).
2. **[`shared/`](../src/quanta/shared/) never imports [`features/`](../src/quanta/features/).** The window receives the feature
   list as an argument, so it stays generic.
3. **The registry is the only feature list.** [`features/registry.py`](../src/quanta/features/registry.py) holds
   it. Adding a feature means adding one package and one line there.
4. **Each feature exposes `FEATURE`.** It follows the `Feature` contract in
   [`shared/ui/feature.py`](../src/quanta/shared/ui/feature.py).

## Startup

```
app.py  activate
 └─ MainWindow(FEATURES)                 shared/ui/window.py
     ├─ for each Feature, sorted by order:
     │    ├─ feature.build_page()       → added to the page stack
     │    └─ sidebar row named feature.id
     └─ select the first row
```

## Threading

1. Blocking work runs off the main loop. Use
   [`async_.background(work, done)`](../src/quanta/shared/ui/async_.py). It runs `work()` on a
   thread and calls `done(result)` on the GTK main loop.
2. Never call a subprocess directly from a signal handler or a widget method.
3. Prefer non-blocking `Gio.Subprocess` calls when they fit.

## State

| State | Owner | Lifetime |
| --- | --- | --- |
| Feature list | [`features/registry.FEATURES`](../src/quanta/features/registry.py) | Process |
| Window and its pages | [`MainWindow`](../src/quanta/shared/ui/window.py) | Until the window closes |

Each feature documents its own state in its own folder under [`code_docs/`](.). See [repo-layout.md](repo-layout.md) for the full folder map.
