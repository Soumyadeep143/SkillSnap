"""Limits and input validation: the parts that stop the endpoint being a liability."""
from __future__ import annotations

import io

import pytest

from skillsnap import api as api_module
from skillsnap.ratelimit import SlidingWindowLimiter, Window

RESUME = "EXPERIENCE\n- Built payment services in Python and Flask for three years.\nSKILLS\nPython, Flask, PostgreSQL"
JD = "Requirements\n- Strong Python experience.\n- Kubernetes in production.\n- PostgreSQL"


@pytest.fixture()
def small_limit(monkeypatch):
    """Two analyses per window, so the third is refused without 12 real requests."""
    monkeypatch.setattr(api_module, "_analyze_limiter", SlidingWindowLimiter(Window(2, 60)))
    return api_module._analyze_limiter


def test_window_parse_keeps_default_on_garbage():
    assert Window.parse("5/30", Window(1, 1)) == Window(5, 30.0)
    assert Window.parse("", Window(1, 1)) == Window(1, 1)
    assert Window.parse("nonsense", Window(1, 1)) == Window(1, 1)
    assert Window.parse("0/60", Window(1, 1)) == Window(1, 1)


def test_sliding_window_rolls_forward():
    limiter = SlidingWindowLimiter(Window(2, 10))
    assert limiter.hit("a", now=0)[0] is True
    assert limiter.hit("a", now=1)[0] is True
    allowed, remaining, retry_after = limiter.hit("a", now=2)
    assert allowed is False and remaining == 0 and retry_after == pytest.approx(8.0)
    # A different client is unaffected.
    assert limiter.hit("b", now=2)[0] is True
    # Once the window slides past the first hits, the client is allowed again.
    assert limiter.hit("a", now=11)[0] is True


def test_analyze_is_rate_limited_per_client(client, small_limit):
    for _ in range(2):
        response = client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD})
        assert response.status_code == 200

    response = client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD})
    assert response.status_code == 429
    body = response.get_json()
    assert body["status"] == 429
    assert body["retry_after"] >= 1
    assert body["limit"] == {"requests": 2, "window_seconds": 60}
    assert response.headers["Retry-After"] == str(body["retry_after"])
    assert response.headers["X-RateLimit-Remaining"] == "0"


def test_rate_limit_is_per_forwarded_client(client, small_limit):
    headers = {"X-Forwarded-For": "203.0.113.9"}
    for _ in range(2):
        assert client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD}, headers=headers).status_code == 200
    assert client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD}, headers=headers).status_code == 429
    # A different address still gets through.
    other = {"X-Forwarded-For": "198.51.100.4"}
    assert client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD}, headers=other).status_code == 200


def test_health_reports_the_limits(client):
    body = client.get("/api/health").get_json()
    assert body["limits"]["analyze"]["requests"] >= 1
    assert body["limits"]["max_upload_bytes"] > 0
    assert "rate_limit_enabled" in body["limits"]


def test_upload_with_wrong_extension_is_refused_before_parsing(client):
    response = client.post(
        "/api/analyze",
        data={
            "resume_file": (io.BytesIO(b"not a resume"), "resume.docx"),
            "jd_text": JD,
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 422
    assert "resume.docx" not in response.get_json()["error"]
    assert ".docx" in response.get_json()["error"]


def test_pdf_without_a_pdf_header_is_refused(client):
    response = client.post(
        "/api/analyze",
        data={
            "resume_file": (io.BytesIO(b"plain text pretending to be a pdf"), "resume.pdf"),
            "jd_text": JD,
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 422
    assert "PDF header" in response.get_json()["error"]


def test_oversized_body_is_refused_with_json(app, client, monkeypatch):
    monkeypatch.setitem(app.config, "MAX_CONTENT_LENGTH", 512)
    response = client.post(
        "/api/analyze",
        data={"resume_file": (io.BytesIO(b"x" * 4000), "resume.txt"), "jd_text": JD},
        content_type="multipart/form-data",
    )
    assert response.status_code == 413
    assert "larger than" in response.get_json()["error"]


def test_limits_can_be_switched_off(client, monkeypatch):
    monkeypatch.setattr(api_module.config, "RATE_LIMIT_ENABLED", False)
    monkeypatch.setattr(api_module, "_analyze_limiter", SlidingWindowLimiter(Window(1, 60)))
    for _ in range(3):
        assert client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD}).status_code == 200
