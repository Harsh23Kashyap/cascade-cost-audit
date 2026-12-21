# Findings

Paper: Kolawole, Dennis, Talwalkar, Smith, "Agreement-Based Cascading for Efficient Inference" (ABC), TMLR 2025, arXiv 2407.02348v4. Released code and results: github.com/stevenkolawole/Agreement-Based-Cascading at commit 4c44c61 (MIT). Fix round 1 (14 Dec) rewrote this file after an internal review; the first version's sealed sentences that changed are listed under Errata. The AMENDMENT-6 regeneration result was added after that run finished at 09:21 the same day.

## Exact released-table replay and an accounting-code check

- Exact replay (B1, released-output replay): from the released CSVs, FrugalGPT 3-level on OVERRULING costs 1.6132 USD and ABC 3-level 0.0624 USD, a ratio of 25.86, the top of the abstract's "2-25x reduction in average price per token/request". Across all 32 released comparisons (4 tasks, 4 baselines, 2 depths) the ratios run from 0.94 to 25.86, and 30 of 32 favour ABC, as in the paper.
- The bug (actual local execution): in `base_cascade._process_in_parallel`, `zip(models, tokens_list)` is passed to `len(list(items))` before `executor.map`, which empties the iterator, so the ensemble tier's cost list is `[]` and every ensemble tier is priced at 0 USD. A 10-line test (tests/test_cost_path.py) shows the zip version returns `[]` and the list version `[1, 2, 3]`.
- Mock control (B2, actual local execution on a no-network mock API): the unmodified upstream EnsembleCascade reports 0.00352 USD, the tier-2 cost alone. With `list(items)` in place of the zip it reports 0.00488 USD, tier 1 (0.00136) plus tier 2 (0.00352). Both make 34 calls and give the same accuracy on the mock, so the bug changes the cost total only.
- CSV fingerprint (released-output replay): the released ABC 3-level cost on OVERRULING (0.0624 USD) is lower than the released ABC 2-level cost (0.0916 USD) and lower than running the three tier-1 models once each on the same 960 rows (0.254 USD, which is the 2-level complete cost of 0.346 USD minus the released 0.0916 USD). A cascade that sends every row to tier 1 cannot cost less than tier 1.
- Provenance: the released CSVs are consistent with this code path having produced them. The package cannot prove it: run.py at the same commit raises TypeError before any API call (line 104 passes four arguments to a three-parameter function), so the exact script behind the CSVs is not in the repository. Only the authors can confirm.

## New lead result: dominance under complete accounting

Locally frozen as AMENDMENT-5 (a post-discovery analysis plan, sealed in results/freeze-amendment-5.json before the recorded run); released-output replay; no model call. For each task and depth, ABC is priced with every tier paid for and compared with the 7 single models, FrugalGPT, AutoMix+T, AutoMix+P and MoT-LLM Cascade at both depths and ABC at the other depth, each at its released cost and released accuracy. A configuration is dominated when another costs no more and scores no lower, with one of the two strict. "Cheapest complete" is the lowest price the package allows: tier-1 and tier-2 tokens at 0.7 of released and, at 3 levels, a tier-2 share of 0.

| Task | Depth | ABC accuracy | Released cost | Complete cost | Cheapest complete | Dominated by (complete) | Dominated at cheapest |
|---|---|---|---|---|---|---|---|
| GSM8K | 2 | 0.931 | 0.313 | 0.789 | 0.646 | Llama 3.1 70B (0.687 USD, 0.933) | none |
| GSM8K | 3 | 0.949 | 0.611 | 2.065 | 0.945 | none | none |
| CoQA | 2 | 0.512 | 0.306 | 0.822 | 0.667 | Gemma 2 27B (0.716 USD, 0.543) | none |
| CoQA | 3 | 0.521 | 0.989 | 2.401 | 1.350 | Gemma 2 27B (0.716 USD, 0.543); AutoMix+P 3-level (1.940 USD, 0.521) | Gemma 2 27B (0.716 USD, 0.543) |
| HEADLINES | 2 | 0.618 | 0.082 | 0.219 | 0.178 | Qwen2 72B (0.207 USD, 0.636); Gemma 2 27B (0.190 USD, 0.624); Llama 3.1 70B (0.216 USD, 0.629) | none |
| HEADLINES | 3 | 0.628 | 0.159 | 0.529 | 0.255 | Qwen2 72B (0.207 USD, 0.636); Llama 3.1 70B (0.216 USD, 0.629) | Qwen2 72B (0.207 USD, 0.636); Llama 3.1 70B (0.216 USD, 0.629) |
| OVERRULING | 2 | 0.949 | 0.092 | 0.346 | 0.270 | none | ABC 3-level (0.240 USD, 0.960) |
| OVERRULING | 3 | 0.960 | 0.062 | 0.584 | 0.240 | Qwen2 72B (0.395 USD, 0.963) | none |

