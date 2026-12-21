# Claims

Every sentence and number that may appear on the site or in the email, with its evidence label and pointers. `python3 validate/check_claims.py` re-reads each checked value from its pointer (703 of 703 matched on 2026-12-14, fix round 1, after C18 took the AMENDMENT-6 regeneration result and C25 its tie-rule rerun note). Ratios are baseline cost over ABC cost; above 1 means ABC is cheaper. Where a claim mixes sources, the label line names which part carries which label. "Conditional interval" means the spread from local tier-1 seed drift alone, with the assumptions of C1 held fixed.

## C1

Reconstructed from released numbers under named assumptions (tau = 1, delta = 0, the released cost-weighted deferral share, and tier-2 tokens on deferred rows at their average), ABC at 3 levels on OVERRULING is 2.76 times cheaper than FrugalGPT at 3 levels when every tier is paid for, against 25.86 as released; local tier-1 seed drift alone gives a conditional interval of 2.67 to 2.86 (960 rows, 3 generation seeds per tier-1 model), which leaves out the deferral-share gap, the token band, tier-2 behaviour and baseline variation.

- Label: released-output replay for the point; actual local execution for the conditional interval
- Evidence: `results/extension-a3/analysis.json#/primary/point`; `results/extension-a3/analysis.json#/primary/ci95/0`; `results/extension-a3/analysis.json#/primary/ci95/1`; `results/extension-a3/analysis.json#/primary/released`; `results/extension-a3/analysis.json#/tasks/overruling/FrugalGPT/n_examples`
- Display values: 2.76, 2.67, 2.86, 25.86, 960, 3

## C2

Recomputed from the released CSVs, FrugalGPT 3-level at 1.6132 USD over ABC 3-level at 0.0624 USD gives 25.86 on OVERRULING, the top of the paper's 2-25x range.

- Label: released-output replay
- Evidence: `results/baseline/b1b2.json#/b1/headline_costs/FrugalGPT 3-level`; `results/baseline/b1b2.json#/b1/headline_costs/CoE 3-level`; `results/baseline/b1b2.json#/b1/headline_ratio`
- Display values: 1.6132, 0.0624, 25.86, 2, 25

## C3

In the released code, _process_in_parallel passes a zip to len(list(items)) before executor.map, which empties it, so the ensemble tier's cost list is empty and every ensemble tier is priced at 0 USD; the released CSVs are consistent with this path having produced them (C6), which only the authors can confirm.

- Label: actual local execution
- Evidence: `results/baseline/b1b2.json#/b2/zip_vs_list/zip`; `results/baseline/b1b2.json#/b2/zip_vs_list/list`; `tests/test_cost_path.py`
- Display values: 0

## C4

On a no-network mock API, the unmodified EnsembleCascade reports 0.00352 USD, the tier-2 cost alone; with list(items) the same code reports 0.00488 USD, tier 1 (0.00136) plus tier 2 (0.00352), over the same 34 calls.

- Label: actual local execution
- Evidence: `results/baseline/b1b2.json#/b2/upstream/reported_cost`; `results/baseline/b1b2.json#/b2/patched/reported_cost`; `results/baseline/b1b2.json#/b2/upstream/tier1_cost`; `results/baseline/b1b2.json#/b2/upstream/tier2_cost`; `results/baseline/b1b2.json#/b2/upstream/calls`
- Display values: 0.00352, 0.00488, 0.00136, 34, 1, 2

## C5

When every tier is paid for, the ABC 3-level cost on OVERRULING rises from 0.0624 USD to 0.584 USD; FrugalGPT 3-level stays at 1.6132 USD.

- Label: released-output replay
- Evidence: `results/baseline/b1b2.json#/b1/table/28/abc_released_cost`; `results/baseline/b1b2.json#/b1/table/28/abc_complete_cost`; `results/baseline/b1b2.json#/b1/table/28/baseline_cost`
- Display values: 0.0624, 0.584, 1.6132, 3

## C6

The released ABC 3-level cost on OVERRULING (0.0624 USD) is lower than the released ABC 2-level cost (0.0916 USD) and lower than running the three tier-1 models once each on the same 960 rows (0.254 USD, the 2-level complete cost of 0.346 USD minus the released 0.0916 USD).

