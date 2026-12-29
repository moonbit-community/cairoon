#!/usr/bin/env python3
"""Tests for the public MoonBit documentation audit."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKER = REPO_ROOT / "scripts" / "check-public-docs.mbtx"


def moon_bin() -> str:
    found = shutil.which("moon")
    if found:
        return found
    return str(pathlib.Path.home() / ".moon" / "bin" / "moon")


def run_checker(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [moon_bin(), "run", str(CHECKER), "--", *args],
        cwd=REPO_ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


class PublicDocsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp_dir.name)
        (self.root / "src").mkdir()
        (self.root / "scripts").mkdir()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def undoc(self, source: str) -> list[str]:
        (self.root / "src" / "sample.mbt").write_text(source, encoding="utf-8")
        res = run_checker("--root", str(self.root), "--print-undocumented")
        self.assertEqual(res.returncode, 0, res.stderr)
        return [line for line in res.stdout.splitlines() if line.strip()]

    def check_with_debt(self, source: str, debt: str) -> subprocess.CompletedProcess[str]:
        (self.root / "src" / "sample.mbt").write_text(source, encoding="utf-8")
        ledger = self.root / "scripts" / "public-docs-debt.txt"
        ledger.write_text(debt, encoding="utf-8")
        return run_checker("--root", str(self.root), "--debt-ledger", str(ledger))

    def test_empty_block_marker_is_not_documentation(self) -> None:
        self.assertEqual(
            self.undoc("///|\npub fn answer() -> Int { 42 }\n"),
            ["src/sample.mbt\tanswer"],
        )

    def test_substantive_markdown_comment_is_documentation(self) -> None:
        self.assertEqual(
            self.undoc("///|\n/// Return the answer.\npub fn answer() -> Int { 42 }\n"),
            [],
        )

    def test_comment_before_attribute_documents_alias(self) -> None:
        self.assertEqual(
            self.undoc(
                '/// Index into the value.\n#alias("_[_]")\n'
                "pub fn Value::at(self : Value, index : Int) -> Int { index }\n"
            ),
            [],
        )

    def test_generic_function_and_public_types_are_discovered(self) -> None:
        res = self.check_with_debt(
            "/// Capture an error.\n"
            "pub fn[T] capture(f : () -> T) -> T { f() }\n"
            "/// A mode.\npub(all) enum Mode { One }\n"
            "/// A value.\npub struct Value { value : Int }\n"
            "/// An alias.\npub type Alias = Value\n"
            "/// An error.\npub suberror Failure { Bad }\n",
            "",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("covers 5 documented declarations", res.stdout)

    def test_default_abstract_type_is_public_and_private_type_is_not(self) -> None:
        res = self.check_with_debt(
            "/// An opaque handle.\nstruct Handle(Int)\n"
            "/// A package-private helper.\npriv struct Hidden(Int)\n",
            "",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("covers 1 documented declarations", res.stdout)

    def test_published_support_packages_are_audited_once(self) -> None:
        res = run_checker()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("across 40 files", res.stdout)
        self.assertIn("579 documented declarations", res.stdout)

    def test_trait_implementations_are_not_documentation_items(self) -> None:
        res = self.check_with_debt(
            "pub impl Eq for Value with op_equal(self, other) { true }\n",
            "",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("covers 0 documented declarations", res.stdout)

    def test_exact_debt_passes(self) -> None:
        res = self.check_with_debt(
            "///|\npub fn missing() -> Unit {}\n"
            "/// Present.\npub fn present() -> Unit {}\n",
            "src/sample.mbt\tmissing\n",
        )
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_new_undocumented_declaration_fails(self) -> None:
        res = self.check_with_debt("///|\npub fn missing() -> Unit {}\n", "")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("missing from debt ledger", res.stderr)

    def test_documented_debt_entry_is_stale(self) -> None:
        res = self.check_with_debt(
            "/// Present.\npub fn present() -> Unit {}\n",
            "src/sample.mbt\tpresent\n",
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("stale public documentation debt", res.stderr)

    def test_unsorted_debt_ledger_fails(self) -> None:
        res = self.check_with_debt("", "src/z.mbt\tz\nsrc/a.mbt\ta\n")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("must be sorted", res.stderr)

    def test_duplicate_debt_ledger_fails(self) -> None:
        res = self.check_with_debt("", "src/a.mbt\ta\nsrc/a.mbt\ta\n")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("duplicate", res.stderr)

    def test_malformed_debt_ledger_fails(self) -> None:
        res = self.check_with_debt("", "src/a.mbt\ta\textra\n")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("malformed", res.stderr)


if __name__ == "__main__":
    unittest.main()
