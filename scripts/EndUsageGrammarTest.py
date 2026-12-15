#!/usr/bin/env python3
"""Ends as SysML 7.13.2 declares them (Fixes 60 and 61).

SysML 7.13.2 declares an end feature as a usage prefixed by `end`. An owned
cross feature, a usage declaration with a usage prefix (`BasicUsagePrefix
UsageDeclaration`, SysML 8.2.2.6.2), goes between `end` and the kind keyword,
which is then required (`end connectingHub [0..1] ordered part hub : Hub;`).
Without a cross feature the kind keyword may be omitted, and the end is a
reference usage (`end tank : FuelTank;`). These tests check that:

  - every usage kind is an end, with or without an owned cross feature, and
    the parse tree has the cross feature and the end's name 7.13.2 gives;
  - an end without a kind keyword is a reference usage named by the end;
  - an interface's default end (SysML 8.2.2.14.1) is still a default end;
  - ends parse in every body that has them;
  - KerML's feature declaration (`all`, chaining, conjugation, type and
    feature relationships, KerML 8.2.4.3.1) is no part of an end or its cross
    feature, and an owned cross feature needs a kind keyword after it;
  - the usage declarations of ends and of other usages need no full-context
    prediction.

Run (Python ANTLR target), with the generated parser in <build>/antlr-python:
    PYTHONPATH=<build>/antlr-python python scripts/EndUsageGrammarTest.py
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from antlr4 import CommonTokenStream, InputStream, ParserRuleContext
from antlr4.atn.ATNState import PlusLoopbackState
from antlr4.atn.ParserATNSimulator import ParserATNSimulator
from antlr4.dfa.DFA import DFA
from antlr4.error.ErrorListener import ErrorListener
from antlr4.PredictionContext import PredictionContextCache
from antlr4.tree.Tree import TerminalNode

from grammar.SysMLv2Lexer import SysMLv2Lexer
from grammar.SysMLv2Parser import SysMLv2Parser

from generate_grammar import Antlr4Transformer, select_patches, sysml_language

ROOT = Path(__file__).resolve().parent.parent

# Declarations the texts below refer to.
CONTEXT = (
    "part def A; part def Hub; part def FuelTank; port def P;"
    " metadata def M; part a { part b; }"
)

# Rules a usage prefix passes through between `end` and the usage it prefixes.
PREFIX_RULES = {
    SysMLv2Parser.RULE_occurrenceUsagePrefix,
    SysMLv2Parser.RULE_unextendedUsagePrefix,
    SysMLv2Parser.RULE_usagePrefix,
}

# Kind keywords, and the rule of the usage each declares.
USAGE_KINDS = (
    ("occurrence", "occurrenceUsage"),
    ("event occurrence", "eventOccurrenceUsage"),
    ("item", "itemUsage"),
    ("part", "partUsage"),
    ("port", "portUsage"),
    ("connection", "connectionUsage"),
    ("interface", "interfaceUsage"),
    ("allocation", "allocationUsage"),
    ("flow", "flowUsage"),
    ("succession flow", "successionFlowUsage"),
    ("message", "message"),
    ("action", "actionUsage"),
    ("state", "stateUsage"),
    ("calc", "calculationUsage"),
    ("constraint", "constraintUsage"),
    ("requirement", "requirementUsage"),
    ("concern", "concernUsage"),
    ("case", "caseUsage"),
    ("analysis", "analysisCaseUsage"),
    ("verification", "verificationCaseUsage"),
    ("use case", "useCaseUsage"),
    ("view", "viewUsage"),
    ("viewpoint", "viewpointUsage"),
    ("rendering", "renderingUsage"),
    ("attribute", "attributeUsage"),
    ("enum", "enumerationUsage"),
    ("ref", "referenceUsage"),
)


class Errors(ErrorListener):
    def __init__(self) -> None:
        self.messages: list[str] = []

    def syntaxError(self, recognizer, offending_symbol, line, column, message, e):
        self.messages.append(f"line {line}:{column} {message}")


class Predictions(ErrorListener):
    """The rules and decision states of full-context predictions and context sensitivities."""

    def __init__(self) -> None:
        self.full_context: list[tuple[str, object]] = []
        self.context_sensitive: list[tuple[str, object]] = []

    def _decision(self, recognizer, dfa):
        state = recognizer.atn.decisionToState[dfa.decision]
        return recognizer.ruleNames[state.ruleIndex], state

    def reportAttemptingFullContext(
        self, recognizer, dfa, startIndex, stopIndex, conflictingAlts, configs
    ):
        self.full_context.append(self._decision(recognizer, dfa))

    def reportContextSensitivity(
        self, recognizer, dfa, startIndex, stopIndex, prediction, configs
    ):
        self.context_sensitive.append(self._decision(recognizer, dfa))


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
    parser = parser_for(text, errors)
    tree = parser.rootNamespace()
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


def end_name(end: ParserRuleContext) -> str | None:
    """The name of an end: its first identification outside its owned cross feature."""
    pending = list(end.getChildren())
    while pending:
        node = pending.pop(0)
        if isinstance(node, TerminalNode):
            continue
        if node.getRuleIndex() == SysMLv2Parser.RULE_endUsagePrefix:
            continue
        if node.getRuleIndex() == SysMLv2Parser.RULE_identification:
            return source(node)
        pending[0:0] = list(node.getChildren())
    return None


def ends(tree) -> list[tuple[str, str | None, str | None]]:
    """Each end of `tree`: its usage's rule, its owned cross feature as written and its name."""
    found = []
    for node in nodes(tree):
        rule = node.getRuleIndex()
        if rule == SysMLv2Parser.RULE_endUsagePrefix:
            end = node.parentCtx
            while end.getRuleIndex() in PREFIX_RULES:
                end = end.parentCtx
            cross = node.ownedCrossFeatureMember()
            found.append(
                (
                    SysMLv2Parser.ruleNames[end.getRuleIndex()],
                    source(cross) if cross else None,
                    end_name(end),
                )
            )
        elif (
            rule == SysMLv2Parser.RULE_defaultReferenceUsage and node.END() is not None
        ) or rule == SysMLv2Parser.RULE_defaultInterfaceEnd:
            found.append((SysMLv2Parser.ruleNames[rule], None, end_name(node)))
    return found


