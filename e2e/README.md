# SkillSnap browser suite

Playwright, run against a URL you name, so the same suite covers a local server
and the deployed one.

```bash
cd e2e
npm install                      # @playwright/test only; no browser download needed if Chrome is installed
SKILLSNAP_BASE_URL=http://127.0.0.1:5000 npx playwright test        # local
SKILLSNAP_BASE_URL=https://skillsnap-soumyadeep.vercel.app npx playwright test   # live
```

Set `CHROME_PATH` if Chrome is somewhere other than `/usr/bin/google-chrome`.

| File | Covers |
| :-- | :-- |
| `tests/smoke.spec.ts` | Page loads, the measured chip and panel come from `/api/evaluation`, the footer states the limits, no console errors |
| `tests/analyze.spec.ts` | Sample pair: the score equals the arithmetic shown, the two buckets are disjoint and complete, every proven skill quotes a line with its number, the ledger matches, the "no known skill" refusal, Clear |
| `tests/upload.spec.ts` | A real PDF produces the same buckets and score as the same text, the parser summary appears, a `.png` is not attached, file and text replace each other |
| `tests/states.spec.ts` | Empty, too-short, error, scanned-PDF and loading states |
| `tests/viewports.spec.ts` | All twelve viewports with a real analysis rendered: no horizontal overflow, screenshots, 40px touch targets below 761px, the evaluation table becoming cards at 390 |

The viewport file replays a captured real response (`fixtures/analysis-sample.json`)
so it measures layout rather than the API, and stays inside the live rate limit.
`fixtures/resume.pdf` is a real PDF generated from the same resume text, so the
upload path goes through `pypdf` rather than a stub.

One worker on purpose: the API allows 12 analyses per minute per address.
