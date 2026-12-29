#!/usr/bin/env python3
"""Tests for the public-package coverage exception gate."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKER = REPO_ROOT / "scripts" / "check-public-coverage.mbtx"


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


class PublicCoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(CHECKER.exists(), f"missing coverage checker: {CHECKER}")
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp_dir.name)
        (self.root / "src").mkdir()
        self.ledger = self.root / "coverage.tsv"
        self.report = self.root / "report.txt"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write_source(self) -> tuple[pathlib.Path, int]:
        source = self.root / "src" / "sample.mbt"
        lines = [
            "///|",
            "fn first() -> Int {",
            "  1",
            "}",
            "",
            "///|",
            "fn sample_status(raw : Int) -> Int {",
            "  match raw {",
            "    0 => 0",
            "    _ => 6",
            "  }",
            "}",
        ]
        source.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return source, lines.index("    _ => 6") + 1

    def write_ledger(self, *rows: str) -> None:
        self.ledger.write_text("\n".join(rows) + "\n", encoding="utf-8")

    def run_analyze(self, report_text: str, version: str = "1.18.4") -> subprocess.CompletedProcess[str]:
        self.report.write_text(report_text, encoding="utf-8")
        return run_checker(
            "--analyze",
            "--root",
            str(self.root),
            "--ledger",
            str(self.ledger),
            "--report-file",
            str(self.report),
            "--cairo-version",
            version,
        )

    def test_report_parser_builds_stable_function_key(self) -> None:
        _, line_no = self.write_source()
        self.write_ledger(
            "src/sample.mbt\tsample_status\t_ => 6\t"
            "defensive-native-value\tall\t"
            "The native API contract excludes unknown status integers."
        )
        res = self.run_analyze(
            f"1 uncovered line(s) in src/sample.mbt:\n\n{line_no}\t    _ => 6\t<-- UNCOVERED\n"
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("1 intentional uncovered lines", res.stdout)

    def test_report_parser_rejects_section_count_mismatch(self) -> None:
        _, line_no = self.write_source()
        self.write_ledger(
            "src/sample.mbt\tsample_status\t_ => 6\t"
            "defensive-native-value\tall\t"
            "The native API contract excludes unknown status integers."
        )
        res = self.run_analyze(
            f"2 uncovered line(s) in src/sample.mbt:\n\n{line_no}\t    _ => 6\t<-- UNCOVERED\n"
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("declares 2 uncovered lines but parsed 1", res.stderr)

    def test_report_parser_rejects_malformed_uncovered_row(self) -> None:
        self.write_source()
        self.write_ledger()
        res = self.run_analyze(
            "1 uncovered line(s) in src/sample.mbt:\n\n"
            "not-a-line-number    _ => 6    <-- UNCOVERED\n"
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("malformed uncovered source line", res.stderr)

    def test_report_parser_rejects_whitespace_variant_marker(self) -> None:
        _, line_no = self.write_source()
        self.write_ledger()
        res = self.run_analyze(
            f"0 uncovered line(s) in src/sample.mbt:\n\n{line_no}\t    _ => 6\t<--  UNCOVERED\n"
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("malformed uncovered source line", res.stderr)

    def test_ledger_entry_must_still_exist_in_named_function(self) -> None:
        self.write_source()
        self.write_ledger(
            "src/sample.mbt\tsample_status\t_ => 6\t"
            "defensive-native-value\tall\t"
            "The native API contract excludes unknown status integers."
        )
        ok = run_checker("--root", str(self.root), "--ledger", str(self.ledger))
        self.assertEqual(ok.returncode, 0, ok.stderr)

        self.write_ledger(
            "src/sample.mbt\tsample_status\t_ => 99\t"
            "defensive-native-value\tall\t"
            "The native API contract excludes unknown status integers."
        )
        bad = run_checker("--root", str(self.root), "--ledger", str(self.ledger))
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("source anchor", bad.stderr)

    def test_ledger_rejects_sources_outside_public_facade(self) -> None:
        internal = self.root / "src" / "internal"
        internal.mkdir()
        (internal / "sample.mbt").write_text("fn hidden() -> Int {\n  42\n}\n", encoding="utf-8")
        self.write_ledger(
            "src/internal/sample.mbt\thidden\t42\t"
            "defensive-native-value\tall\t"
            "The internal source is intentionally outside the public facade."
        )
        res = run_checker("--root", str(self.root), "--ledger", str(self.ledger))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("outside public facade", res.stderr)

    def test_ledger_source_anchor_must_be_unique_in_function(self) -> None:
        (self.root / "src" / "sample.mbt").write_text(
            "fn duplicate() -> Int {\n  let _ = 42\n  let _ = 42\n  42\n}\n",
            encoding="utf-8",
        )
        self.write_ledger(
            "src/sample.mbt\tduplicate\tlet _ = 42\t"
            "defensive-native-value\tall\t"
            "The test contains two identical source anchors in one function."
        )
        res = run_checker("--root", str(self.root), "--ledger", str(self.ledger))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("source anchor is not unique", res.stderr)

    def test_comparison_rejects_new_and_stale_exceptions(self) -> None:
        _, line_no = self.write_source()
        self.write_ledger(
            "src/sample.mbt\tsample_status\t0 => 0\t"
            "defensive-native-value\tall\t"
            "The native API contract excludes unknown status integers."
        )
        res = self.run_analyze(
            f"1 uncovered line(s) in src/sample.mbt:\n\n{line_no}\t    _ => 6\t<-- UNCOVERED\n"
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("unexpected uncovered", res.stderr)
        self.assertIn("stale coverage exception", res.stderr)

    def test_ledger_parser_rejects_duplicate_keys(self) -> None:
        self.write_source()
        row = (
            "src/sample.mbt\tsample_status\t_ => 6\t"
            "defensive-native-value\tall\t"
            "The native API contract excludes unknown status integers."
        )
        self.write_ledger(row, row)
        res = run_checker("--root", str(self.root), "--ledger", str(self.ledger))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("duplicate coverage key", res.stderr)

    def test_ledger_parser_reads_explicit_version_scope(self) -> None:
        self.write_source()
        self.write_ledger(
            "src/sample.mbt\tsample_status\t_ => 6\t"
            "defensive-native-value\tcairo<1.18.0\t"
            "Cairo before 1.18 cannot exercise this native value branch."
        )
        res = run_checker("--root", str(self.root), "--ledger", str(self.ledger))
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_coverage_profile_selects_entries_for_linked_version(self) -> None:
        (self.root / "src" / "sample.mbt").write_text(
            "fn sample_status(raw : Int) -> Int {\n"
            "  match raw {\n"
            "    0 => 0\n"
            "    1 => 1\n"
            "    2 => 2\n"
            "    3 => 3\n"
            "    4 => 4\n"
            "    _ => 6\n"
            "  }\n"
            "}\n",
            encoding="utf-8",
        )
        self.write_ledger(
            "src/sample.mbt\tsample_status\t_ => 6\tdefensive-native-value\tall\tCommon branch across all Cairo releases.",
            "src/sample.mbt\tsample_status\t0 => 0\tdefensive-native-value\tcairo>=1.18.0\tModern branch on Cairo 1.18 and newer.",
            "src/sample.mbt\tsample_status\t1 => 1\tdefensive-native-value\tcairo<1.16.0\tLegacy branch before Cairo 1.16 release.",
            "src/sample.mbt\tsample_status\t2 => 2\tdefensive-native-value\tcairo>=1.16.0\tSince 1.16 branch across newer Cairo.",
            "src/sample.mbt\tsample_status\t3 => 3\tlinked-cairo-version\tcairo<1.16.0|cairo==1.18.0\tPNG status coverage profile disjunction.",
            "src/sample.mbt\tsample_status\t4 => 4\tlinked-cairo-version\tcairo>=1.16.0,cairo!=1.18.0\tFreeType status coverage profile conjunction.",
        )
        cases = (
            ("1.15.10", [(4, "1 => 1"), (6, "3 => 3"), (8, "_ => 6")]),
            ("1.16.0", [(5, "2 => 2"), (7, "4 => 4"), (8, "_ => 6")]),
            ("1.18.0", [(3, "0 => 0"), (5, "2 => 2"), (6, "3 => 3"), (8, "_ => 6")]),
            ("1.18.4", [(3, "0 => 0"), (5, "2 => 2"), (7, "4 => 4"), (8, "_ => 6")]),
        )
        for ver, rows in cases:
            with self.subTest(version=ver):
                body = "\n".join(f"{ln}\t    {code}\t<-- UNCOVERED" for ln, code in rows)
                report = f"{len(rows)} uncovered line(s) in src/sample.mbt:\n\n{body}\n"
                res = self.run_analyze(report, version=ver)
                self.assertEqual(res.returncode, 0, res.stderr)

    def test_cairo_version_parser_accepts_pkg_config_versions(self) -> None:
        self.write_source()
        self.write_ledger()
        ok = self.run_analyze("", version="1.18.4\n")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        bad = self.run_analyze("", version="development")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("invalid Cairo version", bad.stderr)

    def test_ledger_rejects_unknown_version_scope(self) -> None:
        self.write_source()
        invalid_scopes = (
            "cairo=1.18",
            "cairo>1.18.0",
            "|cairo==1.18.0",
            "cairo==1.18.0|",
            "cairo>=1.16.0,,cairo!=1.18.0",
            "cairo>=1.16.0, cairo!=1.18.0",
        )
        for scope in invalid_scopes:
            with self.subTest(scope=scope):
                self.write_ledger(
                    f"src/sample.mbt\tsample_status\t_ => 6\t"
                    f"defensive-native-value\t{scope}\t"
                    "The native API contract excludes unknown status integers."
                )
                res = run_checker("--root", str(self.root), "--ledger", str(self.ledger))
                self.assertNotEqual(res.returncode, 0)
                self.assertIn("unknown version scope", res.stderr)


if __name__ == "__main__":
    unittest.main()
