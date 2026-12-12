> **Note:** These docs are mostly AI-generated.

# Development guide

How to set up, run, test, and send a change.

## 1. System requirements

The app needs these system packages. They are not on PyPI, so the venv
must see them (`--system-site-packages`).

### Base packages

Arch:

```bash
sudo pacman -S python-gobject gtk4 libadwaita
```

Debian/Ubuntu:

```bash
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

Fedora:

```bash
sudo dnf install python3-pygobject gtk4 libadwaita
```

### Feature-specific packages (optional)

#### Monitor Control

Arch:

```bash
sudo pacman -S wlr-randr ddcutil inotify-tools
```

Debian/Ubuntu:

```bash
sudo apt install wlr-randr ddcutil inotify-tools
```

Fedora:

```bash
sudo dnf install wlr-randr ddcutil inotify-tools
```

Notes:

- `wlr-randr` is needed on a wlroots-based compositor (Hyprland, Sway). It is used for the layout canvas.
- `ddcutil` also needs the `i2c-dev` kernel module loaded and your user in the `i2c` group. Access to `/dev/i2c-*` is required.
- `inotify-tools` is only needed for `dev.sh`.


## 2. Install

Install [uv](https://docs.astral.sh/uv/) once, then:

```bash
./run.sh
```

On first run it does the following:

```bash
uv venv --system-site-packages .venv
uv pip install --python .venv/bin/python -e ".[dev]"
```

To install by hand, run those two commands. To install the exact locked
versions from `uv.lock`, run `uv sync --extra dev`.

## 3. Run

```bash
./run.sh                     # launch
./dev.sh                     # relaunch on changes in src/, data/, tests/
.venv/bin/python -m quanta --version
.venv/bin/python -m quanta --app-id io.github.quanta.Debug
```

Use a different `--app-id` for a dev instance so it does not clash with an
installed copy.

## 4. Test and format

`Makefile` has the short commands:

| Command | Does |
|---|---|
| `make test` | Runs `pytest -q` on `tests/`. |
| `make format` | Rewrites `src/` and `tests/` with `ruff format`. |
| `make check` | Fails if any file would change under `ruff format`. |
| `make hooks` | Points git at `.githooks/` (once per clone). |

Formatting uses ruff, configured in `pyproject.toml`: line length 88,
double quotes, target Python 3.11. Run `make format` before you commit.

## 5. Git hooks

After `make hooks`, `.githooks/pre-push` runs on every `git push`:

1. `ruff format --check src tests`. Fails with "run 'make format'".
2. `pytest -q`.

Only clean, passing code reaches the remote. If the hook blocks you,
run `make format`, review the diff, commit, and push again.

## 6. Make a change

1. Make the change. Keep it inside the layer rules in
   [architecture.md](architecture.md#layers).
2. Add or update a test if the change is in `core/` or `backend/`
   (anything that can run without a display).
3. Run `make test` and `make check`.
4. Launch the app and check the UI by hand. The sandbox has no
   `/dev/i2c`, so DDC behavior needs a machine with a real monitor.
5. Commit using [Conventional Commits](https://www.conventionalcommits.org/).
   The history uses types like `feat`, `fix`, `refactor`, `docs`, `build`.
   Example: `fix(ui): keep selected monitor outline visible`.

You might want to read [how-to-change.md](how-to-change.md) to find the right file.

## 7. Working with DDC hardware

- Test one monitor at a time. A hung `ddcutil` call holds a global lock,
  so other monitors look frozen too.
- Run `ddcutil detect` and `ddcutil capabilities` by hand to see what a
  monitor reports before changing the code that reads it.
- Writes change real monitor settings. Use a safe value when you test a
  new feature code, and note the original value so you can restore it.
- Keep blocking calls on the worker thread (`shared/ui/async_.background`).

## 8. Common problems

| Symptom | Likely cause |
|---|---|
| `ModuleNotFoundError: gi` | The venv lacks system site packages. Recreate it with `--system-site-packages`. |
| `Gtk.Window.set_child` aborts at runtime | Use `Adw.ApplicationWindow.set_content` instead. |
| Sliders stay disabled | `ddcutil detect` found no display, or the feature read failed. Run `ddcutil detect` by hand. |
| Dropdowns for gamma or color are missing | The monitor's capabilities do not list the feature, or the current value is not in the list. |
| `make check` fails after your edit | Run `make format`, then check the diff. |
| Layout card and headers misaligned | The card needs the minimum width. See [monitor/code-structure.md](monitor/code-structure.md#card-widths). |