- Label: released-output replay
- Evidence: `results/baseline/b1b2.json#/b1/table/28/abc_released_cost`; `results/baseline/b1b2.json#/b1/table/24/abc_released_cost`; `results/baseline/b1b2.json#/b1/table/24/abc_complete_cost`
- Display values: 0.0624, 0.0916, 0.254, 960, 3, 2, 1, 0.346

## C7

Of the 16 OVERRULING and HEADLINES comparisons, 10 conditional intervals lie above 1 and 6 lie below 1; the side of 1 each point falls on comes from released numbers at tau = 1, delta = 0.

- Label: released-output replay for the points and signs; actual local execution for the conditional intervals
- Evidence: `results/extension-a3/analysis.json#/tasks/overruling`; `results/extension-a3/analysis.json#/tasks/headlines`
- Display values: 16, 10, 1, 6

## C8

At the released share and tau = 1, ABC costs more than FrugalGPT at 2 levels on both tasks (0.82 on OVERRULING, 0.77 on HEADLINES); on OVERRULING this crosses parity inside the plus or minus 30% token band (at tau 0.7 the parity share is 0.272, above the released 0.234), on HEADLINES it does not (0.343, below 0.381). ABC costs more than MoT-LLM Cascade at both depths (OVERRULING 0.69 and 0.41, HEADLINES 0.76 and 0.30).

- Label: released-output replay for the points; AMENDMENT-5 thresholds for the band
- Evidence: `results/extension-a3/analysis.json#/tasks/overruling/FrugalGPT/complete_ratio_point/2`; `results/extension-a3/analysis.json#/tasks/headlines/FrugalGPT/complete_ratio_point/2`; `results/extension-a3/analysis.json#/tasks/overruling/MoT-LLM Cascade/complete_ratio_point/2`; `results/extension-a3/analysis.json#/tasks/overruling/MoT-LLM Cascade/complete_ratio_point/3`; `results/extension-a3/analysis.json#/tasks/headlines/MoT-LLM Cascade/complete_ratio_point/2`; `results/extension-a3/analysis.json#/tasks/headlines/MoT-LLM Cascade/complete_ratio_point/3`; `results/amendment-5/dominance.json#/thresholds/24/w_star/0.7`; `results/amendment-5/dominance.json#/thresholds/16/w_star/0.7`
- Display values: 2, 0.82, 0.77, 0.69, 0.41, 0.76, 0.30, 30, 0.7, 0.272, 0.234, 0.343, 0.381

## C9

With every tier-1 and tier-2 token count moved by plus or minus 30%, the primary ratio ranges from 2.18 to 3.77.

- Label: actual local execution
- Evidence: `results/extension-a3/analysis.json#/tasks/overruling/FrugalGPT/token_band_30pct/3/0`; `results/extension-a3/analysis.json#/tasks/overruling/FrugalGPT/token_band_30pct/3/1`
- Display values: 30, 2.18, 3.77

## C10

The local tier-1 trio defers 0.116, 0.124 and 0.122 of 960 OVERRULING rows per seed; the released numbers imply a cost-weighted share w of 0.234 (released ABC 2-level cost over the Llama 3.1 70B single-run cost), which equals a row deferral rate only if deferred rows carry average 70B tokens. On HEADLINES the row rates are 0.227, 0.235 and 0.223 of 1,000, against w = 0.381.

- Label: actual local execution
- Evidence: `results/extension-a3/analysis.json#/tasks/overruling/FrugalGPT/local_deferral_rate_by_seed`; `results/extension-a3/analysis.json#/tasks/overruling/FrugalGPT/released_deferral_share`; `results/extension-a3/analysis.json#/tasks/headlines/FrugalGPT/local_deferral_rate_by_seed`; `results/extension-a3/analysis.json#/tasks/headlines/FrugalGPT/released_deferral_share`
- Display values: 0.116, 0.124, 0.122, 960, 0.234, 0.227, 0.235, 0.223, 1,000, 0.381, 3.1, 70, 2

## C11

On OVERRULING, a unanimous tier-1 answer is correct on 0.976 of 2,533 row-seed calls (95% interval 0.966 to 0.986); when the three disagree, the majority answer is correct on 0.755 of 347 (0.688 to 0.819). The most common label covers 500 of 960 rows (0.521).

