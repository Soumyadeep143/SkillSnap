"""How well the parser read a document, by stated rules rather than a model.

A wrong extraction is the one failure a user cannot see: a scanned PDF or a
two-column resume can produce text that looks fine and scores badly. This
module turns the parse into something inspectable, using five checks whose
weights are printed on the page. It is a warning light, not a quality verdict.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

from .extract import Line

MIN_LINES = 8
MAX_AVERAGE_LINE_CHARS = 200
MAX_UNREADABLE_SHARE = 0.15
LETTERS = re.compile(r"[A-Za-z\u00C0-\u024F]")

METHOD = (
    "Rules, not a model. Start at 100 and subtract 30 when no section heading was recognised, "
    "25 for fewer than 8 lines, 20 when more than 15% of lines contain no letters at all "
    "(usually a broken extraction), 15 when no bullet lines were found, and 10 when the average "
    "line is longer than 200 characters (usually columns collapsed into one paragraph). "
    "80 and above reads as high, 55 as partial, below that as low."
)


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    penalty: int
    detail: str


def _unreadable_share(lines: Iterable[Line]) -> float:
    items = list(lines)
    if not items:
        return 1.0
    blank = sum(1 for line in items if not LETTERS.search(line.text))
    return blank / len(items)


def _average_length(lines: Iterable[Line]) -> float:
    items = list(lines)
    if not items:
        return 0.0
    return sum(len(line.text) for line in items) / len(items)


def assess(lines: list[Line]) -> dict[str, Any]:
    """A score out of 100, the checks behind it, and a label."""
    unreadable = _unreadable_share(lines)
    average = _average_length(lines)
    headings = [line.text for line in lines if line.is_heading]
    bullets = sum(1 for line in lines if line.is_bullet)

    checks = [
        Check(
            "section headings",
            bool(headings),
            30,
            f"recognised {len(headings)}: {', '.join(headings[:4])}" if headings else "none recognised",
        ),
        Check("enough lines", len(lines) >= MIN_LINES, 25, f"{len(lines)} lines, {MIN_LINES} expected at least"),
        Check(
            "readable text",
            unreadable <= MAX_UNREADABLE_SHARE,
            20,
            f"{round(unreadable * 100)}% of lines contain no letters",
        ),
        Check("bullet structure", bullets > 0, 15, f"{bullets} bullet lines"),
        Check(
            "line lengths",
            average <= MAX_AVERAGE_LINE_CHARS,
            10,
            f"average line is {round(average)} characters",
        ),
    ]

    score = max(0, 100 - sum(check.penalty for check in checks if not check.passed))
    label = "high" if score >= 80 else "partial" if score >= 55 else "low"
    return {
        "score": score,
        "label": label,
        "lines": len(lines),
        "sections": [line.section for line in lines if line.is_heading],
        "checks": [
            {"name": check.name, "passed": check.passed, "penalty": check.penalty, "detail": check.detail}
            for check in checks
        ],
        "method": METHOD,
    }
