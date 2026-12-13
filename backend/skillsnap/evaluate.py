"""Run the labelled test set and write the measured numbers to metrics.json.

    cd backend && python -m skillsnap.evaluate

The output is produced by the same code path the API uses. Nothing in it is
typed by hand: if the pipeline changes, the numbers change with it.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

from . import config, match
from .extract import extract_text


def _pdf_from_text(text: str) -> bytes:
    """Build a real PDF so the PDF extraction path is part of the measurement."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="resume", author="SkillSnap fixture")
    styles = getSampleStyleSheet()
    story: list[Any] = []
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            story.append(Spacer(1, 6))
            continue
        story.append(Paragraph(line.replace("&", "&amp;").replace("<", "&lt;"), styles["BodyText"]))
    doc.build(story)
    return buffer.getvalue()


def _bucket_of(result: dict[str, Any]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in result["proven"]:
        mapping[item["skill"]] = "proven"
    for item in result["not_proven"]:
        mapping[item["skill"]] = "not_proven"
    return mapping


def _score_pair(pair: dict[str, Any]) -> dict[str, Any]:
    result = match.analyze(pair["resume_text"], pair["jd_text"], pair["id"], "job description")
    got = _bucket_of(result)
    expected = pair["expected"]
    expected_map: dict[str, str] = {}
    for skill in expected.get("proven", []):
        expected_map[skill] = "proven"
    for skill in expected.get("not_proven", []):
        expected_map[skill] = "not_proven"

    skills = sorted(set(expected_map) | set(got))
    mismatches = []
    correct = 0
    tp = fp = fn = 0
    for skill in skills:
        want = expected_map.get(skill)
        have = got.get(skill)
        if want == have:
            correct += 1
        else:
            mismatches.append({"skill": skill, "expected": want, "got": have})
        if want == "proven" and have == "proven":
            tp += 1
        elif have == "proven" and want != "proven":
            fp += 1
        elif want == "proven" and have != "proven":
            fn += 1

    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    # Same resume, delivered as a PDF, must produce the same buckets.
    pdf_bytes = _pdf_from_text(pair["resume_text"])
    pdf_text = extract_text(pdf_bytes, f"{pair['id']}.pdf")
    pdf_result = match.analyze(pdf_text, pair["jd_text"], f"{pair['id']}.pdf", "job description")
    pdf_buckets = _bucket_of(pdf_result)

    return {
        "id": pair["id"],
        "title": pair["title"],
        "skills_compared": len(skills),
        "correct": correct,
        "accuracy": round(correct / len(skills), 4) if skills else 0.0,
        "proven_precision": round(precision, 4),
        "proven_recall": round(recall, 4),
        "proven_f1": round(f1, 4),
        "score": result["score"]["value"],
        "verdict": result["score"]["verdict"],
        "mismatches": mismatches,
        "pdf_roundtrip": {
            "identical_buckets": pdf_buckets == got,
            "differences": sorted(
                skill for skill in set(pdf_buckets) | set(got) if pdf_buckets.get(skill) != got.get(skill)
            ),
        },
    }


def _git_commit() -> str:
    """The commit whose code produced these numbers.

    GIT_COMMIT wins when a build sets it; otherwise ask the checkout, so the
    published file names a real commit instead of "unknown".
    """
    explicit = os.getenv("GIT_COMMIT", "").strip()
    if explicit:
        return explicit
    try:
        import subprocess

        result = subprocess.run(
            ["git", "-C", str(config.REPO_DIR), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        return result.stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001 - git may be absent; "unknown" is honest
        return "unknown"


def run(fixture_path: Path | None = None) -> dict[str, Any]:
    path = fixture_path or (config.FIXTURE_DIR / "pairs.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    pairs = payload["pairs"]
    started = time.time()
    results = [_score_pair(pair) for pair in pairs]

    total_skills = sum(item["skills_compared"] for item in results)
    correct = sum(item["correct"] for item in results)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "version": config.APP_VERSION,
        "git_commit": _git_commit(),
        "fixture_file": str(path.name),
        "pairs": len(pairs),
        "duration_ms": int((time.time() - started) * 1000),
        "overall": {
            "skills_compared": total_skills,
            "correct": correct,
            "accuracy": round(correct / total_skills, 4) if total_skills else 0.0,
            "mean_pair_accuracy": round(sum(item["accuracy"] for item in results) / len(results), 4) if results else 0.0,
            "mean_proven_precision": round(sum(item["proven_precision"] for item in results) / len(results), 4) if results else 0.0,
            "mean_proven_recall": round(sum(item["proven_recall"] for item in results) / len(results), 4) if results else 0.0,
            "mean_proven_f1": round(sum(item["proven_f1"] for item in results) / len(results), 4) if results else 0.0,
            "pdf_roundtrip_pass": sum(1 for item in results if item["pdf_roundtrip"]["identical_buckets"]),
            "pairs_with_mismatch": sum(1 for item in results if item["mismatches"]),
        },
        "results": results,
        "how": (
            "Each pair is run through the same match.analyze() the API uses. Accuracy is the share of skills "
            "(expected union actual) whose bucket matches the label. Precision/recall treat 'proven' as the "
            "positive class. The PDF check re-runs each pair from a generated PDF through the real PDF extractor."
        ),
    }


def main() -> None:
    metrics = run()
    config.METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    overall = metrics["overall"]
    print(f"pairs: {metrics['pairs']}  accuracy: {overall['accuracy']:.4f}  "
          f"proven F1: {overall['mean_proven_f1']:.4f}  pdf pass: {overall['pdf_roundtrip_pass']}/{metrics['pairs']}")
    print(f"written to {config.METRICS_PATH}")


if __name__ == "__main__":
    main()
