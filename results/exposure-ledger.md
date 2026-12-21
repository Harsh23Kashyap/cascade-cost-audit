# Exposure ledger

What was seen before the protocol seal, so readers can judge which numbers were known when the design was fixed.

| Date | Material | Rows or values seen | Stage |
|---|---|---|---|
| 2026-12-09 | Released results CSVs (4 files, 17 rows each) | All values, including every ABC, baseline and single-model cost and accuracy | Scout and reading |
| 2026-12-09 | Complete-accounting point ratios with tau = 1 and delta = 0 | All 32 values (0.30 to 6.32), including the primary endpoint's point value 2.76 | Scout (authored diagnostic), recomputed in B1 |
| 2026-12-09 | Worst-case delta interval at the cohort sizes, from released numbers only | All 16 OVERRULING and HEADLINES comparisons; primary [2.57, 2.98] with tau = 1 | Discriminating-power check |
| 2026-12-09 | Mock run of upstream EnsembleCascade | 10 synthetic prompts, no dataset rows | B2 |
| 2026-12-09 | OVERRULING and HEADLINES row counts, column names, label counts | 2,400 OVERRULING rows (1,219 label 1); HEADLINES train and test shapes | Data preparation |
| 2026-12-09 | Development slice rows | Row selection only (40 OVERRULING training rows, 40 HEADLINES training rows); no model output, because B3 did not start before the seal | B3 queued, unrun |

Not seen before the seal: any model output on the 960 OVERRULING cohort rows or the 1,000 HEADLINES cohort rows; any local tau or delta estimate on the cohort. The primary endpoint's point value is known; what the sealed run adds is its interval and the local measurements behind it.
