#!/usr/bin/env python3
"""Give a grammar version its section in CHANGELOG.md.

CHANGELOG.md always starts with a `## [Unreleased]` section, on `main` too:
each pull request adds its changes there. A release turns that section into
the new version's and opens an empty `## [Unreleased]` above it, so the
release's tag has the empty section followed by the version's.

Called by `make bump-revision` (scripts/bump_version.py) and by the
watch-upstream workflow:

- bump-revision: `[Unreleased]` becomes the new revision's section. Without
  entries there the release notes would be empty, so the bump is refused.
- watch-upstream (`--release TAG`): a `### Changed` entry naming the new OMG
  release is added to `[Unreleased]` first, so the version also lists the
  changes merged since the last release.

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
CHANGED = "### Changed"
VERSION_PATTERN = re.compile(r"^\d{4}\.(0[1-9]|1[0-2])\.\d+$")
TAG_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])(\.\d+)?$")


class ChangelogError(ValueError):
    """The changelog cannot get a section for the version asked for."""


def release_note(tag: str) -> str:
    """The changelog entry of a grammar regenerated from OMG release `tag`."""
    if not TAG_PATTERN.match(tag):
        raise ChangelogError(f"invalid OMG release tag '{tag}' (expected YYYY-MM[.N])")
    return f"- The SysML and KerML grammars are regenerated from OMG release `{tag}`."


def _section_end(lines: list[str], start: int) -> int:
    """The index of the first line after the `## ` section starting at `start`."""
    return next(
        (
            index
            for index in range(start + 1, len(lines))
            if lines[index].startswith("## ")
        ),
        len(lines),
    )


def _unreleased(lines: list[str]) -> int:
    """The index of the `[Unreleased]` heading; refused when there is none."""
    if UNRELEASED not in lines:
        raise ChangelogError(f"CHANGELOG.md has no '{UNRELEASED}' section")
    return lines.index(UNRELEASED)


def _check_version(lines: list[str], version: str) -> None:
    if not VERSION_PATTERN.match(version):
        raise ChangelogError(
            f"invalid grammar version '{version}' (expected YYYY.MM.REV)"
        )
    if f"## [{version}]" in lines:
        raise ChangelogError(f"CHANGELOG.md already has a section for {version}")


def _add_release_note(lines: list[str], tag: str) -> list[str]:
    """`lines` with the entry naming OMG release `tag` at the end of the
    `### Changed` subsection of `[Unreleased]`, which is added when missing."""
    note = release_note(tag)
    start = _unreleased(lines)
    end = _section_end(lines, start)
    section = lines[start:end]
    while section and section[-1] == "":
        section.pop()
    if CHANGED in section:
        changed = section.index(CHANGED)
        insert = next(
            (
                index
                for index in range(changed + 1, len(section))
                if section[index].startswith("### ")
            ),
            len(section),
        )
        while section[insert - 1] == "":
            insert -= 1
        section.insert(insert, note)
    else:
        section += ["", CHANGED, "", note]
    return [*lines[:start], *section, "", *lines[end:]]


def release(text: str, version: str, tag: str | None = None) -> str:
    """Return `text` with its `[Unreleased]` section turned into `version`'s,
    below a new, empty `[Unreleased]` section.

    With `tag`, the entry naming that OMG release is added first. Refused
    without an `[Unreleased]` section, when it has no entries, or when
    `version` already has a section.
    """
    lines = text.splitlines()
    _check_version(lines, version)
    if tag is not None:
        lines = _add_release_note(lines, tag)
    start = _unreleased(lines)
    end = _section_end(lines, start)
    if not any(line.startswith("- ") for line in lines[start + 1 : end]):
        raise ChangelogError(
            f"the '{UNRELEASED}' section of CHANGELOG.md has no entries to release"
        )
    lines[start] = f"## [{version}]"
    lines[start:start] = [UNRELEASED, ""]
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
        updated = release(args.file.read_text(), args.version, args.release)
        args.file.write_text(updated)
    except (ChangelogError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
    print(f"✅ Added [{args.version}] to {args.file.name}")


if __name__ == "__main__":
    main()
