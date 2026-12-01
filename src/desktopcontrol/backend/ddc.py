"""DDC/CI access through the ddcutil CLI.

Maps a DRM connector (for example DP-1) to a ddcutil display number and
reads or writes VCP feature values (brightness, contrast, sharpness).
Gamma (0x72) and color preset (0x14) are preset lists: the monitor's
capabilities string gives the SL bytes. Gamma writes as a two-byte value
with SH = 0 (tested on BenQ GW2490: setvcp 72 x0050 .. x00a0 accepted);
color preset writes the one-byte SL value (setvcp 14 x05).
Calls block, so run them from a worker thread, never the GTK main loop.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

_DISPLAY_RE = re.compile(r"^Display (\d+)\s*$")
_CONNECTOR_RE = re.compile(r"DRM_connector:\s+card\d+-(\S+)")
_VALUE_RE = re.compile(r"current value =\s*(\d+),\s*max value =\s*(\d+)")
# Readback regexes: group 1 is the SL byte of the current preset.
_GAMMA_SL_RE = re.compile(r"sl=0x([0-9A-Fa-f]{2})")
# Color readback shows either "(0x05)" or "sl=0x06" depending on ddcutil version.
_COLOR_CUR_RE = re.compile(r"(?:\(0x|sl=0x)([0-9A-Fa-f]{2})")

GAMMA_CODE = "0x72"
COLOR_PRESET_CODE = "0x14"


@dataclass(frozen=True)
class Feature:
    """One adjustable VCP feature. Range comes from the monitor itself."""

    code: str
    label: str


FEATURES: tuple[Feature, ...] = (
    Feature("0x10", "Brightness"),
    Feature("0x12", "Contrast"),
    Feature("0x87", "Sharpness"),
)


# In-flight ddcutil process. Set by _popen() on a worker thread, read by
# cancel() on the GTK thread, so only the reference is shared.
_proc: subprocess.Popen | None = None


def _popen(args: list[str], timeout: int) -> subprocess.CompletedProcess | None:
    """Run one ddcutil call, registered for cancel(); None when it cannot
    start. On timeout the process is killed and stdout discarded.

    ddcutil serializes every instance behind one global lock, so a slow
    call (a monitor that hangs on `capabilities`) blocks all other DDC
    work. cancel() lets a monitor switch kill that straggler.
    """
    global _proc
    try:
        proc = subprocess.Popen(
            ["ddcutil", *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except OSError:
        return None
    _proc = proc
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        out = ""
    finally:
        if _proc is proc:
            _proc = None
    return subprocess.CompletedProcess(proc.args, proc.returncode, out, "")


def cancel() -> None:
    """Kill the in-flight ddcutil call so a monitor switch is not blocked
    behind a straggler from the previous monitor."""
    proc = _proc
    if proc is not None and proc.poll() is None:
        proc.kill()


def _run(args: list[str], timeout: int = 20) -> str:
    """stdout of a ddcutil call, or "" when it cannot run."""
    res = _popen(args, timeout)
    return res.stdout if res is not None else ""


def find_displays() -> dict[str, int]:
    """Return {connector: display number} from `ddcutil detect`.

    Empty dict when ddcutil is missing or no DDC display answers.
    """
    res = _popen(["detect"], 30)
    out = res.stdout if res is not None else ""
    result: dict[str, int] = {}
    number: int | None = None
    for line in out.splitlines():
        m = _DISPLAY_RE.match(line)
        if m:
            number = int(m.group(1))
            continue
        m = _CONNECTOR_RE.search(line)
        if m and number is not None:
            result[m.group(1)] = number
    return result


def get_value(display: int, code: str) -> tuple[int, int] | None:
    """Read (current, maximum) of one VCP feature, or None on failure."""
    out = _run(["--display", str(display), "getvcp", code])
    m = _VALUE_RE.search(out)
    return (int(m.group(1)), int(m.group(2))) if m else None


def get_gamma(display: int) -> int | None:
    """Current gamma preset (SL byte) from getvcp 72, or None."""
    m = _GAMMA_SL_RE.search(_run(["--display", str(display), "getvcp", GAMMA_CODE]))
    return int(m.group(1), 16) if m else None


def capabilities(display: int) -> str:
    """Raw `ddcutil capabilities` output for one display, or "".

    Raw dump only; see presets.get() for the cached parse.
    """
    return _run(["--display", str(display), "capabilities"], timeout=30)


def get_color_preset(display: int) -> int | None:
    """Current color preset (SL byte) from getvcp 14, or None.

    Handles both "(0x05)" and "sl=0x06" readback forms.
    """
    m = _COLOR_CUR_RE.search(
        _run(["--display", str(display), "getvcp", COLOR_PRESET_CODE])
    )
    return int(m.group(1), 16) if m else None


def set_value(display: int, code: str, value: int) -> bool:
    """Write one VCP feature value. True when ddcutil exits 0.

    Gamma: value is the preset SL byte, sent as x00SS (SH = 0).
    Color preset: value is the preset SL byte, sent as xSS (one byte).
    """
    if code == GAMMA_CODE:
        arg = f"x{value:04x}"
    elif code == COLOR_PRESET_CODE:
        arg = f"x{value:02x}"
    else:
        arg = str(value)
    res = _popen(["--display", str(display), "setvcp", code, arg], 20)
    return res is not None and res.returncode == 0
