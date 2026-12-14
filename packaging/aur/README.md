# AUR packaging

Three AUR packages share one upstream. Each directory here is a copy of one
AUR git repository.

| Package      | Source                                        | Branch / tag       | Use case                     |
|--------------|-----------------------------------------------|--------------------|------------------------------|
| `quanta`     | tagged source tarball, built locally          | `v*` tag on `main` | stable, reproducible         |
| `quanta-bin` | release wheel `quanta-X.Y.Z-py3-none-any.whl` | `v*` tag on `main` | stable, no build tools       |
| `quanta-git` | latest commit of `develop`                    | `develop`          | unstable, development builds |

All three install the same files and conflict with each other.

## Branch model

- `main`: stable. Only release-ready code is merged here. Release tags (`vX.Y.Z`) are created on `main`.
- `develop`: unstable. Feature work is merged here first.

## Automated release

The workflow `.github/workflows/release.yml` runs when a tag `vX.Y.Z` is pushed:

1. **test**: runs the CI workflow (ruff format check and pytest). A failing commit is never released.
2. **release**: fails unless the tag points at a commit on `main` and matches `version` in `pyproject.toml`. It builds the wheel and sdist, writes `SHA256SUMS`, and publishes the GitHub release.
3. **aur**: runs `update_pkgbuilds.py`. It sets `pkgver`, resets `pkgrel=1`, and writes real `sha256sums` for `quanta` and `quanta-bin`. Then it pushes both to the AUR, which regenerates `.SRCINFO`.

`quanta-git` is not touched. It always follows `develop`.

To release:

1. On `develop`, bump `version` in `pyproject.toml`, `__version__` in `src/quanta/__init__.py`, and the version string in `app.py`.
2. Merge `develop` into `main`.
3. Tag `vX.Y.Z` on `main` and push the tag: `git tag vX.Y.Z && git push origin vX.Y.Z`.
4. Merge `main` back into `develop`.

Stable recipes in this directory get the new version on the next run, but the repo copies are not committed back to `main`. The workflow always sets the version from the tag, so the copies can lag without harm.

## One-time setup

1. Create an AUR account and register an SSH public key at aur.archlinux.org.
2. Add the matching private key to the GitHub repo as the Actions secret `AUR_SSH_PRIVATE_KEY`. Without it, the `aur` job skips publishing and the release still works.
3. Make sure the names `quanta` and `quanta-bin` are free on AUR (`pacman -Ss` and the AUR web search). The first push to a new name creates that AUR package.
4. Merge the workflows into `main` before the first release tag. GitHub only runs workflows that are on the default branch or the tagged commit.

## Local dry run

```sh
uv build --out-dir dist
python3 packaging/aur/update_pkgbuilds.py 0.1.0 \
  --wheel dist/quanta-0.1.0-py3-none-any.whl \
  --tarball <path-or-url-to-v0.1.0.tar.gz> \
  --aur-dir /tmp/aur-copy    # use a copy so the repo files stay unchanged
```

To check the recipes, run `makepkg --printsrcinfo` in each directory and `namcap PKGBUILD`. A full build needs `makepkg -sf` in a clean chroot (`pkgctl build`).

## Notes

- `paths.data_dir()` falls back to `<prefix>/share/quanta`. The PKGBUILDs install `data/icons` there, so the app finds its icons when it runs from a package.
- The `.desktop` entry and the hicolor icon go to the standard system paths so the launcher works without the app running.
- Runtime deps: `python-gobject`, `gtk4`, `libadwaita`, `wlr-randr`. Optional: `ddcutil` for DDC/CI brightness and picture presets.
