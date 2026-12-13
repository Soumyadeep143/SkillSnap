# Product requirements

## Target user

Someone applying for a specific job, who has a resume and the job description
side by side, and wants to know what the job asks for that their resume does not
show. Secondary user: a person helping them (a friend, a bootcamp mentor, a
recruiter) who needs to see the evidence rather than a number.

Not the target user: a hiring team screening at volume. There is no candidate
database, no account, no ranking across people, and nothing about a person is
stored.

## The problem

Every resume-to-JD tool produces a number. A number cannot be argued with, and
the useful question is not "78% match" but "which of the things this job asks for
does my resume actually demonstrate, and where is the line that demonstrates it?"
Two failure modes matter more than the score:

1. **A skill listed but never used.** "Python" in a skills list is an assertion.
   A line that says what was built with it is evidence. Tools that count keywords
   cannot tell these apart.
2. **A document that did not parse.** A scanned PDF or a two-column resume can
   produce text that looks plausible and scores badly, and the user blames
   themselves.

## Primary workflow

1. Paste or drop a resume (PDF or text) and a job description.
2. Press Analyse.
3. Read the score, with its arithmetic printed.
4. Read the two buckets: wanted and proven (each with the resume line quoted, its
   line number, and the matched characters), and wanted but not proven (each with
   the reason: a bare skills list, or no line at all).
5. Read the parser summary: how many lines and sections were read, and a 0–100
   parsing score with the checks that failed.
6. Optionally read the measured evaluation of the tool itself.

## Existing capabilities (baseline `b6a9da7`, preserved)

- PDF and text ingestion with `pypdf`, section detection from headings.
- An 89-skill dictionary with 207 aliases, word-boundary matching, and plural and
  inflection handling, so `Next.js` does not count as JavaScript.
- Proven vs listed-only distinction: a bare skills list earns 0.4 credit, not 1.0.
- Weighted score (required 3, preferred 1) with the numerator and denominator
  printed for the pair on screen.
- Per-category breakdown, warnings, and "on the resume, not asked for".
- A measured evaluation over 5 labelled pairs served from `/api/evaluation`,
  including an adversarial pair the pipeline fails, shown rather than hidden.

## Capabilities added in `21ea082`

- Twelve-viewport responsive layout with no horizontal overflow, measured.
- Self-hosted fonts, no third-party origin, CLS from webfont swap removed.
- WCAG AA contrast on every text token.
- Upload validation before parsing, size enforced while reading.
- Per-client rate limits on the analysis endpoint.
- `no-store` on analysis responses, and a stated retention answer.
- A parsing confidence per document, with its rules printed.
- A committed Playwright suite and a 43-test backend suite.
- Request logging with an id and a duration, and a production dependency set
  that audits clean.
- A downloadable match report, resume section coverage, and the arithmetic of
  what each unproven requirement would add.

## Missing, and what each needs

| Capability | Why it is missing | What it needs |
| :-- | :-- | :-- |
| Semantic matching (a resume that says "built recommendation systems" against a JD asking for "ML") | Deliberately out of scope: the deterministic score is the baseline, and a semantic path would need its own labelled evaluation before it could be shown | A second, separately labelled evaluation set, and a second score displayed beside the first. Not a change to this formula |
| Skills outside the dictionary | The dictionary is curated and finite | A larger lexicon with a review process, or user-supplied skill terms |
| Two-letter and single-letter skills (`Go`, `R`) | Matching them in prose produces false positives | A context-aware rule with its own regression tests |
| Years of experience, seniority, domain fit | The score is about named skills only | A separate model of experience, with its own evaluation |
| Accounts, history, saved analyses | Nothing about a person is stored today, which is a privacy property worth keeping | A product decision, a database, and a retention policy. BLOCKED on that decision |
| Removing the cold-start wait | The free Render instance sleeps | A paid instance, or a scheduled ping. A money decision |

## API and data requirements

No database. No stored documents. The API surface is five endpoints
(`API_INVENTORY.md`), all stateless, one of which does work and is rate limited.

## Security and privacy requirements

1. An uploaded resume is never written to disk and never cached. Asserted by test.
2. The analysis response says so, in the body and in `Cache-Control`.
3. Uploads are bounded by type, by size, and by a header check for PDFs.
4. The analysis endpoint is rate limited per client.
5. No secret is required, and none is committed.
6. No account means no credential to leak. The API is public compute; the limits
   exist so it cannot be used as free CPU.

## Deployment requirements

- Frontend on Vercel, API on Render, both from `main` on push.
- The frontend must point at the deployed API and nothing else.
- `/api/health` must report the limits actually in force.
- A push to `main` must deploy without a manual step.

## Product acceptance criteria

A release is acceptable when all of these hold on the live deployment:

1. Twelve viewports, 320×568 to 1920×1080, show no horizontal overflow, with a
   real analysis on screen.
2. Every proven skill shows a quoted line that exists verbatim in the input.
3. The score on screen equals the arithmetic printed next to it.
4. A scanned PDF, a wrong file type, an oversized upload and a job description
   with no known skill each produce a specific, actionable message and no score.
5. The parser summary reports what was read, with the rules behind its score.
6. `pytest` and the Playwright suite pass against the live URL.
7. Lighthouse accessibility is 100 on mobile and desktop.
8. The measured evaluation is served from the file the generator wrote, and the
   pair the pipeline fails is visible.
