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

### Why pushes produced no deployment: the commit status says so

Four explanations were offered for silent pushes. Three were wrong. The fourth is
recorded by GitHub itself on every push, and it is the answer.

**"The webhook is broken."** Wrong. Vercel receives the push.

**"The account hit its 100-deployments-a-day cap."** Wrong for the git path. 111
deployments existed in the trailing 24 hours, paged past the API's 100-row limit.
The `api-deployments-free-per-day` refusal is a separate limit that covers only
deployments created through the API or CLI.

**"Zero webhooks on the repository proves the App grant is missing."** Wrong, and
convincing: Vercel connects as a GitHub App, App deliveries never appear in the
repository's webhook list, and a healthy App-linked repository reads zero too.

**What actually happened.** Vercel receives the push and refuses to build because
of an account-level build rate limit. The refusal is written to the commit status:

```
GET /repos/Soumyadeep143/SkillSnap/commits/19435de/status
  combined state: failure   total_count: 1
  context: Vercel   state: failure
  target_url: https://vercel.com/soumyadeep143s-projects?upgradeToPro=build-rate-limit
  description: Deployment rate limited - retry in 24 hours.
  created: 2026-12-13T20:40:55Z
```

A refused build creates no deployment record, which is why "no deployment of any
kind" looked like a broken integration. It is not. The project's git link, its
settings and its repository are all fine, and nothing in the code is wrong: the
same commit builds locally and passes the suite.

**What unblocks it:** the build rate limit clearing on its own (the status says
24 hours from `2026-12-13T20:40:55Z`, so not before `2026-12-14T20:40Z`), or the
account upgrading. Neither is a code change and neither is a repository-access
change. **Do not spend pushes on it:** every push during the limit is a refused
build, and the status on the commit already says what will happen.

**The operational lesson, in one line:** the deployment list is not a health
check, the commit status on the pushed SHA is. A refused build leaves the
deployment list empty and the status explicit, so reading the list first turns a
stated reason into a mystery. That one line would have saved this whole night's
misreading, and it belongs in every project's deployment report.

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

## The documented API host cannot be a localhost address

The developer section on the page shows a runnable `curl` example, so the address
in it is part of the product. A production build now refuses to compile when the
resolved `VITE_API_BASE_URL` is empty, is not https, or is a loopback host
(`vite.config.ts`, checked in the `defineConfig` callback). The failure names the
value it got, so the fix is obvious from the log.

Verified by running each case:

| Build | Result |
| :-- | :-- |
| `npm run build` with no base | exits 1, "got: (empty)" |
| `VITE_API_BASE_URL=http://127.0.0.1:5000 npm run build` | exits 1, "got: http://127.0.0.1:5000" |
| `VITE_API_BASE_URL=https://skillsnap-api-wgei.onrender.com npm run build` | builds |
| `npm run build:local` (mode `sameorigin`, for the local suite) | builds, bundle carries the placeholder `https://your-api-host` |

At runtime the page never prints a loopback address either: `publicApiBase()` in
`src/apiBase.ts` returns the configured base when it is public, the page origin
when that is public, and a clearly-marked placeholder otherwise. The two together
are the belt and braces the mistake needs, because the failure mode is a section
addressed to outside developers pointing at one machine.

## The exact artifact, built locally (`vercel build --prod`)

Vercel build minutes are account-limited, so the production artifact is now built
locally against the pulled production environment and inspected before any push:

```bash
vercel link --yes --project skillsnap
vercel pull --yes --environment=production
vercel build --prod          # from the repository root; the project's root directory is frontend
```

Output: `.vercel/output/static` with 8 files, `index-1qh44Wxp.js` at 56.37 kB
gzip, and `config.json` carrying the security headers and the immutable asset
caching. `VITE_API_BASE_URL` resolves to `https://skillsnap-api-wgei.onrender.com`
from the pulled production environment, so the build guard passes and the
documented example in the page carries the real host.

Served locally with `/api` forwarded to the deployed API (what production does),
the developer and upload specs pass against that artifact: `7 passed (12.8s)`.

### No functions, so no filePathMap, and no `.vercelignore`

Two corrections to how this is evidenced, both learned from another project:

`vercel build --prod` does **not** apply `.vercelignore`. The CLI applies it at
upload time, so "I added an ignore file and the mapped count shrank" measures
something that did not happen. Nothing in this document rests on such a count.

A filename convention is a hope; a pattern match on the value is a control. So the
evidence here is `scripts/check_deployment_artifact.py`, which reads
`.vercel/output` after a real build, prints what is in it, and fails if it finds
an env-shaped filename or a credential-shaped value.

Measured on the current artifact:

| Check | Result |
| :-- | :-- |
| Files in `.vercel/output` | 13: 8 static output plus 5 Vercel build-metadata files (`config.json`, `builds.json`, `diagnostics/`) |
| `.vercel/output/functions/` | does not exist |
| `filePathMap` entries | 0, in `config.json` and everywhere else |
| Env-shaped files | 0 |
| Cache-shaped files | 0 |
| Credential-shaped values | 0 (scanned for Google, OpenAI, Anthropic, GitHub, AWS, Slack, JWT, private-key and Vercel-OIDC shapes) |
| Verdict | PASS |

The check is proved to fail, per provider, by `backend/tests/test_artifact_scan.py`
(14 tests): one realistic key shape per provider is planted in a file and the
script must name the pattern and exit 1, without printing the value. Planting a
key next to the words "fake", "test", "example" and "placeholder" is also a test,
because that is the shape of the failure that matters.

