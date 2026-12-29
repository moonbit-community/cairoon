#!/usr/bin/env python3
"""Tests for vector backend scene and tag-coverage wiring checks."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKER = REPO_ROOT / "scripts" / "check-vector-backend-scenes.mbtx"
TAG_ATTRIBUTE_REQUIREMENTS = {
    "URI link": (
        "uri='https://example.com/tag-attributes'",
        "uri='https://example.com/tag-attributes'",
    ),
    "multi-rectangle link": (
        "rect=[10 28 52 12 72 28 58 12]",
        "rect=[10 28 52 12 72 28 58 12]",
    ),
    "named destination link": (
        "dest='tag-attribute-target'",
        "dest='tag-attribute-target'",
    ),
    "page-position link": (
        "page=2 pos=[18 44]",
        "page=2 pos=[18 44]",
    ),
    "file page-position link": (
        "file='external.pdf' page=3 pos=[12 34]",
        "file='external.pdf' page=3 pos=[12 34]",
    ),
    "file destination link": (
        "file='external.pdf' dest='appendix'",
        "file='external.pdf' dest='appendix'",
    ),
    "internal destination": (
        "name='tag-attribute-target' x=18 y=44 internal",
        "name='tag-attribute-target' x=18 y=44 internal",
    ),
    "extent-derived destination": (
        "name='tag-attribute-extent'",
        "name='tag-attribute-extent'",
    ),
    "content tag": (
        "tag_name='H1' id='tag-attribute-heading'",
        "tag_name='H1' id='tag-attribute-heading'",
    ),
    "content reference": (
        "ref='tag-attribute-heading'",
        "ref='tag-attribute-heading'",
    ),
}
TAG_ATTRIBUTE_RUNTIME_TESTS = (
    "tag attribute validation follows cairo version contract",
    "backend tag attribute matrix stream output matches file output after normalization",
    "backend tag attribute matrix file output matches direct cairo C oracle",
    "backend tag attribute matrix output contains stable markers",
    "ps svg backend tag attribute matrix omits pdf tag metadata",
)
TAG_ATTRIBUTE_VERSION_GUARD = "#if CAIRO_VERSION >= CAIRO_VERSION_ENCODE(1, 18, 0)"
TAG_ATTRIBUTE_HELPER = "cairoon_test_tag_attribute_text"
TAG_ATTRIBUTE_DRAW_FUNCTION = "cairoon_test_draw_backend_tag_attributes"


def moon_bin() -> str:
    found = shutil.which("moon")
    if found:
        return found
    return str(pathlib.Path.home() / ".moon" / "bin" / "moon")


def run_checker(*args: str) -> list[str]:
    res = subprocess.run(
        [moon_bin(), "run", str(CHECKER), "--", *args],
        cwd=REPO_ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if res.returncode == 0:
        return []
    return [line for line in res.stderr.splitlines() if line.strip()]


class VectorBackendSceneCheckerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp_dir.name)
        self.c_source = self.root / "tag_attributes.c"
        self.moonbit_source = self.root / "tag_attributes.mbt"
        self.stream_oracle = self.root / "stream_oracle.mbt"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write_complete_sources(self) -> None:
        c_anchors = [pair[0] for pair in TAG_ATTRIBUTE_REQUIREMENTS.values()]
        moonbit_anchors = [pair[1] for pair in TAG_ATTRIBUTE_REQUIREMENTS.values()]
        moonbit_anchors.extend(f'test "{name}"' for name in TAG_ATTRIBUTE_RUNTIME_TESTS)
        c_anchors.extend(
            (
                TAG_ATTRIBUTE_VERSION_GUARD,
                f"static void {TAG_ATTRIBUTE_HELPER}(void) {{",
                "}",
                "#endif",
                f"static cairo_status_t {TAG_ATTRIBUTE_DRAW_FUNCTION}(void) {{",
                "}",
            )
        )
        self.c_source.write_text("\n".join(c_anchors), encoding="utf-8")
        self.moonbit_source.write_text("\n".join(moonbit_anchors), encoding="utf-8")

    def check_coverage(self) -> list[str]:
        return run_checker(
            "--check-tag-only",
            "--tag-c",
            str(self.c_source),
            "--tag-mbt",
            str(self.moonbit_source),
        )

    def test_complete_tag_attribute_matrix_passes(self) -> None:
        self.write_complete_sources()
        self.assertEqual(self.check_coverage(), [])

    def test_missing_direct_c_tag_attribute_fails(self) -> None:
        self.write_complete_sources()
        missing_feature = "content reference"
        missing_anchor = TAG_ATTRIBUTE_REQUIREMENTS[missing_feature][0]
        self.c_source.write_text(
            self.c_source.read_text(encoding="utf-8").replace(missing_anchor, ""),
            encoding="utf-8",
        )
        errors = self.check_coverage()
        self.assertTrue(any(missing_feature in error for error in errors), errors)

    def test_missing_runtime_test_fails(self) -> None:
        self.write_complete_sources()
        missing_test = TAG_ATTRIBUTE_RUNTIME_TESTS[0]
        self.moonbit_source.write_text(
            self.moonbit_source.read_text(encoding="utf-8").replace(
                f'test "{missing_test}"',
                "",
            ),
            encoding="utf-8",
        )
        errors = self.check_coverage()
        self.assertTrue(any(missing_test in error for error in errors), errors)

    def test_tag_attribute_helper_requires_old_cairo_compile_guard(self) -> None:
        for token in (TAG_ATTRIBUTE_VERSION_GUARD, "#endif"):
            with self.subTest(token=token):
                self.write_complete_sources()
                self.c_source.write_text(
                    self.c_source.read_text(encoding="utf-8").replace(token, "", 1),
                    encoding="utf-8",
                )
                errors = self.check_coverage()
                self.assertTrue(
                    any(TAG_ATTRIBUTE_HELPER in error for error in errors),
                    errors,
                )

    def check_stream_scene_list(
        self,
        source: str,
        scenes: list[tuple[str, int]],
    ) -> list[str]:
        self.stream_oracle.write_text(source, encoding="utf-8")
        spec = ",".join(f"{name}:{scene_id}" for name, scene_id in scenes)
        return run_checker(
            "--stream-oracle",
            str(self.stream_oracle),
            "--check-stream-list",
            spec,
        )

    def test_named_scene_list_with_conditional_push_passes(self) -> None:
        source = """
let scenes = [35]
if cairo_version >= 11800 {
  scenes.push(66)
}
for scene in scenes {
  ignore(scene)
}
"""
        errors = self.check_stream_scene_list(
            source,
            [("BASE", 35), ("CAIRO_1_18", 66)],
        )
        self.assertEqual(errors, [])

    def test_named_scene_list_missing_conditional_scene_fails(self) -> None:
        source = """
let scenes = [35]
for scene in scenes {
  ignore(scene)
}
"""
        errors = self.check_stream_scene_list(
            source,
            [("BASE", 35), ("CAIRO_1_18", 66)],
        )
        self.assertTrue(any("66" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
