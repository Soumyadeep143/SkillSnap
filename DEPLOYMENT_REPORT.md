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

The GitHub integration created no deployment for the first two pushes. Only
`b6a9da7` existed for the project, and a direct API deployment of the same commit
was refused with `payment_required`, `api-deployments-free-per-day`, 100 used of
100 — nine other projects on this account deployed that day. It looked like a
broken webhook.

It was queueing, not broken: once the other builds cleared, the webhook delivered
`388b9ec` and Vercel built it without any manual step. **The lesson for this
account: after a push, give the queue time before assuming the integration is
dead, and never spend the API deployment quota on a manual deploy of a commit the
webhook will pick up anyway.** The quota is shared by every project here, so a
manual deploy of one project can block another project's deploy for a day.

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
