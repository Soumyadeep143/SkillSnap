# SkillSnap readiness

One row, with the evidence behind each cell, for the master readiness table.

| Project | P0 | P1 | P2 | API | Security | Responsive | Tests | Deployment |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| SkillSnap | **VERIFIED** | **IMPLEMENTING** | NOT STARTED | **VERIFIED** | **VERIFIED** | **VERIFIED** | **VERIFIED** | **BLOCKED** |

## What each cell means here

**P0 VERIFIED.** Upload validation, scanned and unsupported PDFs refused with a
reason, nothing stored and `Cache-Control: no-store`, parsing confidence per
document, verbatim evidence behind every match, and the deterministic score
unchanged. Verified against the live deployment, not a local build:
`https://skillsnap-soumyadeep.vercel.app` at `388b9ec`.

**P1 IMPLEMENTING.** Exportable match report, resume section coverage, and gap
arithmetic are built and tested locally. Three P1 items are deferred by decision,
not missing (below).

**P2 NOT STARTED.** By the sequencing rule: no P2 work while P1 is open.

**API VERIFIED.** Five endpoints, live on `skillsnap-api-wgei.onrender.com` at
`79e7a2d`: `/api/health` (with the live limits), `/api/lexicon`, `/api/analyze`,
`/api/evaluation`, `/api/sample`. Evidence in `API_INVENTORY.md`.

**Security VERIFIED, against a stated scope.** The checks below were run and are recorded; there was no penetration test. Rate limits, upload
validation, `no-store`, security headers, CORS, a clean production dependency
audit, and a request log that cannot contain a document. Known limits are listed
in `SECURITY_REVIEW.md` rather than omitted.

**Responsive VERIFIED.** Twelve viewports from 320×568 to 1920×1080 at zero
horizontal overflow against the live URL, with a real analysis rendered, 40px
touch targets below 761px, and the evaluation table becoming labelled cards at
390. `RESPONSIVE_TEST_REPORT.md`.

**Tests VERIFIED.** 43 pytest and 32 Playwright, including an axe-core scan with
zero WCAG 2.1 A/AA violations in three states. `TEST_REPORT.md`.

**Deployment BLOCKED.** The API is current (`79e7a2d`). The frontend serves
`388b9ec` and is behind by every commit since.

Blocked on the account, not on the code. The cause is verified, not inferred. GitHub records a Vercel commit status on
every push, and on `19435de` it reads:

```
context: Vercel   state: failure
target_url: https://vercel.com/soumyadeep143s-projects?upgradeToPro=build-rate-limit
description: Deployment rate limited - retry in 24 hours.
```

The webhook fires, Vercel receives the push, and refuses to build because of an
account-level build rate limit. A refused build creates no deployment record,
which is why an empty deployment list looked like a broken integration for most
of a night. There is no grant to change and nothing in the repository is wrong:
the same commit builds locally and passes the suite.

The limit frees slots intermittently rather than blocking for the full 24 hours
the message claims, so a genuine commit is a free chance at one. `4018d68` is the
last commit that attempted a build.

**The operational lesson, in one line: the deployment list is not a health check,
the commit status on the pushed SHA is.** A refusal leaves the list empty and the
status explicit, so reading the list first turns a stated reason into a mystery.

## The three deferrals, as decisions

1. **Multiple resume versions, job description management, comparison history.**
   All three need stored documents. Not storing resumes is the one thing this
   product deliberately does: it is why there is no account to breach and no
   retention policy to write. Storing them is a product decision before it is
   code, and it should be taken with the retention policy in the same breath.
2. **A larger skill dictionary.** It changes what is recognised, and therefore
   the published evaluation numbers. It needs its own evaluation run reported as
   a change, not a quiet edit to a dictionary that the accuracy figure rests on.
3. **Semantic or model-based matching.** The brief requires it to be a separate,
   independently evaluated result and the deterministic score to remain the
   baseline. That means a second labelled evaluation set first. It is P2 for that
   reason, not for effort.

## What a reader should not conclude

- That 94.9% is an accuracy claim on hiring. It is 37 of 39 skill labels across
  five self-authored pairs, and the app says so on the page that shows it.
- That a match score measures a candidate. The report a user downloads says in
  its own closing lines that it does not, because that artefact outlives the page.
- That the frontend is current. It is one commit behind, for the reason above.
