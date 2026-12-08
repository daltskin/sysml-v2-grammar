"""The KEBNF files of the configured OMG release, for the grammar tests.

The reserved keywords are read with a regex of their own, not with the
generator's parser, so a test checks the generator rather than repeating it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from generate_grammar import download_kebnf

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".grammar-cache"


def kebnf(bnf_key: str) -> str:
    """The text of a configured KEBNF file, of the configured release."""
    config = json.loads((ROOT / "scripts" / "config.json").read_text())
    tag = config["release_tag"]
    path = config["bnf_files"][bnf_key]
    return download_kebnf(config["release_repo"], tag, bnf_key, path, str(CACHE_DIR))


def reserved_keywords(text: str) -> set[str]:
    """The words of the `RESERVED_KEYWORD` production of a KEBNF text.

    Comment lines are dropped first, so a comment neither ends the production
    nor adds its quoted words.
    """
    text = re.sub(r"^[ \t]*//.*\n?", "", text, flags=re.M)
    production = re.search(
        r"^RESERVED_KEYWORD\s*=(.*?)(?=^\S)", text, flags=re.M | re.S
    )
    if production is None:
        raise AssertionError("no RESERVED_KEYWORD production")
    return set(re.findall(r"'([a-z]+)'", production.group(1)))
