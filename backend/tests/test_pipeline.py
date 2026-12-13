import pytest


RESUME = """JANE DOE
Backend Engineer

EXPERIENCE
- Built payment services in Python and Flask for 200k monthly users.
- Migrated reporting to PostgreSQL with partitioned tables.

SKILLS
Python, Flask, PostgreSQL, Docker

EDUCATION
B.E. Computer Science
"""

JD = """Senior Backend Engineer

Requirements
- Strong Python experience.
- Kubernetes in production.

Nice to have
- Familiarity with Kafka.
"""


def test_lexicon_does_not_fire_inside_product_names():
    from skillsnap import lexicon

    skills = {hit.skill for hit in lexicon.find_hits("Built a marketing site in Next.js")}
    assert "Next.js" in skills
    assert "JavaScript" not in skills


def test_lexicon_matches_inflections_and_plurals():
    from skillsnap import lexicon

    assert "Fine-tuning" in {hit.skill for hit in lexicon.find_hits("Fine-tuned a small model")}
    assert "Vector database" in {hit.skill for hit in lexicon.find_hits("using vector databases at scale")}


def test_lexicon_boundaries():
    from skillsnap import lexicon

    hits = {hit.skill for hit in lexicon.find_hits("Ran the go-to-market plan for R&D")}
    assert "Go" not in hits
    assert "R" not in hits


def test_extract_sections_and_bullets():
    from skillsnap.extract import to_lines

    lines = to_lines(RESUME)
    assert lines[0].text.startswith("JANE DOE")
    experience = [line for line in lines if line.section == "experience"]
    assert any(line.is_bullet for line in experience)
    assert any(line.section == "skills" for line in lines)


def test_pdf_extraction_roundtrip():
    from skillsnap.evaluate import _pdf_from_text
    from skillsnap.extract import extract_text

    pdf = _pdf_from_text(RESUME)
    text = extract_text(pdf, "resume.pdf")
    assert "PostgreSQL" in text
    assert "Backend Engineer" in text


def test_unsupported_format_and_empty_pdf():
    from skillsnap.extract import EmptyDocument, UnsupportedFormat, extract_text

    with pytest.raises(UnsupportedFormat):
        extract_text(b"whatever", "resume.docx")
    with pytest.raises(EmptyDocument):
        extract_text(b"", "resume.pdf")


def test_priority_from_headings():
    from skillsnap.extract import to_lines
    from skillsnap.requirements import parse_requirements

    requirements = {item.skill: item for item in parse_requirements(to_lines(JD))}
    assert requirements["Python"].priority == "required"
    assert requirements["Kubernetes"].priority == "required"
    assert requirements["Kafka"].priority == "preferred"


def test_evidence_prefers_context_over_bare_list():
    from skillsnap.evidence import find_evidence
    from skillsnap.extract import to_lines

    lines = to_lines(RESUME)
    python = find_evidence(lines, "Python")
    assert python and python[0].kind == "proven"
    assert "payment services" in python[0].line


def test_match_requires_evidence_for_every_proven_skill():
    from skillsnap.match import analyze

    result = analyze(RESUME, JD)
    assert result["proven"], "expected at least one proven skill"
    for item in result["proven"]:
        assert item["evidence"], f"{item['skill']} marked proven with no evidence line"
        assert item["evidence"][0]["kind"] == "proven"
        assert item["evidence"][0]["line"].strip()


def test_score_matches_the_stated_arithmetic():
    from skillsnap.match import CREDIT, WEIGHTS, analyze

    result = analyze(RESUME, JD)
    score = result["score"]
    expected_numerator = 0.0
    expected_denominator = 0.0
    for item in result["proven"] + result["not_proven"]:
        weight = WEIGHTS[item["priority"]]
        credit = CREDIT["proven"] if item["status"] == "proven" else CREDIT[item["status"].replace("_only", "")]
        assert item["credit"] == pytest.approx(credit)
        expected_numerator += weight * credit
        expected_denominator += weight
    assert score["denominator"] == pytest.approx(expected_denominator)
    assert score["numerator"] == pytest.approx(expected_numerator, abs=0.01)
    assert score["value"] == pytest.approx(100 * expected_numerator / expected_denominator, abs=0.15)


def test_buckets_are_disjoint_and_complete():
    from skillsnap.match import analyze

    result = analyze(RESUME, JD)
    proven = {item["skill"] for item in result["proven"]}
    not_proven = {item["skill"] for item in result["not_proven"]}
    assert not (proven & not_proven)
    assert len(proven | not_proven) == result["job"]["requirements"]


def test_no_requirements_raises():
    from skillsnap.match import NoRequirements, analyze

    with pytest.raises(NoRequirements):
        analyze(RESUME, "We need someone friendly who likes dogs.")
