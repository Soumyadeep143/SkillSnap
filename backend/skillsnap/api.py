"""HTTP API for SkillSnap."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Blueprint, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from . import config, lexicon, match, openapi
from .extract import EmptyDocument, UnsupportedFormat, extract_text
from .ratelimit import SlidingWindowLimiter, Window

bp = Blueprint("api", __name__, url_prefix="/api")

ANALYZE_WINDOW = Window.parse(config.RATE_LIMIT_ANALYZE, Window(12, 60))
GLOBAL_WINDOW = Window.parse(config.RATE_LIMIT_GLOBAL, Window(120, 60))
_analyze_limiter = SlidingWindowLimiter(ANALYZE_WINDOW)
_global_limiter = SlidingWindowLimiter(GLOBAL_WINDOW)


def _error(message: str, status: int = 400, field: str | None = None, **extra: Any):
    payload = {"error": message, "status": status, "field": field}
    payload.update(extra)
    return jsonify(payload), status


def _client_key() -> str:
    """Best available client identity: the first hop Render adds, else the socket."""
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return request.remote_addr or "unknown"


def _rate_limited(limiter: SlidingWindowLimiter, scope: str):
    """None when the request may proceed, otherwise a 429 response with headers."""
    if not config.RATE_LIMIT_ENABLED:
        return None
    window = limiter.window
    allowed, _remaining, retry_after = limiter.hit(f"{scope}:{_client_key()}")
    if allowed:
        return None
    seconds = max(1, int(round(retry_after)))
    response, status = _error(
        f"Too many requests from this address. The limit is {window.limit} per "
        f"{int(window.seconds)} seconds for {scope}.",
        429,
        retry_after=seconds,
        limit={"requests": window.limit, "window_seconds": int(window.seconds)},
    )
    response.headers["Retry-After"] = str(seconds)
    response.headers["X-RateLimit-Limit"] = str(window.limit)
    response.headers["X-RateLimit-Remaining"] = "0"
    return response, status


def _document(file_key: str, text_key: str, label: str) -> tuple[str, str]:
    upload = request.files.get(file_key)
    if upload is not None and upload.filename:
        filename = upload.filename
        suffix = Path(filename).suffix.lower()
        # Reject the wrong kind of file before reading it, not after parsing it.
        if suffix not in config.ALLOWED_UPLOAD_SUFFIXES:
            raise UnsupportedFormat(
                f"The {label} file has the extension '{suffix or 'none'}'. Upload a PDF, a DOCX or a .txt file, "
                "or paste the text."
            )
        data = upload.stream.read(config.MAX_UPLOAD_BYTES + 1)
        if not data:
            raise EmptyDocument(f"The {label} file is empty")
        if len(data) > config.MAX_UPLOAD_BYTES:
            raise RequestEntityTooLarge()
        if suffix == ".pdf" and b"%PDF-" not in data[:1024]:
            raise UnsupportedFormat(
                f"The {label} file is named .pdf but does not start with a PDF header, so it is probably a "
                "renamed file. Export it as a PDF, or paste the text."
            )
        return extract_text(data, filename), filename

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
            "limits": {
                "rate_limit_enabled": config.RATE_LIMIT_ENABLED,
                "analyze": {"requests": ANALYZE_WINDOW.limit, "window_seconds": int(ANALYZE_WINDOW.seconds)},
                "all_api": {"requests": GLOBAL_WINDOW.limit, "window_seconds": int(GLOBAL_WINDOW.seconds)},
                "max_upload_bytes": config.MAX_UPLOAD_BYTES,
                "max_text_chars": config.MAX_TEXT_CHARS,
            },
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
    limited = _rate_limited(_global_limiter, "the API")
    if limited is not None:
        return limited
    limited = _rate_limited(_analyze_limiter, "analysis")
    if limited is not None:
        return limited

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
        "retention": "Neither document is stored. The text is held in memory for this request and discarded.",
    }
    response = jsonify(result)
    # A resume must not sit in a proxy or browser cache after the tab closes.
    response.headers["Cache-Control"] = "no-store"
    return response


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


@bp.get("/openapi.json")
def openapi_document():
    """The developer contract, as one JSON document."""
    return jsonify(openapi.build_spec())