Costs in USD over each task's evaluation rows; accuracy is the released value (CoQA: the upstream macro F1 over answer strings).

- Under complete accounting at the point (tau = 1), 6 of the 8 ABC configurations are dominated, against 2 of 8 as released (CoQA 3-level by Gemma 2 27B, and OVERRULING 2-level by ABC 3-level, which is the CSV fingerprint again). At the cheapest complete price 3 of 8 are dominated: CoQA 3-level and HEADLINES 3-level, which are also dominated at the point, and OVERRULING 2-level, which is dominated as released and at the cheapest price but not at the point (0.346 USD, nothing cheaper scores as high).
- GSM8K 2-level: ABC costs 0.789 USD at 0.931 against 0.687 USD at 0.933 for its own tier-2 model, Llama 3.1 70B, run alone. This does not survive the token band: at the cheapest complete price ABC costs 0.646 USD and is not dominated.
- OVERRULING 3-level, the paper's headline configuration: under complete accounting ABC (0.584 USD, 0.9604) is dominated by Qwen2 72B run alone (0.395 USD, 0.9625). It is not dominated at the cheapest complete price (0.240 USD).
- Each accuracy is one released number per configuration; no per-row released outputs exist, so accuracy differences such as 0.931 against 0.933 carry no interval and are read only as released values. The CoQA 3-level AutoMix+P entry differs from ABC in the fifth decimal of macro F1 (0.52073 against 0.52067).

## Reconstructed ratio for the sealed primary endpoint

- Point, released-output replay: reconstructed from released numbers under named assumptions (tau = 1, delta = 0, the released cost-weighted deferral share, tier-2 tokens on deferred rows at their average), ABC at 3 levels on OVERRULING is 2.76 times cheaper than FrugalGPT at 3 levels when every tier is paid for, against 25.86 as released. The ABC cost rises from 0.0624 USD to 0.584 USD; FrugalGPT stays at 1.6132 USD.
- Conditional interval, actual local execution: local tier-1 seed drift alone gives 2.67 to 2.86 (20,000 Monte Carlo draws over 960 cohort rows; three local tier-1 models with three generation seeds each, 8,640 calls on this task). It covers only run-to-run drift in tier-1 completion tokens and deferral, with the assumptions above held fixed. It leaves out the deferral-share gap, the token band, tier-2 behaviour and the baselines' own variation.
- Assumption-free bracket (AMENDMENT-5): with the tier-2 share anywhere from 0 to 1 at tau = 1, the ratio runs from 1.11 to 5.09. ABC stays cheaper than FrugalGPT at 3 levels up to a share of 1.137 at tau 1 (0.823 at tau 1.3), so at tau 1 it is cheaper at any share.
- At the local row deferral rate (0.120, mean of 3 seeds, substituted for the cost-weighted share) the ratio is 3.55 (per seed 3.60, 3.52 and 3.54), outside the conditional interval. Both shares are reported, since the released row rate is not known.
- Token band: with every tier-1 and tier-2 token count moved by plus or minus 30% (for tokenizer and endpoint differences between Together and the local models), the ratio ranges from 2.18 to 3.77.
- From released numbers alone, before any local run, the worst case for the conditional interval was 2.57 to 2.98 (results/baseline/discriminating_power.json). The seal came after this and after the point 2.76 were known, so the sealed target, an interval inside (1, 12.93), was close to certain to be met; meeting it is not evidence (Errata E1).

## The deferral share w

