"""Monitor information via wlr-randr (wlr-output-management protocol).

Runs wlr-randr and reads sysfs. Fetch is async via Gio.Subprocess so the UI
never blocks. Parsing lives in ``..core``.
"""

from __future__ import annotations

import glob
from typing import Callable

from gi.repository import Gio, GLib

from ..core.edid import _parse_edid
from ..core.outputs import Output, parse_json


def read_edid(connector: str) -> dict | None:
    """Read + parse the EDID of a connector from sysfs.

    Returns {"mfg": str, "date": str, "hdr": [str, ...]} or None when the
    EDID is missing/unreadable (needs read access to /sys/class/drm).
    """
    for path in glob.glob(f"/sys/class/drm/card*-{connector}/edid"):
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            return None
        if len(data) < 128 or data[:8] != b"\x00\xff\xff\xff\xff\xff\xff\x00":
            return None
        return _parse_edid(data)
    return None


def fetch_outputs_async(callback: Callable[[list[Output], str | None], None]) -> None:
    """Run wlr-randr asynchronously. Calls callback(outputs, error)."""

    def _done(proc: Gio.Subprocess, result) -> None:
        """Subprocess finish: parse JSON stdout, hand result to callback."""
        try:
            ok, stdout, _stderr = proc.communicate_utf8_finish(result)
        except GLib.Error as e:  # pragma: no cover
            callback([], str(e))
            return
        if not ok or proc.get_exit_status() != 0:
            callback(
                [], "wlr-randr failed; is it installed and running on wlroots/Hyprland?"
            )
            return
        try:
            callback(parse_json(stdout or ""), None)
        except (ValueError, KeyError) as e:
            callback([], f"could not parse wlr-randr JSON: {e}")

    try:
        proc = Gio.Subprocess.new(
            ["wlr-randr", "--json"],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE,
        )
    except Exception as e:
        callback([], f"could not run wlr-randr: {e}")
        return
    proc.communicate_utf8_async(None, None, _done)
