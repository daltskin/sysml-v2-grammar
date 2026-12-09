#!/usr/bin/env python3
"""An alias in a definition or usage body is an `aliasMember` (Fix 25).

SysML 8.2.2.6.1 gives `DefinitionBodyItem` the alternative
`ownedRelationship += AliasMember`, the production a package body uses
(8.2.2.5.1 `PackageBodyElement`). Fix 25 factors `definitionBodyItem` for SLL
prediction and keeps `aliasMember` an alternative of its own. These tests
check that:

  - an alias is an `aliasMember` in every body built from
    `definitionBodyItem`, with every visibility, short name, name and
    relationship body, and next to the other items of such a body;
  - an alias in the bodies that list `aliasMember` themselves is still one;
  - malformed aliases are syntax errors;
  - `definitionBodyItem` and `definitionBodyItemContent` need no full-context
    prediction.

Run (Python ANTLR target), with the generated parser in <build>/antlr-python:
    PYTHONPATH=<build>/antlr-python python scripts/AliasMemberGrammarTest.py
"""

from __future__ import annotations

import itertools
import unittest
from pathlib import Path

from antlr4 import CommonTokenStream, InputStream, ParserRuleContext
from antlr4.atn.ParserATNSimulator import ParserATNSimulator
from antlr4.dfa.DFA import DFA
from antlr4.error.ErrorListener import ErrorListener
from antlr4.PredictionContext import PredictionContextCache
from antlr4.tree.Tree import TerminalNode

try:
    from grammar.SysMLv2Lexer import SysMLv2Lexer
    from grammar.SysMLv2Parser import SysMLv2Parser
except ModuleNotFoundError:
    # ANTLR writes flat modules when the grammar paths are absolute.
    from SysMLv2Lexer import SysMLv2Lexer
    from SysMLv2Parser import SysMLv2Parser

ROOT = Path(__file__).resolve().parent.parent

# Declarations the texts below refer to.
CONTEXT = "part def A { part f; } part a : A; metadata def M;"

# Owners whose body is built from `definitionBodyItem`: `definitionBody` and
# `usageBody`, a requirement's, a view definition's and a view's body items.
DEFINITION_BODY_OWNERS = (
    "part def D",
    "attribute def D",
    "item def D",
    "port def D",
    "connection def D",
    "occurrence def D",
    "metadata def D",
    "part u : A",
    "attribute u",
    "item u",
    "port u",
    "occurrence u",
    "requirement def R",
    "requirement r",
    "concern def C",
    "view def V",
    "view v",
)

# Owners whose body lists `aliasMember` itself.
OTHER_OWNERS = (
    "package Q",
    "interface def I",
    "action def B",
    "action b",
    "state def S",
    "state s",
    "calc def F",
    "constraint def K",
    "metadata m : M",
)

VISIBILITIES = ("", "public ", "protected ", "private ")
IDENTIFICATIONS = ("<s> x ", "x ", "<s> ", "")
RELATIONSHIP_BODIES = (";", " { doc /* about the alias */ }")


def aliases() -> list[str]:
    """Every combination of visibility, short name, name and relationship body."""
    return [
        f"{visibility}alias {identification}for f{body}"
        for visibility, identification, body in itertools.product(
            VISIBILITIES, IDENTIFICATIONS, RELATIONSHIP_BODIES
        )
    ]


class Errors(ErrorListener):
    def __init__(self) -> None:
        self.messages: list[str] = []

    def syntaxError(self, recognizer, offending_symbol, line, column, message, e):
        self.messages.append(f"line {line}:{column} {message}")


class Predictions(ErrorListener):
    """The rules of the decisions that fell back to full-context prediction."""

    def __init__(self) -> None:
        self.full_context: list[str] = []

    def reportAttemptingFullContext(
        self, recognizer, dfa, startIndex, stopIndex, conflictingAlts, configs
    ):
        state = recognizer.atn.decisionToState[dfa.decision]
        self.full_context.append(recognizer.ruleNames[state.ruleIndex])


