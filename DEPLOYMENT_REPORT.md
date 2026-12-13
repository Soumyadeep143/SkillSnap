# Deployment report

## Where things are

| Piece | URL | Commit deployed | State |
| :-- | :-- | :-- | :-- |
| Frontend (Vercel) | https://skillsnap-soumyadeep.vercel.app | `b6a9da7` | **NOT CURRENT** — deploy of `21ea082` is blocked, see below |
| API (Render) | https://skillsnap-api-wgei.onrender.com | `21ea082` | Live and verified |
| Repository | https://github.com/Soumyadeep143/SkillSnap | `22816da` (code in `21ea082`) | Pushed |

Commit map: `21ea082` is the code, `22816da` is an empty commit pushed only to
re-trigger the Vercel deployment (no file changed), `bbc5dbe` is the nine reports
plus the README, and `388b9ec` rewrites the cold-start message to name the free
instance and the wait. The frontend deploy is blocked for all of them; the API
auto-deployed `21ea082` and nothing after it changes backend behaviour.

Nothing is kept warm, by decision: no cron, no self-ping, no uptime checker. The
cold first request is handled in the interface instead.

## The API: deployed and verified

The Render service builds from `backend/` on push and deployed `21ea082` without
intervention. Verified against the live URL:

- `GET /api/health` returns the new `limits` block:
  `{"rate_limit_enabled":true,"analyze":{"requests":12,"window_seconds":60},"all_api":{"requests":120,"window_seconds":60},"max_upload_bytes":2097152,"max_text_chars":200000}`
  — that key did not exist before `21ea082`.
- `POST /api/analyze` returns `resume.parse_quality` and `job.parse_quality`,
  also new in `21ea082`.
- The same endpoint returns `cache-control: no-store` and
  `meta.retention: "Neither document is stored. The text is held in memory for this request and discarded."`
- A `.docx`, a renamed `.pdf` and a blank (scanned) PDF each return 422 with the
  specific message quoted in `TEST_REPORT.md`.

## The frontend: blocked, with the reason

The live site still serves the `b6a9da7` bundle. Evidence:

```
$ curl -s https://skillsnap-soumyadeep.vercel.app/ | grep -oE 'assets/index-[A-Za-z0-9_-]+\.js'
assets/index-CDI42hlO.js                      # the b6a9da7 bundle

$ curl -s -o /dev/null -w "%{http_code}" https://skillsnap-soumyadeep.vercel.app/fonts/instrument-serif-400.woff2
404                                           # the self-hosted fonts from 21ea082 are not there

$ curl -s -H "Authorization: Bearer $VERCEL_TOKEN" \
    "https://api.vercel.com/v6/deployments?projectId=prj_V05ehAyTt5xv5RznUoUmZGsyYX8P&limit=5"
dpl_DZRmZsJLZbTgybqXx17JzLCFhGZH state=READY sha=b6a9da752e9bdb52b10bf9e9d202f2d712bd1a27
```

One deployment exists for the project, and it is the baseline commit. Nothing was
created for `21ea082` — not within 100 seconds of the push, and not after an empty
commit pushed to re-trigger the GitHub integration.

Triggering the deployment through the Vercel API with a `gitSource` pinned to
`21ea082` was refused:

```
{"error":{"code":"payment_required",
 "message":"Resource is limited - try again in 24 hours (more than 100, code: \"api-deployments-free-per-day\").",
 "limit":{"total":100,"remaining":0,"reset":1797254186617}}}
```

So the account has used all 100 free API deployments for the day (nine other
projects on this account deployed today), and the GitHub webhook is not creating
deployments for this project on push. Both routes are blocked, and neither is
something code can fix.

**Reset:** epoch 1797254186617 ms = 2026-12-14 13:16 UTC = **2026-12-14 18:46 IST**.

## What unblocks it, in order of cost

1. **Wait for the quota reset** (2026-12-14 ~18:46 IST) and re-run the deployment.
   No money, no config change. The commit is already on `main`, so a normal
   deployment picks it up.
2. **Re-connect the GitHub integration** for this project in the Vercel dashboard.
   A git-triggered deployment does not spend the API quota, and the webhook is the
   piece that is not firing. This is a one-click action in the dashboard and it
   needs the account owner.
3. **Raise the limit** by upgrading the plan. Not recommended: the quota is only
   exhausted because ten projects deploy from one account on one day.

## What is verified and what is not

Verified on the live API (`21ea082`): every backend behaviour in `TEST_REPORT.md`
section 3, and the deployed `/api/health` limits.

Verified locally on the production build of `21ea082` (the same `dist` that Vercel
would serve, served by the Flask app): 39 pytest, 26 Playwright, the twelve
viewports at zero overflow, Lighthouse run against that build.

Not verified, and therefore not claimed: the frontend at `21ea082` on the live
Vercel URL. That is one command once the deployment exists:

```bash
cd e2e && SKILLSNAP_BASE_URL=https://skillsnap-soumyadeep.vercel.app npx playwright test
```

## Deployment configuration as it stands

- Vercel: project `skillsnap` (`prj_V05ehAyTt5xv5RznUoUmZGsyYX8P`), root
  `frontend`, framework Vite, build `npm run build`, output `dist`, production
  branch `main`, env `VITE_API_BASE_URL` baked at build time.
- Render: root `backend`, `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`,
  health check `/api/health`, free instance that sleeps when idle.
- Both need no secret beyond the Vercel build variable.
- Rollback: `git revert <sha>` and push, or in Vercel promote the previous
  deployment. Nothing is stateful, so a rollback loses no data.
