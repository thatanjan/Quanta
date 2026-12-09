"""Register or remove Quanta's XDG desktop entry, metainfo and icon.

Wheel installs (``uv tool install``, ``pipx install``) put the ``quanta``
binary on ``$PATH`` but leave ``$XDG_DATA_HOME`` alone, so the launcher and
icon never reach app menus. This module copies those assets out of the
bundled ``quanta/data`` tree into the user's data directory and removes them
again on request.

Nothing here imports ``gi`` or installs system packages. Missing GTK
libraries are reported with the command to run, and the user runs it.
"""

from __future__ import annotations

import glob
import importlib.util
import os
import re
import shutil
import subprocess
from pathlib import Path

from .shared.core.paths import data_dir

APP_ID = "io.github.quanta"
COMMAND = "quanta"
DESKTOP_FILE = f"{APP_ID}.desktop"
METAINFO_FILE = f"{APP_ID}.metainfo.xml"
ICON_FILE = f"{APP_ID}.svg"

_EXEC_LINE = re.compile(r"^Exec=.*$", re.MULTILINE)

_GTK_TYPELIBS = ("Gtk-4.0.typelib", "Adw-1.typelib")

_GTK_HINTS = {
    "debian": "sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1",
    "fedora": "sudo dnf install python3-pygobject gtk4 libadwaita",
    "arch": "sudo pacman -S python-gobject gtk4 libadwaita",
}


def _xdg_data_home() -> Path:
    raw = os.environ.get("XDG_DATA_HOME")
    if raw:
        return Path(raw)
    return Path.home() / ".local" / "share"


def _dest_map() -> list[tuple[Path, Path]]:
    """Source-in-package → destination-under-$XDG_DATA_HOME pairs."""
    src = data_dir()
    home = _xdg_data_home()
    return [
        (
            src / "applications" / DESKTOP_FILE,
            home / "applications" / DESKTOP_FILE,
        ),
        (
            src / "metainfo" / METAINFO_FILE,
            home / "metainfo" / METAINFO_FILE,
        ),
        (
            src / "icons" / "hicolor" / "scalable" / "apps" / ICON_FILE,
            home / "icons" / "hicolor" / "scalable" / "apps" / ICON_FILE,
        ),
    ]


def _pin_exec(desktop_file: Path) -> None:
    """Point ``Exec=`` at the resolved binary.

    App menus often start without ``~/.local/bin`` on ``$PATH``, so a bare
    ``Exec=quanta`` fails to launch a uv or pipx install.
    """
    binary = shutil.which(COMMAND)
    if binary is None or re.search(r"[\s\"'\\;$`]", binary):
        # Keep the bare name when the path would need desktop-entry escaping.
        return
    text = desktop_file.read_text(encoding="utf-8")
    desktop_file.write_text(
        _EXEC_LINE.sub(lambda _: f"Exec={binary}", text), encoding="utf-8"
    )


def _refresh_caches(home: Path) -> None:
    """Ask the desktop caches to pick up changes. Failures are harmless."""
    if shutil.which("update-desktop-database"):
        subprocess.run(
            ["update-desktop-database", str(home / "applications")],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    icon_theme = home / "icons" / "hicolor"
    if shutil.which("gtk-update-icon-cache") and icon_theme.is_dir():
        subprocess.run(
            ["gtk-update-icon-cache", "-q", "-t", str(icon_theme)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )


def _distro_family() -> str:
    try:
        text = Path("/etc/os-release").read_text(encoding="utf-8")
    except OSError:
        return ""
    fields = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
    ids = f"{fields.get('ID', '')} {fields.get('ID_LIKE', '')}".strip('"')
    for family in ("debian", "fedora", "arch"):
        if family in ids or (family == "debian" and "ubuntu" in ids):
            return family
    return ""


def _gtk_typelibs_present() -> bool:
    patterns = [
        "/usr/lib*/girepository-1.0",
        "/usr/lib*/*/girepository-1.0",
        "/usr/local/lib*/girepository-1.0",
    ]
    dirs = [d for pattern in patterns for d in glob.glob(pattern)]
    return all(
        any(os.path.exists(os.path.join(d, lib)) for d in dirs) for lib in _GTK_TYPELIBS
    )


def _warn_missing_gtk() -> None:
    """Print a warning when the GTK runtime looks incomplete. Never installs."""
    missing = []
    if not _gtk_typelibs_present():
        missing.append("GTK 4 and libadwaita typelibs")
    if importlib.util.find_spec("gi") is None:
        missing.append("PyGObject (python 'gi' module)")
    if not missing:
        return

    print(f" ! missing: {', '.join(missing)}")
    print(" ! quanta cannot start until these system packages are installed.")
    hint = _GTK_HINTS.get(_distro_family())
    if hint:
        print(f" ! run: {hint}")
    else:
        print(" ! install PyGObject, GTK 4 and libadwaita with your package manager.")


def install(*, quiet: bool = False) -> int:
    """Copy the bundled desktop assets into the user's data home."""
    home = _xdg_data_home()
    if not quiet:
        print(f">> Registering {DESKTOP_FILE} under {home}")
    for src, dest in _dest_map():
        if not src.exists():
            print(f" ! source missing: {src}")
            return 1
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        if dest.name == DESKTOP_FILE:
            _pin_exec(dest)
        if not quiet:
            print(f" + {dest}")
    _refresh_caches(home)

    if shutil.which(COMMAND) is None:
        print(f" ! '{COMMAND}' is not on PATH; launcher uses the bare name.")
        print(" ! add ~/.local/bin to PATH and run --install again.")
    _warn_missing_gtk()
    return 0


def uninstall(*, quiet: bool = False) -> int:
    """Remove the user-scope assets. System files under /usr/share stay."""
    home = _xdg_data_home()
    if not quiet:
        print(f">> Removing Quanta desktop files from {home}")
    removed = 0
    for _, dest in _dest_map():
        # Guard: never delete anything outside $XDG_DATA_HOME.
        try:
            dest.relative_to(home)
        except ValueError:
            continue
        if dest.exists():
            dest.unlink()
            removed += 1
            if not quiet:
                print(f" - {dest}")
    _refresh_caches(home)
    if not quiet and not removed:
        print(" (nothing to remove)")
    return 0