def in_body(owner: str, items: str) -> str:
    return f"package Q {{ {CONTEXT} {owner} {{ {items} }} }}"


class EndTest(unittest.TestCase):
    def assert_ends(self, text: str, expected: list) -> None:
        tree, errors = parse(text)
        self.assertEqual(errors, [])
        self.assertEqual(ends(tree), expected)

    def assert_end(
        self, declaration: str, rule: str, cross: str | None, name: str | None
    ) -> None:
        self.assert_ends(
            in_body("connection def C", declaration), [(rule, cross, name)]
        )

    def assert_error(self, declaration: str, owner: str = "connection def C") -> None:
        _, errors = parse(in_body(owner, declaration))
        self.assertNotEqual(errors, [])


class EndsOf7132Test(EndTest):
    """The examples of SysML 7.13.2, and the forms of the problem statement."""

    def test_examples(self) -> None:
        for declaration, expected in (
            ("end part hub : Hub;", ("partUsage", None, "hub")),
            (
                "end connectingHub [0..1] ordered part hub : Hub;",
                ("partUsage", "connectingHub [0..1] ordered", "hub"),
            ),
            (
                "end part hub : Hub crosses device.connectingHub;",
                ("partUsage", None, "hub"),
            ),
            (
                "end part device : Device => hub.connectedDevices;",
                ("partUsage", None, "device"),
            ),
            ("end tank : FuelTank;", ("defaultReferenceUsage", None, "tank")),
        ):
            with self.subTest(declaration=declaration):
                self.assert_end(declaration, *expected)

    def test_cross_features(self) -> None:
        for declaration, expected in (
            ("end c : A;", ("defaultReferenceUsage", None, "c")),
            ("end e : A part c;", ("partUsage", "e : A", "c")),
            ("end in e part c : A;", ("partUsage", "in e", "c")),
            ("end ref e part c : A;", ("partUsage", "ref e", "c")),
            ("end [0..*] ordered part c : A;", ("partUsage", "[0..*] ordered", "c")),
        ):
            with self.subTest(declaration=declaration):
                self.assert_end(declaration, *expected)


