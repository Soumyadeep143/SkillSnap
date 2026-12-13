"""P0 checks: honest parsing, verbatim evidence, and nothing left on disk."""
from __future__ import annotations

import io
from pathlib import Path

import pytest

from skillsnap import config, match
from skillsnap.evaluate import _pdf_from_text
from skillsnap.extract import EmptyDocument, UnsupportedFormat, extract_text, to_lines
from skillsnap.parse_quality import METHOD, assess

RESUME = """SUMMARY
Backend engineer, three years, payments and reporting systems.
EXPERIENCE
- Built payment services in Python and Flask for three years.
- Ran PostgreSQL migrations for a payments ledger.
- Wrote the reporting job that reconciles daily settlements.
PROJECTS
- Ledger replay tool, Python and Docker.
SKILLS
Python, Flask, PostgreSQL, Docker
EDUCATION
B.E. Computer Science, 2026
"""
JD = "Requirements\n- Strong Python experience.\n- Kubernetes in production.\n- PostgreSQL"


def _blank_pdf() -> bytes:
    """Pages but no text layer, which is what a scan looks like to pypdf."""
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _encrypted_pdf() -> bytes:
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(io.BytesIO(_pdf_from_text(RESUME)))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt("a-password-the-app-does-not-have")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def test_scanned_pdf_is_reported_rather_than_scored():
    with pytest.raises(EmptyDocument) as caught:
        extract_text(_blank_pdf(), "scan.pdf")
    assert "scan" in str(caught.value).lower()


def test_password_protected_pdf_is_refused():
    with pytest.raises(UnsupportedFormat):
        extract_text(_encrypted_pdf(), "resume.pdf")


def test_scanned_pdf_returns_422_through_the_api(client):
    response = client.post(
        "/api/analyze",
        data={"resume_file": (io.BytesIO(_blank_pdf()), "scan.pdf"), "jd_text": JD},
        content_type="multipart/form-data",
    )
    assert response.status_code == 422
    assert "scan" in response.get_json()["error"].lower()


def test_parse_quality_rewards_a_clean_resume():
    quality = assess(to_lines(RESUME))
    assert quality["score"] >= 80
    assert quality["label"] == "high"
    assert [check["name"] for check in quality["checks"]] == [
        "section headings",
        "enough lines",
        "readable text",
        "bullet structure",
        "line lengths",
    ]
    assert quality["method"] == METHOD


def test_parse_quality_flags_a_collapsed_extraction():
    # One long paragraph with no headings or bullets: what a two-column PDF
    # looks like when the text layer is read in the wrong order.
    squashed = " ".join(["Built payment services in Python and Flask"] * 40)
    quality = assess(to_lines(squashed))
    assert quality["score"] < 55
    assert quality["label"] == "low"
    failed = {check["name"] for check in quality["checks"] if not check["passed"]}
    assert {"section headings", "bullet structure", "line lengths"} <= failed


def test_parse_quality_is_in_the_analysis_payload(client):
    response = client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD})
    body = response.get_json()
    assert 0 <= body["resume"]["parse_quality"]["score"] <= 100
    assert body["job"]["parse_quality"]["label"] in {"high", "partial", "low"}


def test_analysis_is_not_cacheable_and_says_what_it_does_with_the_documents(client):
    response = client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD})
    assert response.headers["Cache-Control"] == "no-store"
    retention = response.get_json()["meta"]["retention"].lower()
    assert "held in memory" in retention and "discarded" in retention


def test_every_quoted_line_is_verbatim_from_its_document(pairs):
    """The anti-fabrication invariant: nothing is paraphrased or invented."""
    for pair in pairs:
        result = match.analyze(pair["resume_text"], pair["jd_text"], pair["id"], "job description")
        for item in result["proven"] + result["not_proven"]:
            assert item["jd_line"] in pair["jd_text"], f"{pair['id']}: job line not verbatim"
            assert item["jd_matched_text"].lower() in item["jd_line"].lower(), f"{pair['id']}: {item['skill']}"
            for evidence in item["evidence"]:
                assert evidence["line"] in pair["resume_text"], f"{pair['id']}: {item['skill']} line not verbatim"
                assert evidence["matched_text"].lower() in evidence["line"].lower()


def test_analyze_leaves_nothing_on_disk(client):
    root = Path(config.BACKEND_DIR)

    def snapshot() -> dict[str, int]:
        return {
            str(path): path.stat().st_mtime_ns
            for path in root.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and ".venv" not in path.parts
        }

    before = snapshot()
    client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD})
    client.post(
        "/api/analyze",
        data={"resume_file": (io.BytesIO(_pdf_from_text(RESUME)), "resume.pdf"), "jd_text": JD},
        content_type="multipart/form-data",
    )
    assert snapshot() == before