- w is a cost-weighted proxy: released ABC 2-level cost over the Llama 3.1 70B single-run cost, 0.234 on OVERRULING and 0.381 on HEADLINES. Because the released code prices the ensemble tier at 0 USD, the released ABC 2-level cost is the 70B's cost on deferred rows only, so w equals the share of deferred rows times the 70B's tokens per deferred row relative to its tokens per row overall. It equals a row deferral rate only if deferred rows carry average 70B tokens (the proportional-token assumption). At 3 levels the same w is multiplied by the tier-2 sum, which assumes the same proportion for the three tier-2 models; this was not measured.
- Local tier-1 row deferral rates on OVERRULING per seed: 0.116, 0.124 and 0.122 (of 960 rows each); on HEADLINES 0.227, 0.235 and 0.223 (of 1,000). Pairwise differences between seeds are at most 0.008 and 0.012. The local Q4 copies defer at about half of w on OVERRULING; this compares two different quantities from separately run configurations and is not read causally.
- 102 OVERRULING rows and 106 HEADLINES rows change deferral status across seeds, above the sealed floor of 20, so the drift variance was estimated from the data rather than the worst-case fallback.

## Thresholds against every baseline

AMENDMENT-5 reports, for each task, baseline and depth, the share w* at which ABC's complete cost equals the baseline's (ABC is cheaper exactly when the share is below w*), at tau 1, 0.7 and 1.3 (results/amendment-5/dominance.json, 32 entries).

- FrugalGPT at 2 levels: parity needs a share of 0.076 on OVERRULING and 0.152 on HEADLINES, against released shares of 0.234 and 0.381. At tau 0.7 the OVERRULING parity share is 0.272, above 0.234, so the OVERRULING 2-level reversal crosses parity inside the token band; the HEADLINES one does not (0.343, below 0.381).
- MoT-LLM Cascade at 3 levels: the parity share is below 0 on both tasks (OVERRULING -0.068, HEADLINES -0.225 at tau 1), so ABC is dearer at any share.

## Secondary results

All on the same 960 OVERRULING rows and the first 1,000 HEADLINES test rows, three seeds per tier-1 model. Points are released-output replay at tau = 1, delta = 0; the bracketed conditional intervals come from local tier-1 seed drift only.

| Task | Baseline | Released 2-level | Complete 2-level | Released 3-level | Complete 3-level (conditional interval) |
|---|---|---|---|---|---|
| OVERRULING | FrugalGPT | 3.10 | 0.82 | 25.86 | 2.76 (2.67 to 2.86) |
| OVERRULING | AutoMix+T | 11.44 | 3.03 | 15.68 | 1.68 (1.62 to 1.73) |
| OVERRULING | AutoMix+P | 7.16 | 1.89 | 10.35 | 1.11 (1.07 to 1.14) |
| OVERRULING | MoT-LLM Cascade | 2.62 | 0.69 | 3.83 | 0.41 (0.40 to 0.42) |
| HEADLINES | FrugalGPT | 2.07 | 0.77 | 4.71 | 1.41 (1.39 to 1.44) |
| HEADLINES | AutoMix+T | 9.95 | 3.73 | 21.05 | 6.32 (6.20 to 6.45) |
| HEADLINES | AutoMix+P | 9.78 | 3.67 | 12.25 | 3.68 (3.61 to 3.75) |
| HEADLINES | MoT-LLM Cascade | 2.04 | 0.76 | 0.995 | 0.30 (0.29 to 0.30) |

Ratios are baseline cost over ABC cost; above 1 means ABC is cheaper.

- Of these 16 comparisons, 10 conditional intervals lie above 1 and 6 below 1. At tau = 1, ABC costs more than FrugalGPT at 2 levels on both tasks (0.82 and 0.77; the OVERRULING one crosses parity in the token band, see Thresholds) and more than MoT-LLM Cascade at both depths (OVERRULING 0.69 and 0.41, HEADLINES 0.76 and 0.30). As released, only HEADLINES MoT-LLM Cascade 3-level (0.995) was not in ABC's favour.
- The 2-level conditional intervals have near-zero width, so they are not printed as intervals: at that depth only the tier-1 token term varies, and tier-1 completion tokens barely move between seeds (OVERRULING answers are a single digit; one row of one Llama 3.1 8B seed carries 18 extra tokens).
- GSM8K and CoQA were not run locally. A point replay from the released CSVs (no interval) gives complete-accounting ratios from 0.39 to 3.53 for those two tasks; across all four tasks the 32 point ratios run from 0.30 to 6.32, against 0.94 to 25.86 released.

## Which tier-1 answers are right (descriptive)

Unit: one row under one seed (a row-seed call); intervals resample whole rows.

