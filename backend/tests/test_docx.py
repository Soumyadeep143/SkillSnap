"""DOCX support: the format most resumes a job seeker actually has.

No new dependency: a .docx is a zip with word/document.xml in it, and the
standard library can read both. These tests build real .docx files rather than
stubbing the parser, and they check that the DOCX path produces the same buckets
as the same resume pasted as text.
"""
from __future__ import annotations

import io
import zipfile

import pytest

from skillsnap import match
from skillsnap.extract import EmptyDocument, UnsupportedFormat, extract_text, to_lines

RESUME = """EXPERIENCE
- Built payment services in Python and Flask for three years.
- Ran PostgreSQL migrations for a payments ledger.
SKILLS
Python, Flask, PostgreSQL, Docker
EDUCATION
B.E. Computer Science, 2026
"""
JD = "Requirements\n- Strong Python experience.\n- Kubernetes in production.\n- PostgreSQL"

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


NUMBERING = '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'


def _paragraph(text: str, *, bullet: bool = False) -> str:
    properties = "<w:pPr>" + (NUMBERING if bullet else "") + "</w:pPr>"
    return f'<w:p>{properties}<w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


def build_docx(paragraphs: list[tuple[str, bool]]) -> bytes:
    body = "".join(_paragraph(text, bullet=bullet) for text, bullet in paragraphs)
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>'
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", CONTENT_TYPES)
        archive.writestr("_rels/.rels", RELS)
        archive.writestr("word/document.xml", document)
    return buffer.getvalue()


def resume_docx() -> bytes:
    return build_docx(
        [
            ("EXPERIENCE", False),
            ("Built payment services in Python and Flask for three years.", True),
            ("Ran PostgreSQL migrations for a payments ledger.", True),
            ("SKILLS", False),
            ("Python, Flask, PostgreSQL, Docker", False),
            ("EDUCATION", False),
            ("B.E. Computer Science, 2026", False),
        ]
    )


def test_docx_text_is_extracted_with_sections_and_bullets():
    text = extract_text(resume_docx(), "resume.docx")
    assert "Built payment services in Python and Flask" in text
    lines = to_lines(text)
    assert "experience" in {line.section for line in lines}
    assert any(line.is_bullet for line in lines), "list items must survive as bullets"


def test_docx_and_the_same_text_score_identically():
    from_text = match.analyze(RESUME, JD)
    from_docx = match.analyze(extract_text(resume_docx(), "resume.docx"), JD)
    assert from_docx["score"]["value"] == from_text["score"]["value"]
    assert [item["skill"] for item in from_docx["proven"]] == [item["skill"] for item in from_text["proven"]]


def test_docx_upload_through_the_api(client):
    response = client.post(
        "/api/analyze",
        data={"resume_file": (io.BytesIO(resume_docx()), "resume.docx"), "jd_text": JD},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["resume"]["name"] == "resume.docx"
    assert body["score"]["value"] > 0
    # Same resume, same parse quality as the pasted path: the DOCX route adds no loss.
    assert body["resume"]["parse_quality"] == match.analyze(RESUME, JD)["resume"]["parse_quality"]
    assert body["resume"]["parse_quality"]["sections"] == ["experience", "skills", "education"]


def test_an_encrypted_or_old_doc_renamed_is_refused_with_its_own_message():
    ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64
    with pytest.raises(UnsupportedFormat) as caught:
        extract_text(ole, "resume.docx")
    assert "password protected" in str(caught.value).lower() or "old .doc" in str(caught.value).lower()


def test_a_file_named_docx_that_is_not_one_is_refused():
    with pytest.raises(UnsupportedFormat):
        extract_text(b"just some text, renamed", "resume.docx")


def test_a_damaged_docx_is_refused_rather_than_guessed():
    damaged = b"PK\x03\x04" + b"not really a zip" * 4
    with pytest.raises(UnsupportedFormat):
        extract_text(damaged, "resume.docx")


def test_a_docx_with_no_body_is_refused():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", CONTENT_TYPES)
    with pytest.raises(UnsupportedFormat) as caught:
        extract_text(buffer.getvalue(), "resume.docx")
    assert "no document body" in str(caught.value).lower()


def test_an_empty_docx_says_so(client):
    empty = build_docx([("", False)])
    response = client.post(
        "/api/analyze",
        data={"resume_file": (io.BytesIO(empty), "resume.docx"), "jd_text": JD},
        content_type="multipart/form-data",
    )
    assert response.status_code == 422
    assert ".docx" in response.get_json()["error"]


def test_the_old_doc_extension_is_refused_and_the_message_names_docx(client):
    response = client.post(
        "/api/analyze",
        data={"resume_file": (io.BytesIO(b"\xd0\xcf\x11\xe0binary"), "resume.doc"), "jd_text": JD},
        content_type="multipart/form-data",
    )
    assert response.status_code == 422
    assert "DOCX" in response.get_json()["error"]