- Label: actual local execution
- Evidence: `results/extension-a3/analysis.json#/tasks/overruling/agreement_accuracy/unanimous`; `results/extension-a3/analysis.json#/tasks/overruling/agreement_accuracy/not_unanimous_majority`; `results/extension-a3/raw/attempt-1/overruling__gemma-2-9b-it__seed13.jsonl`
- Display values: 0.976, 2,533, 0.966, 0.986, 0.755, 347, 0.688, 0.819, 500, 960, 0.521, 3, 95

## C12

On HEADLINES, a unanimous tier-1 answer is correct on 0.644 of 2,315 row-seed calls (0.610 to 0.677). On the 685 non-unanimous calls, under the deterministic tie rule of AMENDMENT-5, the majority answer is correct on 295 (0.431, 95% interval 0.377 to 0.484); ties counted wrong and right bound it at 0.413 to 0.448 (26 three-way ties). Chance on three classes is 0.333.

- Label: actual local execution
- Evidence: `results/extension-a3/analysis.json#/tasks/headlines/agreement_accuracy/unanimous`; `results/extension-validation.json#/recomputed/agreement/headlines/not_unanimous`; `results/amendment-5/dominance.json#/tiebreak/headlines/order`
- Display values: 0.644, 2,315, 0.610, 0.677, 685, 0.413, 0.448, 26, 3, 0.333, 295, 0.431, 0.377, 0.484

## C13

A second implementation that imports none of the analysis code passed 393 of 393 checks and rejected 13 of 13 planted corruptions; on its own resampling stream it gives the primary interval as 2.6746 to 2.8543.

- Label: separately implemented local validation
- Evidence: `results/extension-validation.json#/n_checks`; `results/extension-validation.json#/n_checks_ok`; `results/extension-validation.json#/corruption_tests`; `results/extension-validation.json#/recomputed/primary_ci95`
- Display values: 393, 13, 2.6746, 2.8543

## C14

A clean rerun of the analysis and controls in a fresh environment matched the first run on 386 of 386 analysis fields and 286 of 286 control fields at a tolerance of 1e-9.

- Label: clean rerun
- Evidence: `results/rerun.json#/comparisons/0`; `results/rerun.json#/comparisons/1`; `results/rerun.json#/matched`
- Display values: 386, 286, 1e-9, 1, 9

## C15

Across all 32 released comparisons (4 tasks, 4 baselines, 2 depths), the point ratios fall from 0.94 to 25.86 as released to 0.30 to 6.32 under complete accounting; GSM8K and CoQA are point replays without intervals.

- Label: released-output replay
- Evidence: `results/baseline/b1b2.json#/b1/released_ratio_range`; `results/baseline/b1b2.json#/b1/complete_ratio_range`
- Display values: 32, 4, 2, 0.94, 25.86, 0.30, 6.32

## C16

On GSM8K, ABC at 2 levels costs 0.789 USD under complete accounting at accuracy 0.931, against 0.687 USD at 0.933 for its own tier-2 model, Llama 3.1 70B, run alone; at the cheapest price the package allows (tau 0.7) ABC costs 0.646 USD and is no longer dominated.

- Label: released-output replay
- Evidence: `results/baseline/b1b2.json#/b1/table/0/abc_complete_cost`; `results/baseline/released_gsm8k_llama31_70b.json#/row/cost`; `results/amendment-5/dominance.json#/dominance/0`
- Display values: 2, 0.789, 0.687, 3.1, 70, 0.931, 0.933, 0.646, 0.7

## C17

From released numbers alone, before any local run, the worst case for the conditional interval was 2.57 to 2.98.

- Label: authored diagnostic
- Evidence: `results/baseline/discriminating_power.json#/cohort/overruling|FrugalGPT|3/worst_case_ci95_tau1`
- Display values: 2.57, 2.98

## C18

Every model-output block was regenerated in a fresh environment under AMENDMENT-6: in 18 of 18 blocks (17,640 calls) answer agreement with the first run is 1.0 against the sealed floor of 0.98, all 17,640 rows are identical in every field except wall time, and the primary conditional interval regenerates as 2.6734 to 2.8563, an absolute difference of 0.0 at both ends against the sealed 0.05; a second implementation passed 883 of 883 checks and rejected 17 of 17 planted corruptions.

