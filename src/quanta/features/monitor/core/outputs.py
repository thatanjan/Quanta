"""Pure data model and parsers for wlr-randr output (no I/O, no GTK).

Parses `wlr-randr` stdout into Output dataclasses.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field


@dataclass
class Mode:
    """One video mode: pixel size plus refresh rate in Hz."""

    width: int
    height: int
    refresh: float  # Hz


@dataclass
class Output:
    """One display output (connector) with its modes, placement and details."""

    name: str  # connector, e.g. "DP-1"
    description: str = ""
    make: str = ""
    model: str = ""
    serial: str = ""
    enabled: bool = False
    modes: list[Mode] = field(default_factory=list)
    preferred: Mode | None = None
    current: Mode | None = None
    position: tuple[int, int] = (0, 0)
    transform: str = "normal"
    scale: float = 1.0
    physical_size: tuple[int, int] | None = None  # mm (width, height)
    adaptive_sync: bool | None = None  # None = not reported / unsupported

    @property
    def display_name(self) -> str:
        """Human-friendly name: model, else description, else connector."""
        return self.model or self.description or self.name

    @property
    def max_refresh(self) -> float | None:
        """Highest refresh rate among all modes this output reports."""
        return max((m.refresh for m in self.modes), default=None)


# "1920x1080 px, 143.998 Hz" plus optional "(current, preferred)" flags.
_MODE_RE = re.compile(r"^(\d+)x(\d+) px, ([\d.]+) Hz")


def parse(text: str) -> list[Output]:
    """Parse `wlr-randr` output into a list of Outputs."""
    outputs: list[Output] = []
    cur: Output | None = None
    for line in text.splitlines():
        if not line.strip():
            continue
        # Output headers are unindented; all detail lines are indented.
        if not line[0].isspace():
            m = re.match(r'^(\S+)(?:\s+"(?P<desc>.*)")?\s*$', line)
            if m:
                cur = Output(name=m.group(1), description=m.group("desc") or "")
                outputs.append(cur)
            continue
        if cur is None:
            continue
        s = line.strip()
        if s.startswith("Make:"):
            cur.make = s[5:].strip()
        elif s.startswith("Model:"):
            cur.model = s[6:].strip()
        elif s.startswith("Serial:"):
            cur.serial = s[7:].strip()
        elif s.startswith("Enabled:"):
            cur.enabled = s[8:].strip() == "yes"
        elif s.startswith("Modes:"):
            pass
        elif m := _MODE_RE.match(s):
            mode = Mode(int(m.group(1)), int(m.group(2)), float(m.group(3)))
            cur.modes.append(mode)
            # Flags are the trailing parenthesized list, e.g. "(current, preferred)".
            flags = set()
            if "(" in s and s.endswith(")"):
                flags = {f.strip() for f in s[s.index("(") + 1 : -1].split(",")}
            if "current" in flags:
                cur.current = mode
            if "preferred" in flags:
                cur.preferred = mode
        elif s.startswith("Position:"):
            x, _, y = s[9:].strip().partition(",")
            try:
                cur.position = (int(x), int(y.strip()))
            except ValueError:
                pass
        elif s.startswith("Transform:"):
            cur.transform = s[10:].strip()
        elif s.startswith("Scale:"):
            try:
                cur.scale = float(s[6:].strip())
            except ValueError:
                pass
    return outputs


def parse_json(text: str) -> list[Output]:
    """Parse `wlr-randr --json` output into a list of Outputs."""
    outputs: list[Output] = []
    for o in json.loads(text):
        out = Output(
            name=o["name"],
            description=o.get("description", ""),
            make=o.get("make", ""),
            model=o.get("model", ""),
            serial=o.get("serial", ""),
            enabled=bool(o.get("enabled", False)),
            transform=o.get("transform", "normal"),
            scale=float(o.get("scale", 1.0)),
            adaptive_sync=o.get("adaptive_sync"),
        )
        pos = o.get("position") or {}
        try:
            out.position = (int(pos.get("x", 0)), int(pos.get("y", 0)))
        except (TypeError, ValueError):
            pass
        ps = o.get("physical_size") or {}
        if ps.get("width") and ps.get("height"):
            out.physical_size = (int(ps["width"]), int(ps["height"]))
        for m in o.get("modes", []):
            mode = Mode(int(m["width"]), int(m["height"]), float(m["refresh"]))
            out.modes.append(mode)
            if m.get("current"):
                out.current = mode
            if m.get("preferred"):
                out.preferred = mode
        outputs.append(out)
    return outputs
