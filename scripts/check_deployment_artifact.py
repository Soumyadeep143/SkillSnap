#!/usr/bin/env python3
"""Check the built deployment artifact for files and values that must not ship.

A filename convention is a hope; a pattern match on the value is a control. This
reads `.vercel/output` after `vercel build --prod` and does three things:

1. Counts what the artifact actually contains.
2. Names any env-shaped or cache-shaped file inside it.
3. Scans every file's bytes for credential-shaped values, and fails if one is
   found.

Point 3 matters more here than on a function-based project. This app is a static
build, so there is no filePathMap to inspect, but every `VITE_`-prefixed
environment variable is inlined into the JavaScript bundle at build time. A key
in a `VITE_` variable would not leak through packaging; it would be compiled
straight into a file the browser downloads. That is what this scans for.

Exit code 0 means clean, 1 means something credential-shaped is in the artifact.

Usage: python3 scripts/check_deployment_artifact.py [--output-dir .vercel/output]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Value shapes only. Each entry is (name, pattern).
#
# Every pattern that could match inside a longer word carries a left boundary.
# Without it, "risk-management-platform-engineering" matches the OpenAI pattern
# ("sk-" inside "risk-") and a vendored font table matches the AWS one, which is
# how a scanner earns the right to be ignored. Found by scanning the .venv
# bytecode, where two vendored packages tripped both patterns.
#
# There is deliberately NO placeholder filter here, no "skip a match near the
# word example/fake/test" rule. That filter is how a scanner reports PASS on a
# real key: another project planted keys next to the word "fake" and its
# 70-character placeholder window swallowed both. This scanner runs on a build
# artifact, not on a template, so there is nothing legitimate for a filter to
# suppress: the only placeholder this repository ships is the literal
# "https://your-api-host", which matches no pattern below. If a false positive
# ever appears, narrow the pattern, do not add a suppression window.
CREDENTIAL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("google-api-key", re.compile(rb"AIza[0-9A-Za-z_-]{35}")),
    # Real keys carry a family prefix with hyphens: sk-proj-, sk-svcacct-,
    # sk-admin-. A pattern that allowed only alphanumerics after "sk-" would
    # silently miss every one of them.
    ("openai-key", re.compile(rb"(?<![A-Za-z0-9])sk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{24,}")),
    ("anthropic-key", re.compile(rb"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("github-token", re.compile(rb"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("github-fine-grained", re.compile(rb"github_pat_[A-Za-z0-9_]{22,}")),
    # The ASIA branch still matches a string that genuinely begins with ASIA
    # followed by sixteen capitals. That is deliberate: it is exactly the shape
    # of a temporary AWS key, and telling it apart from a word would take a
    # dictionary. A rare false positive on a fixed-length pattern is the cheaper
    # error than a missed temporary key, so do not "fix" this by narrowing it.
    ("aws-access-key", re.compile(rb"(?<![A-Za-z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}")),
    ("slack-token", re.compile(rb"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("jwt", re.compile(rb"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("private-key", re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("vercel-oidc", re.compile(rb"VERCEL_OIDC_TOKEN\s*=\s*\S+")),
]

ENV_NAME = re.compile(r"(^|/)\.?env(\.|$)|\.env$", re.IGNORECASE)
CACHE_NAME = re.compile(r"(^|/)(__pycache__|node_modules|\.pytest_cache|test-results|\.cache)(/|$)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=".vercel/output")
    args = parser.parse_args()

    root = Path(args.output_dir)
    if not root.exists():
        print(f"FAIL: {root} does not exist. Run `vercel build --prod` first.")
        return 1

    files = sorted(path for path in root.rglob("*") if path.is_file())
    relative = [path.relative_to(root).as_posix() for path in files]

    functions = root / "functions"
    config_path = root / "config.json"
    config_text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    file_path_map = config_text.count("filePathMap")

    env_shaped = [name for name in relative if ENV_NAME.search(name)]
    cache_shaped = [name for name in relative if CACHE_NAME.search(name)]

    print(f"artifact:            {root}")
    print(f"files in artifact:   {len(relative)}")
    print(f"functions directory: {'yes' if functions.is_dir() else 'no'}")
    print(f"filePathMap entries: {file_path_map}  (0 is expected for a static build)")
    print(f"env-shaped files:    {len(env_shaped)}")
    for name in env_shaped:
        print(f"  - {name}")
    print(f"cache-shaped files:  {len(cache_shaped)}")
    for name in cache_shaped:
        print(f"  - {name}")

    hits: list[tuple[str, str]] = []
    for path, name in zip(files, relative):
        try:
            data = path.read_bytes()
        except OSError as exc:
            print(f"could not read {name}: {exc}")
            continue
        for label, pattern in CREDENTIAL_PATTERNS:
            if pattern.search(data):
                hits.append((name, label))

    print(f"credential-shaped:   {len(hits)}")
    for name, label in hits:
        # The value is never printed. Naming the file and the pattern is enough
        # to fix it, and printing it would put the secret in a log.
        print(f"  - {name}: matches {label}")

    print()
    print(f"largest files:")
    for path, name in sorted(zip(files, relative), key=lambda pair: pair[0].stat().st_size, reverse=True)[:5]:
        print(f"  {path.stat().st_size:>8} bytes  {name}")

    ok = not hits and not env_shaped
    print()
    print("PASS" if ok else "FAIL")
    if not ok:
        print(
            "A credential-shaped value or an env file is inside the artifact. Remember that every\n"
            "VITE_-prefixed variable is inlined into the bundle, so a key in one is published, not\n"
            "merely packaged."
        )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
