# Roadmap

Status vocabulary: **NOT STARTED**, **AUDITING**, **IMPLEMENTING**, **TESTING**,
**BLOCKED**, **VERIFIED**. Nothing here is called VERIFIED until the live
deployment proves it.

## P0 — correctness, safety, honesty

| # | Item | Status | Evidence / blocker |
| :-- | :-- | :-- | :-- |
| P0-1 | Reliable upload and parsing with file-type and size validation | IMPLEMENTING → TESTING | Extension allowlist, `%PDF-` header check, capped read, 413/422 with reasons. `tests/test_limits.py` (8 tests). Needs the live deployment check to close |
| P0-2 | Honest handling of scanned and unsupported PDFs instead of a wrong result | TESTING | `EmptyDocument` naming the scan, `UnsupportedFormat` for encrypted and wrong types, both through the API. `test_parsing.py` (4 tests) and a browser test |
| P0-3 | Protect uploaded resumes; deletion and retention controls; nothing on disk indefinitely | TESTING | Nothing is written at all: in-memory parse, `Cache-Control: no-store`, `meta.retention` in the response, and `test_analyze_leaves_nothing_on_disk`. There is no deletion control because there is nothing to delete, which is stated in `SECURITY_REVIEW.md` |
| P0-4 | Show the extracted sections and a parsing confidence | TESTING | `parse_quality.py` (5 stated checks, 0–100), rendered as "What the parser read" with failed checks named. `test_parsing.py` (3 tests), browser test in `upload.spec.ts` |
| P0-5 | Preserve the evidence behind every match; never fabricate a skill or a line | TESTING | Every quoted line is asserted verbatim against its source document for all five fixture pairs (`test_every_quoted_line_is_verbatim_from_its_document`), and the browser test checks each proven card carries a line number |
| P0-6 | Keep the deterministic score as the baseline | VERIFIED (local) | Weights and credits unchanged; the published score still equals the arithmetic printed beside it, asserted in `analyze.spec.ts` |

Remaining to close P0: the live deployment run of the backend suite, the browser
suite and the twelve viewports against the deployed commit. That is a verification
step, not implementation.

## P1 — product quality, after P0 is verified