class OwnedCrossFeatureTest(EndTest):
    """`BasicUsagePrefix UsageDeclaration` between `end` and the kind keyword."""

    def test_usage_prefixes(self) -> None:
        for prefix in (
            "in",
            "out",
            "inout",
            "derived",
            "abstract",
            "variation",
            "constant",
            "ref",
            "in derived abstract constant ref",
            "out derived variation ref",
        ):
            with self.subTest(prefix=prefix):
                self.assert_end(
                    f"end {prefix} e part c;", "partUsage", f"{prefix} e", "c"
                )

    def test_usage_declarations(self) -> None:
        for declaration in (
            "e",
            "<s>",
            "<s> e",
            "e : A",
            "e defined by A",
            "e :> a",
            "e subsets a",
            "e :>> a",
            "e redefines a",
            "e ::> a",
            "e references a",
            "e => a.b",
            "e crosses a.b",
            "e [1]",
            "e [0..*] ordered",
            "e [0..*] nonunique",
            "e [*] ordered nonunique",
            "e [*] nonunique ordered",
            "e : A [1] :> a",
            "e : A, Hub :>> a, b",
            "[1]",
            ": A",
            ":>> a",
            "ordered",
        ):
            with self.subTest(declaration=declaration):
                self.assert_end(
                    f"end {declaration} part c;", "partUsage", declaration, "c"
                )

    def test_with_metadata_prefix(self) -> None:
        self.assert_end("end e #M part c;", "partUsage", "e", "c")

    def test_usage_prefix_only(self) -> None:
        # An empty UsageDeclaration (8.2.2.6.2): the cross feature is its prefix.
        for prefix in (
            "in",
            "out",
            "inout",
            "derived",
            "abstract",
            "variation",
            "constant",
            "ref",
            "in derived abstract constant ref",
            "out variation ref",
            "derived constant",
        ):
            with self.subTest(prefix=prefix):
                self.assert_end(f"end {prefix} part c;", "partUsage", prefix, "c")

    def test_usage_prefix_only_before_ref_and_metadata(self) -> None:
        for declaration, expected in (
            ("end in ref c : A;", ("referenceUsage", "in", "c")),
            ("end derived ref c;", ("referenceUsage", "derived", "c")),
            ("end ref ref c;", ("referenceUsage", "ref", "c")),
            ("end in #M c : A;", ("extendedUsage", "in", "c")),
            ("end ref attribute c;", ("attributeUsage", "ref", "c")),
        ):
            with self.subTest(declaration=declaration):
                self.assert_end(declaration, *expected)

    def test_usage_prefix_only_in_interface(self) -> None:
        self.assert_ends(
            in_body("interface def I", "end ref port p : P;"),
            [("portUsage", "ref", "p")],
        )

    def test_every_usage_kind(self) -> None:
        for keyword, rule in USAGE_KINDS:
            with self.subTest(keyword=keyword):
                self.assert_end(f"end e : A {keyword} c;", rule, "e : A", "c")

    def test_every_usage_kind_without_a_cross_feature(self) -> None:
        for keyword, rule in USAGE_KINDS:
            with self.subTest(keyword=keyword):
                self.assert_end(f"end {keyword} c;", rule, None, "c")


class EndWithoutKindKeywordTest(EndTest):
    """A reference usage, named by the end, with no owned cross feature."""

    def test_reference_usage(self) -> None:
        for declaration, name in (
            ("end;", None),
            ("end c;", "c"),
            ("end <s> c;", "<s> c"),
            ("end :>> a;", None),
            ("end c :>> a;", "c"),
            ("end in c : A;", "c"),
            ("end derived abstract constant c : A;", "c"),
            ("end c : A [1];", "c"),
            ("end c : A = a;", "c"),
            ("end c : A { }", "c"),
        ):
            with self.subTest(declaration=declaration):
                self.assert_end(declaration, "defaultReferenceUsage", None, name)

    def test_with_ref_keyword(self) -> None:
        self.assert_end("end ref c : A;", "referenceUsage", None, "c")


class InterfaceEndTest(EndTest):
    """An interface's default end is a port usage (SysML 8.2.2.14.1)."""

    def test_default_end(self) -> None:
        self.assert_ends(
            in_body("interface def I", "end p : P; end [1] port q : P;"),
            [("defaultInterfaceEnd", None, "p"), ("portUsage", "[1]", "q")],
        )


