# API inventory

Base URL: `https://skillsnap-api-wgei.onrender.com`. Locally `http://127.0.0.1:5000`.
All responses are JSON. All errors share the shape `{"error": str, "status": int, "field": str|null}`
with extra keys where noted.

| Method | Path | Purpose |
| :-- | :-- | :-- |
| GET | `/api/health` | Status, version, lexicon summary, the live limits, whether metrics exist |
| GET | `/api/lexicon` | Every skill, category and alias, for inspection |
| POST | `/api/analyze` | The product: two documents in, score and evidence out |
| GET | `/api/evaluation` | The measured metrics file, served as written by the generator |
| GET | `/api/sample` | A bundled resume/JD pair for the demo button |
| GET | `/api/openapi.json` | The OpenAPI 3.1 contract for every route above, served by the deployment itself |

## GET /api/health

No parameters. Used by the Render health check and by the browser to warm the
instance.

```json
{
  "status": "ok",
  "service": "skillsnap-api",
  "version": "1.0.0",
  "time": "2026-12-13T12:59:38+00:00",
  "lexicon": { "skills": 89, "aliases": 207, "categories": {...}, "implies": {...}, "note": "..." },
  "evaluation_available": true,
  "limits": {
    "rate_limit_enabled": true,
    "analyze": { "requests": 12, "window_seconds": 60 },
    "all_api": { "requests": 120, "window_seconds": 60 },
    "max_upload_bytes": 2097152,
    "max_text_chars": 200000
  }
}
```

## GET /api/lexicon

`{...summary, entries: [{skill, category, aliases[]}]}`. Read-only inspection of
the dictionary, so a user can see whether a skill they care about is even known.

## POST /api/analyze

Accepts either `multipart/form-data` or `application/json`.

| Input | Type | Notes |
| :-- | :-- | :-- |
| `resume_file` | file | `.pdf`, `.txt`, `.md`, `.text` only |
| `resume_text` | string | at least 40 characters in practice; hard cap 200,000 |
| `jd_file` | file | same rules |
| `jd_text` | string | same rules |

For JSON: `{resume_text, jd_text, resume_name?, jd_name?}`.

Response (abridged; `frontend/src/types.ts` is the full contract):

```json
{
  "resume": { "name": null, "chars": 101, "lines": 4, "sections": ["experience","skills"],
              "parse_quality": { "score": 100, "label": "high", "lines": 4, "sections": [...],
                                 "checks": [{"name","passed","penalty","detail"}], "method": "..." } },
  "job":    { "name": null, "chars": 65, "lines": 1, "requirements": 3, "required": 3, "preferred": 0,
              "parse_quality": { ... } },
  "score":  { "value": 46.7, "numerator": 4.2, "denominator": 9.0, "verdict": "weak",
              "weights": {"required": 3.0, "preferred": 1.0},
              "credit": {"proven": 1.0, "listed": 0.4, "missing": 0.0},
              "bands": [[75.0,"strong"],[55.0,"partial"],[0.0,"weak"]],
              "method": "...", "counts": {"proven","not_proven","missing","listed_only"} },
  "proven": [ { "skill","category","priority","weight","credit","status",
                "jd_line","jd_line_index","jd_matched_text","priority_source",
                "evidence": [{"line_index","line","kind","matched_text","section"}] } ],
  "not_proven": [ ... same shape ... ],
  "by_category": [ {"category","proven","total","earned","weight","ratio"} ],
  "resume_skills_not_requested": [ {"skill","category","line","line_index"} ],
  "warnings": [ "..." ],
  "meta": { "version": "1.0.0", "lexicon": {...}, "analysed_at": "...",
            "retention": "Neither document is stored. The text is held in memory for this request and discarded." }
}
```

Status codes:

| Code | When | Body extra |
| :-- | :-- | :-- |
| 200 | scored | — |
| 400 | a document is missing or a text field is over the character cap | `field` names the input |
| 413 | the request body is over `MAX_UPLOAD_BYTES` | message states the limit |
| 422 | wrong file type, a `.pdf` with no PDF header, an empty file, a scanned PDF with no text layer, a password-protected PDF, or a job description with no known skill | message says which, in words a user can act on |
| 429 | rate limited | `retry_after` seconds, `limit: {requests, window_seconds}`, and a `Retry-After` header |
| 500 | unhandled | generic message; the traceback stays in the Render log |

Headers on `/api/analyze`: `Cache-Control: no-store` (a resume must not be
cached), plus `X-RateLimit-Limit` / `X-RateLimit-Remaining` and `Retry-After` on a
429. CORS: `Access-Control-Allow-Origin: *` unless `ALLOWED_ORIGINS` names
origins; the API holds no credentials, so `*` is the honest default.

Measured latency, live, warm instance: `/api/health` 0.16s, `/api/analyze`
0.29s for a four-line resume. A cold free Render instance adds its wake-up time
before the first request completes.

## GET /api/evaluation

Serves `backend/metrics.json` exactly as `python -m skillsnap.evaluate` wrote it.
404 with a readable message if the file is missing, so a deployment that forgot
to generate it says so instead of pretending.

## GET /api/sample

`{id, title, resume_text, jd_text, note}` — the first labelled pair. The note
says it is a bundled test pair whose expected outcome is part of the measurement.

## Environment variables

| Where | Name | Default | Purpose |
| :-- | :-- | :-- | :-- |
| Render | `ALLOWED_ORIGINS` | `*` | Comma-separated browser origins |
| Render | `MAX_UPLOAD_BYTES` | `2097152` | Upload cap, also enforced while reading |
| Render | `MAX_TEXT_CHARS` | `200000` | Pasted-text cap |
| Render | `RATE_LIMIT_ANALYZE` | `12/60` | Analyses per client per window |
| Render | `RATE_LIMIT_GLOBAL` | `120/60` | All `/api` requests per client per window |
| Render | `RATE_LIMIT_ENABLED` | `1` | Set `0` to switch limits off (tests do this) |
| Vercel | `VITE_API_BASE_URL` | — | API origin, baked at build time |

No secret is required by either service.

## GET /api/openapi.json

The contract for every route in this file, as OpenAPI 3.1. `tests/test_openapi.py`
compares its paths against the Flask URL map in both directions, so a route
cannot ship undocumented and the document cannot describe a route that does not
exist. The description carries the two limits a caller must not assume away:
nothing is stored, and the score is not an assessment of a person or a hiring
decision.

Accepted upload types on `POST /api/analyze` are `.pdf`, `.docx`, `.txt` and
`.md`, up to `max_upload_bytes`. A `.docx` is read with the standard library
(`word/document.xml` out of the zip, list paragraphs kept as bullets), so no new
dependency sits in the request path. A password-protected `.docx`, an old binary
`.doc`, and a damaged file each get their own refusal message rather than a
score.
