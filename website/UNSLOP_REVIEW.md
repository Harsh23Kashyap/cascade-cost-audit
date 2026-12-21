# Unslop review: ABC cost recount site (fix round 1, 14 Dec)

Method: unslop by Damir Sokolovsky (github.com/heydamir/unslop, CC BY 4.0), GUIDE.md, references/signs.md and references/tokens.md, in polish mode on the rebuilt page. The first build's review is kept with the package's private records; this one covers the page as rebuilt for the panel rulings (the dominance section, the relabelled recount, the extended application, the deterministic tie rule and the diagnostics table).

## Direction

- Product: a reproduction study that replays the released cost results of agreement-based cascading, bills every tier of the cascade, and shows which ABC configurations another released configuration then beats, for the paper's authors and readers of cascade papers.
- Character: exact, ledger-like, a little dry.
- World: an itemised bill and an audit worksheet: putty-blue form paper, sage-grey ink stamp, ochre for figures as first filed, a pale red for an entry that another entry beats.
- Moments: the four cost and accuracy panels of the dominance section and the drop chart of 32 comparisons; the application reuses the panel for the selected configuration.
- Signature: the ochre ring for every released figure joined to the sage dot for the same figure with every tier billed, in the panels, the strip, the drop chart and the case strip; an ink square only for a configuration that beats ABC.

## The nine passes

1. Spacing: new blocks use the kit scale only (16, 24, 32, 48, 64 between groups; 8 inside table rows); the two tables share one row padding; the dominance and diagnostics tables start on the wrap line with no inset ground.
2. Color: no new hue; "beaten" uses the existing error token at 14% for the panel zones and at full strength only for the "beaten by" text; one accent; dark mode checked on the dominance section.
3. Icons: unchanged, three Lucide icons in buttons; no emoji.
4. Copy: headings name a part or carry a number ("Ensemble tier, priced at 0 USD", "Which of the 8 ABC configurations another configuration beats"); "95% interval" became "conditional interval" wherever only seed drift is in it; "the protocol verdict is supported" and the pre-run worst case are gone; provenance is "consistent with"; the hero holds only the paper's replayed result. Humanizer pass with factcheck (private records): the three numbers it reports as dropped (0.076, 0.152, 0.381) were cut from the #all lead for fit before the pass and stay in the application's parity rows.
5. Type: two families and three weights as before; tables in Figtree with tabular figures at the small size; panel labels at 13px or more.
6. Layout: two-screen sections for dominance, compare and agreement, each with its heading and one visual on screen one; the dominance table and the paragraph above it run full width on screen two; split lines kept at column 7.
7. Details: panels with a plain frame, a muted grid and one label per mark; legend in the chart; the table has one rule per row and none between columns.
8. Visuals: every new visual is drawn from results/amendment-5/dominance.json through data.json (the panels, the per-configuration panel, the deferral bars) and checked by build/check_projection.py.
9. Motion: unchanged (hover layer, one hero entrance, one word-highlight moment, finite playback); the data load and the drop chart now wait for the first paint, so the hero entrance is not delayed.

## slop_check (app/slop_check.md), scored on the final .site-verify screenshots

Images read: contact-sheet.jpg; desktop-light sections 05 (dominance), 06 (recount) and 08 (compare); desktop-dark section 05; mobile-light sections 05 (dominance) and 09 (agreement). One scoring round on the final build.