class EndsInBodiesTest(EndTest):
    """Every body that has occurrence usages or reference usages has ends."""

    OWNERS = (
        "connection def C",
        "connection c",
        "interface def I",
        "interface i",
        "flow def F",
        "allocation def L",
        "part def D",
        "part d",
        "item def T",
        "action def X",
        "action x",
        "state def S",
        "state s",
        "calc def K",
        "calc k",
        "analysis def N",
        "analysis n",
        "use case def U",
        "verification def V",
        "requirement def R",
        "occurrence def O",
    )

    def test_occurrence_ends(self) -> None:
        for owner in self.OWNERS:
            with self.subTest(owner=owner):
                self.assert_ends(
                    in_body(owner, "private end e : A part c; end [1] occurrence o;"),
                    [("partUsage", "e : A", "c"), ("occurrenceUsage", "[1]", "o")],
                )

    def test_ends_without_kind_keyword(self) -> None:
        for owner in self.OWNERS:
            rule = (
                "defaultInterfaceEnd"
                if owner.startswith("interface")
                else "defaultReferenceUsage"
            )
            with self.subTest(owner=owner):
                self.assert_ends(in_body(owner, "end c : A;"), [(rule, None, "c")])

    def test_library_messages(self) -> None:
        self.assert_ends(
            """package Flows {
                abstract action messages: Message[0..*] nonunique :> transfers, actions {
                    end occurrence source: Occurrence :>> Message::source, transfers::source;
                    end occurrence target: Occurrence :>> Message::target, transfers::target;
                }
            }""",
            [
                ("occurrenceUsage", None, "source"),
                ("occurrenceUsage", None, "target"),
            ],
        )


class EndsInOtherPlacesTest(EndTest):
    """Every occurrence usage can be an end: action nodes, package members, `return`, `variant`."""

    def test_action_nodes(self) -> None:
        for declaration, expected in (
            ("end accept s;", ("acceptNode", None, None)),
            ("end e accept s;", ("acceptNode", "e", None)),
            ("end assign a := 1;", ("assignmentNode", None, None)),
            ("end terminate;", ("terminateNode", None, None)),
            ("end if true { }", ("actionNodePrefix", None, None)),
            ("end while true { }", ("actionNodePrefix", None, None)),
            ("end for v in a { }", ("actionNodePrefix", None, None)),
            ("end e action z;", ("actionUsage", "e", "z")),
        ):
            with self.subTest(declaration=declaration):
                self.assert_ends(in_body("action x", declaration), [expected])

    def test_send_node(self) -> None:
        # SendNode = OccurrenceUsagePrefix ActionUsageDeclaration? 'send'
        # (SysML 8.2.2.17.4): after an owned cross feature, the send node's own
        # declaration follows without a keyword. A single declaration is the
        # cross feature, as in the SysML v2 Pilot Implementation.
        for declaration, expected in (
            ("end send s;", ("sendNode", None, None)),
            ("end e send s;", ("sendNode", "e", None)),
            ("end [1] send s;", ("sendNode", "[1]", None)),
            ("end e f send s;", ("sendNode", "e", "f")),
            ("end e action f send s;", ("sendNode", "e", "f")),
        ):
            with self.subTest(declaration=declaration):
                self.assert_ends(in_body("action x", declaration), [expected])

    def test_other_members(self) -> None:
        for owner, declaration, expected in (
            ("package R", "end part c;", ("partUsage", None, "c")),
            ("package R", "end c : A;", ("defaultReferenceUsage", None, "c")),
            ("calc def K", "return end part c : A;", ("partUsage", None, "c")),
            ("variation part def V", "variant end part c;", ("partUsage", None, "c")),
        ):
            with self.subTest(owner=owner, declaration=declaration):
                self.assert_ends(in_body(owner, declaration), [expected])

    def test_names_spelled_like_keywords(self) -> None:
        # Words SysML doesn't reserve (SysML 8.2.2.1.2), KerML keywords among them.
        for declaration, expected in (
            ("end feature part class : A;", ("partUsage", "feature", "class")),
            ("end class part struct;", ("partUsage", "class", "struct")),
            ("end struct : A;", ("defaultReferenceUsage", None, "struct")),
        ):
            with self.subTest(declaration=declaration):
                self.assert_end(declaration, *expected)

    def test_comments_and_notes_containing_end(self) -> None:
        self.assert_ends(
            in_body(
                "connection def C",
                "/* end part x; */ end part c; // end ref y;\n"
                " doc /* end e part z; */ end d : A;",
            ),
            [("partUsage", None, "c"), ("defaultReferenceUsage", None, "d")],
        )

    def test_full_cross_feature_and_own_declaration(self) -> None:
        # The cross feature's prefix and multiplicity part are its own; the
        # end's declaration after the kind keyword has its own multiplicity.
        text = in_body(
            "connection def C",
            "end in derived ref e : A [0..*] ordered nonunique :> a part c : A [1];",
        )
        tree, errors = parse(text)
        self.assertEqual(errors, [])
        self.assertEqual(
            ends(tree),
            [("partUsage", "in derived ref e : A [0..*] ordered nonunique :> a", "c")],
        )
        parts = [
            node
            for node in nodes(tree)
            if node.getRuleIndex() == SysMLv2Parser.RULE_partUsage
            and node.occurrenceUsagePrefix().endUsagePrefix() is not None
        ]
        self.assertEqual(len(parts), 1)
        self.assertEqual(source(parts[0].usage().usageDeclaration()), "c : A [1]")


