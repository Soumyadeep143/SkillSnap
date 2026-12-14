# Test report

Every command below was run. Output is quoted as printed, trimmed to the summary
line.

## 1. Backend suite

```
$ cd backend && python -m pytest tests -q
.......................................                                  [100%]
39 passed in 1.00s
```

43 tests, up from 21 at the baseline. Nothing was removed or skipped. What the
new tests cover:

| File | Tests | What they assert |
| :-- | --: | :-- |
| `tests/test_api.py` (existing) | 9 | Health, lexicon, JSON and PDF analysis, validation, evaluation matches a fresh run, sample pair, 404 |
| `tests/test_pipeline.py` (existing) | 12 | Lexicon inflections and false positives, section and bullet extraction, PDF round-trip, priority from headings, evidence prefers context over a bare list, every proven skill has evidence, score equals the stated arithmetic, buckets disjoint and complete, no-requirements raises |
| `tests/test_limits.py` | 9 | Window parsing, sliding-window roll-forward, per-client 429 with `Retry-After` and `limit` body, per-`X-Forwarded-For` isolation, health advertises limits, wrong extension refused before parsing, `.pdf` without a header refused, oversize → 413, limits can be switched off |
| `tests/test_observability.py` | 4 | Request id on every response, a supplied id kept, one JSON log line with a duration and a hashed client tag, and a marker string proving the document body never reaches the log |
| `tests/test_parsing.py` | 9 | Scanned PDF reported (not scored), password-protected PDF refused, scanned PDF → 422 through the API, parse quality rewards a clean resume, flags a collapsed extraction, appears in the payload, `no-store` + retention sentence, **every quoted line verbatim from its document for all five fixture pairs**, an analysis writes nothing to disk |

## 2. Browser suite

```
$ cd e2e && SKILLSNAP_BASE_URL=http://127.0.0.1:5000 npx playwright test
36 passed (52.1s)
```

| File | Tests | Covers |
| :-- | --: | :-- |
| `smoke.spec.ts` | 3 | Page loads; the measured chip and the evaluation panel come from `/api/evaluation`; the failed pair is visible; the footer states the limits; no console errors; the no-storage sentence is on the page next to the inputs |
| `analyze.spec.ts` | 3 | Sample pair: score equals the arithmetic shown, every proven skill quotes a line with a number, buckets disjoint and complete, counts match, the ledger matches, the "no known skill" refusal shows a reason and no score, Clear resets |
| `upload.spec.ts` | 3 | A real PDF produces the same score and buckets as the same text, the parser summary appears, a `.png` is not attached, file and text replace each other |
| `states.spec.ts` | 5 | Empty, too-short, error, scanned-PDF and loading states |
| `taxonomy.spec.ts` | 3 | The dictionary loads from `/api/lexicon`, filters by skill and by alias, reports an unknown skill as unknown, the score card states its bands; a term the dictionary does not list is searched in the resume and labelled outside the score |
| `report.spec.ts` | 3 | The downloaded Markdown repeats the score, the arithmetic and every quoted line, and states what the score is not; section coverage counts add up to the proven bucket; the gap arithmetic adds up to its header total and carries the "not a prediction" caveat |
| `viewports.spec.ts` | 13 | Twelve viewports with a real analysis rendered: no overflow, 40px touch targets below 761px, screenshots; plus the table-to-cards check at 390 |

Run twice: against a local server on the production build, then against the live
URL once the deployment landed.

```
$ SKILLSNAP_BASE_URL=http://127.0.0.1:5000 npx playwright test
36 passed (52.1s)

$ SKILLSNAP_BASE_URL=https://skillsnap-soumyadeep.vercel.app npx playwright test
13 passed (22.7s)     # smoke, analyze, upload, states
13 passed (20.9s)     # the twelve viewports and the table-to-cards check
```

26 of 26 passed against the live deployment of `388b9ec`; the five tests added since (axe and the report) have run locally, not yet live.

## 3. Live API, probed with curl

All of these ran against `https://skillsnap-api-wgei.onrender.com` on the deployed
backend (commit `21ea082`).

```
POST /api/analyze (text)
  200, cache-control: no-store
  score 46.7 · resume.parse_quality.score 75 · job.parse_quality.label "low"
  meta.retention "Neither document is stored. The text is held in memory for this request and discarded."

POST /api/analyze (resume.docx)
  422  The resume file has the extension '.docx'. Upload a PDF or a .txt file, or paste the text.

POST /api/analyze (a .pdf containing plain text)
  422  The resume file is named .pdf but does not start with a PDF header, so it is probably a renamed file. Export it as a PDF, or paste the text.

POST /api/analyze (a blank PDF, i.e. a scan)
  422  No text could be extracted from that PDF. It is probably a scan; paste the text instead.

GET /api/health
  200, limits.analyze {requests: 12, window_seconds: 60}, limits.all_api {requests: 120, ...},
  max_upload_bytes 2097152
```

