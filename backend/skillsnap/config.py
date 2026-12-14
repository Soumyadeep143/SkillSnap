"""Runtime configuration."""
from __future__ import annotations

import os
from pathlib import Path

APP_VERSION = "1.0.0"

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent
FIXTURE_DIR = Path(os.getenv("FIXTURE_DIR") or (BACKEND_DIR / "fixtures"))
METRICS_PATH = Path(os.getenv("METRICS_PATH") or (BACKEND_DIR / "metrics.json"))

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(2 * 1024 * 1024)))
MAX_TEXT_CHARS = int(os.getenv("MAX_TEXT_CHARS", "200000"))

# Only these are accepted as uploads. A .docx or an image is refused before it is parsed.
ALLOWED_UPLOAD_SUFFIXES = (".pdf", ".docx", ".txt", ".md", ".text")

# Rate limits, as "requests/seconds". In-process counters: see skillsnap/ratelimit.py.
RATE_LIMIT_ANALYZE = os.getenv("RATE_LIMIT_ANALYZE", "12/60")
RATE_LIMIT_GLOBAL = os.getenv("RATE_LIMIT_GLOBAL", "120/60")
RATE_LIMIT_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "1").strip().lower() not in {"0", "false", "no", "off"}


def allowed_origins() -> list[str]:
    """Browser origins allowed to call /api/*.

    This API is public, credential-free and read/compute only, so the default is
    any origin; an operator narrows it with ALLOWED_ORIGINS.
    """
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if not raw or raw == "*":
        return ["*"]
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()] or ["*"]
