"""The artifact scanner, tested against realistic keys.

A scanner that has never failed is not a control, and a scanner that has never
been tested against a real-shaped key is not a scanner. Both failure modes are
covered here:

- Too narrow: a pattern that misses the key shape a provider actually issues, so
  the scan reports PASS on a leaked credential. `sk-proj-` keys are the concrete
  case: a pattern allowing only alphanumerics after `sk-` never matches them.
- Too forgiving: a placeholder filter that suppresses a true hit. This scanner
  has no such filter, and a test asserts that a key next to the word "fake" or
  "test" is still reported.

Every key below is synthetic and shaped like the real thing. None is a working
credential.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_deployment_artifact.py"

# One realistic shape per provider the scanner claims to detect.
#
# Assembled from parts at import time rather than written as literals. The point
# of the test is that the pattern matches a realistic key; the point of the
# assembly is that no provider-shaped string sits in this file, where it would
# trip a host's secret scanning on push and make a real finding indistinguishable
# from a fixture. GitHub's push protection and every reviewer's grep both work on
# the bytes in the file, not on the intent behind them.
def _assembled(*parts: str) -> str:
    return "".join(parts)


REALISTIC_KEYS = {
    "google-api-key": _assembled("AIza", "SyD-9tSrke72PouQMnMX", "-a7eZSW0jkFMBWY"),
    "openai-key": _assembled("sk-", "proj-", "T3BlbkFJx9kQ2mNv7pR4sT1uW8yZ3aB6cD0eF5gH2iJ4kL"),
    "anthropic-key": _assembled("sk-", "ant-api03-", "R7xK2mQ9pL4nT8vW1yZ5aB3cD6eF0gH2iJ4kL-mN9oP"),
    "github-token": _assembled("ghp", "_", "9xT2mQ7pL4nK8vW1yZ5aB3cD6eF0gH2iJ4kLm"),
    "github-fine-grained": _assembled(
        "github", "_pat_", "11ABCDEFG0123456789_abcdefghijklmnopqrstuvwxyz0123456789ABCDEF"
    ),
    "aws-access-key": _assembled("AKIA", "7X2Q9PL4NK8VW1YZ"),
    "slack-token": _assembled("xoxb", "-2894517392-7394518293-", "Kq7pL4nK8vW1yZ5aB3cD6eF0"),
    "jwt": _assembled(
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
        ".",
        "eyJzdWIiOiIxMjM0NTY3ODkwIn0",
        ".",
        "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
    ),
    "private-key": _assembled("-----BEGIN ", "RSA PRIVATE KEY", "-----"),
    "vercel-oidc": _assembled(
        "VERCEL_OIDC_TOKEN",
        "=",
        "eyJhbGciOiJSUzI1NiJ9",
        ".",
        "eyJpc3MiOiJ2ZXJjZWwifQ",
        ".",
        "c2lnbmF0dXJl",
    ),
}


def load_module():
    spec = importlib.util.spec_from_file_location("check_deployment_artifact", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("label,key", sorted(REALISTIC_KEYS.items()))
def test_each_provider_pattern_matches_its_realistic_key(label, key):
    module = load_module()
    patterns = dict(module.CREDENTIAL_PATTERNS)
    assert label in patterns, f"no pattern for {label}"
    assert patterns[label].search(key.encode()), f"the {label} pattern misses a realistic key shape"


def test_every_pattern_matches_a_value_in_an_artifact(tmp_path):
    """End to end through the real script: each key is planted in a file, and the
    script must name the pattern and exit non-zero."""
    module = load_module()
    for label, key in REALISTIC_KEYS.items():
        output = tmp_path / label
        (output / "static" / "assets").mkdir(parents=True)
        (output / "config.json").write_text("{}", encoding="utf-8")
        (output / "static" / "assets" / "index.js").write_text(f'const k = "{key}";\n', encoding="utf-8")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--output-dir", str(output)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 1, f"{label} was not caught:\n{result.stdout}"
        assert f"matches {label}" in result.stdout, result.stdout
        # The value itself must never be printed into a log.
        assert key not in result.stdout


def test_a_placeholder_does_not_hide_a_real_key(tmp_path):
    """The failure another project hit: a key next to the word "fake" was skipped
    by a wide placeholder window. This scanner has no such window, and this test
    is what keeps one from being added later."""
    output = tmp_path / "artifact"
    (output / "static").mkdir(parents=True)
    key = REALISTIC_KEYS["openai-key"]
    (output / "static" / "index.js").write_text(
        f'// fake test example placeholder\nconst k = "{key}";\n', encoding="utf-8"
    )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(output)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 1, result.stdout
    assert "matches openai-key" in result.stdout


def test_a_clean_artifact_passes(tmp_path):
    output = tmp_path / "artifact"
    (output / "static" / "assets").mkdir(parents=True)
    (output / "config.json").write_text('{"version": 3}', encoding="utf-8")
    (output / "static" / "index.html").write_text("<html><body>hello</body></html>", encoding="utf-8")
    (output / "static" / "assets" / "index.js").write_text(
        'const api = "https://your-api-host";\n', encoding="utf-8"
    )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(output)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout
    assert "PASS" in result.stdout


def test_an_env_file_inside_the_artifact_fails(tmp_path):
    output = tmp_path / "artifact"
    (output / "static").mkdir(parents=True)
    (output / "static" / "index.html").write_text("<html></html>", encoding="utf-8")
    (output / "static" / ".env.production").write_text("NOT_A_SECRET=1\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(output)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 1, result.stdout
    assert "env-shaped files:    1" in result.stdout


@pytest.mark.parametrize(
    "probe",
    [
        # "sk-" inside an ordinary word, followed by enough word characters to
        # satisfy the length: the false positive that made a vendored SPDX table
        # and a font module look like leaked keys.
        "risk-management-platform-engineering-services",
        "task-orchestration-framework-for-distributed-systems",
        "desk-assignment-scheduling-infrastructure-team",
    ],
)
def test_ordinary_words_do_not_match_any_pattern(probe):
    """A scanner that cries wolf on vendored code earns the right to be ignored.

    Found by scanning the .venv bytecode: two vendored packages tripped the
    OpenAI and AWS patterns. Both patterns now carry a left word boundary, and
    this test is what keeps one from being dropped.
    """
    module = load_module()
    hits = [label for label, pattern in module.CREDENTIAL_PATTERNS if pattern.search(probe.encode())]
    assert hits == [], f"{probe!r} matched {hits}"


def test_fixture_keys_are_assembled_with_a_join():
    """CPython folds adjacent literals at compile time, so "AI" + "za" lands in
    the .pyc as the literal "AIza" even though the source never contains it. A
    join is not folded, and the whole point of the assembly is that the shape
    exists nowhere on disk, bytecode included."""
    test_source = Path(__file__).read_text(encoding="utf-8")
    assert 'return "".join(parts)' in test_source, "fixtures must be joined, not concatenated"
    for prefix in ('"AIza"', '"sk-"', '"ghp"', '"xoxb"', '"AKIA"'):
        assert f"{prefix} +" not in test_source, f"{prefix} is concatenated, which CPython folds"
        assert f"+ {prefix}" not in test_source, f"{prefix} is concatenated, which CPython folds"
