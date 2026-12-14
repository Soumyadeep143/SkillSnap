import json


def test_health(client):
    body = client.get("/api/health").get_json()
    assert body["status"] == "ok"
    assert body["version"] == "1.0.0"
    assert body["lexicon"]["skills"] > 50


def test_lexicon_endpoint_lists_aliases(client):
    body = client.get("/api/lexicon").get_json()
    entry = next(item for item in body["entries"] if item["skill"] == "PostgreSQL")
    assert "postgres" in entry["aliases"]
    assert body["categories"]["Language"] > 5


def test_analyze_json(client):
    body = client.post(
        "/api/analyze",
        json={
            "resume_text": "EXPERIENCE\n- Built Python services with Flask and PostgreSQL.\nSKILLS\nPython, Flask",
            "jd_text": "Requirements\n- Python\n- Kubernetes",
        },
    ).get_json()
    assert body["proven"][0]["evidence"][0]["line"]
    assert body["score"]["value"] > 0
    assert body["meta"]["version"] == "1.0.0"


def test_analyze_pdf_upload(client):
    from skillsnap.evaluate import _pdf_from_text

    pdf = _pdf_from_text("EXPERIENCE\n- Built Python services with Flask.\nSKILLS\nPython, Flask")
    response = client.post(
        "/api/analyze",
        data={
            "resume_file": (__import__("io").BytesIO(pdf), "resume.pdf"),
            "jd_text": "Requirements\n- Python",
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert response.get_json()["proven"][0]["skill"] == "Python"


def test_analyze_validation(client):
    assert client.post("/api/analyze", json={"jd_text": "Python"}).status_code == 400
    assert client.post("/api/analyze", json={"resume_text": "Python"}).status_code == 400
    unsupported = client.post(
        "/api/analyze",
        data={"resume_file": (__import__("io").BytesIO(b"binary"), "resume.docx"), "jd_text": "Python"},
        content_type="multipart/form-data",
    )
    assert unsupported.status_code == 422


def test_evaluation_endpoint_serves_measured_numbers(client):
    body = client.get("/api/evaluation").get_json()
    assert body["pairs"] >= 3
    assert 0.0 <= body["overall"]["accuracy"] <= 1.0
    assert body["results"][0]["pdf_roundtrip"]["identical_buckets"] in (True, False)


def test_evaluation_matches_a_fresh_run(client):
    """The numbers the page shows must come from this code, not a stale file."""
    from skillsnap import config
    from skillsnap.evaluate import run

    served = client.get("/api/evaluation").get_json()
    fresh = run()
    assert fresh["overall"]["accuracy"] == served["overall"]["accuracy"]
    assert fresh["pairs"] == served["pairs"]
    for fresh_pair, served_pair in zip(fresh["results"], served["results"]):
        assert fresh_pair["id"] == served_pair["id"]
        assert fresh_pair["mismatches"] == served_pair["mismatches"]


def test_sample_pair_is_served(client):
    body = client.get("/api/sample").get_json()
    assert body["resume_text"] and body["jd_text"]


def test_unknown_route(client):
    assert client.get("/api/nope").status_code == 404


def test_the_host_health_path_answers_with_json_not_the_spa(client):
    """Render probes /health. The single-page catch-all would answer that path
    with index.html and a 200 whenever a local build exists, which reads as
    healthy to a status-code probe and tells the host nothing. This route has to
    exist independently of the frontend build."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.is_json
    body = response.get_json()
    assert body["status"] == "ok"
    assert body["service"] == "skillsnap-api"
    assert "version" in body
