<h1 align="center">Quanta</h1>

<p align="center">
  A native Wayland control center for your desktop, built with GTK 4 and libadwaita.
</p>

![Monitor layout preview](./preview.png)

> [!WARNING]
> This software is at a very early stage. Expect bugs and breaking changes.

## ✨ What it is

Quanta is an all-in-one desktop settings control app for Linux Wayland.
It brings system settings together in one native app. Today it covers monitor OSD control(Limited), monitor information, and
monitor picture controls, with Wi-Fi, Bluetooth, and theme settings planned.

Most vendor OSD software, such as Gigabyte Control Center and BenQ Display Pilot, does not run on Linux. Quanta fills that gap with a native alternative.

## 🖥️ Current features

### Monitor Control

- **Picture controls (DDC/CI):** adjust your monitor's on-screen display
  settings, such as brightness, contrast and sharpness, directly from the
  desktop instead of using the monitor's OSD menu buttons. Features are limited to [ddcutil](http://ddcutil.com/).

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

## Installation

First make sure you have the system packages installed:

```sh
# Arch
sudo pacman -S gobject-introspection cairo gtk4 libadwaita
# Debian / Ubuntu
sudo apt install libgirepository-2.0-dev libcairo2-dev gir1.2-gtk-4.0 gir1.2-adw-1
# Fedora
sudo dnf install gobject-introspection-devel cairo-gobject-devel gtk4 libadwaita
```

Install feature-specific packages only for the features you plan to use. You
can leave out a package if you do not need its feature. For now, it's just ddcutil.

```sh
# Arch
sudo pacman -S ddcutil
# Debian / Ubuntu
sudo apt install ddcutil
# Fedora
sudo dnf install ddcutil
```

- `ddcutil`: For monitor osd control

For installing Quanta, run:

```sh
curl -LsSf https://raw.githubusercontent.com/thatanjan/quanta/main/install.sh | sh
```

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
