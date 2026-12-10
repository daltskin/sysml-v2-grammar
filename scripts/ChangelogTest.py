#!/usr/bin/env python3
"""A release turns CHANGELOG.md's [Unreleased] section into the version's (scripts/changelog.py)."""

from __future__ import annotations

import sys
import unittest

from changelog import ChangelogError, release

CHANGELOG = """# Changelog

## [Unreleased]

### Fixed

- A fix.

### Changed

- A change.

## [2026.09.2]

### Fixed

- An older fix.
"""


class ReleaseTest(unittest.TestCase):
    def test_unreleased_becomes_the_version_below_an_empty_unreleased(self) -> None:
        self.assertEqual(
            release(CHANGELOG, "2026.09.3"),
            CHANGELOG.replace(
                "## [Unreleased]\n", "## [Unreleased]\n\n## [2026.09.3]\n"
            ),
        )

    def test_a_released_changelog_starts_with_an_empty_unreleased(self) -> None:
        released = release(CHANGELOG, "2026.09.3")
        self.assertTrue(
            released.startswith("# Changelog\n\n## [Unreleased]\n\n## [2026.09.3]\n")
        )

    def test_the_next_release_takes_only_the_new_entries(self) -> None:
        released = release(CHANGELOG, "2026.09.3").replace(
            "## [Unreleased]\n", "## [Unreleased]\n\n### Fixed\n\n- A later fix.\n"
        )
        again = release(released, "2026.09.4")
        self.assertIn(
            "## [2026.09.4]\n\n### Fixed\n\n- A later fix.\n\n## [2026.09.3]\n", again
        )

    def test_refused_without_unreleased(self) -> None:
        text = CHANGELOG.replace("## [Unreleased]", "## [2026.09.3]")
        with self.assertRaisesRegex(ChangelogError, "no '## \\[Unreleased\\]' section"):
            release(text, "2026.09.4")

    def test_refused_when_unreleased_has_no_entries(self) -> None:
        empty = "# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n## [2026.09.2]\n\n- An older fix.\n"
        with self.assertRaisesRegex(ChangelogError, "no entries to release"):
            release(empty, "2026.09.3")

    def test_refused_when_the_version_has_a_section(self) -> None:
        with self.assertRaisesRegex(
            ChangelogError, "already has a section for 2026.09.2"
        ):
            release(CHANGELOG, "2026.09.2")

    def test_refused_for_an_invalid_version(self) -> None:
        with self.assertRaisesRegex(ChangelogError, "invalid grammar version"):
            release(CHANGELOG, "2026.13.0")


class UpstreamReleaseTest(unittest.TestCase):
    NOTE = "- The SysML and KerML grammars are regenerated from OMG release `2026-10`."

    def test_note_goes_at_the_end_of_changed_with_the_merged_changes(self) -> None:
        released = release(CHANGELOG, "2026.10.0", "2026-10")
        self.assertIn(
            "## [Unreleased]\n\n## [2026.10.0]\n\n### Fixed\n\n- A fix.\n\n"
            f"### Changed\n\n- A change.\n{self.NOTE}\n\n## [2026.09.2]\n",
            released,
        )

    def test_note_adds_changed_when_missing(self) -> None:
        text = CHANGELOG.replace("### Changed\n\n- A change.\n\n", "")
        released = release(text, "2026.10.0", "2026-10")
        self.assertIn(
            f"## [2026.10.0]\n\n### Fixed\n\n- A fix.\n\n### Changed\n\n{self.NOTE}\n\n## [2026.09.2]\n",
            released,
        )

    def test_note_is_enough_for_an_empty_unreleased(self) -> None:
        released = release(CHANGELOG, "2026.09.3")
        again = release(released, "2026.10.0", "2026-10")
        self.assertIn(
            f"## [Unreleased]\n\n## [2026.10.0]\n\n### Changed\n\n{self.NOTE}\n\n## [2026.09.3]\n",
            again,
        )

    def test_changed_followed_by_another_subsection(self) -> None:
        text = CHANGELOG.replace(
            "- A change.\n", "- A change.\n\n### Added\n\n- An addition.\n"
        )
        released = release(text, "2026.10.0", "2026-10")
        self.assertIn(f"- A change.\n{self.NOTE}\n\n### Added\n", released)

    def test_refused_for_an_invalid_tag(self) -> None:
        with self.assertRaisesRegex(ChangelogError, "invalid OMG release tag"):
            release(CHANGELOG, "2026.10.0", "2026-10-rc1")


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
