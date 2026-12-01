#!/usr/bin/env bash
# Convenience launcher: creates the venv on first run, then starts the app.
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -d .venv ]]; then
    echo "Creating virtual environment (with system-site-packages for PyGObject)..."
    uv venv --system-site-packages .venv
    uv pip install --quiet --python .venv/bin/python -e ".[dev]"
fi

exec .venv/bin/python -m desktopcontrol "$@"