## 4. The measurement of the tool itself

```
$ cd backend && python -m skillsnap.evaluate
pairs: 5  accuracy: 0.9487  proven F1: 1.0000  pdf pass: 5/5
```

5 pairs, 39 skills compared, 37 correct, bucket accuracy 94.87%, proven
precision/recall/F1 100%, PDF round-trip 5/5. One pair mismatches and is shown in
the app: the adversarial "go-to-market" resume against a job asking for Go and R,
where neither is recognised as a requirement at all. The scoring code is
unchanged by this work; the numbers are the same as the baseline, which is the
point.

## 5. Lighthouse

Baseline, live `b6a9da7`:

| | Perf | A11y | Best practices | SEO | LCP | CLS |
| :-- | --: | --: | --: | --: | --: | --: |
| Mobile | 99 | 96 | 100 | 100 | 1.6s | 0.04 |
| Desktop | 100 | 96 | 100 | 100 | 0.5s | 0.041 |

The accessibility 96 was `color-contrast`; the CLS was the webfont swap. Both were
fixed and re-measured against the live deployment of `388b9ec`:

| | Perf | A11y | Best practices | SEO | LCP | CLS |
| :-- | --: | --: | --: | --: | --: | --: |
| Mobile | **100** | **100** | **100** | **100** | **0.9s** | **0.002** |
| Desktop | **100** | **100** | **100** | **100** | **0.3s** | **0.001** |

`color-contrast` now scores 1 on both. Performance was already 99/100 before this
work; the self-hosted fonts moved mobile LCP from 1.6s to 0.9s and CLS from 0.04
to 0.002, because the page no longer waits on a Google Fonts stylesheet on two
extra origins, and the two above-the-fold fonts are preloaded.

## 5b. Accessibility scan (axe-core, WCAG 2.1 A and AA)

Lighthouse gives one number; axe names the rule and the element. Three states are
scanned, because most of the interface only exists after an analysis.

```
$ SKILLSNAP_BASE_URL=https://skillsnap-soumyadeep.vercel.app npx playwright test tests/a11y.spec.ts
  3 passed (8.7s)
```

No violations on the empty page, on a page with a full analysis rendered, or in
the error state. That is a measurement of the rules axe checks, not a substitute
for listening to the page with a screen reader.

## 5c. The security headers, exercised

The production build was served locally with the exact header set from
`frontend/vercel.json` (`Content-Security-Policy`, `X-Frame-Options: DENY`,
`Referrer-Policy`, `Permissions-Policy`, `nosniff`) and the whole suite was run
against it, with the build pointing at the cross-origin API so `connect-src` was
actually used:

```
$ SKILLSNAP_BASE_URL=http://127.0.0.1:5055 npx playwright test
29 passed (46.3s)
```

29 of 29, so the policy blocks nothing the app needs. The policy itself reaches
the live site with the next deployment, not before.

## 5d. Latency and payload size

A full analysis (parse both documents, match, score) over the bundled pair, 60
sequential requests against the local server, default configuration except a
raised rate limit so the measurement is not a rate-limit test:

```
n=60  p50=51.8ms  p95=96.7ms  p99=132.9ms  min=50.1  max=132.9
```

The production build:

| Asset | Size | Gzip |
| :-- | --: | --: |
| App JS | 165.9 kB | **52.3 kB** |
| App CSS | 18.0 kB | **4.3 kB** |
| Fonts (4 woff2, latin subset) | 94.4 kB | already compressed |

No charting library, no UI framework, no icon font. The JS is React plus this
app.

## 5e. Dependency audit

```
$ pip-audit -r backend/requirements.txt
No known vulnerabilities found

$ pip-audit -r backend/requirements-dev.txt
pillow 12.3.0  CVE-2026-96778 / GHSA-78g4-xqwv-q3g8 / CVE-2026-128067 / CVE-2026-128066   fix: 13.0.0

$ cd frontend && npm audit          -> found 0 vulnerabilities
$ cd e2e && npm audit               -> found 0 vulnerabilities
```

`reportlab` (and the `pillow` it pulls in) was in the production requirements
although the API never imports it: it exists to generate the evaluation's PDFs at
release time. It now lives in `requirements-dev.txt`, so the server ships Flask,
pypdf and gunicorn only, and that set audits clean. The pillow findings that
remain are in the release tooling, and the fix version (13.0.0) is not published
yet, so they cannot be upgraded away today.

## 6. Not tested

- No load test beyond the rate limits and single-request latency.
- No penetration test, and no dependency audit.
- No physical device, no Firefox or Safari, no screen reader (axe is not one).
- No CI has run. The workflow is written and its commands were run by hand here,
  but GitHub refuses to accept a workflow file from a token without `workflow`
  scope, so it is not in the repository yet (`ROADMAP.md`, P1-7).
- No test of the 429 path against the live deployment: it is covered by 9 local
  tests, but triggering it live would spend the live bucket the browser suite
  needs.
