#!/usr/bin/env python3
"""The SysML grammar's productions: SysML's own replace KerML's (SysML 8.1, 8.2.2).

The SysML grammar is generated from the KerML KEBNF, then the SysML KEBNF.
SysML's textual notation "is generally distinct from that of KerML, though
consistent on common elements" (SysML 8.1), and SysML 8.2.2 gives its own
production wherever it differs from KerML's. So a production both files define
is SysML's in the SysML grammar, and a production only KerML defines stays, as
SysML's productions refer to it (expressions, names, feature chains).

A lexical rule both files define keeps the alternatives of both: the reserved
words of `RESERVED_KEYWORD` are not changed here, and the rules both define
alike (`SPECIALIZES`, `SUBSETS`, ...) repeat their alternatives, which the
lexer generation reads once. A file defines each rule once.

Run:
    python scripts/KebnfMergeTest.py
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

from generate_grammar import KebnfParser, NonTerminal, download_bnf

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".grammar-cache"

KERML = """
RootNamespace : Namespace =
    NamespaceBodyElement*

Body =
    ';' | '{' Element* '}'

Element =
    Name ';'

RESERVED_KEYWORD =
    'classifier' | 'feature'
"""

SYSML = """
Body =
    ';' | '{' Annotation* '}'

Annotation =
    'doc' Name

RESERVED_KEYWORD =
    'part'
"""


def parsed(*contents: str) -> KebnfParser:
    """The KEBNF texts parsed in order, as the generator reads them."""
    parser = KebnfParser()
    for index, content in enumerate(contents):
        parser.parse_file(content, f"file{index}")
    return parser


def nonterminals(elements: list) -> set[str]:
    """The rule names a list of rule elements refers to, nested ones included."""
    names: set[str] = set()
    for element in elements:
        if isinstance(element, NonTerminal):
            names.add(element.name)
        for value in vars(element).values():
            if isinstance(value, list):
                for item in value:
                    names |= nonterminals(item if isinstance(item, list) else [item])
            elif hasattr(value, "__dict__"):
                names |= nonterminals([value])
    return names


class MergeTest(unittest.TestCase):
    def test_later_production_replaces_earlier_one(self) -> None:
        merged = parsed(KERML, SYSML)
        self.assertEqual(
            merged.rules["Body"].alternatives, parsed(SYSML).rules["Body"].alternatives
        )
        self.assertEqual(merged.rules["Body"].source, "file1")

    def test_replaced_production_keeps_its_place(self) -> None:
        self.assertEqual(
            parsed(KERML, SYSML).rule_order,
            ["RootNamespace", "Body", "Element", "RESERVED_KEYWORD", "Annotation"],
        )

    def test_production_only_the_earlier_file_defines_stays(self) -> None:
        merged = parsed(KERML, SYSML)
        self.assertEqual(
            merged.rules["Element"].alternatives,
            parsed(KERML).rules["Element"].alternatives,
        )

    def test_rule_defined_twice_in_one_file_is_an_error(self) -> None:
        for body in ("';'", "{}"):
            with self.subTest(body=body):
                with self.assertRaises(ValueError):
                    parsed(KERML + f"\nBody =\n    {body}\n")

    def test_lexical_rule_has_the_alternatives_of_both(self) -> None:
        merged = parsed(KERML, SYSML).rules["RESERVED_KEYWORD"].alternatives
        self.assertEqual(
            merged,
            parsed(KERML).rules["RESERVED_KEYWORD"].alternatives
            + parsed(SYSML).rules["RESERVED_KEYWORD"].alternatives,
        )


class ReleaseMergeTest(unittest.TestCase):
    """The KEBNF files of the configured release."""

    @classmethod
    def setUpClass(cls) -> None:
        config = json.loads((ROOT / "scripts" / "config.json").read_text())
        kerml, sysml = download_bnf(config, str(CACHE_DIR))
        cls.kerml = parsed(kerml).rules
        cls.sysml = parsed(sysml).rules
        cls.merged = parsed(kerml, sysml).rules
        cls.shared = sorted(set(cls.kerml) & set(cls.sysml))
        # The files must share productions, or the tests below test nothing
        # (an explicit raise, which `python -O` does not strip as it does `assert`).
        if len(cls.shared) < 50:
            raise AssertionError(f"too few productions both files define: {cls.shared}")

    def test_production_both_define_is_sysmls(self) -> None:
        for name in self.shared:
            if self.merged[name].is_lexical:
                continue
            with self.subTest(production=name):
                self.assertEqual(
                    self.merged[name].alternatives, self.sysml[name].alternatives
                )

    def test_lexical_rule_both_define_has_the_alternatives_of_both(self) -> None:
        for name in self.shared:
            if not self.merged[name].is_lexical:
                continue
            with self.subTest(rule=name):
                self.assertEqual(
                    self.merged[name].alternatives,
                    self.kerml[name].alternatives + self.sysml[name].alternatives,
                )

    def test_kerml_production_sysml_refers_to_stays(self) -> None:
        referred = set()
        for rule in self.sysml.values():
            for alternative in rule.alternatives:
                referred |= nonterminals(alternative)
        kerml_only = sorted(referred & (set(self.kerml) - set(self.sysml)))
        if not kerml_only:
            raise AssertionError("SysML refers to no production only KerML defines")
        for name in kerml_only:
            with self.subTest(production=name):
                self.assertEqual(
                    self.merged[name].alternatives, self.kerml[name].alternatives
                )


if __name__ == "__main__":
    result = unittest.main(exit=False).result
    sys.exit(0 if result.wasSuccessful() else 1)
