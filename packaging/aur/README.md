# AUR packaging

Three AUR packages share one upstream. Each directory here is a copy of one
AUR git repository.

| Package      | Source                                        | Branch / tag | Use case                    |
|--------------|-----------------------------------------------|--------------|-----------------------------|
| `quanta`     | tagged source tarball, built locally          | `v*` tag on `main` | stable, reproducible  |
| `quanta-bin` | release wheel `quanta-X.Y.Z-py3-none-any.whl` | `v*` tag on `main` | stable, no build tools |
| `quanta-git` | latest commit of `develop`                    | `develop`    | unstable, development builds |

All three install the same files and conflict with each other.

## Branch model

- `main`: stable. Only release-ready code is merged here. Release tags (`vX.Y.Z`) are created on `main`.
- `develop`: unstable. Feature work is merged here first.
- Release flow: `develop` → merge into `main` → tag `vX.Y.Z` on `main` → publish.

## Release checklist (for `quanta` and `quanta-bin`)

1. On `develop`, bump `version` in `pyproject.toml`, `__version__` in `src/quanta/__init__.py`,
   and the version string in `app.py` (About dialog).
2. Merge `develop` into `main`. Check out `main`.
3. Tag `vX.Y.Z` on `main` and push the tag.
4. Build the wheel and attach it to the GitHub release:
   `uv build` then upload `dist/quanta-X.Y.Z-py3-none-any.whl`.
5. Bump `pkgver` in `quanta/PKGBUILD` and `quanta-bin/PKGBUILD`. Reset `pkgrel=1`.
6. Update checksums: `updpkgsums` (needs the tag and the release asset to exist).
   `quanta-git` stays `SKIP`.
7. Regenerate `.SRCINFO`: `makepkg --printsrcinfo > .SRCINFO`.
8. Test: `makepkg -sf` in a clean chroot (`extra-x86_64-build` or `pkgctl build`),
   then `namcap PKGBUILD` and `namcap *.pkg.tar.zst`.
9. Copy `PKGBUILD` and `.SRCINFO` into each AUR repo, commit, and push.
10. Merge `main` back into `develop` so the version bump is not lost.

## First-time AUR publish

```sh
git clone ssh://aur@aur.archlinux.org/quanta.git aur-quanta   # repeat per package
cp packaging/aur/quanta/{PKGBUILD,.SRCINFO} aur-quanta/
cd aur-quanta && git add PKGBUILD .SRCINFO && git commit -m "Initial import" && git push
```

The AUR account needs an SSH key registered at aur.archlinux.org. The
package names must be free on AUR. Check with `pacman -Ss` and the AUR web
search before the first push.

## Notes

- `paths.data_dir()` falls back to `<prefix>/share/quanta`. The PKGBUILDs install
  `data/icons` there, so the app finds its icons when it runs from a package.
- The `.desktop` entry and the hicolor icon go to the standard system paths so
  the launcher works without the app running.
- Runtime deps: `python-gobject`, `gtk4`, `libadwaita`, `wlr-randr`. Optional:
  `ddcutil` for DDC/CI brightness and picture presets.