- OVERRULING: when the three tier-1 models agree, the shared answer is correct on 0.976 of 2,533 row-seed calls (95% interval 0.966 to 0.986). On the 347 non-unanimous calls the majority answer is correct on 262 (0.755, 95% interval 0.688 to 0.819); there are no three-way ties, so every tie rule gives the same value. The most common label is 500 of 960 rows (0.521).
- HEADLINES: unanimous answers are correct on 0.644 of 2,315 row-seed calls (0.610 to 0.677). On the 685 non-unanimous calls, under the deterministic tie rule of AMENDMENT-5 (two of three agreeing wins; on a three-way tie the first model's non-empty answer in the order Llama 3 8B, Llama 3.1 8B, Gemma 2 9B), the majority answer is correct on 295 (0.431, 95% interval 0.377 to 0.484; 10,000 row-cluster bootstrap resamples from one resampling stream). Ties counted wrong and right bound it at 0.413 to 0.448 (26 three-way ties). The lexicographic rule gives 294. The new rule gives 295 under PYTHONHASHSEED 0, 1 and 2; the sealed rule gave 294, 288 and 290 (Errata E4). On the regenerated blocks the order rule again gives 295 of 685, while the sealed rule gave 290 in the package's comparison and 294 in its clean rerun, so the clean rerun did not match on that field. The most common label is 340 of 1,000 rows (0.340); chance on three classes is 0.333.
- These strata come from one cohort and are descriptive; no test was run on them.

## Per-model and per-seed diagnostics

From the 18 local blocks (AMENDMENT-5 item 7). Truncated means done_reason "length" at the 512-token cap.

| Task | Model | Seed | Rows | Accuracy | Empty | Truncated | Mean completion tokens | Mean s per call |
|---|---|---|---|---|---|---|---|---|
| OVERRULING | Llama 3 8B | 11 | 960 | 0.941 | 0.000 | 0.000 | 5.00 | 2.08 |
| OVERRULING | Llama 3 8B | 12 | 960 | 0.938 | 0.000 | 0.000 | 5.00 | 1.99 |
| OVERRULING | Llama 3 8B | 13 | 960 | 0.935 | 0.000 | 0.000 | 5.00 | 1.70 |
| OVERRULING | Llama 3.1 8B | 11 | 960 | 0.893 | 0.000 | 0.000 | 5.00 | 2.36 |
| OVERRULING | Llama 3.1 8B | 12 | 960 | 0.882 | 0.001 | 0.000 | 5.02 | 1.29 |
| OVERRULING | Llama 3.1 8B | 13 | 960 | 0.889 | 0.000 | 0.000 | 5.00 | 1.27 |
| OVERRULING | Gemma 2 9B | 11 | 960 | 0.960 | 0.000 | 0.000 | 7.00 | 3.58 |
| OVERRULING | Gemma 2 9B | 12 | 960 | 0.961 | 0.000 | 0.000 | 7.00 | 4.05 |
| OVERRULING | Gemma 2 9B | 13 | 960 | 0.964 | 0.000 | 0.000 | 7.00 | 3.94 |
| HEADLINES | Llama 3 8B | 11 | 1,000 | 0.583 | 0.001 | 0.000 | 4.00 | 2.43 |
| HEADLINES | Llama 3 8B | 12 | 1,000 | 0.573 | 0.003 | 0.000 | 4.00 | 2.13 |
| HEADLINES | Llama 3 8B | 13 | 1,000 | 0.581 | 0.001 | 0.000 | 4.00 | 1.14 |
| HEADLINES | Llama 3.1 8B | 11 | 1,000 | 0.567 | 0.002 | 0.000 | 4.02 | 1.21 |
| HEADLINES | Llama 3.1 8B | 12 | 1,000 | 0.579 | 0.001 | 0.000 | 4.24 | 1.21 |
| HEADLINES | Llama 3.1 8B | 13 | 1,000 | 0.587 | 0.001 | 0.000 | 4.11 | 2.89 |
| HEADLINES | Gemma 2 9B | 11 | 1,000 | 0.611 | 0.003 | 0.000 | 6.00 | 1.74 |
| HEADLINES | Gemma 2 9B | 12 | 1,000 | 0.610 | 0.001 | 0.000 | 6.00 | 1.47 |
| HEADLINES | Gemma 2 9B | 13 | 1,000 | 0.609 | 0.002 | 0.000 | 6.00 | 1.43 |

- No call in the 18 blocks reached the 512-token cap, and the empty-answer rate is at most 0.003, so truncated or empty answers do not explain the halved deferral rate. Seconds per call reflect a shared server under other studies' load and are not a speed comparison between models.

## Checks on the result

- Second implementation of the first analysis (validate/validate_abc.py, imports nothing from src/ or scripts/): 393 of 393 checks passed and 13 of 13 planted corruptions were rejected. On its own resampling stream it gives the same point (2.7619) and a conditional interval of 2.6746 to 2.8543, against 2.6734 to 2.8563 reported.
- Second implementation of AMENDMENT-5 (validate/validate_a5.py): 793 of 793 checks passed and 20 of 20 planted corruptions were rejected (3 reorders, 8 score changes, 5 membership changes, 4 label or flag flips), each by its own check; its bootstrap interval ends equal the producer's.
- Clean reruns (clean rerun): a fresh venv from environment/uv.lock with the uv cache off reran the analysis and controls (386 of 386 analysis fields and 286 of 286 B1 and B2 fields matched at 1e-9) and, separately, AMENDMENT-5 (826 of 826 dominance fields at 1e-9, 0 differences; the second implementation's 90 recomputed fields identical). These cover the analysis; the generation blocks were regenerated separately (next item).
- Regeneration of every model-output block (clean rerun under AMENDMENT-6, sealed in results/freeze-amendment-6.json): all 18 tier-1 blocks (17,640 calls: 3 models, 2 tasks, 3 seeds) were generated again from a fresh venv built from environment/uv.lock, into a new run directory, on the shared server at num_ctx 8192 with the first run's model digests, from 04:09 to 09:21 on 14 Dec, one attempt per model and every step exit 0. Answer agreement with the first run is 1.0 in each of the 18 blocks against the sealed floor of 0.98. All 17,640 rows equal the first run in answer, full text, completion token count, correct flag, prompt hash and per-call seed; only wall time differs (on 17,635 of 17,640 rows). The primary conditional interval regenerates as 2.6734 to 2.8563, an absolute difference of 0.0 at both ends against the sealed 0.05, and all 32 interval ends of the 16 comparisons differ by 0.0. Per-seed deferral rates are unchanged (OVERRULING 0.116, 0.124 and 0.122; HEADLINES 0.227, 0.235 and 0.223). The first-run blocks came from a shared and a private server and, for Llama 3.1 8B, a context length of 32,768; none of these differences changed an output field. So the same seeds give the same output through this pipeline. That is not a measure of run-to-run noise; the three seeds supply that.
- Second implementation of the regeneration comparison (validate/validate_a6.py, reads the raw first and regenerated files and imports nothing from src/ or scripts/): 883 of 883 checks passed and 17 of 17 planted corruptions were rejected, including a first-run block copied in place of a regenerated one. Each regenerated block's summed row seconds fall between 0.9 and 1.0 of its receipt's wall time and every file was written inside the run window, so the blocks were generated in this run rather than copied. On its own resampling stream it gives 2.6746 to 2.8543 on both the first and the regenerated blocks.
- Clean rerun of the regeneration comparison (results/rerun-a6.json): a fresh venv reran scripts/compare_a6.py and the second implementation; compare.json (384 fields), every cost and interval field and the second implementation's 222 recomputed fields matched at 1e-9. The clean rerun did not match on one field: the sealed hash-order tie rule's HEADLINES non-unanimous majority on the regenerated blocks (290 of 685 in the package, 294 in the rerun), the hash dependence described under the tie rule above. It was reported and not retried (results/rerun-a6-disposition.json); no reported value changes.
- Server check: on the 795 OVERRULING rows that a killed Gemma 2 9B seed 12 attempt (separate local server) shares with the completed block (shared server), answers, full text and completion token counts agree on 795 of 795. This compares two runs with the same seed; it is not an estimate of run-to-run noise.

## Errata for sealed sentences

PROTOCOL.md, AMENDMENT-1 to 4 and the first records stay unedited; these entries correct how they are read.

- E1. PROTOCOL.md "Status at registration" and "Primary endpoint": the seal followed the point 2.76 and the 2.57 to 2.98 worst case, so the protocol is a locally frozen, post-discovery analysis plan. The first version's "the protocol verdict is supported" is withdrawn as a result.
- E2. PROTOCOL.md "Primary endpoint" decision rule: it calls an interval wholly below 1 "partly supported" and gives no outcome for an interval between 12.93 and 25.86. No verdict is drawn from the rule here; the result is stated as the numbers above.
- E3. PROTOCOL.md and the first findings call the 2.67 to 2.86 range a "95% Monte Carlo interval" for the corrected comparison. It is a conditional seed-drift interval under the assumptions named with it.
- E4. The sealed HEADLINES non-unanimous majority (0.4234, results/extension-a3/analysis.json) breaks 26 three-way ties by string hash order; it stays in that file, and the AMENDMENT-5 rule (0.431) replaces it in the text.
- E5. The first findings stated "ABC costs more than FrugalGPT at 2 levels on both tasks" without qualification; PROTOCOL.md's own analysis plan put OVERRULING 2-level parity at tau = 0.757, inside the token band.
- E6. The first claims labelled C1, C7 and C8 "actual local execution"; their points and signs are released-output replay, and only the conditional intervals come from local runs.
- E7. The first findings said "The cause is in the released code"; the CSVs are consistent with that path, which the authors would have to confirm.

## What failed

- The development-slice run B3 (Llama 3.1 8B, 40 plus 40 training rows) never ran: the model download ran at 0.8 to 6.4 MB/s and the shared heavy-job queue gave no slot within the stage. The tau spread it was meant to check is covered here only by the plus or minus 30% band.
- The shared Ollama server restarted twice before the first cohort call and the sealed runner had no retry (AMENDMENT-1 added one that re-sends the identical request). Later, other studies' models evicted ours and calls slowed from about 1 s to 53 to 141 s (AMENDMENT-2 moved the remaining calls to a private loopback server with the same binary, weights and settings). After an interruption that server could no longer be started under the shared-server rule, so the last five Gemma 2 9B blocks ran on the shared server at num_ctx 8192 (AMENDMENT-3). The Gemma OVERRULING seed 12 attempt on the private server stopped at 795 of 960 rows and is kept unchanged as a failed attempt.
- Hypothesis, cohort, seeds, prompts, sampling, deferral rule, accounting and endpoint did not change in any amendment. Server settings did: Llama 3.1 8B ran without a num_ctx option (context length 32,768), while the Gemma 2 9B blocks ran at 8,192.

## Limits

- Tier 1 ran as local 4-bit (Q4_K_M) copies through Ollama, not on Together's endpoints, so local token counts and deferral rates are used only for drift around the released values. Tiers 2 and 3 were not run (no local 70B to 405B models); tier-2 drift is drawn from the tier-1 drift distribution, and tier-2 tokens on deferred rows are assumed average. Neither was measured.
- The baselines' own costs are held at their released values; their run-to-run variation is in no interval. Only ABC's cost path was mock-audited (B2); the FrugalGPT, AutoMix and MoT paths are taken as correctly priced from reading the code.
- The dominance table compares released accuracies with no per-row outputs, so it shows which configurations are cheaper at no lower released accuracy, not that any accuracy difference is real.
- GSM8K and CoQA have point ratios only. The image and GPU experiments of Sections 5.1, 5.2.1 and 5.2.2 are out of scope.
- The released OVERRULING split is unseeded upstream; this study fixed `train_test_split(test_size=.4, seed=0)`, so its 960 rows need not be the paper's 960.
- Other upstream points, outside the cost result: run.py line 104 raises TypeError before any API call; the API runs use a fixed unanimity threshold of 1.0 where Appendix B describes a threshold estimated from about 100 samples; the CoQA "F1" is sklearn macro F1 over normalised answer strings, not token F1; Proposition 4.1 writes the ensemble cost factor as k^rho where Eq. 1 gives k^(1 - rho); the Figure 5 axis reads "$ per 1K tokens" while its values are the CSV totals times 1,000.
- The bug is in the cost path only; this study does not test ABC's released accuracies.

## Unrun

- Development slice B3: `cd <workspace>/toolkit && python3 -m prt heavy -- env -i HOME=~ PATH=/usr/bin:/bin TOGETHER_NO_BANNER=1 HF_HUB_OFFLINE=1 ./.venv/bin/python ./scripts/run_baseline.py --part b3 --seeds 1 2`.
- Any rerun on Together's paid API: not done and not planned (no paid APIs).
