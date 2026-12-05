#!/usr/bin/env python3
"""Generated SDKs: each grammar in its own folder of each target's, `sysml/` and `kerml/`,
and in PHP in a namespace of its own."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import generate_sdks


class SdkLayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name)
        config = generate_sdks.load_config()
        self.files = generate_sdks.grammar_files(config, generate_sdks.GRAMMARS)
        self.packages = generate_sdks.sdk_packages(config, generate_sdks.GRAMMARS)

    def run_antlr(self, command, cwd, capture_output, text):
        """Stand in for ANTLR: write one file named after each grammar file into `-o`."""
        out = Path(command[command.index("-o") + 1])
        for grammar in command[command.index("-lib") + 2 :]:
            (out / Path(grammar).with_suffix(".gen").name).write_text("generated")
        return subprocess.CompletedProcess(command, 0, "", "")

    def generate(self, grammars: list[str]) -> Path:
        files = {grammar: self.files[grammar] for grammar in grammars}
        with patch.object(generate_sdks.subprocess, "run", side_effect=self.run_antlr):
            code, _, _, _ = generate_sdks.generate_language("Go", self.output, files)
        self.assertEqual(code, 0)
        return self.output / "Go"

    def test_each_grammar_in_its_own_folder(self) -> None:
        target = self.generate(["sysml", "kerml"])
        self.assertEqual(sorted(p.name for p in target.iterdir()), ["kerml", "sysml"])
        self.assertEqual(
            sorted(p.name for p in (target / "sysml").iterdir()),
            ["SysMLv2Lexer.gen", "SysMLv2Parser.gen"],
        )
        self.assertEqual(
            sorted(p.name for p in (target / "kerml").iterdir()),
            ["KerMLLexer.gen", "KerMLParser.gen"],
        )

    def test_one_grammar_alone(self) -> None:
        self.assertEqual(
            sorted(p.name for p in self.generate(["sysml"]).iterdir()), ["sysml"]
        )
        self.assertEqual(
            sorted(p.name for p in self.generate(["kerml"]).iterdir()), ["kerml"]
        )

    def test_relative_output_root_is_resolved(self) -> None:
        # ANTLR runs from grammar/, so its output and library paths must be absolute.
        commands: list[list[str]] = []

        def run(command, cwd, capture_output, text):
            commands.append(command)
            return subprocess.CompletedProcess(command, 0, "", "")

        with (
            patch.object(generate_sdks.subprocess, "run", side_effect=run),
            patch.object(generate_sdks, "ensure_clean_dir"),
            patch.object(Path, "mkdir"),
        ):
            generate_sdks.generate_language("Go", Path(".build/sdks"), self.files)
        self.assertEqual(len(commands), 2)
        for command in commands:
            for flag in ("-o", "-lib"):
                self.assertTrue(Path(command[command.index(flag) + 1]).is_absolute())

    def antlr_commands(self, language: str) -> dict[str, list[str]]:
        """The ANTLR command of each grammar's generation for `language`, by grammar."""
        commands: list[list[str]] = []

        def run(command, cwd, capture_output, text):
            commands.append(command)
            return subprocess.CompletedProcess(command, 0, "", "")

        with patch.object(generate_sdks.subprocess, "run", side_effect=run):
            generate_sdks.generate_language(
                language, self.output, self.files, self.packages
            )
        return dict(zip(self.files, commands))

    def test_php_grammars_get_distinct_packages(self) -> None:
        commands = self.antlr_commands("PHP")
        packages = {
            grammar: command[command.index("-package") + 1]
            for grammar, command in commands.items()
        }
        self.assertEqual(packages, {"sysml": "SysML", "kerml": "KerML"})

    def test_targets_without_a_configured_package_get_none(self) -> None:
        for command in self.antlr_commands("Go").values():
            self.assertNotIn("-package", command)

    def test_manifest_keeps_earlier_keys_and_names_each_folder(self) -> None:
        generate_sdks.write_manifest(self.output, ["Go"], generate_sdks.GRAMMARS)
        manifest = json.loads((self.output / "manifest.json").read_text())
        config = generate_sdks.load_config()
        self.assertEqual(manifest["grammar_version"], config["grammar_version"])
        self.assertEqual(manifest["release_tag"], config["release_tag"])
        self.assertEqual(manifest["languages"], ["Go"])
        self.assertEqual(manifest["grammars"]["sysml"]["directory"], "sysml")
        self.assertEqual(manifest["grammars"]["kerml"]["directory"], "kerml")
        self.assertEqual(manifest["grammars"]["kerml"]["parser"], "KerMLParser")
        self.assertEqual(manifest["grammars"]["sysml"]["packages"], {"PHP": "SysML"})
        self.assertEqual(manifest["grammars"]["kerml"]["packages"], {"PHP": "KerML"})


# A PHP namespace statement, braced or not, and a class or interface declaration.
PHP_NAMESPACE = re.compile(r"^namespace\s+([\w\\]+)\s*[;{]", re.MULTILINE)
PHP_TYPE = re.compile(
    r"^\s*(?:(?:abstract|final)\s+)?(?:class|interface)\s+(\w+)", re.MULTILINE
)


def php_types(path: Path) -> set[str]:
    """The fully qualified classes and interfaces a generated PHP file declares.

    A type belongs to the last namespace statement before it, or to the global
    namespace when there is none.
    """
    text = path.read_text()
    namespaces = [(m.start(), m.group(1)) for m in PHP_NAMESPACE.finditer(text)]
    types: set[str] = set()
    for match in PHP_TYPE.finditer(text):
        namespace = next(
            (name for start, name in reversed(namespaces) if start < match.start()),
            "",
        )
        types.add(f"{namespace}\\{match.group(1)}" if namespace else match.group(1))
    return types


@unittest.skipUnless(
    shutil.which("java") and generate_sdks.ANTLR_JAR.exists(),
    "needs java and the ANTLR jar (make test downloads it)",
)
class PhpNamespaceTest(unittest.TestCase):
    """Both PHP SDKs, generated by the real ANTLR, can be loaded in one PHP process."""

    @classmethod
    def setUpClass(cls) -> None:
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        config = generate_sdks.load_config()
        code, stdout, stderr, _ = generate_sdks.generate_language(
            "PHP",
            Path(directory.name),
            generate_sdks.grammar_files(config, generate_sdks.GRAMMARS),
            generate_sdks.sdk_packages(config, generate_sdks.GRAMMARS),
        )
        if code != 0:
            raise AssertionError(f"ANTLR failed:\n{stdout}{stderr}")
        cls.types = {
            grammar: {
                path.name: php_types(path)
                for path in (Path(directory.name) / "PHP" / grammar).glob("*.php")
            }
            for grammar in generate_sdks.GRAMMARS
        }

    def test_every_type_is_in_its_grammars_namespace(self) -> None:
        for grammar, namespace in (("sysml", "SysML"), ("kerml", "KerML")):
            for name, types in self.types[grammar].items():
                with self.subTest(grammar=grammar, file=name):
                    self.assertTrue(types)
                    for type_ in types:
                        self.assertTrue(type_.startswith(namespace + "\\"), type_)

    def test_no_type_is_declared_by_both_grammars(self) -> None:
        sysml = set().union(*self.types["sysml"].values())
        kerml = set().union(*self.types["kerml"].values())
        self.assertIn("SysML\\Context\\NameContext", sysml)
        self.assertIn("KerML\\Context\\NameContext", kerml)
        self.assertEqual(sysml & kerml, set())


if __name__ == "__main__":
    result = unittest.main(exit=False).result
    sys.exit(0 if result.wasSuccessful() else 1)
