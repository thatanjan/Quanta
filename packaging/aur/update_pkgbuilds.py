#!/usr/bin/env python3
"""Update the stable AUR PKGBUILDs for a release.

Sets ``pkgver``, resets ``pkgrel`` to 1 and writes real ``sha256sums`` into
``quanta/PKGBUILD`` (source tarball) and ``quanta-bin/PKGBUILD`` (wheel, then
source tarball). The git package (``quanta-git``) is not touched.

Usage:
    update_pkgbuilds.py VERSION --wheel SRC --tarball SRC [--aur-dir DIR]

SRC is a local path or an http(s) URL. Standard library only, so it runs on
any runner.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent


def sha256_of(source: str) -> str:
    """Return the hex SHA-256 of a local file or an http(s) URL."""
    digest = hashlib.sha256()
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source) as response:
            for chunk in iter(lambda: response.read(1 << 20), b""):
                digest.update(chunk)
    else:
        with open(source, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
    return digest.hexdigest()


def rewrite(text: str, version: str, sums: list[str]) -> str:
    """Return PKGBUILD text with pkgver, pkgrel and sha256sums replaced."""
    text, count = re.subn(r"^pkgver=.*$", f"pkgver={version}", text, flags=re.MULTILINE)
    if count != 1:
        raise ValueError("pkgver line not found exactly once")

    text, count = re.subn(r"^pkgrel=.*$", "pkgrel=1", text, flags=re.MULTILINE)
    if count != 1:
        raise ValueError("pkgrel line not found exactly once")

    if len(sums) == 1:
        block = f"sha256sums=('{sums[0]}')"
    else:
        entries = "".join(f"  '{value}'\n" for value in sums)
        block = f"sha256sums=(\n{entries})"
    # Match the whole array (it may span lines) plus any trailing comment.
    text, count = re.subn(
        r"^sha256sums=\([^)]*\)[^\n]*$", block, text, count=1, flags=re.MULTILINE
    )
    if count != 1:
        raise ValueError("sha256sums array not found")
    return text


def main() -> None:
    """Parse arguments and rewrite the two stable PKGBUILDs."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", help="release version, e.g. 0.1.0")
    parser.add_argument("--wheel", required=True, help="wheel path or URL")
    parser.add_argument("--tarball", required=True, help="source tarball path or URL")
    parser.add_argument(
        "--aur-dir", type=pathlib.Path, default=ROOT, help="directory with the recipes"
    )
    args = parser.parse_args()

    tarball_sum = sha256_of(args.tarball)
    wheel_sum = sha256_of(args.wheel)
    print(f"tarball sha256: {tarball_sum}")
    print(f"wheel   sha256: {wheel_sum}")

    targets = {
        "quanta": [tarball_sum],
        "quanta-bin": [wheel_sum, tarball_sum],
    }
    for package, sums in targets.items():
        path = args.aur_dir / package / "PKGBUILD"
        updated = rewrite(path.read_text(encoding="utf-8"), args.version, sums)
        path.write_text(updated, encoding="utf-8")
        print(f"updated {path} -> pkgver={args.version}")


if __name__ == "__main__":
    main()
