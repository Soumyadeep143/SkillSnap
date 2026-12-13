"""HTTP API for SkillSnap."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, jsonify, request

from . import config, lexicon, match
from .extract import EmptyDocument, UnsupportedFormat, extract_text

bp = Blueprint("api", __name__, url_prefix="/api")


def _error(message: str, status: int = 400, field: str | None = None, **extra: Any):
    payload = {"error": message, "status": status, "field": field}
    payload.update(extra)
    return jsonify(payload), status


def _document(file_key: str, text_key: str, label: str) -> tuple[str, str]:
    upload = request.files.get(file_key)
    if upload is not None and upload.filename:
        data = upload.read()
        if not data:
            raise ValueError(f"The {label} file is empty")
        if len(data) > config.MAX_UPLOAD_BYTES:
            raise ValueError(f"The {label} file is larger than {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
        return extract_text(data, upload.filename), upload.filename

    text = (request.form.get(text_key) or "").strip()
    if not text:
        raise ValueError(f"Provide the {label} as a PDF or .txt file, or paste its text")
    if len(text) > config.MAX_TEXT_CHARS:
        raise ValueError(f"The {label} text is longer than {config.MAX_TEXT_CHARS:,} characters")
    return text, ""


@bp.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "skillsnap-api",
            "version": config.APP_VERSION,
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "lexicon": lexicon.summary(),
            "evaluation_available": config.METRICS_PATH.exists(),
        }
    )


@bp.get("/lexicon")
def get_lexicon():
    return jsonify(
        {
            **lexicon.summary(),
            "entries": [
                {"skill": skill, "category": category, "aliases": list(aliases)}
                for skill, (category, aliases) in sorted(lexicon.SKILLS.items())
            ],
        }
    )


@bp.post("/analyze")
def analyze():
    if request.is_json:
        body = request.get_json(silent=True) or {}
        resume_text = (body.get("resume_text") or "").strip()
        jd_text = (body.get("jd_text") or "").strip()
        if not resume_text:
            return _error("Paste the resume text or upload a file", 400, "resume")
        if not jd_text:
            return _error("Paste the job description text or upload a file", 400, "jd")
        resume_name, jd_name = body.get("resume_name") or "", body.get("jd_name") or ""
    else:
        resume_text, resume_name = _document("resume_file", "resume_text", "resume")
        jd_text, jd_name = _document("jd_file", "jd_text", "job description")

    try:
        result = match.analyze(resume_text, jd_text, resume_name, jd_name)
    except (UnsupportedFormat, EmptyDocument, match.NoRequirements) as exc:
        return _error(str(exc), 422)

    result["meta"] = {
        "version": config.APP_VERSION,
        "lexicon": lexicon.summary(),
        "analysed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    return jsonify(result)


@bp.get("/evaluation")
def evaluation():
    if not config.METRICS_PATH.exists():
        return _error(
            "No evaluation has been run for this deployment yet. Run `python -m skillsnap.evaluate` in backend/.",
            404,
            "metrics",
        )
    payload = json.loads(config.METRICS_PATH.read_text(encoding="utf-8"))
    return jsonify(payload)


@bp.get("/sample")
def sample():
    path = config.FIXTURE_DIR / "pairs.json"
    if not path.exists():
        return _error("No sample fixture is bundled with this deployment", 404, "fixtures")
    pairs = json.loads(path.read_text(encoding="utf-8"))["pairs"]
    first = pairs[0]
    return jsonify(
        {
            "id": first["id"],
            "title": first["title"],
            "resume_text": first["resume_text"],
            "jd_text": first["jd_text"],
            "note": "Bundled test pair. Its expected outcome is part of the measured evaluation.",
        }
    )
