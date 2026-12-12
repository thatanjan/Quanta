> **Note:** These docs are mostly AI-generated.

# Quanta: developer docs

Quanta is an all-in-one desktop settings control app for Linux Wayland.
It brings system settings together in one native window, with one sidebar
page per feature. Today it covers monitor layout, monitor information, and
monitor picture controls, with Wi-Fi, Bluetooth, and theme settings planned.

Most vendor OSD software, such as Gigabyte Control Center and BenQ Display Pilot, does not run on Linux. Quanta fills that gap with a native alternative.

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