"""Runner, downstream-consumer, and local-matrix reliability gates."""

from __future__ import annotations

import pathlib
import re
import shlex


DOWNSTREAM_CONSUMER_CONTRACT = (
    (
        "image_render_test.mbt",
        ("consumer renders paths and patterns",),
    ),
    (
        "mapped_lifecycle_test.mbt",
        ("consumer maps and unmaps image data with scoped ownership",),
    ),
    (
        "value_error_test.mbt",
        (
            "consumer composes matrix and region values",
            "consumer matches typed cairo errors",
        ),
    ),
    ("stream_helpers_test.mbt", ()),
    (
        "png_stream_test.mbt",
        ("consumer round trips PNG stream callbacks",),
    ),
    (
        "pdf_stream_test.mbt",
        ("consumer finishes PDF stream callbacks",),
    ),
)
DOWNSTREAM_GATE_LINES = (
    'if cli_args.length() == 2 && cli_args[0] == "--archive" {',
    "archive_path = @fs.realpath(raw_archive)",
    "test_source = false",
    '["package", "--list"],',
    '[repo_root + "/scripts/check-publication-archive.py", archive_path],',
    '["-m", "zipfile", "-e", archive_path, published_root],',
    'let artifact_workspace = @fs.tmpdir(prefix="cairoon-package-consumer.")',
    "@fs.remove(artifact_workspace, recursive=true, allow_missing=true)",
    "for source in consumer_sources {",
    '#|  "./published",',
    '#|  "./consumer",',
    '["-C", artifact_consumer_root, "fmt", "--check", consumer_package],',
    '"-C", artifact_consumer_root, "check", consumer_package, "--target", "native",',
    '"-C", artifact_consumer_root, "test", consumer_package, "--target", "native",',
    'println("Published archive passes all six isolated consumer workflows.")',
)
MOONBIT_NAMED_TEST = re.compile(
    r'^[ \t]*test[ \t]+"([^"\n]+)"[ \t]*\{',
    re.MULTILINE,
)
VERIFY_RUN_CALL = re.compile(
    r'^\s*run\(\s*"([^"\n]+)"\s*,\s*cwd\s*=\s*repo_root\s*,?\s*\)\s*$',
    re.MULTILINE,
)
VERIFY_COMMANDS = (
    "moon fmt --check",
    "python3 -m unittest discover -s scripts/tests -p 'test_*.py'",
    "python3 ./scripts/check-project-layout.py",
    "moon run scripts/check-source-size-budget.mbtx",
    "moon run scripts/configure-cairo-constants.mbtx -- --check",
    "python3 ./scripts/check-ffi-ownership.py",
    "python3 ./scripts/check-external-owners.py",
    "moon run scripts/check-stream-cleanup.mbtx",
    "python3 ./scripts/check-api-inventory.py",
    "moon run scripts/check-public-docs.mbtx",
    "moon run scripts/check-public-coverage.mbtx",
    "python3 ./scripts/check-pycairo-test-parity.py",
    "python3 ./scripts/check-reliability-ledger.py",
    "moon run scripts/check-vector-backend-scenes.mbtx",
    "moon check --target native --deny-warn --warn-list +73",
    "moon run scripts/check-downstream-consumer.mbtx",
    "moon test --target native --deny-warn",
    "moon info --target native",
    "python3 ./scripts/sanitizers/run.py",
)
SANITIZER_MODULE_MARKERS = {
    "run.py": (
        "from leak_probes import (",
        "from toolchain import (",
        "discover_packages",
        "MOON_TOOLCHAIN_ROOT",
    ),
    "toolchain.py": (
        "compiler_preflight",
        "-fsanitize=address,undefined",
        "UBSAN_OPTIONS",
        "validate_ubsan_probe",
    ),
    "leak_probes.py": (
        "probe_recording_snapshot_leak",
        "RECORDING_SNAPSHOT_PACKAGES",
        "probe_pdf_jbig2_missing_leak",
        "PDF_JBIG2_MISSING_PACKAGES",
        "validate_suppression_usage",
        "validate_pdf_jbig2_suppression_usage",
    ),
}


def shell_token_lines(text: str) -> list[list[str]]:
    lines: list[list[str]] = []
    for line in text.splitlines():
        try:
            tokens = shlex.split(line, comments=True, posix=True)
        except ValueError:
            continue
        if tokens:
            lines.append(tokens)
    return lines


def strip_line_comments(text: str) -> str:
    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("//")
    )


def check_verify_gate(verify: pathlib.Path) -> list[str]:
    text = strip_line_comments(verify.read_text(encoding="utf-8"))
    active_commands = {
        tuple(shlex.split(cmd, posix=True))
        for cmd in VERIFY_RUN_CALL.findall(text)
    }
    errors: list[str] = []
    for command in VERIFY_COMMANDS:
        expected = tuple(shlex.split(command, posix=True))
        if expected not in active_commands:
            errors.append(f"{verify}: verify gate no longer runs {command!r}")
    return errors