class NotAnEndTest(EndTest):
    """KerML's feature declaration, and cross features without a kind keyword."""

    KERML_PARTS = (
        "all c",
        "c chains a.b",
        "c unions A",
        "c intersects A",
        "c differences A",
        "c disjoint from A",
        "c ~ A",
        "c conjugates A",
        "c inverse of a",
        "c featured by A",
        "c typed by A",
    )

    def test_kerml_feature_declaration(self) -> None:
        for declaration in self.KERML_PARTS:
            with self.subTest(declaration=declaration):
                self.assert_error(f"end {declaration};")

    def test_kerml_feature_declaration_after_kind_keyword(self) -> None:
        for declaration in self.KERML_PARTS:
            with self.subTest(declaration=declaration):
                self.assert_error(f"end part {declaration};")

    def test_kerml_feature_declaration_as_cross_feature(self) -> None:
        for declaration in self.KERML_PARTS:
            cross = declaration.replace("c", "e", 1)
            with self.subTest(declaration=cross):
                self.assert_error(f"end {cross} part c;")

    def test_cross_feature_without_kind_keyword(self) -> None:
        for declaration in (
            "end e c : A;",
            "end e : A c;",
            "end [1] c : A;",
            "end in e out c;",
        ):
            with self.subTest(declaration=declaration):
                self.assert_error(declaration)

    def test_usage_prefix_out_of_order(self) -> None:
        for declaration in (
            "end in in part c;",
            "end ref derived part c;",
            "end constant abstract part c;",
            "end ref in part c;",
        ):
            with self.subTest(declaration=declaration):
                self.assert_error(declaration)

    def test_individual_and_portion_ends(self) -> None:
        for declaration in (
            "end individual part c;",
            "end snapshot part c;",
            "end e individual part c;",
        ):
            with self.subTest(declaration=declaration):
                self.assert_error(declaration)

    def test_malformed_ends(self) -> None:
        for declaration in (
            "end end part c;",
            "end part c : ;",
            "end part c : A :>> ;",
            "end [0..] part c : A;",
            "end part c : A",
        ):
            with self.subTest(declaration=declaration):
                self.assert_error(declaration, owner="action x")


