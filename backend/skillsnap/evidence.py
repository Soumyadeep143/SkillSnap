"""Resume evidence for a requirement, always as a quoted line."""
from __future__ import annotations

from dataclasses import dataclass

from . import lexicon
from .extract import Line

MAX_EVIDENCE_LINES = 3


@dataclass
class Evidence:
    line_index: int
    line: str
    kind: str  # proven | listed
    matched_text: str
    section: str | None

    def as_dict(self) -> dict[str, object]:
        return {
            "line_index": self.line_index,
            "line": self.line,
            "kind": self.kind,
            "matched_text": self.matched_text,
            "section": self.section,
        }


def _is_bare_list(line: Line) -> bool:
    """A skills-section line that is just a list of technologies."""
    if line.section != "skills":
        return False
    words = line.text.split()
    commas = line.text.count(",") + line.text.count("|") + line.text.count("/")
    return commas >= 2 or len(words) <= 6


def find_evidence(lines: list[Line], skill: str) -> list[Evidence]:
    """Best-first evidence lines for one skill."""
    candidates: list[Evidence] = []
    for line in lines:
        if line.is_heading:
            continue
        hits = [
            hit
            for hit in lexicon.find_hits(line.text)
            if hit.skill == skill or skill in lexicon.IMPLIES.get(hit.skill, ())
        ]
        if not hits:
            continue
        kind = "listed" if _is_bare_list(line) else "proven"
        candidates.append(
            Evidence(
                line_index=line.index,
                line=line.text,
                kind=kind,
                matched_text=hits[0].matched_text,
                section=line.section,
            )
        )

    proven = [item for item in candidates if item.kind == "proven"]
    listed = [item for item in candidates if item.kind == "listed"]
    # Prefer the richest proven line (a bullet with context beats a bare mention).
    proven.sort(key=lambda item: (-len(item.line.split()), item.line_index))
    ordered = proven + listed
    return ordered[:MAX_EVIDENCE_LINES]
