"""What the job description asks for, and where it says so."""
from __future__ import annotations

from dataclasses import dataclass

from . import lexicon
from .extract import Line

REQUIRED_DEFAULT = "required"


@dataclass
class Requirement:
    skill: str
    category: str
    priority: str  # required | preferred
    jd_line: str
    jd_line_index: int
    matched_text: str
    priority_source: str

    def as_dict(self) -> dict[str, object]:
        return {
            "skill": self.skill,
            "category": self.category,
            "priority": self.priority,
            "jd_line": self.jd_line,
            "jd_line_index": self.jd_line_index,
            "matched_text": self.matched_text,
            "priority_source": self.priority_source,
        }


def _priority_for(line: Line) -> tuple[str, str]:
    """Required unless the line sits under a 'preferred' heading."""
    if line.section == "preferred":
        return "preferred", "under a preferred/nice-to-have heading"
    lowered = line.text.lower()
    for marker in ("nice to have", "nice-to-have", "preferred", "bonus", "good to have"):
        if marker in lowered:
            return "preferred", f'line says "{marker}"'
    return REQUIRED_DEFAULT, "default: mentioned in the job description"


def parse_requirements(lines: list[Line]) -> list[Requirement]:
    found: dict[str, Requirement] = {}
    for line in lines:
        if line.is_heading:
            continue
        hits = lexicon.find_hits(line.text)
        if not hits:
            continue
        priority, source = _priority_for(line)
        for hit in hits:
            existing = found.get(hit.skill)
            if existing is not None:
                # A skill named twice keeps the stronger priority but the first quoted line.
                if existing.priority == "preferred" and priority == "required":
                    existing.priority = "required"
                    existing.priority_source = source
                continue
            found[hit.skill] = Requirement(
                skill=hit.skill,
                category=hit.category,
                priority=priority,
                jd_line=line.text,
                jd_line_index=line.index,
                matched_text=hit.matched_text,
                priority_source=source,
            )
    return list(found.values())
