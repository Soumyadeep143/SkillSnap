# Architecture

## Shape

```
browser (React 18 + TS, Vite build on Vercel)
   │  POST /api/analyze (multipart or JSON)
   ▼
Flask app (Render, gunicorn, 2 workers)
   ├── extract.py        bytes → text → numbered lines with sections
   ├── lexicon.py        89 skills, 207 aliases, word-boundary regexes
   ├── requirements.py   what the JD asks for, and its priority
   ├── evidence.py       the resume lines that support each requirement
   ├── match.py          the score, its arithmetic, the two buckets
   └── parse_quality.py  how well each document parsed, by stated rules
```

Two stateless services and no database. That is the whole system.

## Why no database

The product answers a question about two documents a user has in front of them.
There is no history, no account, no shareable result and no stored document, so
there is nothing to persist. The absence is also the privacy answer: a resume is
parsed from memory inside one request and discarded, and
`tests/test_parsing.py::test_analyze_leaves_nothing_on_disk` asserts the file tree
is unchanged after both a text and a PDF analysis.

The cost: no saved analyses, no usage analytics, no way to reproduce a specific
user's result later. All three would need a deliberate product decision.

## Request lifecycle of an analysis

1. **Rate limit** — two sliding windows, per client: 12 analyses/min and 120 API
   requests/min. The client is the first hop of `X-Forwarded-For` (what Render
   adds), else the socket address. Refusal is 429 with `Retry-After`.
2. **Read** — for uploads, the extension is checked against an allowlist before
   anything is parsed, the stream is read with a hard cap, and a `.pdf` must
   carry `%PDF-` in its first kilobyte. Text inputs are length-capped.
3. **Extract** — `pypdf` for PDFs, UTF-8 (latin-1 fallback) for text. Lines are
   numbered, bullets are detected, and headings are mapped to a small set of
   sections (summary, experience, projects, skills, education, requirements,
   preferred). A PDF with no text layer raises `EmptyDocument` with the word
   "scan" in it; a password-protected one raises `UnsupportedFormat`.
4. **Requirements** — every dictionary hit in the JD becomes a requirement.
   Priority is `preferred` when the line sits under a preferred heading or says
   "nice to have"; otherwise `required`.
5. **Evidence** — for each requirement, every resume line containing the skill
   (or a skill that implies it, such as PostgreSQL → SQL). A line in a bare
   skills list is `listed`, anything else is `proven`. Proven lines are sorted by
   word count, so the richest line is quoted first.
6. **Score** — `100 × Σ(weight × credit) / Σ(weight)`, weight 3 for required and
   1 for preferred, credit 1.0 / 0.4 / 0.0. The numerator and denominator are
   returned and printed, so the number can be checked by hand.
7. **Parse quality** — five checks with fixed penalties produce a 0–100 reading
   per document. Rules, not a model, and the rules are printed in the response.
8. **Respond** — `Cache-Control: no-store`, a `retention` sentence in `meta`.

Everything in step 3 onwards is pure: same input, same output, no clock, no
randomness, no network.

## Observability

One JSON line per request on stdout, which Render collects:

```json
{"event":"request","request_id":"4d7c33c5a7c649ab","method":"POST","path":"/api/analyze",
 "status":429,"duration_ms":0.1,"request_bytes":1546,"client_tag":"12ca17b49af2"}
```

The request id is generated (or taken from an inbound `X-Request-Id`) and echoed
in the response header, so a user's report can be matched to a line. The client is
a 12-character hash of the address, enough to group a client's requests and to
debug a rate limit without storing where anyone is. The body is never logged:
`tests/test_observability.py` posts a unique marker and asserts it appears in no
log record.

There is no error reporter and no dashboard. For a single stateless service with
a health endpoint and request logs, adding one would be infrastructure without a
reader.

## Why dictionary matching, not a model

Every claim in the product has to be checkable by eye. A quoted line either
contains the characters that matched or it does not, and
`tests/test_parsing.py::test_every_quoted_line_is_verbatim_from_its_document`
asserts exactly that for every pair in the fixture set. A model would make the
output smoother and the claims unfalsifiable, and it would put a key, a cost and
a latency tail into a tool whose whole argument is "look at the line".

The cost is visible and stated: the dictionary is finite, so a skill it does not
know is invisible to the score, and `Go` and `R` are not matched at all.

## The evaluation harness

`backend/skillsnap/evaluate.py` runs the same `match.analyze()` the API uses over
`backend/fixtures/pairs.json`, and re-runs every pair from a generated PDF through
the real extractor, so the PDF path is measured rather than assumed. It writes
`backend/metrics.json`, which `/api/evaluation` serves verbatim. The file records
the commit it ran on (`git_commit`), so a published number can be tied to code.

The labels were written alongside the dictionary. That is a real limitation, and
the page says so rather than calling 94.9% an accuracy claim on hiring.

## Deployment

- **Vercel** builds `frontend/` with `VITE_API_BASE_URL` baked in, output `dist`.
  A push to `main` deploys. No server-side code, no edge functions.
- **Render** runs `gunicorn app:app --workers 2 --timeout 120` from `backend/`,
  health check `/api/health`. The free instance sleeps when idle.
- `requirements.txt` is what the server needs to answer a request. `reportlab`
  and `pytest` are in `requirements-dev.txt`, because they generate and check the
  evaluation at release time and a request never touches them.
- Two gunicorn workers mean two independent rate-limit counters, so a client can
  reach up to twice the configured limit. Stated in `SECURITY_REVIEW.md` rather
  than papered over.

## Failure modes and what happens

| Failure | What the user sees |
| :-- | :-- |
| API asleep (cold start) | The button says "Reading both documents…", and after 4 seconds a line explains the instance sleeps and can take up to a minute. The client waits 120 seconds before giving up |
| API down | "The API could not be reached. Check the connection and try again." with a retry |
| Scanned PDF | 422 naming the problem and suggesting pasting the text |
| Wrong file type | Refused by the picker, and again by the server if it gets through |
| Job description with no known skill | 422 explaining it is a limit of the tool, not a verdict on the job |
| Rate limited | 429 with the wait in seconds, shown in the error state |
| Bad parse that still produces text | The parse summary shows the failed checks, so a bad score is not silently blamed on the resume |
