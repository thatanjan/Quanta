<p align="center">
  <img src="data/icons/hicolor/scalable/apps/io.github.desktopcontrol.svg" width="128" alt="Desktop-Control logo">
</p>

<h1 align="center">Desktop-Control</h1>

<p align="center">
  A native Wayland control center for your desktop, built with GTK 4 and libadwaita.
</p>

![Monitor layout preview](preview.png)

## ✨ What it is

Desktop-Control is a settings app for Linux Wayland sessions. It looks and
behaves like a GNOME app: a collapsible sidebar, one page per feature, and
native libadwaita widgets. It is written in Python and talks to the system
through standard tools (`wlr-randr`, `ddcutil`), not through a daemon.

Each sidebar page is a **feature**. Features are isolated in their own
folders, so new ones can be added without touching the rest of the app.

## 🖥️ Current features

### Monitor Control

- **Display layout:** draws every connected output at its real position,
  size and scale (from `wlr-randr`). Zoom with buttons or Ctrl+scroll, and
  click a monitor to select it.
- **Monitor information:** make, model, resolution, refresh rate, scale,
  rotation, panel type, adaptive sync and HDR support. Manufacturer and
  manufacture date come from the monitor's EDID.
- **Picture controls (DDC/CI):** brightness, contrast and sharpness sliders,
  plus gamma and color-temperature presets. Each monitor's own capabilities
  decide which presets appear. Nothing is hardcoded per model.

## 🗺️ Roadmap

- [ ] 📶 **Wi-Fi:** scan, connect and manage networks
- [ ] 🔵 **Bluetooth:** pair and manage devices
- [ ] 🎨 **Theme:** appearance and accent color control

Ideas and feature requests are welcome in the issue tracker.

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Language | 🐍 Python 3.11+ |
| UI toolkit | 🪟 GTK 4 and libadwaita, through PyGObject |
| Display | 🖼️ `wlr-randr` (wlroots compositors such as Hyprland and Sway) |
| Monitor control | 🔆 `ddcutil` (DDC/CI over I²C) |
| Dependency management | 📦 uv |
| Formatting and tests | 🧹 ruff, pytest |

The app has no runtime dependencies from PyPI. GTK and PyGObject come from
your system packages.

## 🧭 Project structure

```
src/desktopcontrol/
├── app.py, main.py        application shell
├── shared/                code used by more than one feature
└── features/
    ├── registry.py        the list of features shown in the sidebar
    └── monitor/           Monitor Control (core, backend, ui)
```

Features follow three layers: `core` (pure logic), `backend` (system
calls), `ui` (GTK widgets). Read the developer docs for details.

## 📚 Documentation

- [Developer docs](code_docs/README.md): architecture, repository layout,
  how to change things, development workflow.
- [Monitor Control code structure](code_docs/monitor/code-structure.md):
  file map, key symbols, DDC safety notes.

## 🤝 Contributing

Contributions are welcome. Before you start, read the
[developer docs](code_docs/README.md), especially the ground rules in
[architecture.md](code_docs/architecture.md).

> [!IMPORTANT]
> **Agentic coding is welcome. Vibe coding is not.**
>
> Using AI tools to write, refactor or test code is fine. Accepting code
> you have not read, run or understood is not. You own every line you
> submit: review it, test it on real hardware where it matters, and be able
> to explain every change in the review.

### Workflow

1. Open an issue first for larger changes, so we can agree on the approach.
2. Keep changes small and focused. One feature or fix per pull request.
3. Follow the layer rules: no GTK in `core/` or `backend/`, and no imports
   from `features/` into `shared/`.
4. Format and test before you push:

   ```bash
   make format   # apply ruff formatting
   make check    # fail if formatting differs
   make test     # run the test suite
   make hooks    # enable the pre-push hook (once per clone)
   ```

5. Use [Conventional Commits](https://www.conventionalcommits.org/) for
   commit messages, for example `feat(monitor): add HDR badge`.
6. Describe what changed and why, and how you tested it.

> [!NOTE]
> Tests run without a display or a monitor. Hardware behavior (DDC/CI,
> wlr-randr) must be checked by hand on a real machine. Say in the pull
> request which hardware you tested on.

> [!WARNING]
> DDC/CI writes change real monitor settings. Test with a safe value and
> note the original value so you can restore it. A hung `ddcutil` call can
> freeze every monitor, so read [the DDC safety notes](code_docs/monitor/code-structure.md#ddc-safety)
> before touching that code.

## 🙌 Acknowledgements

Built on the GNOME platform: [GTK](https://www.gtk.org/),
[libadwaita](https://gnome.pages.gitlab.gnome.org/libadwaita/) and
[PyGObject](https://pygobject.gnome.org/). Monitor control is powered by
[ddcutil](https://www.ddcutil.com/) and layout data by
[wlr-randr](https://gitlab.freedesktop.org/emersion/wlr-randr).
