# UI Review

Six-pillar visual audit of website/dist (build of 14 Dec, 03:02), graded 1 to 4 against website/UI-SPEC.md, by the final verifier, who did not build the site. Evidence: qa/screenshots (desktop-home, desktop-expanded, desktop-dark, phone-home and step-pin-and-compare-two-cases opened, the first three cropped to full resolution), qa/qa-report.json (41 of 41), the taste gate rerun on this build (GATE: OPEN 5) and slop_scan (0 gating).

## Pillar Scores

| Pillar | Score |
|---|---|
| 1 Copywriting | 3 |
| 2 Visuals | 3 |
| 3 Color | 4 |
| 4 Typography | 3 |
| 5 Spacing | 3 |
| 6 Experience Design | 3 |

No pillar is under 3.

## Top 3 Priority Fixes

1. Spacing (WARNING): at 1440 the hero's left column leaves about 270px of empty surface between the two buttons and the three-count row, and at 390 the bill card is followed by about 200px of surface before "How agreement-based cascading works". The 366px gap before #compare at 390 is the taste gate's one section-gaps finding.
2. Visuals (WARNING): at 390 the cascade diagram sits in a sideways scroll region whose first screen cuts the third tier-1 pill and the deferral note mid-word ("0.234 of rows go on (rele"). No page overflow (QA checks it at every width), but a reader who does not scroll sideways loses the 0.116 to 0.124 local share.
3. Typography (WARNING): body text uses `hyphens: auto`, so the recount paragraph splits words at line ends ("inter-" then "val", "to-" after "tier-2") at 1440, where the measure is wide enough not to need it.

## Detailed Findings

### Pillar 1: Copywriting (3/4)

Plain and specific: "Price ratio with every tier billed 2.76" against "Price ratio in the released results 25.86", costs in USD with three to four decimals, the interval and its denominators in the bill footnote. The h1 "A reproduction study of agreement-based cascading" states the page type, which suits the sensitive_finding framing, but it is generic; the claim sits in the bill, not the heading. No hype, no exclamation marks.

### Pillar 2: Visuals (3/4)

The signature (the saved OVERRULING bill, the ring-to-dot strip and the 32-comparison drop chart) comes from results/ and claims.json. The phone scroll region on the cascade diagram is the one weakness (fix 2).

### Pillar 3: Color (4/4)

Sage grey surface, putty blue panels, one dark-green action colour and ochre kept for released figures (25.86 in both themes). Dark theme keeps the same roles with no washed-out text. palette.json pairs pass `prt contrast`; Lighthouse accessibility 100.

### Pillar 4: Typography (3/4)

Bricolage Grotesque for headings and Figtree for body, three weights, tabular figures in the bill and case card. The h1 breaks "agreement-" at the line end by design of the phrase; the auto hyphenation in body text is fix 3.

### Pillar 5: Spacing (3/4)

Kit spacing scale is consistent inside sections. Fix 1 covers the empty stretches; the five phone rhythm findings left OPEN by the taste gate are recorded with reasons in TASTE_REVIEW.md.

### Pillar 6: Experience Design (3/4)

The recount tool works end to end in QA: task, baseline, depth, pin and compare (4 rows), a point-replay case with no interval, playback with pause and reduced motion, download with a checked export. Loading, error with Retry and empty compare states exist. Not tested: a spoken screen-reader session and a usability session with people (qa-report.json lists both as unverified).

## Files Audited

- website/dist/index.html
- website/src/base.css, website/src/site.css (hyphenation and scroll-region rules)
- website/UI-SPEC.md, website/TASTE_REVIEW.md, website/UNSLOP_REVIEW.md
- qa/screenshots/*.png (5 opened), qa/qa-report.json

After this review (14 Dec, site stage of fix round 1): fix 3 is applied at 1024px and wider (`p, li { hyphens: manual; }` in website/src/site.css); phones keep automatic hyphenation for the narrow measure. Warnings 1 and 2 are unchanged on the hero and the cascade diagram; on a phone the recount strip's values now also sit in a list under it.

## Site fix build, self-audit (14 Dec, by the builder; the final verifier grades it again)

Build: dist/assets/main-CrFPJ5q1.js and main-CorYEWox.css. Evidence opened: qa/screenshots desktop-dark (first screen, statement, cropped), phone-home (#all), tablet-home (cascade diagram into #reproduction), the verify contact sheet, and the measure shots of the desktop, tablet and phone first screens; blank bands measured by script on the QA full-page shots.

| Pillar | Score |
|---|---|
| 1 Copywriting | 3 |
| 2 Visuals | 3 |
| 3 Color | 4 |
| 4 Typography | 3 |
| 5 Spacing | 3 |
| 6 Experience Design | 3 |

- Copywriting 3: the share row now reads "Cost-weighted share w, released; the w at which the two costs are equal, tokens as released (tokens x0.7, x1.3)"; the statement cards state the assumption and that the interval covers seed drift only.
- Visuals 3: the drop chart's task names no longer overprint a row label at any width or theme (names in their own column).
- Spacing 3 (was 2): tablet blank bands 0 (was 10, two of 1,259px), phone 0 (was one of 548px); desktop 4 bands of 326 to 523px, all inside the kit's two-screen paging (the largest is between the chart group and the table group of #agreement), none over 700px.
- Experience 3: the first screen at 1440x900, 768x1024 and 390x844 holds the question, the replayed 25.86 with both costs, the 6 of 8 finding with its released count, the B2 control and one action.

