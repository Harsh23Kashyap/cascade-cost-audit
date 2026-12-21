# AMENDMENT-5: dominance table, deferral-share thresholds and a deterministic tie rule

Written 2026-12-14 by the experimenter stage of fix round 1, after the panel review of the first delivery. The protocol seal and the AMENDMENT-1 to 4 seals are unchanged; this amendment has its own seal, results/freeze-amendment-5.json, taken before the recorded run.

## Status

A post-discovery analysis plan, locally frozen. Everything it uses was known before the seal: the released CSVs, the 32 complete-accounting points, the 18 local blocks and results/extension-a3/analysis.json. It adds no new model call. It does not change any first-run file or the primary endpoint of PROTOCOL.md.

## Change

1. scripts/dominance_a5.py reads the four released CSVs (sha256 pinned in src/abc_audit/upstream.py) and the 18 complete blocks (chosen by the sealed lookup in scripts/analyze_extension_a3.py). It writes results/amendment-5/dominance.json and a run record, results/amendment-5/run-record.json, and keeps one gzip receipt in results/amendment-5/receipts/.
2. Dominance table. For each of the four tasks (GSM8K, CoQA, HEADLINES, OVERRULING) and each depth (2 and 3 levels), the configurations are the 7 single models, FrugalGPT, AutoMix_T, AutoMix_P and MoT-LLM Cascade at both depths, and ABC at both depths: 17 per task, each with its released accuracy and a cost. ABC is priced by the complete accounting of src/abc_audit/accounting.py at tau = 1, delta = 0; every other configuration keeps its released cost. A configuration X is dominated when some other configuration Y on the same task has cost(Y) <= cost(X) and accuracy(Y) >= accuracy(X), with at least one strict. For each ABC configuration the table lists every configuration that dominates it, under three ABC prices: released (as published), complete at the point, and the cheapest complete price the package allows (tau1 = tau2 = 0.7 and, at 3 levels, a tier-2 share of 0). A dominance that holds at the cheapest price is called robust to the token band and the share.
3. Accuracy is the single released value of each configuration. No per-row released outputs exist, so accuracy differences carry no interval; the table reports them as differences in released accuracy and does not read them causally.
4. Deferral-share threshold. w = released ABC 2-level cost / Llama 3.1 70B single-run cost is a cost-weighted proxy: it equals the share of deferred rows times the 70B's tokens per deferred row relative to its tokens per row overall, and it equals a row deferral rate only if deferred rows carry average tokens. For each task, baseline and depth the script reports the share w* at which ABC's complete cost equals the baseline's cost. At 2 levels the complete cost is tau1 x (tier-1 sum) + w x (70B single cost), so w* = (baseline - tau1 x tier-1 sum) / (70B single cost). At 3 levels it is tau1 x (tier-1 sum) + w x tau2 x (tier-2 sum) + released 3-level cost, so w* = (baseline - tau1 x tier-1 sum - released 3-level cost) / (tau2 x tier-2 sum). Both at tau = 1, 0.7 and 1.3. ABC is cheaper exactly when the share is below w*.
5. Brackets at 3 levels. The ratio at a tier-2 share of 0 and of 1 (tau = 1): the range that needs no assumption about the share. The ratio at the local tier-1 row deferral rate (mean over the three seeds, and each seed) on OVERRULING and HEADLINES, labelled as a row rate substituted for a cost-weighted share.
6. Deterministic tie rule. The sealed majority for non-unanimous rows, `max(set(votes), key=votes.count)`, breaks three-way ties by string hash order. The new rule: an answer given by at least two of the three models wins; when all three differ, the non-empty answer of the first model in the order Llama 3 8B, Llama 3.1 8B, Gemma 2 9B wins; an empty or missing winner counts as wrong. Secondary rule: the lexicographically smallest non-empty tied answer. Bounds: ties counted wrong, and ties counted right when any tied answer matches the label. Intervals: 10,000 row-cluster bootstrap resamples, numpy default_rng(295). The script runs this computation again in two child processes with PYTHONHASHSEED 1 and 2, and records whether the new rule's output is identical in all three and how often the sealed rule's output differs.
7. Diagnostics. Per task, model and seed: rows, accuracy against labels, empty-answer rate, truncation rate (done_reason "length"), mean completion tokens and mean seconds per call; per task and seed, the row deferral rate.
8. The run goes through `prt heavy` with PRT_HEAVY_GB=2 (CPU only).

## Disclosed before the seal

Before the seal, tests/test_a5_dominance.py ran (4 passed) and the functions ran once on synthetic votes and on the released CSVs, printing the GSM8K Pareto sets; no local block was read by the new script before the seal.

## What does not change

PROTOCOL.md, its hypothesis, cohort, seeds, models, prompts, sampling, deferral rule, accounting, Monte Carlo seed, primary endpoint and decision rule; AMENDMENT-1 to 4; every first-run output. The sealed HEADLINES majority value (0.4234, results/extension-a3/analysis.json) stays as written, with the new value reported beside it.

## Known limits

- Baseline costs are released values. Only ABC's cost path was mock-audited (B2); the FrugalGPT, AutoMix and MoT paths are taken as correctly priced from reading the code.
- Tier-2 token drift is not measured; the 0.7 to 1.3 band stands in for it.
- CoQA accuracy is the upstream macro F1 over strings, not a proportion.
