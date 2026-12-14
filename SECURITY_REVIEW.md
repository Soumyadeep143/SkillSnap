# Security review

Scope: the SkillSnap API and web app as deployed at `skillsnap-api-wgei.onrender.com`
and `skillsnap-soumyadeep.vercel.app`. This is a review of the code and the live
behaviour. **It is not a penetration test, and no third-party audit has been
performed.**

## What the system holds

Nothing about a person, by design. No account, no database, no stored document,
no cookie, no session, no analytics identifier. An analysis is computed from the
request body and discarded. That removes most of the usual surface: there is no
stored data to breach, no credential to steal, and no cross-user access to get
wrong.

The remaining surface is **availability and compute**: an endpoint that parses
uploaded files and is open to the internet.

## Tested and enforced

| Control | Where | How it is verified |
| :-- | :-- | :-- |
| Upload type allowlist (`.pdf`, `.txt`, `.md`, `.text`) | `api.py::_document` | `tests/test_limits.py::test_upload_with_wrong_extension_is_refused_before_parsing` |
| A `.pdf` must carry a `%PDF-` header | `api.py::_document` | `test_pdf_without_a_pdf_header_is_refused` |
| Upload size cap (2 MB default), enforced while reading the stream | `api.py`, `config.MAX_UPLOAD_BYTES` | `test_oversized_body_is_refused_with_json` (413) |
| Pasted text cap (200,000 chars) | `api.py::_document` | `config.MAX_TEXT_CHARS`, returned as 400 |
| Per-client rate limit on `/api/analyze` (12/min) | `ratelimit.py` | `test_analyze_is_rate_limited_per_client`, `test_rate_limit_is_per_forwarded_client` |
| Per-client rate limit on all of `/api` (120/min) | `api.py` | same module, global limiter |
| Rate limits can be switched off deliberately, not by accident | `RATE_LIMIT_ENABLED` | `test_limits_can_be_switched_off` |
| No caching of an analysis | `Cache-Control: no-store` | `test_analysis_is_not_cacheable_and_says_what_it_does_with_the_documents` |
| Nothing written to disk | in-memory parsing only | `test_analyze_leaves_nothing_on_disk` (tree snapshot before/after, text and PDF) |
| Scanned PDF refused rather than scored | `extract.py` | `test_scanned_pdf_is_reported_rather_than_scored`, and through the API |
| Password-protected PDF refused | `extract.py` | `test_password_protected_pdf_is_refused` |
| Errors do not leak internals | `__init__.py` handlers | 500 returns a generic message; tracebacks stay in the Render log |
| No secret in the repo | `.gitignore`, `.env.example` | the app needs no key at all |

## Known limits, stated rather than hidden

1. **The rate limiter is per process.** Two gunicorn workers keep two counters, so
   a client can reach up to twice the configured limit, and a restart clears them.
   It stops one script from monopolising the service; it is not a distributed
   quota. Fixing it properly needs a shared store (Redis or similar), which is
   infrastructure this project does not otherwise need.
2. **`X-Forwarded-For` is trusted for client identity.** That is correct behind
   Render's proxy, which sets it. Run this app directly on the internet and a
   client could forge the header to get a fresh bucket per request. The deployment
   is the former, and `SECURITY_REVIEW.md` names the assumption instead of
   pretending it does not exist.
3. **No authentication.** There is no account to authenticate and no data behind
   the endpoint, so a key would protect nothing but compute. The limits are the
   control. If the API ever gains per-user history, it needs authentication first.
4. **PDF parsing is a parser on untrusted input.** `pypdf` runs on bytes from
   anyone. It is pinned to a version range, uploads are capped at 2 MB, and the
   work is rate limited, but a parser bug remains a parser bug. Sandboxing the
   parser in a separate process is the next step if this ever handles volume.
5. **The CSP is set at the host, not by the app.** `frontend/vercel.json` sends
   `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline';
   font-src 'self'; img-src 'self' data:; connect-src 'self'
   https://skillsnap-api-wgei.onrender.com; object-src 'none'; base-uri 'none';
   form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests`, with
   `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` and `nosniff`.
   `style-src 'unsafe-inline'` is needed because React sets inline `style`
   attributes; removing it means moving every inline style into the stylesheet,
   which is worth doing but is not done. The policy was verified by serving the
   production build with the exact headers and running the full browser suite
   against it (29/29, `TEST_REPORT.md` 5c); it reaches the live site with the next
   deployment.
6. **The dependency audit is manual.** `pip-audit` and `npm audit` are run and
   recorded in `TEST_REPORT.md` 5e, but nothing runs them on a schedule: that is
   the CI item blocked on token scope.
7. **`reportlab` and `pillow` are release tools, not server dependencies.** The
   API never imports them; they generate the evaluation's PDFs. They were in
   `requirements.txt` until this pass, which put `pillow` 12.3.0 and its eight
   advisories on the server for no reason. Production is now Flask, pypdf and
   gunicorn, and `pip-audit -r requirements.txt` reports no known
   vulnerabilities. The dev set still carries the pillow advisories because the
   fix (13.0.0) is not published yet.

## What changed in this pass, and why it mattered

- `/api/analyze` was open and unmetered. It accepts a file upload, so anyone could
  spend the instance's CPU. It is now limited per client, with `Retry-After`.
- A `.docx` used to be read into memory and parsed before being refused. The type
  is now checked first.
- A file named `.pdf` that is not a PDF used to reach the parser. It is refused
  with a sentence a user can act on.
- The upload size limit existed in Flask's config but was not enforced on the read
  path; it is now.
- Analysis responses were cacheable. They now say `no-store`.

## Data retention, in one sentence

Neither document is stored: the text is held in memory for the length of the
request and discarded when it ends. The API says this in every analysis response
(`meta.retention`), and a test asserts that an analysis leaves the file tree
unchanged.

## Known tooling advisory, deliberately not fixed yet

`npm audit` on the frontend reports two advisories, both real, both in the
development toolchain rather than in what ships:

| Package | Severity | Advisory | Where it lives |
| :-- | :-- | :-- | :-- |
| vite <= 6.4.3 | high | Path traversal in optimized-deps `.map` handling | the Vite dev server |
| esbuild <= 0.24.2 | moderate | Dev server accepts cross-site requests and returns the response | the Vite dev server |

Neither is in the deployed artifact. The production build is eight static files
(`index.html`, one JS, one CSS, four fonts, `favicon.svg`) served by Vercel; there
is no dev server in production and no code from either advisory in the bundle.
The only fix is vite 8, a major upgrade that changes the plugin API and could
break the build.

Revisit the next time the frontend is touched for a real feature. Making a major
upgrade during a deployment freeze, to close a vulnerability that does not exist
in the deployed artifact, trades a real risk (a broken build nobody can deploy a
fix for) for an imaginary one.

