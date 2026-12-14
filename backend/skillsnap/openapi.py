"""A machine-readable contract for the API, served at /api/openapi.json.

Recruitment workflows are mostly built by other people: an ATS plugin, a
screening script, a spreadsheet import. They need the shape of the answer before
they write code against it, so the contract ships with the product rather than
living in a wiki that drifts. `tests/test_openapi.py` fails when a route exists
that this document does not describe, or the reverse, so the two cannot separate.

The description carries the product's limits in the same place as its fields: a
developer reading this document should not be able to conclude that the score is
an assessment of a person, or that anything is stored.
"""
from __future__ import annotations

from typing import Any

from . import config

DESCRIPTION = """\
Turns a resume and a job description into evidence, not a verdict.

Two things to know before you build on this:

- **Nothing is stored.** Both documents are held in memory for the length of the
  request and discarded. There is no account, no history and no database, so
  there is nothing to delete and nothing to leak.
- **The score is dictionary-based and deterministic.** It measures how much of
  the job description's vocabulary is evidenced in the resume text, with the
  quoted line for every point awarded. It is not a prediction of job
  performance, not an assessment of a person, and not a hiring decision. Do not
  use it to rank or reject candidates; use it to see what a resume does and does
  not show against one posting, and to ask better questions.

Limits are per client address and are reported live by `/api/health`.
"""


def _error_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "required": ["error", "status"],
        "properties": {
            "error": {"type": "string", "description": "A sentence safe to show to the person who uploaded the file."},
            "status": {"type": "integer"},
            "field": {"type": ["string", "null"], "description": "Which input the error is about, when it is about one."},
        },
        "additionalProperties": True,
    }


def _parse_quality_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "description": "What the parser actually read, and the rule that scored it. Shown next to the result so a bad extraction is visible instead of silently scoring nothing.",
        "properties": {
            "score": {"type": "integer", "minimum": 0, "maximum": 100},
            "label": {"type": "string", "enum": ["high", "partial", "low"]},
            "lines": {"type": "integer"},
            "sections": {"type": "array", "items": {"type": "string"}},
            "checks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "passed": {"type": "boolean"},
                        "penalty": {"type": "integer"},
                        "detail": {"type": "string"},
                    },
                },
            },
            "method": {"type": "string", "description": "The scoring rule in words, so the number can be checked."},
        },
    }


def _skill_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "required": ["skill", "category", "priority", "weight", "credit", "status"],
        "properties": {
            "skill": {"type": "string", "description": "The dictionary's name for the skill, not the resume's spelling."},
            "category": {"type": "string"},
            "priority": {"type": "string", "enum": ["required", "preferred"]},
            "priority_source": {"type": "string", "description": "Why the requirement was read as required or preferred."},
            "weight": {"type": "number"},
            "credit": {"type": "number", "description": "Fraction of the weight awarded: 1 proven, 0.5 listed without evidence, 0 missing."},
            "status": {"type": "string", "enum": ["proven", "listed", "missing"]},
            "jd_line": {"type": "string", "description": "The line of the job description this requirement came from."},
            "jd_line_index": {"type": "integer"},
            "jd_matched_text": {"type": "string"},
            "evidence": {
                "type": "array",
                "description": "Resume lines that prove the skill, quoted verbatim. Empty for a missing skill.",
                "items": {
                    "type": "object",
                    "properties": {
                        "line": {"type": "string"},
                        "line_index": {"type": "integer"},
                        "section": {"type": ["string", "null"]},
                        "kind": {"type": "string"},
                    },
                },
            },
        },
    }


def _analysis_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "required": ["resume", "job", "score", "proven", "not_proven"],
        "properties": {
            "resume": {
                "type": "object",
                "properties": {
                    "name": {"type": ["string", "null"]},
                    "chars": {"type": "integer"},
                    "lines": {"type": "integer"},
                    "sections": {"type": "array", "items": {"type": "string"}},
                    "parse_quality": _parse_quality_schema(),
                },
            },
            "job": {
                "type": "object",
                "properties": {
                    "name": {"type": ["string", "null"]},
                    "chars": {"type": "integer"},
                    "lines": {"type": "integer"},
                    "requirements": {"type": "integer"},
                    "required": {"type": "integer"},
                    "preferred": {"type": "integer"},
                    "parse_quality": _parse_quality_schema(),
                },
            },
            "score": {
                "type": "object",
                "required": ["value", "verdict", "method"],
                "properties": {
                    "value": {"type": "number", "minimum": 0, "maximum": 100},
                    "numerator": {"type": "number"},
                    "denominator": {"type": "number"},
                    "verdict": {"type": "string"},
                    "weights": {"type": "object", "properties": {"required": {"type": "number"}, "preferred": {"type": "number"}}},
                    "credit": {"type": "object", "properties": {"proven": {"type": "number"}, "listed": {"type": "number"}, "missing": {"type": "number"}}},
                    "bands": {"type": "array", "items": {"type": "array"}},
                    "counts": {"type": "object"},
                    "method": {"type": "string", "description": "The arithmetic, stated so anyone can recompute the number from the buckets."},
                },
            },
            "proven": {"type": "array", "items": _skill_schema()},
            "not_proven": {"type": "array", "items": _skill_schema()},
            "by_category": {"type": "array", "items": {"type": "object"}},
            "resume_skills_not_requested": {"type": "array", "items": {"type": "object"}},
            "warnings": {"type": "array", "items": {"type": "string"}},
        },
    }


