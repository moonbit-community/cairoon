#!/usr/bin/env python3
"""Tests for exact local-matrix reliability gate wiring."""

from __future__ import annotations

import importlib.util
import pathlib
import tempfile
import unittest
from unittest import mock


CHECKER = pathlib.Path(__file__).resolve().parents[1] / "check-reliability-ledger.py"


def load_checker():
    spec = importlib.util.spec_from_file_location("check_reliability_ledger", CHECKER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {CHECKER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReliabilityMatrixDelegationTests(unittest.TestCase):
    def test_matrix_wrapper_delegates_current_paths(self) -> None:
        checker = load_checker()
        with mock.patch.object(
            checker,
            "_check_local_matrix",
            return_value=["matrix"],
        ) as check_matrix:
            self.assertEqual(checker.check_local_matrix(), ["matrix"])
        check_matrix.assert_called_once_with(
            checker.REPO_ROOT,
            checker.MATRIX,
            checker.SANITIZER,
        )


class LocalMatrixGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.checker = load_checker()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp_dir.name)
        self.matrix = self.root / "scripts" / "test-cairo-matrix.mbtx"
        self.lane = self.root / "scripts" / "matrix" / "run-lane.sh"
        self.dockerfile = self.root / "scripts" / "matrix" / "Dockerfile"
        self.sanitizer = self.root / "scripts" / "sanitizers" / "run.py"
        self.sanitizer_toolchain = self.sanitizer.with_name("toolchain.py")
        self.sanitizer_leak_probes = self.sanitizer.with_name("leak_probes.py")
        self.lane.parent.mkdir(parents=True)
        self.sanitizer.parent.mkdir(parents=True)
        self.matrix.write_text(
            "cairo-1.15.10\n"
            "cairo-1.18.4\n"
            "ubuntu-24.04-system\n"
            '["--target", "system-cairo"]\n'
            "--platform\n"
            "--docker-context\n"
            'build_args.push("--platform")\n'
            'run_args.push("--platform")\n'
            "platform_image_suffix\n"
            "CAIROON_SANITIZER_LEAKS=on\n"
            '["package", "--list"]\n'
            "dst=/artifact/cairoon.zip,readonly\n",
            encoding="utf-8",
        )
        self.dockerfile.write_text(
            "FROM ubuntu:24.04 AS matrix-base\n"
            "FROM matrix-base AS lane-runner\n"
            "FROM lane-runner AS system-cairo\n"
            'ENV CAIROON_MATRIX_CAIRO_VERSION="1.18.0"\n'
            'RUN test "$(pkg-config --modversion cairo)" = '
            '"${CAIROON_MATRIX_CAIRO_VERSION}"\n'
            "RUN printf '%s\\n' \\\n"
            "  'retry = 5' \\\n"
            "  'retry-all-errors' \\\n"
            "  'retry-delay = 2' \\\n"
            "  'connect-timeout = 30' \\\n"
            "  'continue-at = -' \\\n"
            "  > /root/.curlrc\n"
            "FROM matrix-base AS exact-cairo\n",
            encoding="utf-8",
        )
        self.sanitizer.write_text(
            "\n".join(
                [
                    "from leak_probes import (",
                    "from toolchain import (",
                    "discover_packages",
                    "MOON_TOOLCHAIN_ROOT",
                ]
            ) + "\n",
            encoding="utf-8",
        )
        self.sanitizer_toolchain.write_text(
            "\n".join(
                [
                    "compiler_preflight",
                    "-fsanitize=address,undefined",
                    "UBSAN_OPTIONS",
                    "validate_ubsan_probe",
                ]
            ) + "\n",
            encoding="utf-8",
        )
        self.sanitizer_leak_probes.write_text(
            "\n".join(
                [
                    "probe_recording_snapshot_leak",
                    "RECORDING_SNAPSHOT_PACKAGES",
                    "probe_pdf_jbig2_missing_leak",
                    "PDF_JBIG2_MISSING_PACKAGES",
                    "validate_suppression_usage",
                    "validate_pdf_jbig2_suppression_usage",
                ]
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def check(self, lane_text: str) -> list[str]:
        self.lane.write_text(lane_text, encoding="utf-8")
        with (
            mock.patch.object(self.checker, "REPO_ROOT", self.root),
            mock.patch.object(self.checker, "MATRIX", self.matrix),
            mock.patch.object(self.checker, "SANITIZER", self.sanitizer),
        ):
            return self.checker.check_local_matrix()

    def test_matrix_lane_requires_instrumented_public_coverage(self) -> None:
        errors = self.check(
            "moon run scripts/check-downstream-consumer.mbtx -- --archive /artifact/cairoon.zip\n"
            "moon run scripts/verify.mbtx\n"
        )
        self.assertTrue(any("--analyze" in error for error in errors))

    def test_matrix_requires_ubuntu_system_cairo_lane_contract(self) -> None:
        lane_text = (
            "moon run scripts/check-downstream-consumer.mbtx -- --archive "
            "/artifact/cairoon.zip\n"
            "moon run scripts/check-public-coverage.mbtx -- --analyze\n"
            "moon run scripts/verify.mbtx\n"
        )
        mutations = (
            (self.matrix, "ubuntu-24.04-system"),
            (self.matrix, '["--target", "system-cairo"]'),
            (self.dockerfile, "AS matrix-base"),
            (self.dockerfile, "FROM lane-runner AS system-cairo"),
            (self.dockerfile, "FROM matrix-base AS exact-cairo"),
            (
                self.dockerfile,
                'CAIROON_MATRIX_CAIRO_VERSION="1.18.0"',
            ),
            (
                self.dockerfile,
                'RUN test "$(pkg-config --modversion cairo)" = '
                '"${CAIROON_MATRIX_CAIRO_VERSION}"',
            ),
        )
        for path, anchor in mutations:
            with self.subTest(path=path.name, anchor=anchor):
                original = path.read_text(encoding="utf-8")
                self.assertIn(anchor, original)
                path.write_text(
                    original.replace(anchor, "", 1),
                    encoding="utf-8",
                )

                errors = self.check(lane_text)

                self.assertTrue(
                    any("Ubuntu system Cairo" in error for error in errors),
                    errors,
                )
                path.write_text(original, encoding="utf-8")

        download_markers = (
            "'retry = 5'",
            "'retry-all-errors'",
            "'retry-delay = 2'",
            "'connect-timeout = 30'",
            "'continue-at = -'",
        )
        for marker in download_markers:
            with self.subTest(download_marker=marker):
                original = self.dockerfile.read_text(encoding="utf-8")
                self.assertIn(marker, original)
                self.dockerfile.write_text(
                    original.replace(marker, "", 1),
                    encoding="utf-8",
                )

                errors = self.check(lane_text)

                self.assertTrue(
                    any("resumable download policy" in error for error in errors),
                    errors,
                )
                self.dockerfile.write_text(original, encoding="utf-8")

    def test_matrix_lane_accepts_active_instrumented_public_coverage(self) -> None:
        errors = self.check(
            "moon run scripts/check-downstream-consumer.mbtx -- --archive /artifact/cairoon.zip\n"
            "moon run scripts/check-public-coverage.mbtx -- --analyze\n"
            "moon run scripts/verify.mbtx\n"
        )
        self.assertEqual(errors, [])

    def test_matrix_lane_rejects_commented_instrumented_coverage(self) -> None:
        errors = self.check(
            "moon run scripts/check-downstream-consumer.mbtx -- --archive /artifact/cairoon.zip\n"
            ": # moon run scripts/check-public-coverage.mbtx -- --analyze\n"
            "moon run scripts/verify.mbtx\n"
        )
        self.assertTrue(any("--analyze" in error for error in errors))

    def test_matrix_lane_requires_undefined_behavior_preflight(self) -> None:
        self.sanitizer_toolchain.write_text(
            self.sanitizer_toolchain.read_text(encoding="utf-8").replace(
                "validate_ubsan_probe\n",
                "",
            ),
            encoding="utf-8",
        )
        errors = self.check(
            "moon run scripts/check-downstream-consumer.mbtx -- --archive /artifact/cairoon.zip\n"
            "moon run scripts/check-public-coverage.mbtx -- --analyze\n"
            "moon run scripts/verify.mbtx\n"
        )
        self.assertTrue(any("validate_ubsan_probe" in error for error in errors))

    def test_matrix_lane_requires_unmodified_archive_consumer(self) -> None:
        errors = self.check(
            "moon run scripts/check-public-coverage.mbtx -- --analyze\n"
            "moon run scripts/verify.mbtx\n"
        )
        self.assertTrue(any("--archive" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
