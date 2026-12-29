#!/usr/bin/env python3
"""Regression tests for language-specific source size budgets."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "check-source-size-budget.mbtx"


def moon_bin() -> str:
    found = shutil.which("moon")
    if found:
        return found
    candidate = pathlib.Path.home() / ".moon" / "bin" / "moon"
    return str(candidate)


def run_budget(root: pathlib.Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [moon_bin(), "run", str(SCRIPT_PATH), "--", "--root", str(root)],
        cwd=REPO_ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


class SourceSizeBudgetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp_dir.name)
        (self.root / "src").mkdir()
        (self.root / "scripts").mkdir()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write_lines(self, rel: str, count: int) -> pathlib.Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("line\n" * count, encoding="utf-8")
        return path

    def test_every_checked_source_uses_the_600_line_budget(self) -> None:
        for rel in (
            "src/scene.c",
            "src/private.h",
            "src/facade.mbt",
            "src/guide.mbt.md",
            "scripts/checker.py",
            "scripts/test_checker.py",
            "scripts/verify.mbtx",
            "scripts/run.sh",
        ):
            self.write_lines(rel, 600)
        res = run_budget(self.root)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("8 source files checked at 600 lines", res.stdout)

    def test_c_budget_rejects_601_lines_but_accepts_600(self) -> None:
        self.write_lines("src/at_limit.c", 600)
        self.assertEqual(run_budget(self.root).returncode, 0)
        self.write_lines("src/over_limit.c", 601)
        res = run_budget(self.root)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("src/over_limit.c: 601 lines exceeds the 600-line source budget", res.stderr)

    def test_python_budget_rejects_601_lines_but_accepts_600(self) -> None:
        self.write_lines("scripts/test_at_limit.py", 600)
        self.assertEqual(run_budget(self.root).returncode, 0)
        self.write_lines("scripts/test_over_limit.py", 601)
        res = run_budget(self.root)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("scripts/test_over_limit.py: 601 lines exceeds the 600-line source budget", res.stderr)

    def test_moonbit_budget_rejects_601_lines_but_accepts_600(self) -> None:
        self.write_lines("src/at_limit.mbt", 600)
        self.write_lines("README.md", 1000)
        self.write_lines("docs/audit/history.md", 600)
        self.write_lines("AGENTS.md", 1500)
        self.assertEqual(run_budget(self.root).returncode, 0)

        self.write_lines("src/over_limit.mbt", 601)
        self.write_lines("src/guide.mbt.md", 601)
        self.write_lines("scripts/verify.mbtx", 601)
        self.write_lines("README.md", 1001)
        self.write_lines("docs/audit/history.md", 601)
        self.write_lines("AGENTS.md", 1501)
        res = run_budget(self.root)
        self.assertNotEqual(res.returncode, 0)
        for expected in (
            "src/over_limit.mbt: 601 lines exceeds the 600-line source budget",
            "src/guide.mbt.md: 601 lines exceeds the 600-line source budget",
            "scripts/verify.mbtx: 601 lines exceeds the 600-line source budget",
            "README.md: 1001 lines exceeds the 1000-line document budget",
            "docs/audit/history.md: 601 lines exceeds the 600-line document budget",
            "AGENTS.md: 1501 lines exceeds the 1500-line document budget",
        ):
            self.assertIn(expected, res.stderr)


if __name__ == "__main__":
    unittest.main()