def parser_for(text: str, *listeners: ErrorListener) -> SysMLv2Parser:
    lexer = SysMLv2Lexer(InputStream(text))
    lexer.removeErrorListeners()
    parser = SysMLv2Parser(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    for listener in listeners:
        lexer.addErrorListener(listener)
        parser.addErrorListener(listener)
    return parser


def parse(text: str):
    """The parse tree of `text` and its lexer and parser errors."""
    errors = Errors()
    tree = parser_for(text, errors).rootNamespace()
    return tree, errors.messages


def source(ctx: ParserRuleContext) -> str:
    """The text of `ctx` as written."""
    return ctx.start.getInputStream().getText(ctx.start.start, ctx.stop.stop)


def nodes(ctx):
    """`ctx` and its rule descendants, in document order."""
    yield ctx
    for child in ctx.getChildren():
        if not isinstance(child, TerminalNode):
            yield from nodes(child)


def alias_members(tree) -> list[str]:
    """The `aliasMember`s of `tree`, as written."""
    return [
        source(node)
        for node in nodes(tree)
        if node.getRuleIndex() == SysMLv2Parser.RULE_aliasMember
    ]


def in_body(owner: str, items: str) -> str:
    return f"package P {{ {CONTEXT} {owner} {{ {items} }} }}"


class AliasTest(unittest.TestCase):
    def assert_aliases(self, text: str, expected: list[str]) -> None:
        tree, errors = parse(text)
        self.assertEqual(errors, [], text)
        self.assertEqual(alias_members(tree), expected, text)


class AliasInDefinitionBodyTest(AliasTest):
    """SysML 8.2.2.6.1: `DefinitionBodyItem` has `AliasMember`."""

    def test_example(self) -> None:
        self.assert_aliases(
            "package P { alias PA for B::f;"
            " part def B { part f; alias fa for f; }"
            " part u : B { alias ua for f; } }",
            ["alias PA for B::f;", "alias fa for f;", "alias ua for f;"],
        )

    def test_every_alias_form_in_every_body(self) -> None:
        for owner in DEFINITION_BODY_OWNERS:
            for alias in aliases():
                with self.subTest(owner=owner, alias=alias):
                    self.assert_aliases(in_body(owner, alias), [alias])

    def test_body_expression(self) -> None:
        # functionBodyPart reaches aliasMember through definitionBodyItem and
        # typeBodyElement (Fix 51); either way it is an aliasMember.
        for alias in aliases():
            with self.subTest(alias=alias):
                self.assert_aliases(
                    f"package P {{ {CONTEXT} attribute v = a.?{{ {alias} true }}; }}",
                    [alias],
                )

    def test_next_to_other_items(self) -> None:
        items = (
            "private import A::*;",
            "variant part w;",
            "part def E;",
            "part p;",
            "attribute b;",
            "part q1; then part q2;",
            "ref r;",
        )
        alias, private_alias = "alias x for f;", "private alias y for f;"
        for owner in ("part def D", "part u : A", "requirement def R", "view v"):
            for item in items:
                with self.subTest(owner=owner, item=item):
                    self.assert_aliases(
                        in_body(owner, f"{item} {alias} {item} {private_alias}"),
                        [alias, private_alias],
                    )

    def test_visibility_before_other_items(self) -> None:
        # The visibility of the next item does not join the alias.
        for item in ("part p;", "variant part w;", "part def E;", "attribute b;"):
            with self.subTest(item=item):
                self.assert_aliases(
                    in_body("part def D", f"protected alias x for f; protected {item}"),
                    ["protected alias x for f;"],
                )

    def test_names_spelled_like_keywords(self) -> None:
        self.assert_aliases(
            in_body("part def D", "alias 'alias' for 'for';"),
            ["alias 'alias' for 'for';"],
        )


class AliasInOtherBodiesTest(AliasTest):
    """Bodies that list `aliasMember` themselves keep it."""

    def test_every_alias_form(self) -> None:
        for owner in OTHER_OWNERS:
            for alias in aliases():
                with self.subTest(owner=owner, alias=alias):
                    self.assert_aliases(in_body(owner, alias), [alias])


class MalformedAliasTest(unittest.TestCase):
    def test_syntax_errors(self) -> None:
        for owner in ("part def D", "part u : A", "requirement def R"):
            for alias in (
                "alias x;",
                "alias x f;",
                "alias x for;",
                "alias x for f",
                "public private alias x for f;",
                "variant alias x for f;",
                "alias <s> <t> for f;",
            ):
                with self.subTest(owner=owner, alias=alias):
                    _, errors = parse(in_body(owner, alias))
                    self.assertNotEqual(errors, [])


class PredictionTest(unittest.TestCase):
    """No full-context prediction in `definitionBodyItem` or `definitionBodyItemContent`."""

    RULES = {"definitionBodyItem", "definitionBodyItemContent"}

    def test_no_full_context_prediction(self) -> None:
        body = " ".join(
            [*aliases(), "private import A::*;", "variant part w;", "part def E;"]
            + ["protected part p;", "attribute b;", "part q1; then part q2;"]
        )
        texts = [in_body(owner, body) for owner in DEFINITION_BODY_OWNERS]
        texts += [
            path.read_text() for path in sorted((ROOT / "examples").glob("*.sysml"))
        ]
        # One prediction cache, new to this test, for all texts: a decision
        # that needs full context reports it on every parse, cached or not.
        atn = SysMLv2Parser.atn
        dfa = [DFA(state, i) for i, state in enumerate(atn.decisionToState)]
        cache = PredictionContextCache()
        for text in texts:
            predictions, errors = Predictions(), Errors()
            parser = parser_for(text, predictions, errors)
            parser._interp = ParserATNSimulator(parser, atn, dfa, cache)
            parser.rootNamespace()
            self.assertEqual(errors.messages, [], text[:200])
            self.assertEqual(
                [rule for rule in predictions.full_context if rule in self.RULES],
                [],
                text[:200],
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
