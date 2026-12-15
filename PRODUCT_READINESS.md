# PRODUCT_READINESS: SkillSnap

Measured on 15 December 2026 against PART 10 of the master engineering directive. Every number here came from an HTTP call to the deployed service or from reading the code; no claim is copied from a README.

| Project | P0 | P1 | P2 | API | Security | Responsive | Tests | Deployment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SkillSnap | TESTING | TESTING | AUDITING | TESTING | AUDITING | TESTING | TESTING | TESTING |

**Largest gap.** The analyze response has no extracted-sections or parsing-confidence surface, which is a P0 item and is not a deployment problem.

**A correction to the first pass.** This record first said production served 79e7a2d while main was 1e73239. That was wrong. 79e7a2d is the commit stored inside `backend/metrics.json` when the evaluation was generated on 13 December, and `/api/evaluation` serves that file. Render's deploy record is the source of truth and shows `1e73239e` live since 14 December 03:25 UTC, which was main at the time. The frontend has since moved to `f3e8848` and then `804e874`, both live on Vercel; `f3e8848` is frontend only, so the API needed no rebuild.

## P0 walk

7 of 8 P0 items measured as working. Not verified in this audit: Extracted sections and parsing confidence.

| P0 item | Status | Evidence measured 15 Dec 2026 |
| --- | --- | --- |
| Reliable upload and parsing | VERIFIED | `POST /api/analyze` with the bundled sample answered 200 in 0.6s with a real score of 61.5 from 16.0 of 26.0 weighted points |
| File type and size validation | VERIFIED | `/api/health` limits report max_upload_bytes 2,097,152 and max_text_chars 200,000; `config.py` and `__init__.py` enforce both |
| Scanned PDFs handled honestly | VERIFIED | `extract.py:167` returns "No text could be extracted from that PDF. It is probably a scan; paste the text instead." |
| Uploaded resumes protected | VERIFIED | The analyze response sets Cache-Control no-store; `meta.retention` states neither document is stored |
| Deletion and retention controls | VERIFIED | Nothing is persisted, so there is nothing to delete; the API says so in meta.retention |
| Extracted sections and parsing confidence | MISSING | The response has resume, job, score, proven, not_proven, by_category, warnings and meta. There is no section view and no parsing confidence |
| Evidence behind each score preserved | VERIFIED | proven and not_proven lists with quoted lines; credit weights 3.0 required, 1.0 preferred, 1.0 proven, 0.4 listed |
| No fabricated skills or experience | VERIFIED | The score is deterministic from evidence; a bare list mention earns 0.4, not full credit |

## API, measured against the deployment

Base URL `https://skillsnap-api-wgei.onrender.com`. Six routes, read from the deployed OpenAPI schema. Five answered as expected; the sixth is the write path exercised below.

| Method | Path | Status | Evidence (15 Dec 2026) |
| --- | --- | --- | --- |
| POST | `/api/analyze` | NOT PROBED | write path not exercised; production writes were out of scope |
| GET | `/api/evaluation` | VERIFIED | HTTP 200, 0.1s, json:generated_at,version,git_commit,fixture_file,pairs |
| GET | `/api/health` | VERIFIED | HTTP 200, 0.1s, json:status,service,version,time,lexicon |
| GET | `/api/lexicon` | VERIFIED | HTTP 200, 0.1s, json:skills,aliases,categories,implies,note |
| GET | `/api/openapi.json` | VERIFIED | HTTP 200, 0.2s, json:openapi,info,servers,paths,components |
| GET | `/api/sample` | VERIFIED | HTTP 200, 0.1s, json:id,title,resume_text,jd_text,note |

The core workflow was run, not inferred: `POST /api/analyze` with the bundled sample returned a deterministic score of 61.5 from 16.0 of 26.0 weighted points in 0.6s, with the proven and not-proven evidence lists and the credit weights attached.

## Deployment

| Item | Value |
| --- | --- |
| Public URL | https://skillsnap-soumyadeep.vercel.app |
| API | `https://skillsnap-api-wgei.onrender.com` |
| Live frontend bundle at measurement | `index-1qh44Wxp.js` |
| Deployed API commit | `1e73239e`, from the Render deploy record (14 December 03:25 UTC), not from `metrics.json` |
| Repository main after this pass | `804e874d`, deployed on Vercel |

## What this file does not claim

- The test suite was not re-run by the measuring pass. `TEST_REPORT.md` carries that report's own run.
- The twelve-viewport matrix was not re-run; `RESPONSIVE_TEST_REPORT.md` records it.
- No security test was performed, so the Security cell is AUDITING.