class PredictionTest(unittest.TestCase):
    """No full-context prediction in usage declarations.

    With KerML's feature declaration after an end's cross feature, no keyword
    separated two usage declarations, so SLL prediction in usageDeclaration,
    featureSpecializationPart, multiplicityPart and identification read past a
    declaration into the next members and fell back to full context. The one
    full-context decision left in these rules is the loop back of
    `featureSpecialization+` in `featureSpecialization+ multiplicityPart?
    featureSpecialization*`, a decision of the production itself: without a
    multiplicity, a specialization after the first belongs to either loop (an
    ambiguity), and only a multiplicity after it decides which (context
    sensitivity).
    """

    @classmethod
    def in_usage_declarations(cls, decisions) -> list[str]:
        """The rules of `decisions` in usage declarations, but for the loop back of `featureSpecialization+`."""
        return [
            rule
            for rule, state in decisions
            if rule in cls.RULES and not isinstance(state, PlusLoopbackState)
        ]

    RULES = {
        "usageDeclaration",
        "featureSpecializationPart",
        "multiplicityPart",
        "identification",
    }

    # Usage declarations and ends that parse before and after the fix, so the
    # test fails before it on its predictions, not on syntax errors.
    BODY = (
        "attribute x : A = 1.2; ref r : A [1]; attribute :>> y : A [0..*] ordered;"
        " part p : A [1] :> a.b { attribute z : A; } in item i : A [*] nonunique;"
        " end [0..1] part c : A crosses a.b; end f : A;"
        " end ref h : A; ref part q : A[2] = a; <s> t : A;"
        " :>> u : A; end :>> v; end w : A [1] :> a;"
    )

    def parse_with_new_dfa(self, text: str) -> Predictions:
        """The predictions of parsing `text` with no prediction cached from earlier parses."""
        predictions = Predictions()
        errors = Errors()
        parser = parser_for(text, predictions, errors)
        atn = parser.atn
        parser._interp = ParserATNSimulator(
            parser,
            atn,
            [DFA(state, i) for i, state in enumerate(atn.decisionToState)],
            PredictionContextCache(),
        )
        parser.rootNamespace()
        self.assertEqual(errors.messages, [])
        return predictions

    def test_no_full_context_prediction_in_usage_declarations(self) -> None:
        texts = [
            in_body(owner, self.BODY)
            for owner in ("connection def C", "part def D", "action x")
        ]
        texts += [
            path.read_text() for path in sorted((ROOT / "examples").glob("*.sysml"))
        ]
        for text in texts:
            predictions = self.parse_with_new_dfa(text)
            self.assertEqual(self.in_usage_declarations(predictions.full_context), [])
            self.assertEqual(
                [
                    rule
                    for rule, _ in predictions.context_sensitive
                    if rule not in self.RULES
                ],
                [],
            )
            self.assertEqual(
                self.in_usage_declarations(predictions.context_sensitive), []
            )


class PatchDriftTest(unittest.TestCase):
    """Generation fails if the productions Fixes 60, 61 and 62 change."""

    def apply(self, fix: str, grammar: str) -> None:
        patch_file = json.loads(
            (Path(__file__).resolve().parent / "patches.json").read_text()
        )
        transformer = Antlr4Transformer(
            {},
            [],
            sysml_language(
                "SysMLv2Lexer", "SysMLv2Parser", select_patches(patch_file, [fix])
            ),
        )
        transformer._apply_grammar_patches(grammar)

    def test_occurrence_usage_prefix(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "Fix 60: occurrenceUsagePrefix has changed"
        ):
            self.apply("60", "occurrenceUsagePrefix\n    : basicUsagePrefix\n    ;")

    def test_default_reference_usage(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "Fix 61: defaultReferenceUsage has changed"
        ):
            self.apply(
                "61", "defaultReferenceUsage\n    : refPrefix usageDeclaration\n    ;"
            )

    FIX_62_DRIFT = (
        "Fix 62: ownedCrossFeature, refPrefix or basicUsagePrefix has changed"
    )

    def test_owned_cross_feature(self) -> None:
        with self.assertRaisesRegex(ValueError, self.FIX_62_DRIFT):
            self.apply(
                "62",
                "ownedCrossFeature\n    : basicFeaturePrefix featureDeclaration\n    ;",
            )

    def test_ref_prefix_copied_by_owned_cross_feature_prefix(self) -> None:
        with self.assertRaisesRegex(ValueError, self.FIX_62_DRIFT):
            self.apply(
                "62",
                "ownedCrossFeature\n    : basicUsagePrefix usageDeclaration\n    ;\n\n"
                "refPrefix\n    : ( featureDirection )? ( DERIVED )? ( CONSTANT )?\n    ;\n\n"
                "basicUsagePrefix\n    : refPrefix ( REF )?\n    ;",
            )


if __name__ == "__main__":
    unittest.main()