def check_downstream_consumer_gate(
    downstream_consumer: pathlib.Path,
    consumer_package: pathlib.Path,
) -> list[str]:
    text = downstream_consumer.read_text(encoding="utf-8")
    active_lines = {
        stripped
        for line in text.splitlines()
        if (stripped := line.strip()) and not stripped.startswith("//")
    }
    errors = [
        f"{downstream_consumer}: downstream gate is missing active line {line!r}"
        for line in DOWNSTREAM_GATE_LINES
        if line not in active_lines
    ]

    expected_sources = tuple(source for source, _ in DOWNSTREAM_CONSUMER_CONTRACT)
    source_match = re.search(
        r"^let consumer_sources : Array\[String\] = \[[ \t]*\n"
        r"(?P<body>.*?)^\][ \t]*$",
        text,
        re.MULTILINE | re.DOTALL,
    )
    manifest_sources: tuple[str, ...] | None = None
    if source_match is not None:
        parsed_sources: list[str] = []
        valid_manifest = True
        for line in source_match.group("body").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("//"):
                continue
            remainder = stripped
            while remainder:
                item_match = re.match(r'"([^"]+)"\s*,?\s*', remainder)
                if item_match is None:
                    valid_manifest = False
                    break
                parsed_sources.append(item_match.group(1))
                remainder = remainder[item_match.end() :]
            if not valid_manifest:
                break
        if valid_manifest:
            manifest_sources = tuple(parsed_sources)
    if manifest_sources != expected_sources:
        errors.append(
            f"{downstream_consumer}: consumer_sources must list the exact "
            f"downstream contract sources in order: {expected_sources!r}"
        )

    if not consumer_package.is_dir():
        errors.append(f"{consumer_package}: downstream contract package is missing")
        return errors

    actual_sources = tuple(
        sorted(path.name for path in consumer_package.glob("*.mbt"))
    )
    if actual_sources != tuple(sorted(expected_sources)):
        errors.append(
            f"{consumer_package}: expected exact downstream contract sources "
            f"{tuple(sorted(expected_sources))!r}; found {actual_sources!r}"
        )

    for source, expected_tests in DOWNSTREAM_CONSUMER_CONTRACT:
        path = consumer_package / source
        if not path.is_file():
            continue
        source_text = path.read_text(encoding="utf-8")
        actual_tests = tuple(MOONBIT_NAMED_TEST.findall(source_text))
        if actual_tests != expected_tests:
            errors.append(
                f"{path}: expected named consumer workflows {expected_tests!r}; "
                f"found {actual_tests!r}"
            )
    return errors


def check_local_matrix(
    repo_root: pathlib.Path,
    matrix: pathlib.Path,
    sanitizer: pathlib.Path,
) -> list[str]:
    matrix_text = matrix.read_text(encoding="utf-8")
    lane_text = (repo_root / "scripts" / "matrix" / "run-lane.sh").read_text(
        encoding="utf-8"
    )
    dockerfile = repo_root / "scripts" / "matrix" / "Dockerfile"
    dockerfile_text = (
        dockerfile.read_text(encoding="utf-8") if dockerfile.is_file() else ""
    )
    errors: list[str] = []
    matrix_markers = (
        "cairo-1.15.10",
        "cairo-1.18.4",
        "--platform",
        "--docker-context",
        'build_args.push("--platform")',
        'run_args.push("--platform")',
        "platform_image_suffix",
        "CAIROON_SANITIZER_LEAKS=on",
        '["package", "--list"]',
        "dst=/artifact/cairoon.zip,readonly",
    )
    for marker in matrix_markers:
        if marker not in matrix_text and marker not in lane_text:
            errors.append(f"{matrix}: local release matrix is missing {marker!r}")

    system_cairo_contract = (
        (matrix, matrix_text, "ubuntu-24.04-system"),
        (matrix, matrix_text, '["--target", "system-cairo"]'),
        (dockerfile, dockerfile_text, "AS matrix-base"),
        (dockerfile, dockerfile_text, "FROM lane-runner AS system-cairo"),
        (dockerfile, dockerfile_text, "FROM matrix-base AS exact-cairo"),
        (
            dockerfile,
            dockerfile_text,
            'CAIROON_MATRIX_CAIRO_VERSION="1.18.0"',
        ),
        (
            dockerfile,
            dockerfile_text,
            'RUN test "$(pkg-config --modversion cairo)" = '
            '"${CAIROON_MATRIX_CAIRO_VERSION}"',
        ),
    )
    for path, source, marker in system_cairo_contract:
        if marker not in source:
            errors.append(
                f"{path}: Ubuntu system Cairo lane is missing {marker!r}"
            )

    download_contract = (
        "'retry = 5'",
        "'retry-all-errors'",
        "'retry-delay = 2'",
        "'connect-timeout = 30'",
        "'continue-at = -'",
    )
    for marker in download_contract:
        if marker not in dockerfile_text:
            errors.append(
                f"{dockerfile}: resumable download policy is missing {marker!r}"
            )

    coverage_command = "moon run scripts/check-public-coverage.mbtx -- --analyze"
    if shlex.split(coverage_command) not in shell_token_lines(lane_text):
        errors.append(f"{matrix}: pinned Cairo lanes must run {coverage_command!r}")

    archive_command = (
        "moon run scripts/check-downstream-consumer.mbtx -- --archive "
        "/artifact/cairoon.zip"
    )
    if shlex.split(archive_command) not in shell_token_lines(lane_text):
        errors.append(f"{matrix}: pinned Cairo lanes must run {archive_command!r}")

    for filename, markers in SANITIZER_MODULE_MARKERS.items():
        path = sanitizer.parent / filename
        if not path.is_file():
            errors.append(f"{path}: sanitizer module is missing")
            continue
        source = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in source:
                errors.append(f"{path}: sanitizer gate is missing {marker!r}")
    return errors
