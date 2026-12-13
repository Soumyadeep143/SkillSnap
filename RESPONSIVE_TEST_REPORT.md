# Responsive test report

Twelve viewports, from 320×568 to 1920×1080. Every number here comes from a real
run, not from reading CSS.

## What was wrong at the baseline (`b6a9da7`, live)

Measured with Playwright against `https://skillsnap-soumyadeep.vercel.app`,
`document.documentElement.scrollWidth − window.innerWidth`:

| Viewport | Horizontal overflow | Cause |
| :-- | --: | :-- |
| 320×568 | **58px** | `.topbar__meta` → the "94.9% measured accuracy · 5 pairs" chip, `white-space: nowrap`, pushed the document to 378px |
| 360×800 | **18px** | same |
| 375×812 | **3px** | same |
| 390×844 and above | 0 | the chip fitted |

The resume and JD columns were not the failure: they already collapsed to one
column at 760px. The score card was not the failure either. The header was, and it
dragged the whole page sideways on every phone narrower than 378px.

Two other measured defects, from Lighthouse on the same live build:

- **Accessibility 96.** `color-contrast` failed on `--muted-2 #7b8298` at 3.83:1
  on white, 3.63:1 on `--surface-2`, 3.54:1 on the page background. Used by
  `.panel__hint`, `.meta-line`, `.section__eyebrow`, `.eval-stat__label`.
- **CLS 0.04**, attributed to `<div class="inputs">`: the webfont swap, after a
  render-blocking Google Fonts stylesheet on two extra origins.

## What changed

1. The header wraps instead of overflowing: `.topbar__inner` is `flex-wrap: wrap`,
   the brand takes a full row below 620px, the measured chip and the Source link
   take the second row, and `.chip` is allowed to wrap its text. Nothing is
   hidden: both chips are still there on a 320 phone.
2. The header stops being sticky below 620px, so it does not eat 100px of a 568px
   viewport while scrolling.
3. The evaluation table becomes labelled cards below 640px: `thead` visually
   hidden, each `td` shows its column name through `data-label`. No sideways
   scroll, and the column name is still on screen.
4. Long unbreakable content wraps: quotes, ledger lines, skill names, file names,
   the formula. `overflow-wrap: anywhere` where a single long token could widen
   the page.
5. Touch targets: 44px buttons below 761px, 40px small buttons and the header
   Source link.
6. Category bars put their label on its own line below 440px.
7. Contrast: `--muted-2` → `#616880` (5.53:1 on white, 4.79:1 on `--accent-soft`,
   the worst surface it appears on), `--muted` → `#4b5268` (7.76:1), `--gap` →
   `#94561f` (5.82:1 on white, 5.11:1 on `--gap-soft`). Every text colour now
   clears 4.5:1 on every surface it is used on.
8. Fonts self-hosted (4 woff2 files, 103 kB total, latin subset) with the two
   above-the-fold files preloaded. No third-party stylesheet, no swap reflow.

## Result: all twelve viewports, empty and with a real analysis on screen

Run: `SKILLSNAP_BASE_URL=<url> npx playwright test tests/viewports.spec.ts`
(Chromium, `/usr/bin/google-chrome`, 1 worker). Each test loads the page, checks
the empty state, then renders a real analysis response and checks again.

| Viewport | Page overflow, empty | Page overflow, results | Elements past the edge | Touch targets < 40px |
| :-- | --: | --: | --: | --: |
| 320×568 | 0 | 0 | 0 | 0 |
| 360×800 | 0 | 0 | 0 | 0 |
| 375×812 | 0 | 0 | 0 | 0 |
| 390×844 | 0 | 0 | 0 | 0 |
| 430×932 | 0 | 0 | 0 | 0 |
| 600×960 | 0 | 0 | 0 | 0 |
| 768×1024 | 0 | 0 | 0 | 0 |
| 1024×768 | 0 | 0 | 0 | 0 |
| 1280×800 | 0 | 0 | 0 | 0 |
| 1366×768 | 0 | 0 | 0 | 0 |
| 1440×900 | 0 | 0 | 0 | 0 |
| 1920×1080 | 0 | 0 | 0 | 0 |

Result: `26 passed (36.1s)` for the whole suite, including the twelve above.
Screenshots of all twelve, empty and with results, are written to
`e2e/results/screens/` by the suite (git-ignored).

The detector counts an element as overflow only if it is past the right edge and
not inside a deliberately scrollable box, and it ignores visually-hidden helper
boxes (the screen-reader table header, the skip link) whose children keep their
full width inside a 1px clipped container. The first run failed on exactly those
`th` elements, which is why the rule is written down here.

## Where these numbers come from, precisely

All twelve were measured against the live URL, `https://skillsnap-soumyadeep.vercel.app`,
serving the build of `388b9ec` (bundle `index-rdby5Dl7.js`, self-hosted fonts
returning 200):

```
$ cd e2e && SKILLSNAP_BASE_URL=https://skillsnap-soumyadeep.vercel.app npx playwright test tests/viewports.spec.ts
13 passed (20.9s)
```

Screenshots of all twelve, empty and with results, were taken from that live build
into `e2e/results/screens/` (git-ignored).

## Not covered

- Physical devices. These are Chrome device emulation at the exact widths.
- Firefox and Safari. Neither is installed here.
- Landscape phone (e.g. 568×320). The layout is width-driven and 568px is covered
  by the 600×960 run, but the short height was not measured.
- A screen reader.
