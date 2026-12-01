# Desktop-Control: developer docs

Desktop-Control is a native Wayland app (Python, GTK 4, libadwaita). Each
sidebar page is a **feature**. Today there is one: **Monitor Control**
(layout canvas, monitor info, DDC/CI picture controls). Planned: Wi-Fi,
Bluetooth, theme.

These docs are for people who want to understand the code and send
changes. Read them in this order:

| # | Doc | Read it to learn |
|---|---|---|
| 1 | [architecture.md](architecture.md) | Features, layers, shared code, threading, startup flow |
| 2 | [repo-layout.md](repo-layout.md) | Folder map at a glance |
| 3 | [how-to-change.md](how-to-change.md) | Generic changes: add a feature, window, shared code, tooling |
| 4 | [development.md](development.md) | Setup, running, tests, formatting, git hooks |

Per-feature code structure (file map, symbols, "if you want to change X"):

| Feature | Doc |
|---|---|
| Monitor Control | [monitor/code-structure.md](monitor/code-structure.md) |

## Glossary

- **DDC/CI**: protocol that lets software read and write monitor settings
  over the display cable (I2C). Brightness is one "VCP feature".
- **VCP code**: hex id of a monitor feature, e.g. `0x10` brightness,
  `0x12` contrast, `0x87` sharpness, `0x72` gamma, `0x14` color preset.
- **ddcutil**: the CLI that talks DDC/CI. The app shells out to it.
- **capabilities**: monitor's self-description (`ddcutil capabilities`),
  lists which values a feature accepts.
- **SL byte**: the low byte of a VCP value; presets are written as SL bytes.
- **wlr-randr**: CLI for wlroots/Hyprland-style compositors. Reports
  outputs, modes, position, scale. Used for the layout canvas.
- **connector**: the port name of a display, e.g. `DP-1`, `HDMI-A-1`.
- **display number**: ddcutil's own index of a DDC display (`--display 2`).
  Mapped to a connector by `ddcutil detect`.
- **EDID**: monitor identity blob (maker, manufacture date, HDR support),
  read from `/sys/class/drm`.
- **libadwaita (Adw)**: GNOME widget library: rows, clamps, split views.

## Ground rules

- Never block the GTK main loop. Run `ddcutil` and other subprocesses off
  the main thread (see [architecture.md](architecture.md#threading-model)).
- Respect the layer order (core → backend → ui → shell). See
  [architecture.md](architecture.md#layers).
- Do not hardcode monitor models. Presets come from each monitor's own
  capabilities.
