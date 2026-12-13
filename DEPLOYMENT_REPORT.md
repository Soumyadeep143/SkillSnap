# Deployment report

## Where things are

| Piece | URL | Commit deployed | State |
| :-- | :-- | :-- | :-- |
| Frontend (Vercel) | https://skillsnap-soumyadeep.vercel.app | `388b9ec` | Live, bundle `index-rdby5Dl7.js`, verified |
| API (Render) | https://skillsnap-api-wgei.onrender.com | `21ea082` | Live, verified |
| Repository | https://github.com/Soumyadeep143/SkillSnap | `388b9ec` + reports | Pushed |

Commit map: `21ea082` is the code (layout, limits, parse confidence, self-hosted
fonts, both test suites), `22816da` is an empty commit pushed only to re-trigger
the Vercel webhook (no file changed), `bbc5dbe` is the nine reports plus the README,
`388b9ec` rewrites the cold-start message to name the free instance and the wait,
and the last commit carries these documents. `388b9ec` is a superset of `21ea082`:
the only difference is that one string and the docs.

## The API: deployed and verified

The Render service builds from `backend/` on push and deployed `21ea082` without
intervention. Verified against the live URL:

- `GET /api/health` returns the new `limits` block:
  `{"rate_limit_enabled":true,"analyze":{"requests":12,"window_seconds":60},"all_api":{"requests":120,"window_seconds":60},"max_upload_bytes":2097152,"max_text_chars":200000}`
  — that key did not exist before `21ea082`.
- `POST /api/analyze` returns `resume.parse_quality` and `job.parse_quality`, also
  new in `21ea082`.
- The same endpoint returns `cache-control: no-store` and
  `meta.retention: "Neither document is stored. The text is held in memory for this request and discarded."`
- A `.docx`, a renamed `.pdf` and a blank (scanned) PDF each return 422 with the
  specific message quoted in `TEST_REPORT.md`.
- Warm latency: `/api/health` 0.16s, `/api/analyze` 0.29s–0.61s. Cold: the free
  instance sleeps after 15 minutes without traffic and takes about a minute to
  wake.

## The frontend: deployed and verified

The live site serves `388b9ec`:

```
$ curl -s https://skillsnap-soumyadeep.vercel.app/ | grep -oE 'assets/index-[A-Za-z0-9_-]+\.(js|css)'
assets/index-rdby5Dl7.js
assets/index-DEdESSIC.css

$ curl -s -o /dev/null -w "%{http_code}" https://skillsnap-soumyadeep.vercel.app/fonts/instrument-serif-400.woff2
200

$ curl -s -H "Authorization: Bearer $VERCEL_TOKEN" \
    "https://api.vercel.com/v6/deployments?projectId=prj_V05ehAyTt5xv5RznUoUmZGsyYX8P&limit=2"
READY 388b9ec
READY b6a9da7
```

Against that deployment: 26 of 26 Playwright tests pass, and Lighthouse measures
100 on performance, accessibility, best practices and SEO for both mobile and
desktop (`TEST_REPORT.md` section 5).

### What went wrong on the way, so it is not repeated

Three explanations were offered for pushes that produced no deployment. The
first two were wrong and the third is the one the evidence supports. The record
matters because each wrong one cost time.

**"The webhook is broken."** Wrong. The first silent pushes were queueing behind
other projects, and `388b9ec` deployed on its own.

**"The account hit its 100-deployments-a-day cap."** Wrong. 111 deployments
existed in the trailing 24 hours, paged past the API's 100-row page limit, and
another project deployed 58 seconds after a SkillSnap push that produced nothing.
The `api-deployments-free-per-day` refusal is a real but separate limit covering
only deployments created through the API or CLI; it never gated the git path.

**"Zero webhooks on the repository proves the integration is missing."** Also
wrong, and worth writing down because it looks convincing: Vercel connects as a
GitHub App, and App deliveries never appear in the repository's webhook list. A
perfectly healthy App-linked repository also reads zero. The count is not
evidence either way.

**What the evidence shows.** This project has exactly two deployments, both
`source=git`: `b6a9da7` at `12:40:34Z` and `388b9ec` at `13:24:27Z`, the second
created three seconds after its push. Fifteen plain `git push origin main` pushes
followed with the same credential helper and remote, and created no record at
all. Meanwhile, in the same window, other repositories on the account began
deploying again: the RAG dashboard for the first time after thirteen silent
pushes, and AgentGuard's console at `8650e48`. Project settings rule out the
configuration explanations (`ignoreCommand`, `commandForIgnoringBuildStep` and
`deploymentEnabled` are all null).

That pattern is a partial GitHub App grant: access restored for some
repositories and not for this one.

**The fix, and it is one account action:** in the Vercel GitHub App installation,
either include `SkillSnap` explicitly in the repository list or select All
repositories. Then one push deploys `4018d68` and everything behind it. Nothing
in the code is wrong: the same commit builds locally and passes the suite.

## Deployment configuration

- Vercel: project `skillsnap` (`prj_V05ehAyTt5xv5RznUoUmZGsyYX8P`), root
  `frontend`, framework Vite, build `npm run build`, output `dist`, production
  branch `main`, env `VITE_API_BASE_URL` baked at build time.
- Render: root `backend`, `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`,
  health check `/api/health`, free instance that sleeps when idle.
- Neither needs a secret beyond the Vercel build variable.
- Nothing is kept warm: no cron, no self-ping, no uptime checker. The cold first
  request is handled in the interface, which names the free instance and the wait.
- Rollback: `git revert <sha>` and push, or promote the previous deployment in
  Vercel. Nothing is stateful, so a rollback loses no data.