def _json_body() -> dict[str, Any]:
    return {
        "required": ["resume_text", "jd_text"],
        "properties": {
            "resume_text": {"type": "string", "description": "The resume as text. Preferred for a server-to-server call: no extraction step, no ambiguity."},
            "jd_text": {"type": "string"},
        },
    }


def build_spec(server_url: str | None = None) -> dict[str, Any]:
    """The OpenAPI document. Pure data: the same call answers the route and the tests."""
    spec: dict[str, Any] = {
        "openapi": "3.1.0",
        "info": {
            "title": "SkillSnap API",
            "version": config.APP_VERSION,
            "summary": "Resume to job description evidence, with the quoted line for every point awarded.",
            "description": DESCRIPTION,
            "license": {"name": "See the repository", "identifier": "MIT"},
        },
        "servers": [{"url": server_url or "/", "description": "This deployment"}],
        "paths": {
            "/api/health": {
                "get": {
                    "summary": "Status, limits and dictionary size",
                    "description": "Also the warm-up call: the hosted API sleeps when idle, so call this first and allow a cold start.",
                    "operationId": "getHealth",
                    "responses": {
                        "200": {
                            "description": "Service is up.",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "status": {"type": "string"},
                                            "service": {"type": "string"},
                                            "version": {"type": "string"},
                                            "time": {"type": "string", "format": "date-time"},
                                            "lexicon": {"type": "object"},
                                            "evaluation_available": {"type": "boolean"},
                                            "limits": {
                                                "type": "object",
                                                "properties": {
                                                    "rate_limit_enabled": {"type": "boolean"},
                                                    "analyze": {"type": "object"},
                                                    "all_api": {"type": "object"},
                                                    "max_upload_bytes": {"type": "integer"},
                                                    "max_text_chars": {"type": "integer"},
                                                },
                                            },
                                        },
                                    }
                                }
                            },
                        }
                    },
                }
            },
            "/api/lexicon": {
                "get": {
                    "summary": "The skill dictionary",
                    "description": "Every skill, its category and its aliases. Read it before you interpret a result: a skill the dictionary does not list cannot appear in the score, and that is a limit of this tool, not of the candidate.",
                    "operationId": "getLexicon",
                    "responses": {
                        "200": {
                            "description": "The dictionary as loaded by this deployment.",
                            "content": {"application/json": {"schema": {"type": "object"}}},
                        }
                    },
                }
            },
            "/api/analyze": {
                "post": {
                    "summary": "Analyse a resume against one job description",
                    "description": (
                        "Send two documents, get the score with its arithmetic, the requirements that are proven "
                        "(with the quoted resume line), those listed without evidence, and those missing. "
                        "Nothing is stored. The score is not an assessment of a person and not a hiring decision."
                    ),
                    "operationId": "analyze",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {"schema": _json_body()},
                            "multipart/form-data": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "resume_text": {"type": "string"},
                                        "jd_text": {"type": "string"},
                                        "resume_file": {
                                            "type": "string",
                                            "format": "binary",
                                            "description": "A .pdf, .docx, .txt or .md file. Read in memory and discarded; nothing is written to disk or storage.",
                                        },
                                        "jd_file": {"type": "string", "format": "binary"},
                                    },
                                }
                            },
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "The analysis.",
                            "headers": {"X-Request-Id": {"schema": {"type": "string"}, "description": "Quote this when reporting a problem."}},
                            "content": {"application/json": {"schema": _analysis_schema()}},
                        },
                        "413": {"description": "A file is larger than the limit reported by /api/health.", "content": {"application/json": {"schema": _error_schema()}}},
                        "422": {"description": "A document could not be read, or the job description lists no skill the dictionary knows. The message is written to be shown to the person who uploaded it.", "content": {"application/json": {"schema": _error_schema()}}},
                        "429": {"description": "Rate limited. The response says how long to wait.", "content": {"application/json": {"schema": _error_schema()}}},
                    },
                }
            },
            "/api/evaluation": {
                "get": {
                    "summary": "The measured evaluation",
                    "description": "The metrics file produced by the evaluation run in this deployment: the adversarial pairs, the PDF round-trip, the extraction comparison. Served as written, not summarised.",
                    "operationId": "getEvaluation",
                    "responses": {
                        "200": {"description": "The metrics.", "content": {"application/json": {"schema": {"type": "object"}}}},
                        "404": {"description": "No evaluation has been run for this deployment.", "content": {"application/json": {"schema": _error_schema()}}},
                    },
                }
            },
            "/api/sample": {
                "get": {
                    "summary": "A bundled resume and job description pair",
                    "operationId": "getSample",
                    "responses": {"200": {"description": "One pair from the measured fixture set.", "content": {"application/json": {"schema": {"type": "object"}}}}},
                }
            },
            "/api/openapi.json": {
                "get": {
                    "summary": "This document",
                    "operationId": "getOpenApi",
                    "responses": {"200": {"description": "The OpenAPI contract for this deployment.", "content": {"application/json": {"schema": {"type": "object"}}}}},
                }
            },
        },
        "components": {"schemas": {"Error": _error_schema(), "Analysis": _analysis_schema()}},
    }
    return spec
