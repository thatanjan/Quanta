"""Run blocking work off the GTK main loop."""

from __future__ import annotations

import threading

from gi.repository import GLib


def background(work, done) -> None:
    """Run work() in a daemon thread, then call done(result) on the GTK
    main loop. Keeps blocking ddcutil calls off the UI thread."""

    def run() -> None:
        """Thread body: run work(), then schedule done() on the main loop."""
        result = work()
        GLib.idle_add(done, result)

    threading.Thread(target=run, daemon=True).start()
