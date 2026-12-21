# UI design contract: ABC cost recount site

Written before markup, 14 Dec. Route: /ui SKILL.md, then themes/site.md, Site mode on the Vite + TypeScript starter (no ui_infra.py, toolbar, editor or font-scale calc; system cursor; fonts self-hosted through @fontsource). The taste kit's system.css, motion layer and the word-highlight moment are vendored into public/assets (tasteskill 2.5.1, MIT) so its gate checks the same classes it ships.

## Audience and job

- Audience: the paper's authors and readers who know cascades, plus an admissions reader who does not.
- Job: show what agreement-based cascading (ABC, TMLR 2025, arXiv 2407.02348) set out to do, what we reproduced from its released code and results, what changes when every tier of the cascade is billed, and let a visitor recount any of the 32 released comparisons and export the recount.
- Primary action (verb and object): "Compare cascade costs", which opens the recount application.
- Kind for the taste kit: tech. Category for the gate: "ABC reproduction study".
- LOCAL_STATUS.json has sensitive_finding true, so the h1 and the lead carry the question and the paper's own result; the recount sits in the study sections, worded as a difference in how cost is counted.

## Plan line 1 and 2 (taste GUIDE step 3)

1. Kind: tech (a research study of an inference method; no photographs exist of the subject).
2. Deal: hero `photo` was dealt first and dealt again, because the subject has no photograph and a stand-in picture would be a mood shot; `deal.mjs --type product --has ui --kind tech` returned no hero, so the hero is the split the layout spec allows (text on columns 1 to 6, the saved bill on 7 to 12). Palette `swap-pastels` (cool putty ground #c3d7e5, ink #141414, teal accent #0f5257) fits a cost audit because a putty-blue ledger ground reads as paper forms, not as a product launch; its teal accent was 5.9 CIEDE2000 from an earlier registry entry, so the accent moved to a muted sage grey (#4e554a, the only earthy accent at least 15 from every entry the registry check names) and the putty blue stays as the band ground. Type `bricolage` (Bricolage Grotesque / Figtree), first pairing taken. Moment `word-highlight` (one statement in its own section). Nav `nav-split`, footer `footer-dark`, close `close-type`, rhythm `brand-band`, buttons `pill`, mark `initial`.

## Token plan, pass 1

- Colour (6 named hex, light): paper #f3f5f1, ledger blue #dfe8ef (band ground, from the dealt #c3d7e5 lifted for text), ink #1c1f1b, muted #50564d, sage accent #4e554a, ochre #8a5a12 (the released-accounting marks in charts only).
- Dark: paper #151916, ledger blue #1d272e, ink #e8ece6, muted #a9b1a5, sage #b4bfac, ochre #d9a75a.
- Type: Bricolage Grotesque Variable for headings and the large figures (weight 500 on tech), Figtree Variable for text, labels, tables and controls (400 and 500). Two families, three weights in use (400, 500, 600 for the mark initial only).
- Layout concept: the page reads like an itemised bill: the paper's total on the left, the line items on the right, and each later section adds one line the released total left out.
- Alignment: everything starts on the left `.wrap` line; the split line is column 7 (x 732 at 1440) on every split; nothing centred.
- Signature: the drop chart, drawn from results/baseline/b1b2.json and analysis.json: each of the 32 comparisons is a short horizontal line from its released ratio (ochre ring) to its complete-accounting ratio (sage dot, with its 95% interval where local runs exist) on a log axis, with the parity line at 1 and the region where ABC is cheaper on the ledger-blue ground.

ASCII wireframe of the first screen at 1440x900:

```
| [A] Paper  Reproduction  Recount  Agreement  Limits      ABC recount      (Compare cascade costs) |
|--------------------------------------------------------------------------------------------------|
| A reproduction study of            |  Released bill, OVERRULING, 3 levels, 960 rows               |
| agreement-based cascading          |  ABC, as released ............................ 0.0624 USD    |
|                                    |  three tier-1 models once each ............... 0.254 USD     |
| lead: what ABC does, the paper's   |  FrugalGPT, as released ...................... 1.6132 USD    |
| 2 to 25 times claim, what we did   |  ratio in the released results ............... 25.86         |
| (Compare cascade costs) (Read the  |  ratio with every tier billed ................ 2.76 (2.67-2.86)|
|  cost test)                        |  source line: released CSV, B1 replay                        |
```

## Pass 2, critique against the defaults

- Cream + serif + terracotta (look 1): not used; the ground is a cool grey-green paper and a putty-blue band, the display face is a grotesque, and the one warm colour (ochre) only marks released numbers in charts.
- Near-black with one acid accent (look 2): dark mode sits on #151916 with a pale sage accent; no acid or vermilion.
- Broadsheet hairlines (look 3): no rules between sections (the taste system forbids them); separation by ground change only; the radius is soft (8/12/20).
- SaaS card kit (look 4): the first draft had three equal stat cards under the hero. Revised: no stat cards; the hero holds one bill with rows, and later sections each use a different structure (a cascade diagram, a code block, the chart, the application, a bar pair, an open FAQ).
- Template chrome (look 5): no eyebrows, no ALL-CAPS, no middle-dot meta, no arrow glyphs on links; numbers sit in Figtree with tabular figures, not monospace labels. Monospace appears once, for the 10-line test, where it is code.
- What changed after the critique: dropped the stat cards; moved the accent from teal (registry clash) to sage; made the chart the one bold element and kept the rest flat; cut a second chart colour (blue) so only two series colours exist.

## Two first-screen directions

- A (kept): the bill split above. The saved bill is real data and states the fingerprint (ABC 3-level below its own tier-1 trio) in one glance.
- B (taste deal): the `statement` style, one large sentence about the paper over the ledger-blue ground with four facts docked below. Rendered to website/.taste-skill/directions/ and read: it carried no picture of the subject and pushed the saved example below the fold.
- Kept A because the first screen must hold the question, the paper's result, the control and one saved example, and B fits only two of them.

## Spacing

Only 8, 16, 24, 32, 48, 64, 96 for margins, gaps and padding I write; the kit's section tokens (--padt 120, --padb 72) own section rhythm. Card padding 24 (32 on the bill). Heading to content 48 (32 on a phone).

## Typography

| Role | Size 1440 / 390 | Weight | Line height |
|---|---|---|---|
| h1 | 56 / 36 | 500 | 1.05 |
| h2 | 40 / 28 | 500 | 1.1 |
| h3 | 25 / 20 | 500 | 1.2 |
| Lead | 20 / 18 | 400 | 1.5 |
| Body | 16 | 400 | 1.6 |
| Label, table | 14 (never under 13) | 500 | 1.3 |
| Bill figure | 32 / 25 | 500 | 1.1 |

Scale 1.25 (16, 20, 25, 32, 40, 50 rounded to 56 for the h1). Reading measure at most 62ch for prose, about 75ch for the limits list.

## Colour (60/30/10) with contrast (palette.json holds every pair, light and dark)

| Role | Light | Dark | Use |
|---|---|---|---|
| Dominant | #f3f5f1 | #151916 | page ground |
| Secondary | #dfe8ef | #1d272e | the brand band, the bill, the "ABC cheaper" chart region |
| Accent | #4e554a | #b4bfac | primary button, focus ring, links, recount marks, selected states only |
| On accent | #f3f5f1 | #151916 | button label |
| Muted fg | #50564d | #a9b1a5 | labels, source lines |
| Ochre | #8a5a12 | #d9a75a | released-accounting marks and their legend only |
| Border | #71776e | #6b7368 | input and chart axis lines, 3:1 on the ground |
| Error | #9a3b30 | #e39a8f | the load error text only |

## Copy contract

| Element | Copy |
|---|---|
| Primary CTA | Compare cascade costs |
| Secondary | Read the cost test |
| Export | Download this recount |
| Playback | Play the 16 measured cases, Pause, Reset |
| Loading | Loading saved results |
| Error | The saved results could not be loaded. Check the connection and press Retry; nothing on this page is computed live. |
| Empty compare slot | Pin a case to compare it with the one selected. |

Voice card: technical-dry. Exact, not cold; "we" for the work, the method or the code as the subject in result lines; sentences 8 to 18 words; no humour; house words: tier, deferral, released accounting, complete accounting, recount; never a virtue word about ourselves.

## UI states

- Data load: loading (aria-busy status line), error with Retry, success; corrupt JSON and 404 show the same explained error.
- Application: default case selected; a case without local runs shows "point replay only, no interval" in place of the interval (partial); pinned compare slot empty or filled; export disabled never (always one case selected); playback idle, playing, paused, done; under reduced motion the play control hides and every state is reachable by the selectors.
- Storage denied or corrupt: the selected case falls back to OVERRULING FrugalGPT 3 levels.
- Long text: table cells wrap; the chart and the table sit in labelled scroll regions on a phone.

## References used (grammar only, studied 14 Dec)

1. figma.com and x.ai frames described in the taste layout spec: one section per screen, equal edges; informed the section heights.
2. Our World in Data chart pages: source line under each chart; informed the provenance line under the drop chart.
3. Distill.pub articles: figures that sit beside the claim they support; informed putting each number next to its chart.
4. The paper's own Figure 5 (cost against accuracy): informed using the cost ratio, not the raw cost, as the chart's axis.
5. A printed utility bill: line items, a total, a note of what is included; informed the hero bill.

## Fix round 1 revision (14 Dec)

The panel rulings change what the page leads with, so the contract changes in four places. Palette, type, accent (#4e554a, registry claim unchanged), spacing and the deal stay as above.

- First screen: the bill now holds only the paper's own result, replayed (FrugalGPT 1.6132 USD, ABC 0.0624 USD, ratio 25.86 to the last digit). The tier-1 row and the recounted ratio moved out of the hero, because LOCAL_STATUS.json has sensitive_finding true and the first screen leads with the question and what the paper showed.
- Reproduction leads with the bug, then the exact replay, then the CSV fingerprint (0.0624 below 0.0916 below 0.254), worded as "consistent with".
- New results lead with a dominance section placed straight after the statement moment: four small cost-and-accuracy panels, one per task (the paper's cost and accuracy figure redrawn with every tier billed), then the eight-row dominance table beside three short paragraphs. Two screens (`.g2`): screen one holds the heading and the panels, screen two the prose and the table.
- Signature element, revised: the dominance panels, drawn from results/amendment-5/dominance.json. Each ABC configuration is a dashed move from its released cost (ochre ring) to its every-tier-billed cost (sage dot, red ring when beaten); each configuration that beats it is an ink square with its name, and the region it beats is a pale error tint. Under 1024 px the same data draws as a two-by-two grid in a sideways scroll region.
- The recount section drops "the protocol verdict is supported" and the pre-run worst case; its strip now shows the reconstruction with its conditional interval and token band, the assumption-free bracket for a tier-2 share from 0 to 1 (1.11 to 5.09) and the ratio at the local row rate (3.55).
- The agreement section becomes two screens: the bars and the deterministic tie rule (295 of 685), then the 18-block diagnostics table.
- The application gains, per comparison, the cost-weighted share w, the parity shares at tau 1, 0.7 and 1.3, the share bracket and the local-rate ratio where they exist, and a panel saying whether another configuration beats ABC under each price rule; the export carries both and the checker re-reads them.

Wireframe of the dominance section at 1440x900, screen one then screen two:

```
| Which ABC configurations another released configuration beats                                  |
| lead: definition of beaten; 2 of 8 as released, 6 of 8 billed, 3 of 8 at the cheapest price      |
| [OVERRULING]      [HEADLINES]       [GSM8K]          [CoQA]          cost (USD) across, score up |
|  o----->(x) [ ]    o--->(x) [][]     o--->(x) [ ]     o--->(x) [ ]                               |
| legend: ring released, dot billed, square beats it, tint costs no less and scores no higher      |
|--------------------------------------------------------------------------------------------------|
| GSM8K 2-level example    | table: configuration, accuracy, as released, billed, cheapest allowed |
| OVERRULING 3-level       |  each cost cell names what beats it, or "not beaten"                 |
| cheapest price rule      |                                                                      |
```

Critique of the revision against the defaults and the five looks: four equal panels in a row risk the SaaS card kit (look 4), so the panels have no card ground, no radius and no shadow, only the plot frame, and they share one axis grammar with the strip and the drop chart. The red tint is the one new colour role; it marks "beaten" only and uses the existing --error token, so the palette stays at six named colours. The table could read as broadsheet hairlines (look 3); it keeps one rule per row and no vertical rules, as the existing case table does. Revised after the first render: the first draft put the panels in a two-by-two grid beside the prose; the screenshot showed it pushing the table out of the section, so the panels moved to one full-width row and the prose and table share screen two.

## Site fix revision (14 Dec, after VERIFICATION.md Website quality FAIL)

- First screen: under the replayed bill, a "What the recount finds" card holds the finding (6 of 8 ABC configurations beaten with every tier billed, 2 of 8 as released) and the control (the released ensemble code on the no-network mock reports 0.00352 USD for 34 calls, 0.00488 with tier 1). On a tablet the bill and this card sit side by side; on a phone one card holds the replayed 25.86, the finding and the control on short lines.
- Statement screen (#accounting): the sentence is followed by its worked example, the hero comparison under both counts (ABC 0.0624 USD and 25.86 as released; 0.5841 USD and 2.76 with every tier billed, with its assumption and the seed-drift-only interval), one action per card.
- Drop chart: task names sit in their own column on each group's first row, with a rule between groups, so a name never meets the row above.
- Section height from 640 to 1279px: content height (no screen-sized minimum), and a two-screen section stacks its two groups at their own heights. This departs from the kit's rule that a section keeps at least its screens at those widths; the gate checks 1440 and 390 only, and at 768 the minimum left up to 1,259px of empty ground. 1440 and 390 keep the kit's screens.
- Motion: the hero lead carries `data-enter-media`, so it is on screen at first paint and settles with the visual, while the h1, buttons and facts still enter. It is the phone's largest text block, and waiting for the entrance put its paint 1.4 s after the first (lab LCP 3.5 s, mobile performance 89 under machine load).