- Label: clean rerun
- Evidence: `results/regen-a6/compare.json#/blocks`; `results/regen-a6/compare.json#/tolerances`; `results/regen-a6/compare.json#/primary_regenerated`; `results/regen-a6/compare.json#/primary_abs_diff`; `results/regen-a6/compare.json#/matched`; `results/regen-a6-validation.json#/recomputed/totals`; `results/regen-a6-validation.json#/corruption_tests`; `results/regen-a6/run-record.json`; `results/freeze-amendment-6.json`
- Display values: 6, 18, 17,640, 1.0, 0.98, 2.6734, 2.8563, 0.0, 0.05, 883, 17

## C19

For each of the 32 comparisons (4 tasks, 4 baselines, 2 depths) the application shows ABC's released cost, its complete-accounting cost and the baseline's released cost in USD, the released and complete-accounting ratios, and for the 16 OVERRULING and HEADLINES comparisons the conditional interval from local tier-1 seed drift and the plus or minus 30% token band of the complete-accounting ratio.

- Label: released-output replay for costs and point ratios; actual local execution for the 16 conditional intervals and token bands
- Evidence: `results/baseline/b1b2.json#/b1/table`; `results/extension-a3/analysis.json#/tasks/overruling`; `results/extension-a3/analysis.json#/tasks/headlines`
- Display values: 164 strings, one per rounded value (costs to 4 decimals, ratios and interval ends to 2), each re-read by `validate/check_claims.py` from its own pointer (224 checks)

## C20

Under complete accounting at the point (tau = 1), 6 of the 8 ABC configurations (4 tasks, 2 depths) are dominated by another released configuration, that is, some configuration costs no more and scores no lower, against 2 of 8 as released; at the cheapest price the package allows (tau 0.7 and, at 3 levels, a tier-2 share of 0) 3 of 8 are dominated. Accuracy is one released value per configuration, so the accuracy side carries no interval.

- Label: released-output replay
- Evidence: `results/amendment-5/dominance.json#/counts`; `results/amendment-5/dominance.json#/dominance`
- Display values: 6, 8, 4, 2, 1, 0.7, 0, 3

## C21

On OVERRULING, ABC at 3 levels under complete accounting (0.584 USD, accuracy 0.9604) is dominated by Qwen2 72B run alone (0.395 USD, 0.9625); at the cheapest allowed price ABC costs 0.240 USD and is not dominated.

- Label: released-output replay
- Evidence: `results/amendment-5/dominance.json#/dominance/7`
- Display values: 3, 0.584, 0.9604, 2, 72, 0.395, 0.9625, 0.240

## C22

Three ABC configurations are dominated at the cheapest allowed price: CoQA 3-level (1.350 USD, macro F1 0.521) by Gemma 2 27B alone (0.716 USD, 0.543); HEADLINES 3-level (0.255 USD, 0.628) by Qwen2 72B alone (0.207 USD, 0.636) and Llama 3.1 70B alone (0.216 USD, 0.629); and OVERRULING 2-level (0.270 USD, 0.949) by ABC 3-level (0.240 USD, 0.960).

- Label: released-output replay
- Evidence: `results/amendment-5/dominance.json#/dominance/3`; `results/amendment-5/dominance.json#/dominance/5`; `results/amendment-5/dominance.json#/dominance/6`
- Display values: 3, 1.350, 0.521, 2, 27, 0.716, 0.543, 0.255, 0.628, 72, 0.207, 0.636, 3.1, 70, 0.216, 0.629, 0.270, 0.949, 0.240, 0.960

## C23

For OVERRULING 3-level against FrugalGPT, ABC stays cheaper up to a tier-2 share of 1.137 at tau 1 (0.823 at tau 1.3), so at tau 1 it is cheaper at any share; the assumption-free bracket over a share of 0 to 1 is 1.11 to 5.09, and at the local row deferral rate (0.120, mean of 3 seeds, substituted for the cost-weighted share) the ratio is 3.55 (per seed 3.60, 3.52 and 3.54).

- Label: released-output replay for the thresholds and bracket; actual local execution for the row rate
- Evidence: `results/amendment-5/dominance.json#/thresholds/28`
- Display values: 3, 1.137, 1, 0.823, 1.3, 0, 1.11, 5.09, 0.120, 3.55, 3.60, 3.52, 3.54

## C24

Against MoT-LLM Cascade at 3 levels the parity share is below 0 on both tasks (OVERRULING -0.068, HEADLINES -0.225 at tau 1), so ABC is dearer at any share; against FrugalGPT at 2 levels parity needs a share of 0.076 on OVERRULING and 0.152 on HEADLINES, against released shares of 0.234 and 0.381.

