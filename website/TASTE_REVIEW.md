# Taste review: ABC cost recount site (fix round 1, 14 Dec)

Kit: tasteskill 2.5.1 (vendored copy in /ui site/taste), run on the built page `dist/index.html` with `--root dist`, kind tech, category "ABC reproduction study", primary action "Compare cascade costs". The gate was armed again for this round before the rebuilt markup was checked (`gate.mjs --start dist/index.html --root dist ...`).

GATE: OPEN 3 (rounds used up)

Site fix build (14 Dec, after VERIFICATION.md failed Website quality on three defects): the gate was armed again on the rebuilt page (`gate.mjs --start dist/index.html --root dist --kind tech --category "ABC reproduction study" --primary "Compare cascade costs"`). Before the first round, the checkers were run by hand (not rounds): consistency.mjs at 1440 and 390 with the 320 pass found a priced-card cta FAIL on the new statement cards, a phone hero no-visual FAIL, a figure larger than the phone h2, and at 320 a button 14px past the screen; all four were fixed (one action in each card, the finding card marked as a kit fragment, figures under the h2 size, the button wraps at 400px and under). Round 1 GATE: FAIL 3 (round 1 of 3), round 2 GATE: FAIL 3 (round 2 of 3, after the hero lead was made visible at first paint), round 3 GATE: OPEN 3 (rounds used up, after the case bill's share label was rewritten). The three open items are the same phone screen-height items listed below, with the same reasons; the waiver is unchanged. An experiment that let #dominance, #compare and #agreement grow from one phone screen (`--hm: 1`) still gave the same three findings and was reverted. Final build: dist/assets/main-CrFPJ5q1.js and main-CorYEWox.css.

Regeneration update (14 Dec, after the AMENDMENT-6 result): the page text changed (the #checks regeneration card, the HEADLINES tie paragraph, the #dominance lead and the evidence-label key), so the gate was armed again on the rebuilt page (start 04:34 UTC). Round 1 GATE: FAIL 1 plus the waiver: section-gaps at 1440, 498px between #agreement and #checks against a median of 301px; fixed by centring the diagnostics table in its screen at 1280px and wider. Round 2 GATE: FAIL 3, the same three phone screen-height items as before. Between rounds 2 and 3 the agreement chart, which on a phone scrolled sideways and showed only the first quarter of its axis, was redrawn for phones with its labels above the bars. The first round 3 run printed GATE: ERROR (check.mjs: Chrome did not start, a profile still held by the previous screenshot run); it was not counted as a round and was run again once, giving GATE: OPEN 3 (rounds used up) on the final build (assets main-wGsLhUwT.js, main-DRbcGYMo.css). A later run prints GATE: OFF (no build active), because the last round closes the build. #agreement on a phone is now about 2.58 screens (the redrawn chart is taller than the clipped one).

Round history of the earlier builds this round: armed 04:56; round 1 GATE: FAIL 6, round 2 GATE: FAIL 5, round 3 GATE: OPEN 5 (rounds used up). After the QA performance fixes the gate was armed again: round 1 FAIL 5, round 2 FAIL 5, then (06:30, after the wide-width hyphenation fix) round 3 GATE: OPEN 8 (rounds used up), which added three findings the earlier rounds had not reported: button-styles, same-action and text-contrast. Those three are real and were fixed (below), so the gate was armed a third time on that page: round 1 FAIL 5, round 2 FAIL 4 (both section-gaps fixed; #recount then ran to 2.41 phone screens), round 3 GATE: OPEN 3 (rounds used up) on the final build. Measured at 390x844 on the final build: #recount, #checks and #limits are each 1688px (2 screens) with their content ending 48px from the bottom.

## Open items, each a conflict with a research-site requirement (all at 390x844, 3 of 3)

1. screen-height, #dominance (about 2.65 phone screens): the section holds the lead new result, the four cost and accuracy panels and the table of the 8 ABC configurations under three prices with every configuration that beats each. On a phone the table rows stack as labelled text; cutting a row or a price column would drop part of the result the panel asked to lead with, and the two-screen rule cannot hold 8 rows with up to 3 dominators each.
2. screen-height, #compare (about 2.58 phone screens): the application has to let a visitor select a case, inspect its evidence (the case bill, the ratio strip, the per-configuration dominance panel), compare it with a pinned case and export an artifact the bundled checker accepts. Hiding any of those on a phone removes one of the required steps.
3. screen-height, #agreement (about 2.58 phone screens): the agreement bars, the deterministic tie rule (295 of 685) and its result on the regenerated blocks sit with the per-model and per-seed diagnostics of the 18 local blocks, which the panel required to be shown. The diagnostics rows stack as labelled text on a phone.

Not fixed on the final page: in the phone values list the long reconstruction row still breaks "tokens" at the line end. A fix was built after the last gate round and then reverted, so that the final build is the page the gate line above was taken on.

## Waiver (1, kept from the first build)

- text-only, section#limits (WAIVED): the methods, limits and sources disclosures are a research-site requirement and are text by nature.

## Fixed during this round (from the taste check and rounds 1 and 2)

- section-gaps at 390, #recount / #all: the recount strip scrolls sideways on a phone, so its values and the deferral values now sit in a labelled list under it ("The two charts as values"), and the deferral bars are left out at that width; the section's content now fills its two screens.
- section-gaps at 390, #checks / #limits: the four check cards have 48px between them on a phone (the evidence label sat against the next card heading); the content fills two screens.
- button-styles and same-action: the closing band drew "Compare cascade costs" in the inverse fill #c9d3c1; it now uses the page's primary fill #4e554a with a 1px #c9d3c1 ring (the fill is 2.02:1 against the band, the ring 10.08:1, so the ring carries the 3:1 edge; label 7.03:1).
- text-contrast: the diagram note under the paper section's text was body text in the muted grey (6.89:1); it is set in the ink (15.18:1).
- typography: running text no longer splits words automatically at 1024px and wider (UI-REVIEW fix 3); phones and table cells keep automatic hyphenation.
- copy-headings: headings now name a part, a number or the study ("Ensemble tier, priced at 0 USD", "Checks on this reproduction study", "Study methods, limits and sources").
- forms: the comparison controls are a labelled group, not a form that sends nothing.
- section-height at 1440: #dominance, #compare and #agreement are two-screen sections in two groups; #all fits one screen.
- split-pair, row-lines, one-section, ui-fit, cut-text: the dominance and diagnostics tables sit full width without a band ground and stack as labelled rows on a phone.
- off-viewport at 768 and collide at 320: grid groups may shrink (`min-width: 0`) and the drop chart no longer fills a fixed-height block on a phone.
- neighbour at 390 for #recount, #checks and #limits: each is two phone screens.

## Deal used (unchanged from the first build)

Hero split (photo dealt first, no photograph exists of the subject), palette swap-pastels with the accent moved to sage grey #4e554a for the registry, type bricolage, moment word-highlight in #accounting, nav nav-split, footer footer-dark, close close-type, rhythm brand-band (#checks), buttons pill, mark initial.

## House rules kept as research-site exceptions (WARN level, not blocking)

- Words per screen run above the tech budget in the recount, dominance and agreement sections, because each number carries its denominator, its interval or its assumption.
- The charts carry axis labels and short legends; the evidence label lines are a package requirement.
- The footer carries the two disclosure lines the package standard requires.

## First build (13 and 14 Dec)

The first build's taste review (GATE: OPEN 5, five phone rhythm items) is kept in the package history; its items were #reproduction, #compare, #checks, #limits and the #all to #compare gap at 390.
