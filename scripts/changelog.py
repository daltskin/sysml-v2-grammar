#!/usr/bin/env python3
"""Add a grammar version's section to CHANGELOG.md.

Called by the watch-upstream workflow and by `make bump-revision`
(scripts/bump_version.py):

- watch-upstream (`--release TAG`): the new version gets a section of its own
  above the newest one, whose `### Changed` names the new OMG release. The
  workflow starts from `main`, which never has an `[Unreleased]` section, so
  pull requests not yet merged are not part of it.
- bump-revision: the `## [Unreleased]` heading, which a pull request adds for
  its changes, becomes the next revision's. Without one the release notes are
  missing, so the bump is refused.

Usage:
    python scripts/changelog.py 2026.09.3                   # bump-revision
    python scripts/changelog.py 2026.10.0 --release 2026-10 # watch-upstream
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"
UNRELEASED = "## [Unreleased]"
VERSION_PATTERN = re.compile(r"^\d{4}\.(0[1-9]|1[0-2])\.\d+$")
TAG_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])(\.\d+)?$")


class ChangelogError(ValueError):
    """The changelog cannot get a section for the version asked for."""


def release_note(tag: str) -> str:
    """The changelog entry of a grammar regenerated from OMG release `tag`."""
    if not TAG_PATTERN.match(tag):
        raise ChangelogError(f"invalid OMG release tag '{tag}' (expected YYYY-MM[.N])")
    return f"- The SysML and KerML grammars are regenerated from OMG release `{tag}`."


def _check_version(lines: list[str], version: str) -> None:
    if not VERSION_PATTERN.match(version):
        raise ChangelogError(
            f"invalid grammar version '{version}' (expected YYYY.MM.REV)"
        )
    if f"## [{version}]" in lines:
        raise ChangelogError(f"CHANGELOG.md already has a section for {version}")


def add_release_section(text: str, version: str, tag: str) -> str:
    """Return `text` with a new section for `version`, naming OMG release `tag`.

    The section goes above the newest one. `main`, which the watch-upstream
    workflow starts from, never has an `[Unreleased]` section, so one is refused.
    """
    lines = text.splitlines()
    _check_version(lines, version)
    if UNRELEASED in lines:
        raise ChangelogError(
            "CHANGELOG.md has an [Unreleased] section, which main never has"
        )
    section = [f"## [{version}]", "", "### Changed", "", release_note(tag)]
    start = next(
        (index for index, line in enumerate(lines) if line.startswith("## ")),
        len(lines),
    )
    before, after = lines[:start], lines[start:]
    while before and before[-1] == "":
        before.pop()
    result = [*before, "", *section]
    if after:
        result += ["", *after]
    return "\n".join(result) + "\n"


def stamp_unreleased(text: str, version: str) -> str:
    """Return `text` with its `[Unreleased]` heading replaced by `version`.

    Without an `[Unreleased]` section the release notes are missing: refused.
    """
    lines = text.splitlines()
    if UNRELEASED not in lines:
        raise ChangelogError(
            "CHANGELOG.md has no [Unreleased] section with the changes to release"
        )
    _check_version(lines, version)
    lines[lines.index(UNRELEASED)] = f"## [{version}]"
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", help="the grammar version, YYYY.MM.REV")
    parser.add_argument(
        "--release",
        metavar="TAG",
        help="the OMG release the grammar is regenerated from",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=CHANGELOG,
        help="the changelog (default: CHANGELOG.md)",
    )
    args = parser.parse_args()
    try:
        text = args.file.read_text()
        if args.release:
            updated = add_release_section(text, args.version, args.release)
        else:
            updated = stamp_unreleased(text, args.version)
        args.file.write_text(updated)
    except (ChangelogError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
    print(f"✅ Added [{args.version}] to {args.file.name}")


if __name__ == "__main__":
    main()
