#!/usr/bin/env python3
"""SysML's names follow its reserved keywords (SysML 8.2.2.1.2, Fix 44).

A reserved keyword cannot be used as a basic name (KerML 8.2.2.6), and SysML
reserves the words of its list (SysML 8.2.2.1.2). The SysML lexer has a token
for every keyword of the KerML and SysML productions, so each of its keywords
SysML doesn't reserve must still be a name. The release's SysML KEBNF list
reserves `new` as well, the keyword of the constructor expression (KerML
7.4.9.3), which neither specification list names; it stays a keyword.

The keywords are read from the generated lexer and the `RESERVED_KEYWORD`
production of the SysML KEBNF file alone, not written here.

Run (Python ANTLR target):
    PYTHONPATH=<build>/antlr-python python scripts/ReservedKeywordTest.py
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener
from antlr4.tree.Tree import TerminalNode

try:
    from grammar.SysMLv2Lexer import SysMLv2Lexer
    from grammar.SysMLv2Parser import SysMLv2Parser
except ModuleNotFoundError:
    # ANTLR writes flat modules when the grammar paths are absolute.
    from SysMLv2Lexer import SysMLv2Lexer
    from SysMLv2Parser import SysMLv2Parser

from generate_grammar import download_kebnf

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".grammar-cache"
CONFIG = json.loads((ROOT / "scripts" / "config.json").read_text())

# The name positions, `{w}` for the word: declared name, short name,
# qualified-name segment, feature-chain segment, import, alias and
# redefinition target.
NAME_POSITIONS = {
    "declared name": "package P {{ attribute {w}; }}",
    "short name": "package P {{ attribute <{w}> x; }}",
    "qualified name": "package P {{ attribute x : P::{w}; }}",
    "feature chain": "package P {{ attribute a; attribute y :> a.{w}; }}",
    "import": "package P {{ private import Q::{w}; }}",
    "alias": "package P {{ alias {w} for Q; }}",
    "redefinition": "package P {{ part def D {{ attribute :>> {w}; }} }}",
}

# The positions where no keyword fits: a declared name may be left out, and
# keywords such as `def`, `ordered` and `nonunique` may follow `attribute`.
NAME_ONLY_POSITIONS = {
    key: text for key, text in NAME_POSITIONS.items() if key != "declared name"
}

# Keyword uses of the words that change: SysML syntax where the word is a
# keyword, with no name in its place.
KEYWORD_USES = (
    "package P { part def A { end item a : A[1] crosses b.c; } }",
    "package P { part def A { end item a : A[1] => b.c; } }",
    'package P { rep r language "ocl" /* x */ }',
    'package P { comment c locale "en_US" /* x */ }',
    "package P { attribute x = new T(); }",
)


def kebnf(bnf_key: str) -> str:
    """The text of a configured KEBNF file, of the configured release."""
    path = CONFIG["bnf_files"][bnf_key]
    return download_kebnf(
        CONFIG["release_repo"], CONFIG["release_tag"], bnf_key, path, str(CACHE_DIR)
    )


def reserved_keywords(text: str) -> set[str]:
    """The words of the `RESERVED_KEYWORD` production of a KEBNF text."""
    production = re.search(
        r"^RESERVED_KEYWORD\s*=(.*?)(?=^\S)", text, flags=re.M | re.S
    )
    if production is None:
        raise AssertionError("no RESERVED_KEYWORD production")
    return set(re.findall(r"'([a-z]+)'", production.group(1)))


def lexer_keywords() -> set[str]:
    """The keywords of the generated SysML lexer."""
    lexer = (ROOT / CONFIG["sysml"]["output"]["lexer_grammar"]).read_text()
    return set(re.findall(r"^[A-Z_]+ : '([a-z]+)' ;$", lexer, flags=re.M))


class Errors(ErrorListener):
    def __init__(self) -> None:
        self.messages: list[str] = []

    def syntaxError(self, recognizer, offending_symbol, line, column, message, e):
        self.messages.append(f"line {line}:{column} {message}")


def parse(text: str):
    """The parse tree of `text` from rootNamespace, and its syntax errors."""
    errors = Errors()
    lexer = SysMLv2Lexer(InputStream(text))
    lexer.removeErrorListeners()
    lexer.addErrorListener(errors)
    parser = SysMLv2Parser(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(errors)
    return parser.rootNamespace(), errors.messages


def keywords_read_as_names(tree) -> list[str]:
    """The words of a parse tree that `unreservedKeyword` matched."""
    words, pending = [], [tree]
    while pending:
        node = pending.pop()
        if isinstance(node, TerminalNode):
            continue
        if node.getRuleIndex() == SysMLv2Parser.RULE_unreservedKeyword:
            words.append(node.getText())
        pending.extend(node.getChildren() or [])
    return words


class ReservedKeywordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.reserved = reserved_keywords(kebnf("sysml"))
        cls.keywords = lexer_keywords()
        cls.unreserved = cls.keywords - cls.reserved
        # The lists must be found, or the tests below test nothing (an explicit
        # raise, which `python -O` does not strip as it does `assert`).
        if len(cls.reserved) <= 100 or len(cls.keywords) <= len(cls.reserved):
            raise AssertionError("SysML reserved keywords or lexer keywords not found")
        if not cls.unreserved:
            raise AssertionError("no lexer keyword SysML doesn't reserve")

    def test_every_reserved_keyword_is_a_lexer_keyword(self) -> None:
        self.assertEqual(self.reserved - self.keywords, set())

    def test_keyword_sysml_does_not_reserve_is_a_name(self) -> None:
        for word in sorted(self.unreserved):
            for position, template in NAME_POSITIONS.items():
                text = template.format(w=word)
                with self.subTest(word=word, position=position):
                    _, errors = parse(text)
                    self.assertEqual(errors, [], text)

    def test_reserved_keyword_is_not_a_basic_name(self) -> None:
        for word in sorted(self.reserved):
            for position, template in NAME_ONLY_POSITIONS.items():
                text = template.format(w=word)
                with self.subTest(word=word, position=position):
                    _, errors = parse(text)
                    self.assertNotEqual(errors, [], text)

    def test_reserved_keyword_is_an_unrestricted_name(self) -> None:
        for word in sorted(self.reserved):
            for position, template in NAME_POSITIONS.items():
                text = template.format(w=f"'{word}'")
                with self.subTest(word=word, position=position):
                    _, errors = parse(text)
                    self.assertEqual(errors, [], text)

    def test_new_is_reserved(self) -> None:
        # The constructor expression's keyword (KerML 7.4.9.3), which the
        # release's SysML KEBNF list reserves.
        self.assertIn("new", self.reserved)

    def test_keyword_use_is_not_read_as_a_name(self) -> None:
        for text in KEYWORD_USES:
            with self.subTest(text=text):
                tree, errors = parse(text)
                self.assertEqual(errors, [])
                self.assertEqual(keywords_read_as_names(tree), [])


if __name__ == "__main__":
    result = unittest.main(exit=False).result
    sys.exit(0 if result.wasSuccessful() else 1)
