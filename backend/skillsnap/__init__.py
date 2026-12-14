"""SkillSnap application factory."""
from __future__ import annotations

import logging
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from . import config, observability

log = logging.getLogger("skillsnap")


def create_app() -> Flask:
    from .api import bp as api_bp
    from .extract import EmptyDocument, UnsupportedFormat

    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_BYTES
    app.json.sort_keys = False

    app.register_blueprint(api_bp)
    observability.install(app)
    _register_frontend(app)

    @app.errorhandler(UnsupportedFormat)
    @app.errorhandler(EmptyDocument)
    def _unprocessable(exc: ValueError):
        return jsonify({"error": str(exc), "status": 422}), 422

    @app.errorhandler(ValueError)
    def _value_error(exc: ValueError):
        return jsonify({"error": str(exc), "status": 400}), 400

    @app.errorhandler(404)
    def _not_found(_exc):
        return jsonify({"error": "Not found", "status": 404}), 404

    @app.errorhandler(405)
    def _not_allowed(_exc):
        return jsonify({"error": "Method not allowed", "status": 405}), 405

    @app.errorhandler(413)
    def _too_large(_exc):
        limit_mb = config.MAX_UPLOAD_BYTES // (1024 * 1024)
        return jsonify({"error": f"That file is larger than {limit_mb} MB", "status": 413}), 413

    @app.errorhandler(500)
    def _server_error(_exc):
        return jsonify({"error": "Internal server error", "status": 500}), 500

    @app.after_request
    def _headers(response):
        if request.path.startswith("/api/"):
            origin = request.headers.get("Origin")
            allowed = config.allowed_origins()
            if origin and ("*" in allowed or origin.rstrip("/") in allowed):
                response.headers["Access-Control-Allow-Origin"] = "*" if "*" in allowed else origin
                response.headers["Vary"] = "Origin"
                response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
                response.headers["Access-Control-Allow-Headers"] = "Content-Type"
                response.headers["Access-Control-Max-Age"] = "86400"
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # The host's health probe path, which is not the same thing as the API's
    # health endpoint. Render probes /health by default; without an explicit
    # route that path is either a 404 or, worse, the single-page catch-all
    # returning index.html with a 200, which looks healthy to a status-code
    # probe and is not a health answer at all. Declared here, before the
    # frontend routes, so it exists with or without a local build.
    @app.get("/health")
    def health_probe():
        return jsonify(
            {
                "status": "ok",
                "service": "skillsnap-api",
                "version": config.APP_VERSION,
            }
        )

    return app


def _register_frontend(app: Flask) -> None:
    dist = Path(config.REPO_DIR) / "frontend" / "dist"
    if not dist.is_dir():
        return

    @app.get("/")
    def index():  # pragma: no cover - needs a local build
        return send_from_directory(dist, "index.html")

    @app.get("/<path:path>")
    def frontend_asset(path: str):  # pragma: no cover
        if path.startswith("api/"):
            return jsonify({"error": "Not found", "status": 404}), 404
        candidate = dist / path
        if candidate.is_file():
            return send_from_directory(dist, path)
        return send_from_directory(dist, "index.html")
