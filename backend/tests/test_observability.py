"""PART 7: request ids, structured logs, and no document content in the logs."""
from __future__ import annotations

import json
import logging

from skillsnap import observability

RESUME = "EXPERIENCE\n- Built payment services in Python and Flask for three years.\nSKILLS\nPython, Flask"
JD = "Requirements\n- Strong Python experience.\n- Kubernetes"


def test_every_response_carries_a_request_id(client):
    response = client.get("/api/health")
    assert len(response.headers["X-Request-Id"]) == 16


def test_a_supplied_request_id_is_kept(client):
    response = client.get("/api/health", headers={"X-Request-Id": "abc123def456"})
    assert response.headers["X-Request-Id"] == "abc123def456"


def test_the_log_line_is_json_with_a_duration(client, caplog):
    caplog.set_level(logging.INFO, logger="skillsnap.request")
    client.post("/api/analyze", data={"resume_text": RESUME, "jd_text": JD})
    lines = [json.loads(record.message) for record in caplog.records if record.name == "skillsnap.request"]
    analyze = [line for line in lines if line["path"] == "/api/analyze"]
    assert analyze, "no log line for the analysis request"
    entry = analyze[-1]
    assert entry["event"] == "request"
    assert entry["status"] == 200
    assert isinstance(entry["duration_ms"], float) and entry["duration_ms"] >= 0
    assert len(entry["client_tag"]) == 12


def test_the_document_never_reaches_the_log(client, caplog):
    caplog.set_level(logging.INFO, logger="skillsnap.request")
    marker = "ZEBRAFISH-MARKER-UNIQUE-STRING"
    client.post(
        "/api/analyze",
        data={"resume_text": f"EXPERIENCE\n- {marker} in Python and Flask for three years.\nSKILLS\nPython", "jd_text": JD},
    )
    for record in caplog.records:
        assert marker not in record.message
        assert marker not in str(record.args)
    assert observability.log.name == "skillsnap.request"
