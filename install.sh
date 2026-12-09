#!/usr/bin/env sh
# Convenience installer for Quanta.
#
# Default: detect uv or pipx (bootstrap uv from https://astral.sh/uv if
# neither is available), install or upgrade quanta, and register its
# desktop entry, metainfo and icon under $XDG_DATA_HOME.
#
# Pass --uninstall to remove the desktop entry and uninstall the package.
#
# Override the install source with QUANTA_SOURCE, e.g.:
#   QUANTA_SOURCE=quanta sh install.sh   # once published to PyPI

set -eu

PACKAGE='quanta'
COMMAND='quanta'
SOURCE="${QUANTA_SOURCE:-git+https://github.com/thatanjan/Quanta.git}"
ACTION='install'

usage() {
    cat <<'EOF'
Usage: install.sh [--uninstall] [--help]

  (no args)       Install or upgrade quanta, then register desktop entry.
  --uninstall     Remove the desktop entry and uninstall quanta.

Environment:
  QUANTA_SOURCE   Override install source
                  (default: git+https://github.com/thatanjan/Quanta.git)
EOF
}

for arg in "$@"; do
    case "$arg" in
        --uninstall) ACTION='uninstall' ;;
        --help|-h) usage; exit 0 ;;
        *) printf 'Unknown argument: %s\n' "$arg" >&2; usage >&2; exit 2 ;;
    esac
done

err() { printf '%s\n' "$*" >&2; }
have() { command -v "$1" >/dev/null 2>&1; }

bootstrap_uv() {
    err "Neither 'uv' nor 'pipx' is available."
    # Use /dev/tty so prompts work when this script is invoked via curl|sh.
    if [ ! -r /dev/tty ]; then
        err 'No terminal available for the bootstrap prompt.'
        err 'Install uv (https://astral.sh/uv) or pipx, then re-run this script.'
        exit 1
    fi
    printf 'Bootstrap uv from https://astral.sh/uv ? [Y/n] ' > /dev/tty
    read -r ans < /dev/tty
    case "$ans" in
        [Nn]*) err 'Aborted. Install uv or pipx, then re-run this script.'; exit 1 ;;
    esac
    curl -LsSf https://astral.sh/uv/install.sh | sh
    if [ -f "$HOME/.local/bin/env" ]; then
        # shellcheck source=/dev/null
        . "$HOME/.local/bin/env"
    else
        PATH="$HOME/.local/bin:$PATH"
        export PATH
    fi
    have uv || { err 'uv installation failed.'; exit 1; }
}

# Sets INSTALLER rather than echoing it: a command substitution would run
# bootstrap_uv in a subshell and lose the PATH update it makes.
pick_installer() {
    if have uv; then INSTALLER=uv; return; fi
    if have pipx; then INSTALLER=pipx; return; fi
    bootstrap_uv
    INSTALLER=uv
}

is_installed_uv() {
    uv tool list 2>/dev/null | awk '{print $1}' | grep -qx "$PACKAGE"
}

is_installed_pipx() {
    pipx list --short 2>/dev/null | awk '{print $1}' | grep -qx "$PACKAGE"
}

do_install() {
    pick_installer
    printf '>> Using %s\n' "$INSTALLER"

    if [ "$INSTALLER" = uv ]; then
        if is_installed_uv; then printf '>> Reinstalling %s\n' "$PACKAGE"
        else printf '>> Installing %s\n' "$PACKAGE"; fi
        # Reinstall, not upgrade: upgrade can re-resolve dependencies while
        # leaving the app at the already-installed commit, so the new code
        # would never be picked up.
        uv tool install --force "$SOURCE"
    else
        if is_installed_pipx; then printf '>> Reinstalling %s\n' "$PACKAGE"
        else printf '>> Installing %s\n' "$PACKAGE"; fi
        pipx install --force "$SOURCE"
    fi

    # The new binary may not be on PATH in this shell yet, so check first.
    if ! have "$COMMAND"; then
        err "'$COMMAND' is not on PATH in this shell. Open a new shell (or add"
        err "~/.local/bin to PATH) and run: $COMMAND --install"
        exit 1
    fi

    printf '>> Registering desktop entry\n'
    # quanta imports GTK at startup; without PyGObject this fails and the
    # desktop entry is not registered.
    if ! "$COMMAND" --install; then
        err "Desktop registration failed. Install PyGObject, GTK 4 and libadwaita"
        err "(see the warning above), then run: $COMMAND --install"
        exit 1
    fi
    printf '>> Done. Launch Quanta from your app menu, or run: %s\n' "$COMMAND"
}

do_uninstall() {
    # Remove desktop files while the binary still exists to do it.
    if have "$COMMAND"; then
        "$COMMAND" --uninstall || true
    fi

    if command -v uv >/dev/null 2>&1 && is_installed_uv; then
        printf '>> Uninstalling %s (uv)\n' "$PACKAGE"
        uv tool uninstall "$PACKAGE"
    elif command -v pipx >/dev/null 2>&1 && is_installed_pipx; then
        printf '>> Uninstalling %s (pipx)\n' "$PACKAGE"
        pipx uninstall "$PACKAGE"
    else
        err "$PACKAGE is not installed with uv or pipx."
        err 'It may have come from your distro package manager (for example'
        err 'pacman -R quanta or apt remove quanta). Remove it there.'
        exit 1
    fi
    printf '>> Done.\n'
}

case "$ACTION" in
    install) do_install ;;
    uninstall) do_uninstall ;;
esac
