"""Application entry point."""

from __future__ import annotations

import argparse
import sys

from gi.repository import Gio

from . import __version__
from .app import QuantaApp

APP_ID = "io.github.quanta"


def main() -> int:
    """Parse CLI arguments and run the application; returns the exit code."""
    parser = argparse.ArgumentParser(prog="quanta", description="quanta")
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "--app-id",
        default=APP_ID,
        help="Override the application ID (useful when running unpackaged).",
    )
    # Unknown flags are left for GTK, which parses its own options (--gapplication-*).
    args, extra = parser.parse_known_args()

    flags = Gio.ApplicationFlags.DEFAULT_FLAGS
    app = QuantaApp(application_id=args.app_id, flags=flags)
    return app.run([args.app_id, *extra])


if __name__ == "__main__":
    sys.exit(main())
