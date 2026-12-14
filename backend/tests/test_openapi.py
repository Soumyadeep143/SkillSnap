"""The developer contract, held to the code.

Two failure modes this catches: a route ships that the document never mentions,
and the document describes a route that does not exist. Either one wastes a
developer's afternoon, so both are test failures.
"""
from __future__ import annotations

import pytest

from skillsnap import openapi


@pytest.fixture(scope="module")
def spec():
    return openapi.build_spec()


def _documented(spec) -> dict[str, set[str]]:
    return {
        path: {method.upper() for method in operations if method in {"get", "post", "put", "patch", "delete"}}
        for path, operations in spec["paths"].items()
    }


def _implemented(app) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for rule in app.url_map.iter_rules():
        if not str(rule).startswith("/api"):
            continue
        methods = {method for method in rule.methods or set() if method not in {"HEAD", "OPTIONS"}}
        found.setdefault(str(rule), set()).update(methods)
    return found


def test_every_implemented_route_is_documented_and_nothing_else_is(client, spec):
    app = client.application
    assert _documented(spec) == _implemented(app)


def test_the_document_is_served_at_the_documented_path(client, spec):
    response = client.get("/api/openapi.json")
    assert response.status_code == 200
    body = response.get_json()
    assert body["openapi"] == spec["openapi"]
    assert set(body["paths"]) == set(spec["paths"])


def test_it_is_openapi_3_1_with_a_version_and_a_title(spec):
    assert spec["openapi"].startswith("3.1")
    assert spec["info"]["title"]
    assert spec["info"]["version"]


def test_every_operation_explains_itself_and_has_a_response(spec):
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            assert operation.get("summary"), f"{method.upper()} {path} has no summary"
            assert operation.get("responses"), f"{method.upper()} {path} documents no response"
            for status in operation["responses"]:
                assert str(status).isdigit(), f"{method.upper()} {path} has a non-numeric status {status}"


def test_a_post_documents_what_it_accepts(spec):
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            if method != "post":
                continue
            assert operation.get("requestBody", {}).get("content"), f"POST {path} documents no request body"


def test_the_contract_states_the_two_things_a_developer_must_not_assume(spec):
    description = spec["info"]["description"].lower()
    assert "nothing is stored" in description
    assert "not a hiring decision" in description
    assert "not a prediction" in description


def test_the_analysis_schema_carries_the_arithmetic_and_the_evidence(spec):
    analysis = spec["components"]["schemas"]["Analysis"]
    assert {"resume", "job", "score", "proven", "not_proven"} <= set(analysis["required"])
    score = analysis["properties"]["score"]
    assert {"value", "verdict", "method"} <= set(score["required"])
    assert score["properties"]["value"]["maximum"] == 100
    evidence = analysis["properties"]["proven"]["items"]["properties"]["evidence"]
    assert evidence["description"].startswith("Resume lines that prove")


def test_the_upload_types_named_in_the_contract_are_the_ones_accepted(spec):
    from skillsnap import config

    form = spec["paths"]["/api/analyze"]["post"]["requestBody"]["content"]["multipart/form-data"]["schema"]
    documented = form["properties"]["resume_file"]["description"].lower()
    for suffix in (".pdf", ".docx", ".txt"):
        assert suffix in documented, f"{suffix} is accepted but not documented"
        assert suffix in config.ALLOWED_UPLOAD_SUFFIXES
