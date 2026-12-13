# Production audit

Repository: `Soumyadeep143/SkillSnap`. Audited at `b6a9da7` (the deployed baseline),
after reading every source file, the README, the tests, the fixtures, the metrics
file and the live deployment.

Status vocabulary used here: **PASS** (implemented and verified), **FAIL**
(implemented incorrectly), **MISSING** (required and absent), **BLOCKED** (needs a
credential, an external decision or money), **NOT APPLICABLE** (genuinely
unnecessary for this project).

## 1. What the project is

Paste a resume and a job description. It lists every skill the job description
names, finds the resume line that proves each one, and quotes it. A skill with no
supporting line is reported as not proven. No model is involved in the score: it
is dictionary matching with a pointer back to the characters that produced each
hit.

## 2. Stack

| Layer | What is there |
| :-- | :-- |
| Frontend | React 18.3 + TypeScript 5.5, Vite 5.4, one page, no router, hand-written CSS (one stylesheet, ~330 lines) |
| Backend | Flask 3.1, Python 3.10+, `pypdf` for PDFs, `reportlab` for the evaluation's generated PDFs, gunicorn |
| Data | None. No database, no session, no uploaded file kept |
| External services | None at runtime. No model API, no auth provider, no analytics |
| Frontend hosting | Vercel, root `frontend/`, framework preset Vite, `VITE_API_BASE_URL` baked at build |
| API hosting | Render, root `backend/`, `gunicorn app:app --workers 2 --timeout 120`, health check `/api/health` |
| Tests | pytest (backend), Playwright (browser, added in `21ea082`) |

## 3. Findings

### Frontend

| Item | Status | Evidence |
| :-- | :-- | :-- |
| Framework, entry points, build | PASS | `frontend/src/main.tsx` → `App.tsx`; `npm run build` = `tsc --noEmit && vite build`, clean |
| Routing | NOT APPLICABLE | One page. Results render in place; there is no second view to route to |
| Styling system | PASS | `frontend/src/styles/app.css`, tokens in `:root`, one file, no framework |
| Responsive layout | FAIL → fixed | 58px horizontal overflow at 320, 18px at 360, 3px at 375, caused by a `white-space: nowrap` header chip. See `RESPONSIVE_TEST_REPORT.md` |
| Colour contrast | FAIL → fixed | `--muted-2 #7b8298` measured 3.5–3.8:1 on every surface it was used on; Lighthouse accessibility 96 |
| Layout shift | FAIL → fixed | CLS 0.04 from the webfont swap after a third-party Google Fonts stylesheet |
| Empty, loading, error states | PASS | `States.tsx`; empty state disables the button with a reason, the error state carries a retry, the loading state names the work |
| Form validation | PASS | 40-character minimum on each document, enforced in the UI and again on the server |
| Accessibility basics | PASS | Skip link, labelled inputs, `aria-live` status, `aria-busy` skeleton, focus-visible ring, semantic headings |
| Analytics / monitoring | NOT APPLICABLE | No product decision needs it; Vercel and Render both keep request logs |

### Backend

| Item | Status | Evidence |
| :-- | :-- | :-- |
| API surface | PASS | Five endpoints, documented in `API_INVENTORY.md` |
| Input validation | FAIL → fixed | A `.docx` was read and only refused after parsing; a `.pdf` with no PDF header reached `pypdf`. Both are now refused before parsing, with a reason |
| Upload size | FAIL → fixed | The limit existed (`MAX_CONTENT_LENGTH`) but was not enforced while reading the file stream; now the read is capped |
| Rate limiting | MISSING → added | `/api/analyze` accepted unlimited uploads from any address. Sliding-window per-IP limits now cover it and the whole API |
| Response caching | FAIL → fixed | `/api/analyze` responses carried no cache directive; a resume could sit in an intermediary cache. Now `Cache-Control: no-store` |
| Retention | PASS (by design, now stated) | Nothing is written to disk: the upload is parsed from memory and discarded. `tests/test_parsing.py::test_analyze_leaves_nothing_on_disk` asserts the tree is unchanged |
| Persistence | NOT APPLICABLE | The product answers a question about two documents. There is no account, no history and nothing to store |
| Auth / accounts | NOT APPLICABLE | No user data is stored, so there is no account to protect. The API is public compute with limits; see `SECURITY_REVIEW.md` |
| Background jobs | NOT APPLICABLE | An analysis is ~10ms of CPU. Nothing queues |
| Parse honesty | MISSING → added | A badly extracted PDF scored silently. `parse_quality` now reports five stated checks with a score and the failed checks on the page |
| Evidence integrity | PASS | Every quoted line is verbatim from the input, now asserted for all five fixtures |
| Error handling | PASS | Typed errors map to 400/413/422/429 with a JSON body; the browser shows the message and a retry |
| Evaluation harness | PASS | `python -m skillsnap.evaluate` re-runs the labelled pairs through the real pipeline, including a PDF round-trip |
| Dependency pinning | PASS | `requirements.txt` upper-bounds Flask, pypdf, gunicorn; release tools are separate |
| Dependency audit | MISSING → added | `pip-audit` and `npm audit` run and recorded. Found `pillow` 12.3.0 with eight advisories pulled in by `reportlab`, which the API never imports; moved to the dev set, so the production set audits clean |
| Observability | MISSING → added | One JSON log line per request with a request id, duration and hashed client tag; `X-Request-Id` echoed; the body is never logged. No error reporter: single stateless service, nothing to read it |

### Deployment

| Item | Status | Evidence |
| :-- | :-- | :-- |
| Frontend deployed | PASS | Vercel, `skillsnap-soumyadeep.vercel.app`, HTTP 200 |
| API deployed | PASS | Render, `skillsnap-api-wgei.onrender.com`, `/api/health` 200 in 0.16s |
| Frontend points at the live API | PASS | The served bundle contains `https://skillsnap-api-wgei.onrender.com` and nothing else |
| Auto-deploy on push | PASS | Vercel is connected to the repository; `21ea082` built and deployed without a manual step |
| Stale URL in the README | FAIL → fixed | README named `skillsnap-soumyadeep143s-projects.vercel.app` and `skillsnap-api.onrender.com`; the second one no longer resolves (connection failed, HTTP 000) |
| Cold start | BLOCKED (vendor) | The free Render instance sleeps when idle; the first analysis after a quiet spell waits for it. Handled in the UI with a 4-second "still working" message and a 120-second client timeout. Removing it needs a paid instance: a user decision, not a code change |
| Secrets in the repo | PASS | None. `.env.example` only, and the app needs no key |

### Tests

| Item | Status | Evidence |
| :-- | :-- | :-- |
| Backend suite | PASS | 21 tests at the baseline, 39 now, all passing |
| Browser suite | MISSING → added | No browser tests existed. `e2e/` covers the flow, the states and the twelve viewports |
| Viewport coverage | MISSING → added | Twelve viewports asserted for horizontal overflow, screenshots kept, touch targets measured |
| Metrics provenance | FAIL → fixed | `metrics.json` recorded `git_commit: "unknown"`; the generator now records the commit it ran on |

## 4. What this audit did not do

- No penetration test. `SECURITY_REVIEW.md` says what was checked and how.
- No load test beyond the rate limits and single-request latency.
- No screen-reader pass. Accessibility was measured with Lighthouse and by
  reading the markup, not by listening to it.
- No physical device testing. The viewports are Chrome device emulation.
