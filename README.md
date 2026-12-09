<p align="center">
  <img src="src/quanta/data/icons/hicolor/scalable/apps/io.github.quanta.svg" width="128" alt="Quanta logo">
</p>

<h1 align="center">Quanta</h1>

<p align="center">
  A native Wayland control center for your desktop, built with GTK 4 and libadwaita.
</p>

![Monitor layout preview](preview.png)

## ✨ What it is

Quanta is an all-in-one desktop settings control app for Linux Wayland.
It brings system settings together in one native window, with one sidebar
page per feature. Today it covers monitor layout, monitor information, and
monitor picture controls, with Wi-Fi, Bluetooth, and theme settings planned.

Most vendor OSD software, such as Gigabyte Control Center and BenQ Display Pilot, does not run on Linux. Quanta fills that gap with a native alternative.

## 🖥️ Current features

### Monitor Control

- **Picture controls (DDC/CI):** adjust your monitor's on-screen display
  settings, such as brightness, contrast and sharpness, directly from the
  desktop instead of using the monitor's OSD menu buttons. Gamma and
  color-temperature presets are also available. Each monitor's own
  capabilities decide which controls appear.

## 🗺️ Roadmap

- [ ] 📶 **Wi-Fi:** scan, connect and manage networks
- [ ] 🔵 **Bluetooth:** pair and manage devices
- [ ] 🎨 **Theme:** appearance and accent color control

Ideas and feature requests are welcome in the issue tracker.

## 🧰 Tech stack

| Layer                 | Technology                                                     |
| --------------------- | -------------------------------------------------------------- |
| Language              | 🐍 Python 3.11+                                                |
| UI toolkit            | 🪟 GTK 4 and libadwaita, through PyGObject                     |
| Display               | 🖼️ `wlr-randr` (wlroots compositors such as Hyprland and Sway) |
| Monitor control       | 🔆 `ddcutil` (DDC/CI over I²C)                                 |
| Dependency management | 📦 uv                                                          |
| Formatting and tests  | 🧹 ruff, pytest                                                |

The app has no runtime dependencies from PyPI. GTK and PyGObject come from
your system packages.



## 🤝 Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before you start.

> [!IMPORTANT]
> **Agentic coding is welcome. Vibe coding is not.**
>
> Using AI tools to write, refactor or test code is fine. Accepting code
> you have not read, run or understood is not. You own every line you
> submit: review it, test it on real hardware where it matters, and be able
> to explain every change in the review.

## 🙌 Acknowledgements

- [HyprMod](https://github.com/BlueManCZ/hyprmod)