| Tell | Kind | Score | Where and why |
|---|---|---|---|
| T1 concept | B | 9 | the panels, the bill and the ring-to-dot marks come from this study's numbers; no other site could ship them unchanged |
| T2 AI palette | B | 9 | sage, putty blue, ochre and a toned red; no purple, cream-terracotta or acid accent |
| T3 effects | B | 9 | flat surfaces, no gradients, glows or glass |
| T4 accent sprawl | M | 8 | one chrome accent; the red appears only for "beaten" |
| T5 hierarchy | B | 8 | each section leads with its heading and one figure or chart; the dominance table is secondary to the panels |
| T6 card kit | M | 8 | the four panels have no card ground; cards remain only for the bill, the case and the dominance note in the application |
| T7 template layout | B | 8 | split hero with a data bill; one quiet three-count row under the hero |
| T8 spacing drift | M | 8 | kit scale throughout; the five phone rhythm items are listed in TASTE_REVIEW.md |
| T9 type noise | M | 8 | two families, three weights; the dominance table uses one small size with bold only for a beaten cost |
| T10 icon mess | M | 9 | three Lucide icons in buttons only |
| T11 shape without a rule | m | 8 | pills for buttons and segments (dealt), 20 for cards, 8 for controls, none on panels |
| T12 template copy | M | 8 | no hype words; numbers carry units, denominators and the assumption they rest on |
| T13 platform misses | B | 8 | 44px targets, skip link first, no sideways page scroll at 320, 390 or 768 |
| T14 stock illustration | M | 10 | none |
| T15 decorative data | M | 9 | each chart answers one question with real values; the beaten zones mark exactly the dominated region |
| T16 happy path only | M | 8 | loading, error with Retry, corrupt data, empty compare slot, point-replay case, storage denied (toolkit QA) |
| T17 motion for its own sake | m | 8 | hover layer, one entrance, one moment, finite playback |
| T18 low contrast | B | 9 | palette.json pairs pass in both themes; the red "beaten by" text is the error token, checked in the axe runs of toolkit QA |

Verdict: PASS (every tell 8 or more, no B tell under 8).

