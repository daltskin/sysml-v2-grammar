#!/usr/bin/env python3
"""A release turns CHANGELOG.md's [Unreleased] section into the version's (scripts/changelog.py)."""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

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


class UpstreamPullRequestTest(unittest.TestCase):
    def run_creation(self, lookup: str) -> subprocess.CompletedProcess[str]:
        workflow = (
            Path(__file__).resolve().parent.parent
            / ".github"
            / "workflows"
            / "watch-upstream.yml"
        ).read_text()
        step = workflow.split("      - name: Create Pull Request\n", 1)[1]
        script = textwrap.dedent(step.split("        run: |\n", 1)[1])
        stubs = f"""
gh() {{
  if [[ "$*" != "pr list "* ]]; then
    echo "unexpected gh mutation" >&2
    return 99
  fi
  {lookup}
}}
git() {{
  echo "unexpected git mutation" >&2
  return 99
}}
"""
        return subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", stubs + script],
            env={**os.environ, "LATEST": "2026-10"},
            capture_output=True,
            text=True,
            check=False,
        )

    def test_existing_pull_request_preserves_branch_and_release_notes(self) -> None:
        result = self.run_creation("echo 42")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PR #42 already exists", result.stdout)
        self.assertNotIn("unexpected", result.stderr)

    def test_failed_lookup_stops_before_changing_the_branch(self) -> None:
        result = self.run_creation("echo 'lookup failed' >&2; return 1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("lookup failed", result.stderr)
        self.assertNotIn("unexpected", result.stderr)


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
