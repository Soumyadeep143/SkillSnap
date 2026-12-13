"""Match a resume against a job description and score it with stated weights."""
from __future__ import annotations

from typing import Any

from . import lexicon
from .evidence import find_evidence
from .parse_quality import assess as assess_parse
from .extract import Line, sections_present, to_lines
from .requirements import parse_requirements

# --- The scoring method, in one place so the page can state it exactly. ----
WEIGHTS: dict[str, float] = {"required": 3.0, "preferred": 1.0}
CREDIT: dict[str, float] = {"proven": 1.0, "listed": 0.4, "missing": 0.0}
VERDICT_BANDS: list[tuple[float, str]] = [(75.0, "strong"), (55.0, "partial"), (0.0, "weak")]

METHOD_TEXT = (
    "Every skill the job description names is one line item. Required skills weigh 3, "
    "preferred skills weigh 1. A skill the resume proves with a line of context earns full credit (1.0); "
    "a skill that only appears in a bare skills list earns 0.4, because a list asserts a skill without "
    "showing it; a skill with no line at all earns 0. The score is 100 x (sum of weight x credit) / "
    "(sum of weight). No keyword count is used anywhere in this number."
)


class NoRequirements(ValueError):
    pass


def _verdict(score: float) -> str:
    for threshold, label in VERDICT_BANDS:
        if score >= threshold:
            return label
    return "weak"


def _resume_skills(lines: list[Line]) -> list[dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    for line in lines:
        if line.is_heading:
            continue
        for hit in lexicon.find_hits(line.text):
            if hit.skill in seen:
                continue
            seen[hit.skill] = {
                "skill": hit.skill,
                "category": hit.category,
                "line_index": line.index,
                "line": line.text,
            }
    return sorted(seen.values(), key=lambda item: (item["category"], item["skill"]))


def analyze(resume_text: str, jd_text: str, resume_name: str = "", jd_name: str = "") -> dict[str, Any]:
    resume_lines = to_lines(resume_text)
    jd_lines = to_lines(jd_text)

    requirements = parse_requirements(jd_lines)
    if not requirements:
        raise NoRequirements(
            "No skill in the job description matched the skill dictionary, so there is nothing to score. "
            "That is a limit of this tool, not a verdict on the job."
        )

    ordered = sorted(requirements, key=lambda item: (-WEIGHTS[item.priority], item.category, item.skill))
    proven: list[dict[str, Any]] = []
    not_proven: list[dict[str, Any]] = []
    numerator = 0.0
    denominator = 0.0
    by_category: dict[str, dict[str, float]] = {}

    for requirement in ordered:
        weight = WEIGHTS[requirement.priority]
        evidence = find_evidence(resume_lines, requirement.skill)
        best = evidence[0] if evidence else None
        if best and best.kind == "proven":
            credit, reason = CREDIT["proven"], "proven"
        elif best and best.kind == "listed":
            credit, reason = CREDIT["listed"], "listed_only"
        else:
            credit, reason = CREDIT["missing"], "missing"

        numerator += weight * credit
        denominator += weight

        bucket = by_category.setdefault(requirement.category, {"weight": 0.0, "earned": 0.0, "total": 0.0, "proven": 0.0})
        bucket["weight"] += weight
        bucket["earned"] += weight * credit
        bucket["total"] += 1
        bucket["proven"] += 1 if reason == "proven" else 0

        item = {
            "skill": requirement.skill,
            "category": requirement.category,
            "priority": requirement.priority,
            "weight": weight,
            "credit": credit,
            "status": reason,
            "jd_line": requirement.jd_line,
            "jd_line_index": requirement.jd_line_index,
            "jd_matched_text": requirement.matched_text,
            "priority_source": requirement.priority_source,
            "evidence": [entry.as_dict() for entry in evidence],
        }
        if reason == "proven":
            proven.append(item)
        else:
            not_proven.append(item)

    score = round(100.0 * numerator / denominator, 1) if denominator else 0.0
    resume_skill_list = _resume_skills(resume_lines)
    requested = {requirement.skill for requirement in requirements}

    warnings: list[str] = []
    if len(resume_lines) < 8:
        warnings.append("The resume text is very short; evidence may be thin because there is little to quote.")
    if len(requirements) < 3:
        warnings.append("The job description named very few recognisable skills, so the score rests on few items.")
    if not any(item["status"] == "proven" for item in proven + not_proven):
        warnings.append("No requirement found a line of proof in the resume.")

    return {
        "resume": {
            "name": resume_name or None,
            "chars": len(resume_text),
            "lines": len(resume_lines),
            "sections": sections_present(resume_lines),
            "parse_quality": assess_parse(resume_lines),
        },
        "job": {
            "name": jd_name or None,
            "chars": len(jd_text),
            "lines": len(jd_lines),
            "requirements": len(requirements),
            "required": sum(1 for item in requirements if item.priority == "required"),
            "preferred": sum(1 for item in requirements if item.priority == "preferred"),
            "parse_quality": assess_parse(jd_lines),
        },
        "score": {
            "value": score,
            "numerator": round(numerator, 2),
            "denominator": round(denominator, 2),
            "verdict": _verdict(score),
            "weights": WEIGHTS,
            "credit": CREDIT,
            "bands": VERDICT_BANDS,
            "method": METHOD_TEXT,
            "counts": {
                "proven": len(proven),
                "not_proven": len(not_proven),
                "missing": sum(1 for item in not_proven if item["status"] == "missing"),
                "listed_only": sum(1 for item in not_proven if item["status"] == "listed_only"),
            },
        },
        "proven": proven,
        "not_proven": not_proven,
        "by_category": [
            {
                "category": category,
                "proven": int(values["proven"]),
                "total": int(values["total"]),
                "earned": round(values["earned"], 2),
                "weight": round(values["weight"], 2),
                "ratio": round(values["earned"] / values["weight"], 3) if values["weight"] else 0.0,
            }
            for category, values in sorted(by_category.items())
        ],
        "resume_skills_not_requested": [
            item for item in resume_skill_list if item["skill"] not in requested
        ],
        "warnings": warnings,
    }
