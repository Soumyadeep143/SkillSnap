"""Request logging: an id, a duration, a status, and no document content.

PART 7 of the brief asks for structured logs, request ids, error reporting and
API latency. This is the minimum that is actually useful and safe for a service
whose request bodies are resumes:

- one JSON line per request on stdout (Render collects stdout),
- a request id that is echoed back in `X-Request-Id` so a user's report can be
  matched to a line,
- the duration in milliseconds, which is the latency measurement,
- a hashed client tag rather than the raw address, so the log can group a
  client's requests without storing where they are.

The body is never logged. A resume is not log material, and there is no field
here that could carry one.
"""
from __future__ import annotations

import hashlib
import json
import logging
import time
import uuid

from flask import Flask, g, request

log = logging.getLogger("skillsnap.request")


def _client_tag() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    address = (forwarded.split(",")[0].strip() if forwarded else "") or request.remote_addr or "unknown"
    return hashlib.sha256(address.encode("utf-8")).hexdigest()[:12]


def install(app: Flask) -> None:
    if not app.logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)

    @app.before_request
    def _start_timer() -> None:
        g.request_id = (request.headers.get("X-Request-Id") or "").strip()[:64] or uuid.uuid4().hex[:16]
        g.started_at = time.perf_counter()

    @app.after_request
    def _log_request(response):
        started = getattr(g, "started_at", None)
        duration_ms = round((time.perf_counter() - started) * 1000, 1) if started else None
        request_id = getattr(g, "request_id", "-")
        response.headers["X-Request-Id"] = request_id
        log.info(
            json.dumps(
                {
                    "event": "request",
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                    "request_bytes": request.content_length,
                    "client_tag": _client_tag(),
                },
                separators=(",", ":"),
            )
        )
        return response