| # | Item | Why | Blocked by |
| :-- | :-- | :-- | :-- |
| P1-1 | Content-Security-Policy and security headers | Fonts are self-hosted, so the policy is strict: no third-party origin at all | **IMPLEMENTING** — in `frontend/vercel.json`, verified locally under the exact headers (29/29). Reaches the live site with the next deployment; `style-src 'unsafe-inline'` still needed for React inline styles |
| P1-2 | Shared rate-limit store | Two workers keep two counters today | Infrastructure decision: a Redis instance, or accept the doubling |
| P1-3 | Cold-start removal | First analysis after idle waits for the free instance to wake | Money: a paid Render instance. A user decision |
| P1-4 | Larger lexicon with a review process | Skills outside the 89 are invisible | A curated source and a review step |
| P1-5 | Context-aware matching for `Go` and `R` | Two-letter skills are currently not matched at all | Regression tests that prove prose does not fire |
| P1-6 | Accessibility pass with a screen reader | Lighthouse is not a screen reader | **PARTIAL** — axe-core scans three states live with zero WCAG 2.1 A/AA violations, but no screen reader session has happened |
| P1-7 | Tests and a dependency audit in CI | Versions are pinned and nothing watched them | **BLOCKED** — the dependency audit is written and run (`pip-audit`, `npm audit`, results in `TEST_REPORT.md` 5e), and the CI workflow is written, but GitHub refuses the push: `refusing to allow a Personal Access Token to create or update workflow .github/workflows/ci.yml without workflow scope`. Needs a token with `workflow` scope, or the file added from a browser session. Until then both suites and both audits are run by hand |
| P1-8 | Exportable match report | A user should be able to keep the result | **TESTING** — `Download report (.md)` builds the report in the browser from the response already on screen: score, arithmetic, every quoted line with its number and section, the not-proven reasons, parse quality, and a closing statement of what the score is not. No request, no storage. Two Playwright tests; needs a deployment to be live |
| P1-9 | Resume section feedback | Which part of the resume actually carried the evidence | **TESTING** — a coverage block counted from the quoted lines, with sections that proved nothing named. Derived on the page, so it cannot drift from the buckets |
| P1-10 | Skill gap analysis and missing requirement analysis | The gap list is the useful half of the product | **TESTING** — every unproven requirement carries its reason (a bare list, or no line), the closest resume line, and what proving it would add, computed from the printed formula and totalled with a caveat that it is arithmetic, not a prediction of an offer. Per-requirement advice is still not written: advice that is not evidence-backed is what this tool exists to avoid |
| P1-11 | Multiple resume versions, job description management, comparison history | Asked for in the brief | **DECIDED: OUT OF SCOPE** — all three need stored documents. PART 4 says to minimise collected information and choose the simplest secure design; a product that never stores a resume has no retention problem, no deletion workflow to get wrong and no breach surface. The property is stated on the page. Reversing it is a new decision with a storage design, not an increment |
| P1-12 | Better extraction for tools and frameworks | A larger dictionary finds more | **DEFERRED, DELIBERATELY** — the published 94.9% is tied to this dictionary, so growing it invalidates the number until it has its own evaluation run. Users can check their own terms beside the score (P1-13) without the score moving |
| P1-13 | A taxonomy the user can extend | A user cannot tell why a skill did not count unless they can see the dictionary, and the dictionary will never know every tool | **TESTING** — `What it can recognise` loads `/api/lexicon` on demand: skills, aliases, categories, implied skills and a filter, with an explicit message when a skill is absent. Below it, a box takes terms the dictionary does not list and searches the pasted resume for them in the page, quoting the line and number, labelled as not part of the score. The score keeps its dictionary-only formula; this is a separate answer shown beside it. Three Playwright tests |
| P1-14 | The scoring methodology stated clearly | The number has to be readable without the docs | **TESTING** — the score card now prints its bands (75+ strong, 55+ partial, below that weak) beside the weights, credits and the formula, and says the score is about the skills the job names and nothing else |

## P2 — new product surface, after P1

| # | Item | Why | Blocked by |
| :-- | :-- | :-- | :-- |
| P2-1 | A semantic matching score shown beside the deterministic one | "Built recommendation systems" should count for an ML requirement | A second labelled evaluation set. The existing formula must not change |
| P2-2 | Accounts and saved analyses | Useful for repeat applicants | A product decision on storing resumes, plus a database and a retention policy. This trades away the current privacy property, so it is the user's call |
| P2-3 | Experience and seniority modelling | The score only counts named skills | A model of experience with its own evaluation |
| P2-4 | Export the evidence ledger | A user may want to paste it into a cover note | Nothing |

## Sequencing rule

P0 is verified first. P1 items are independent of each other and can land in any
order. No P2 item starts while a P0 item is open, and P2-1 in particular does not
touch the existing score: a second number is added, the first one does not move.

## Shipped since the P1 close

| Item | State | Evidence |
| :-- | :-- | :-- |
| DOCX ingestion, storage-free | VERIFIED locally | `skillsnap/extract.py` (`_docx_text`, stdlib zipfile + ElementTree), 9 tests in `tests/test_docx.py`, one Playwright test proving a real .docx reaches the same buckets and parse quality as the same resume pasted as text |
| OpenAPI 3.1 developer contract | VERIFIED locally | `skillsnap/openapi.py`, served at `/api/openapi.json`, 8 tests in `tests/test_openapi.py` comparing it to the Flask URL map in both directions |
| Developer section on the page | VERIFIED locally | `frontend/src/components/DeveloperApi.tsx`; the table's paths are asserted equal to the served contract in `e2e/tests/developers.spec.ts` |

Both are unblocked by storage: neither writes anything, so the no-storage
property that ruled out P1 accounts and history does not apply to them.