Round 2 (14 Dec, after the gate's last-round fixes: one primary button look in the closing band, the diagram note in the ink, no automatic word splits at 1024px and wider, the phone values list under the recount strip, 48px between the phone check cards). Images read: the new contact-sheet.jpg, desktop-light sections 06 (recount) and 12 (closing), mobile-light section 06 (recount) and 10 (checks), mobile-light and desktop-dark folds. Every tell re-scored: T8 spacing drift 8 to 9 (two of the five phone rhythm items are gone, three remain and are listed in TASTE_REVIEW.md), T11 shape without a rule 8 to 9 (one primary look on every ground), T13 platform misses 8 to 9 (the recount values read on a phone without sideways scrolling), T18 low contrast 9 (diagram note 15.18:1, closing ring 10.08:1); the other 14 tells keep their scores. Verdict: PASS (every tell 8 or more, no B tell under 8).

Round 3 (14 Dec, regeneration update: the #checks card now reports the AMENDMENT-6 regeneration, the tie paragraph its regenerated-block result; the diagnostics table is centred in its screen at 1280px and wider; the agreement chart is redrawn for phones). Images read: the new contact-sheet.jpg, desktop-light sections 09 (agreement) and 10 (checks), desktop-dark section 09, mobile-light section 10 (checks), the mobile-light fold, and the phone tile of the redrawn agreement chart. Every tell re-scored: T13 platform misses stays 9 (the agreement chart now reads on a phone without sideways scrolling); T8 spacing drift stays 9 (the gap above the checks band now matches the other ground changes; at 1440 the agreement section's two screens leave about 500px between the chart and the table, the kit's two-screen paging); T15 decorative data stays 9 (the phone chart carries the same six values, intervals and baselines); T12 template copy stays 8 (the regeneration card states counts, the floor and the tolerance); the other 14 tells keep their scores. Verdict: PASS (every tell 8 or more, no B tell under 8).

Round 4 (14 Dec, site fix build for the three verification defects; scored by the builder, so the final verifier scores it again). Changes: the drop chart sets each task name in its own column on its first row, with a rule between groups, so no header meets a row label; from 640 to 1279px a section is as tall as its content and a two-screen section stacks its groups at their own heights; the statement screen holds the hero comparison under both counts (0.0624 against 0.5841 USD, 25.86 against 2.76) with one action per card; the first screen adds "What the recount finds" (6 of 8 beaten with every tier billed, 2 of 8 as released; the B2 mock control, 0.00352 USD against 0.00488 with tier 1); the hero lead shows at first paint; the case bill's share row reads "Cost-weighted share w, released; the w at which the two costs are equal". Images read: the new contact-sheet.jpg; desktop-light and desktop-dark first screens; the desktop-dark statement screen; the desktop #all screen with the drop chart; the tablet and phone first screens; the tablet stretch from the cascade diagram into #reproduction; the phone #all screen. Blank bands (rows of one flat colour, 300px or more, on the QA full-page shots): tablet 0 (was 10, largest 1,259px), phone 0 (was 1, 548px), desktop 4, largest 523px inside the two-screen #agreement section (was 5, largest 681px under the statement). Re-scored: T8 spacing drift 6 to 8 (no header collision; no tablet band; the desktop bands left are the kit's two-screen paging); T5 hierarchy stays 8; T12 template copy stays 8 (the share row now reads cold); T13 platform misses stays 9 (the new button wraps at 320); T15 decorative data stays 9 (every new figure is a data.json value); the other tells keep their scores. Verdict: PASS (every tell 8 or more, no B tell under 8).

## core/self-check judgement rows

- Reading measure: prose capped at 62ch; the dominance note at 62ch; table text in cells.
- Type floor: 13px for labels, chart ticks and table text; 16px body.
- Hover is a bonus: every control works by click and keyboard; nothing is hover-only.
- UI states: loading, error, retry, corrupt data, empty compare, point replay without an interval, reduced motion, hidden-tab pause and storage denied, all exercised by toolkit QA; the new dominance panel has no state of its own beyond the selected case.
- Edge cases (references/edge-cases.md, relevant rows): long dominator lists wrap in table cells and stack on a phone; the recount strip and the drop chart sit in labelled scroll regions on phones, the agreement chart is redrawn to fit; 200% and 250% text pass the QA overflow and squeeze checks; keyboard order starts at the skip link.

## Final runs after the last fix

Order on the final build (regeneration update): slop_scan, verify.mjs, taste.sh gate, toolkit QA. The graded gate line is the round 3 run on this same build (taken before the last verify run; the source did not change between them, and verify's own rebuild gave the same asset hashes, main-wGsLhUwT.js and main-DRbcGYMo.css). The gate run after verify prints GATE: OFF (no build active), because round 3 closed the build. One QA run in between printed QA FAIL 41 of 42 (phone Lighthouse performance 89 against the floor of 90 on the localhost lab); the next run on the unchanged build passed with 91. Both reports are in qa/history.

- slop_scan.py website/src website/index.html: 1 signs (0 gating *): components 1 no mechanical slop found: still do the eye audit (spacing, alignment, template look)
- verify.mjs --min-seo 60: [verify] PASS: 0 failures, 5 warnings (SEO 66 because the page is noindex until it is published; the warnings are tall full-page shots and the kit's skip link targeting #top)
- taste.sh gate: GATE: OPEN 3 (rounds used up) (three phone screen-height items and one waiver, each with its research-site reason in TASTE_REVIEW.md)
- toolkit QA (qa.mjs): QA PASS: 42 passed, 0 failed

Site fix build (14 Dec), final build main-CrFPJ5q1.js and main-CorYEWox.css: slop_scan.py src index.html "1 signs (0 gating *): components 1"; verify.mjs --min-seo 60 "[verify] PASS: 0 failures, 3 warnings" (mobile perf 99, desktop 100; its own rebuild gave the same asset hashes); taste gate "GATE: OPEN 3 (rounds used up)"; toolkit QA "QA PASS: 42 passed, 0 failed" (mobile perf 95 at load average 24 to 25; the run before the last copy change gave 97 at load average 30, after the lead was made visible at first paint, which moved the phone LCP from 3.5 s to 2.1 s in the lab).