- Label: released-output replay
- Evidence: `results/amendment-5/dominance.json#/thresholds/31`; `results/amendment-5/dominance.json#/thresholds/23`; `results/amendment-5/dominance.json#/thresholds/24`; `results/amendment-5/dominance.json#/thresholds/16`
- Display values: 3, 0, -0.068, -0.225, 1, 2, 0.076, 0.152, 0.234, 0.381

## C25

The deterministic tie rule gives 295 of 685 on HEADLINES under PYTHONHASHSEED 0, 1 and 2, where the sealed rule gave 294, 288 and 290; OVERRULING has no three-way ties and gives 262 of 347 (0.755) under every rule; on the regenerated blocks the deterministic rule again gives 295 of 685, while the sealed rule gave 290 in the package's comparison and 294 in its clean rerun, so that clean rerun did not match on this one field.

- Label: actual local execution
- Evidence: `results/amendment-5/dominance.json#/hash_check`; `results/amendment-5/dominance.json#/tiebreak/overruling`; `results/regen-a6-validation.json#/checks/882`; `results/regen-a6/analysis.json#/tasks/headlines/agreement_accuracy/not_unanimous_majority`; `results/rerun-a6-disposition.json`
- Display values: 295, 685, 0, 1, 2, 294, 288, 290, 262, 347, 0.755, 3

## C26

A second implementation of AMENDMENT-5 that imports none of the analysis code passed 793 of 793 checks and rejected 20 of 20 planted corruptions; a clean rerun in a fresh environment matched the dominance output on 826 of 826 fields at 1e-9.

- Label: separately implemented local validation; clean rerun for the 826 fields
- Evidence: `results/amendment-5-validation.json#/n_checks`; `results/amendment-5-validation.json#/n_checks_ok`; `results/amendment-5-validation.json#/corruption_tests`; `results/rerun-a5.json#/comparisons/0`
- Display values: 5, 793, 20, 826, 1e-9

## C27

In all 18 local blocks no call hit the 512-token cap (truncation rate 0), the empty-answer rate is at most 0.003, and mean completion tokens run from 4.0 to 7.0; OVERRULING accuracy per seed is 0.935 to 0.941 for Llama 3 8B, 0.882 to 0.893 for Llama 3.1 8B and 0.960 to 0.964 for Gemma 2 9B.

- Label: actual local execution
- Evidence: `results/amendment-5/dominance.json#/diagnostics`
- Display values: 18, 512, 0, 0.003, 4.0, 7.0, 0.935, 0.941, 3, 8, 0.882, 0.893, 3.1, 0.960, 0.964, 2, 9

## C28

For each of the 8 ABC configurations (4 tasks, 2 depths) the application shows ABC's released accuracy (macro F1 on CoQA) and its cost in USD under three price rules (as released, every tier billed at tau 1 and the released share, and the cheapest the package allows), and every released configuration that dominates it under each rule, with that configuration's cost and accuracy.

- Label: released-output replay
- Evidence: `results/amendment-5/dominance.json#/dominance`
- Display values: 44 strings, one per rounded value, each re-read by `validate/check_claims.py` from its own pointer (64 checks)

## C29

For each of the 18 local tier-1 blocks (2 tasks, 3 models, 3 generation seeds) the page shows accuracy, empty-answer rate, truncation rate at the 512-token cap and mean completion tokens over its rows.

- Label: actual local execution
- Evidence: `results/amendment-5/dominance.json#/diagnostics`
- Display values: 32 strings, one per rounded value, each re-read by `validate/check_claims.py` from its own pointer (90 checks)

## C30

For each of the 32 comparisons the application shows the cost-weighted share w implied by the released costs and the parity share at which ABC stops being cheaper at tau 1, 0.7 and 1.3; for the 16 3-level comparisons it also shows the ratio at a tier-2 share of 0 and of 1, and for the 8 OVERRULING and HEADLINES 3-level comparisons the ratio at the mean local row deferral rate.

- Label: released-output replay for w, the parity shares and the share-0 and share-1 ratios; the local row deferral rate that the last ratio substitutes is actual local execution
- Evidence: `results/amendment-5/dominance.json#/thresholds`
- Display values: 138 strings, one per rounded value, each re-read by `validate/check_claims.py` from its own pointer (168 checks)
