#!/usr/bin/env python3
"""Tests for strict interpretation of Moon's publish dry-run output."""

from __future__ import annotations

import os
import pathlib
import shutil
import stat
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKER = REPO_ROOT / "scripts" / "check-publish-dry-run.mbtx"
SUCCESS_OUTPUT = """\
Running moon check ...
Check passed
validating packaged zip: /tmp/CAIMEOX-cairoon-0.2.0.zip
extracting packaged zip to /tmp/mooncake_publish_check
running moon check on extracted package
Running moon check ...
Check passed
Server status: 202 Accepted, detail: Dry run completed successfully. No changes were made. The dry-run was made for package CAIMEOX/cairoon version 0.2.0.
Error: `moon publish` failed
"""
ZERO_EXIT_SUCCESS_OUTPUT = SUCCESS_OUTPUT.replace("Error: `moon publish` failed\n", "")


def moon_bin() -> str:
    found = shutil.which("moon")
    if found:
        return found
    return str(pathlib.Path.home() / ".moon" / "bin" / "moon")


class PublishDryRunOutputTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def check(self, output: str, returncode: int = 255) -> list[str]:
        out_file = self.root / "output.txt"
        out_file.write_text(output, encoding="utf-8")
        res = subprocess.run(
            [
                moon_bin(),
                "run",
                str(CHECKER),
                "--",
                "--validate-file",
                str(out_file),
                "--exit-code",
                str(returncode),
                "--name",
                "CAIMEOX/cairoon",
                "--version",
                "0.2.0",
            ],
            cwd=REPO_ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if res.returncode == 0:
            return []
        return [line for line in res.stderr.splitlines() if line.strip()]

    def test_current_moon_nonzero_success_is_accepted(self) -> None:
        self.assertEqual(self.check(SUCCESS_OUTPUT), [])
        self.assertTrue(
            self.check(
                SUCCESS_OUTPUT.replace("Error: `moon publish` failed\n", ""),
            )
        )

    def test_future_zero_exit_success_is_accepted(self) -> None:
        self.assertEqual(self.check(ZERO_EXIT_SUCCESS_OUTPUT, returncode=0), [])
        self.assertTrue(self.check(SUCCESS_OUTPUT, returncode=0))

    def test_non_success_or_spoofed_registry_response_is_rejected(self) -> None:
        duplicate = SUCCESS_OUTPUT.replace(
            "202 Accepted, detail: Dry run completed successfully. No changes were made.",
            "409 Conflict, detail: Version Error: duplicate version.",
        )
        spoofed = SUCCESS_OUTPUT.replace(
            "Server status: 202 Accepted, detail: Dry run completed successfully. "
            "No changes were made. The dry-run was made for package "
            "CAIMEOX/cairoon version 0.2.0.",
            "Server status: 202 Accepted, detail: unrelated response\n"
            "Dry run completed successfully. No changes were made.\n"
            "The dry-run was made for package CAIMEOX/cairoon version 0.2.0.",
        )
        for output in (duplicate, spoofed):
            with self.subTest(output=output):
                self.assertTrue(self.check(output))

    def test_missing_extracted_check_or_wrong_identity_is_rejected(self) -> None:
        outputs = (
            SUCCESS_OUTPUT.replace("running moon check on extracted package\n", ""),
            SUCCESS_OUTPUT.replace("version 0.2.0.", "version 0.1.0."),
        )
        for output in outputs:
            with self.subTest(output=output):
                self.assertTrue(self.check(output))

    def test_unexpected_exit_code_is_rejected(self) -> None:
        self.assertTrue(self.check(SUCCESS_OUTPUT, returncode=1))

    def test_runner_invokes_only_the_fixed_dry_run_command(self) -> None:
        repo = self.root / "repo"
        repo.mkdir()
        (repo / "moon.mod").write_text(
            'name = "CAIMEOX/cairoon"\nversion = "0.2.0"\n',
            encoding="utf-8",
        )
        argv_log = self.root / "argv.txt"
        fake_moon = self.root / "fake-moon.sh"
        fake_moon.write_text(
            "#!/bin/sh\n"
            f'printf "%s\\n" "$@" > "{argv_log}"\n'
            f"cat <<'EOF'\n{SUCCESS_OUTPUT}EOF\n"
            "exit 255\n",
            encoding="utf-8",
        )
        os.chmod(fake_moon, fake_moon.stat().st_mode | stat.S_IXUSR)

        res = subprocess.run(
            [
                moon_bin(),
                "run",
                str(CHECKER),
                "--",
                "--moon",
                str(fake_moon),
                "--repo-root",
                str(repo),
            ],
            cwd=REPO_ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(
            argv_log.read_text(encoding="utf-8").splitlines(),
            ["publish", "--dry-run"],
        )


if __name__ == "__main__":
    unittest.main()