### Two scanner defects found by testing it, and fixed

**Too narrow.** The OpenAI pattern was `sk-[A-Za-z0-9]{32,}`, which matches no key
OpenAI actually issues: real keys carry a family prefix with hyphens (`sk-proj-`,
`sk-svcacct-`, `sk-admin-`). Proved: against a realistic `sk-proj-` key the old
pattern returns False and the current one returns True. Reverting the pattern
makes three of the scanner's tests fail, so the fix cannot be quietly undone. The
AWS pattern also gained the `ASIA` prefix, which is the same key in temporary
form.

**No placeholder filter, on purpose.** This scanner never skips a match near the
word "fake" or "example". Another project's scanner reported PASS on a planted
key because a 70-character placeholder window swallowed it: the filter that stops
false positives on template lines is the same filter that swallows a true
positive. This scanner runs on a build artifact, not a template, so there is
nothing legitimate for a filter to suppress. If a false positive ever appears,
the fix is a narrower pattern, not a suppression window.

This matters more here than on a function-based project. There is no filePathMap
to inspect, but every `VITE_`-prefixed variable is inlined into the bundle at
build time, so a key in a `VITE_` variable would not leak through packaging: it
would be compiled into a file the browser downloads. That is what the scan
covers.

**Why there is no `.vercelignore`.** This project is a pure static build with no
function, so there is nothing whose file list an ignore file could narrow, and
the artifact check above proves the output carries no env file and no credential.
Adding one would look like a safeguard without being one. If a serverless route
is ever added, that changes: the ignore file then applies at upload, and the
check script should be extended to read the `filePathMap` it will produce.

**Tracked env files in the repository:** two, both examples with placeholders and
no values, `frontend/.env.example` (`VITE_API_BASE_URL=https://your-service.onrender.com`)
and `backend/.env.example` (`ALLOWED_ORIGINS=` empty). Neither is in the artifact.
`vercel link` wrote a root `.env.local` containing a `VERCEL_OIDC_TOKEN`; it was
deleted before the final build, and the check above confirms no env-shaped file
reached the output.

## Which code the live API is actually serving

A Render deploy object reporting `live` is not proof that the new code serves, so
the live API is identified by probes that are true only of the commit in question.
Run against `https://skillsnap-api-wgei.onrender.com` at 2026-12-14 08:30 IST:

| Probe | Response | Why it identifies the commit |
| :-- | :-- | :-- |
| `GET /api/openapi.json` | 200, openapi 3.1.0, 6 paths, description contains "not a hiring decision", `resume_file` description names `.docx` | the endpoint and the sentence exist in no earlier commit |
| `POST /api/analyze` with `resume.doc` | 422, "The resume file has the extension '.doc'. Upload a PDF, a DOCX or a .txt file, or paste the text." | the words "or a DOCX" were added in that commit |
| `POST /api/analyze` with a real `.docx` | 200, score 61.5, parse quality 100, sections summary/experience/skills/education, `X-Request-Id eea3c234a17b4747` | DOCX ingestion did not exist before it |

Conclusion: the live API serves the DOCX and contract commit, not stale code.

The frontend is the opposite case and is stated plainly: nothing built. The
project's deployment list holds two records, `388b9ec` and `b6a9da7`, both READY
and both older than this work. Every push since carries a Vercel commit status of
`failure` with "Deployment rate limited - retry in 24 hours."

## How a deployed frontend will be identified when it finally builds

A local build compared to a served file is not evidence, whatever command
produced it. Two independent rebuilds of the same commit have produced different
filenames and different chunks, from dependency-resolution drift rather than
anything in the source, so a hash match is not reproducible by a second person.
A match is worth noting as corroboration. A mismatch proves nothing either: it is
usually just a different build.

What counts, in order:

1. **Content markers.** A string that exists only in the commit believed to be
   deployed, fetched out of the served bundle. For this batch: `Use it from a
   script`, `05 — For developers`, `OpenAPI contract`, `api-example`. Limit worth
   knowing: a marker cannot see a string the code assembles at run time, so a
   bundle grep would miss anything built as `"story" + "s"`.
2. **Served against served.** Fetch the bytes the production alias serves and the
   bytes the immutable deployment URL serves and compare them. No build is
   involved, so this is reproducible: it establishes that the alias points at that
   deployment, which with the commit status on that deployment gives commit to
   deployment to alias.
3. **The commit status**, as the record that the deployment belongs to that SHA.

Local build hashes, including `index-1qh44Wxp.js` from `vercel pull` plus
`vercel build --prod`, are corroboration only. They are recorded here because they
describe the artifact, not because they identify what is served.

## The build typechecks, so its install must include devDependencies

`npm run build` is `tsc --noEmit && vite build`. The typecheck needs `typescript`,
`vite` and the React type packages, all of which are devDependencies, and
`tsconfig.json` asks for `"types": ["vite/client"]`, which only exists once vite is
installed. If the platform installed production dependencies only, the build would
fail there and pass here, with the failure being a missing type definition rather
than anything about the code.

It does not, on this project: `vercel build --prod` runs the project's
`installCommand` (`npm install`, which includes devDependencies) and the typecheck
passes inside that build, repeatedly. The check that this stays true is the build
itself, which is why the artifact is built locally before any push.

`packageManager` is now pinned in `frontend/package.json` to `npm@10.9.9`, the
version that built and tested this batch. Without it, "it builds locally" is a
true statement about a different build: another project's Vercel log showed pnpm
10 against a lockfile written by pnpm 12, which is a failure nobody can reproduce
on their own machine.

