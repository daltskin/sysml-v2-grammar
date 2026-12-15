#!/usr/bin/env python3
"""SysML's productions, not KerML's, in the SysML grammar (SysML 8.1, 8.2.2).

Where SysML 8.2.2 gives its own production, KerML's notation for it is not
SysML. These tests check, for the productions both KEBNF files define, that the
SysML grammar rejects KerML's notation, that the KerML grammar still accepts it
where KerML has it, and that SysML's own notation still parses:

  SysML 8.2.2.2 RelationshipBody: a dependency's or alias's body holds
  annotations only.
  SysML 8.2.2.6.5 TypedBy, FeatureTyping: `:` or `defined by` and a type; no
  `typed by`, and no feature typing declared on its own.
  SysML 8.2.2.6.2 OwnedCrossFeature: a usage declaration.
  SysML 8.2.2.16 FlowDeclaration, PayloadFeature: no `all`; a payload with a
  value only, with or without a name, parses, in a flow and in an accept
  action's payload parameter (SysML 8.2.2.17.4), which uses PayloadFeature
  (Fix 59, as in the SysML v2 Pilot Implementation, departing from SysML
  8.2.2.16).
  SysML 8.2.2.27 MetadataBody: definitions, metadata body usages, aliases and
  imports; no KerML features.

Run (Python ANTLR target), after generating both grammars' Python parsers:
    python scripts/SysMLProductionsTest.py
with <build>/antlr-python/grammar and <build>/antlr-python-kerml/grammar, or
the directories in SYSML_PYTHON_DIR and KERML_PYTHON_DIR.
"""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path

from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / ".build"
for variable, default in (
    ("SYSML_PYTHON_DIR", BUILD / "antlr-python" / "grammar"),
    ("KERML_PYTHON_DIR", BUILD / "antlr-python-kerml" / "grammar"),
):
    sys.path.insert(0, os.environ.get(variable, str(default)))

GRAMMARS = {
    "sysml": ("SysMLv2Lexer", "SysMLv2Parser"),
    "kerml": ("KerMLLexer", "KerMLParser"),
}

# Declarations the texts below refer to, in each language.
SYSML_CONTEXT = "part def A; part a { out item x; } part b { in item y; }"
KERML_CONTEXT = "classifier A; feature a { out feature x; } feature b { in feature y; }"


class Errors(ErrorListener):
    def __init__(self) -> None:
        self.messages: list[str] = []

    def syntaxError(self, recognizer, offending_symbol, line, column, message, e):
        self.messages.append(f"line {line}:{column} {message}")


def parse(language: str, text: str) -> list[str]:
    """The lexer and parser errors of `text`, parsed from rootNamespace with `language`'s grammar."""
    lexer_name, parser_name = GRAMMARS[language]
    lexer_class = getattr(importlib.import_module(lexer_name), lexer_name)
    parser_class = getattr(importlib.import_module(parser_name), parser_name)
    errors = Errors()
    lexer = lexer_class(InputStream(text))
    lexer.removeErrorListeners()
    lexer.addErrorListener(errors)
    parser = parser_class(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(errors)
    parser.rootNamespace()
    return errors.messages


def sysml(body: str) -> str:
    return f"package P {{ {SYSML_CONTEXT} {body} }}"


def kerml(body: str) -> str:
    return f"package P {{ {KERML_CONTEXT} {body} }}"


class KerMLNotationTest(unittest.TestCase):
    """KerML's notation of a production SysML defines itself."""

    # (SysML text, KerML text with the same notation, or None if KerML has none).
    CASES = (
        ("part p typed by A;", "feature p typed by A;"),
        (
            "dependency from a to b { classifier C; }",
            "dependency from a to b { classifier C; }",
        ),
        (
            "alias Q for a { flow f from a.x to b.y; }",
            "alias Q for a { flow f from a.x to b.y; }",
        ),
        (
            "dependency from a to b { specialization typing a typed by A; }",
            "dependency from a to b { specialization typing a typed by A; }",
        ),
        ("flow all a.x to b.y;", "flow all a.x to b.y;"),
        (
            "metadata def M { attribute m; } part r { metadata M { feature m; } }",
            "metaclass M { feature m; } feature r { metadata M { feature m; } }",
        ),
        # A bare name is no element of a relationship body, in either language.
        ("alias R for a { x y z }", None),
        ("alias R for a { type feature x; }", None),
    )

    def test_is_a_syntax_error_in_sysml(self) -> None:
        for text, _ in self.CASES:
            with self.subTest(text=text):
                self.assertNotEqual(parse("sysml", sysml(text)), [])

    def test_parses_in_kerml_where_kerml_has_it(self) -> None:
        for _, text in self.CASES:
            if text is None:
                continue
            with self.subTest(text=text):
                self.assertEqual(parse("kerml", kerml(text)), [])

    def test_bare_names_in_a_relationship_body_are_a_syntax_error_in_kerml(
        self,
    ) -> None:
        self.assertNotEqual(parse("kerml", kerml("alias R for a { x y z }")), [])


class SysMLNotationTest(unittest.TestCase):
    """SysML's own notation of the same productions."""

    def test_parses(self) -> None:
        for text in (
            "part p : A;",
            "part p defined by A;",
            "part q : A, A;",
            "part r defined by A, A;",
            "dependency from a to b;",
            "dependency from a to b { doc /* d */ comment /* c */ }",
            "dependency D from a to b { }",
            "alias Q for a { doc /* d */ }",
            "flow f of v : A from a.x to b.y;",
            "flow f from a.x to b.y;",
            "flow a.x to b.y;",
            "flow of A from a.x to b.y;",
            "flow of v = 1 from a.x to b.y;",
            "flow of = 1 from a.x to b.y;",
            "flow of v : A = 1 from a.x to b.y;",
            "flow f;",
            "action act { accept v : A; }",
            "action act { accept v = 1; }",
            "action act { accept = 1; }",
            "port pt; action act { accept = 1 via pt; }",
            "action act { accept v : A = 1 via a; }",
            "metadata def M { attribute x; } part r { metadata M { :>> x = 1; } }",
            "metadata def M { attribute x; } part r { metadata M { ref :>> x = 1; } }",
            "metadata def M { attribute x; } part r { metadata M { part def N; alias Y for x; private import A::*; } }",
            "metadata def M; #M part s;",
            "part t [2];",
            "part u : A [0..*] ordered nonunique;",
            "connection def C { end [1] part c : A crosses a.x; }",
            "connection def C { end c [1] part d : A crosses a.x; end e part f; }",
        ):
            with self.subTest(text=text):
                self.assertEqual(parse("sysml", sysml(text)), [])


if __name__ == "__main__":
    result = unittest.main(exit=False).result
    sys.exit(0 if result.wasSuccessful() else 1)
