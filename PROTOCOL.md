# PROTOCOL: complete-accounting cost ratios for Agreement-Based Cascading, with intervals

## Status at registration

UNRUN; locally frozen on 2026-12-09 by `python3 -m prt seal` (results/freeze.json). The extension has not run. Known before the seal (results/exposure-ledger.md): every released value, the 32 complete-accounting point ratios with tau = 1 and delta = 0 (primary point 2.76), and a worst-case interval from released numbers alone. No model output on any cohort row has been seen.

## Question

The paper (Kolawole, Dennis, Talwalkar, Smith, TMLR 2025, arXiv 2407.02348) reports a "2-25x reduction in average price per token/request" against prior LLM cascades on four API tasks. Its released code prices an ensemble tier at 0 USD, because `_process_in_parallel` consumes `zip(models, tokens_list)` in `len(list(items))` before `executor.map`. When every tier is paid for, what are the cost ratios on OVERRULING and HEADLINES, and how certain are they, given that an ensemble run's tokens and deferral rate differ from run to run?

## Hypothesis

For OVERRULING at 3 levels, the FrugalGPT/ABC cost ratio under complete accounting has a 95% interval inside (1, 12.93): above cost parity and below half of the released 25.86. Mechanism: the released ABC cost equals only the cost of the last tier reached, so adding the tier-1 trio on all 960 inputs (0.2544 USD at single-run token counts) and the tier-2 trio on deferred inputs raises the ABC cost from 0.0624 to about 0.584 USD.

## Data

- Released results CSVs at upstream commit 4c44c61 (sha256 pinned in src/abc_audit/upstream.py): single-run and cascade costs at Together prices for 7 models, ABC and 4 baselines at 2 and 3 levels.
- OVERRULING (LawInformedAI/overruling, revision 5d8dc61, 2,400 rows) and HEADLINES (steve1989/financial_news_headlines, revision 56ac346), sha256 pinned in src/abc_audit/data.py. No license on either card: local use only, no rows redistributed; outputs store row ids, labels and model answers.
- Local tier-1 models through Ollama 0.32.1: llama3:8b-instruct-q4_K_M (for Meta-Llama-3-8B-Instruct-Lite), llama3.1:8b-instruct-q4_K_M (for Meta-Llama-3.1-8B-Instruct-Turbo), gemma2:9b-instruct-q4_K_M (for google/gemma-2-9b-it). Digests are recorded at run start in results/extension/progress.jsonl.

## Evaluation cohort

- OVERRULING: the 960-row test portion of `train_test_split(test_size=.4, seed=0)` over the 2,400 rows (upstream uses the same call with no seed).
- HEADLINES: rows 0 to 999 of the test split, as upstream inference_cascade takes the first 1,000.
- Development slice: 40 rows sampled with seed 20261209 from the OVERRULING training portion and 40 HEADLINES training rows, never cohort rows. Before the seal it was used only through released numbers and the mock run; the local model run on it (B3) could not start inside this stage (model download at 0.8 to 6.4 MB/s and a full shared heavy-job queue) and is listed under Unrun. It may run after the seal because it touches no cohort row and changes nothing sealed.
- The cohort rule is fixed here; no row is dropped after the run. Empty or truncated answers stay in and count as disagreement, as in upstream coe.py.

## Methods

1. For each tier-1 model, each task and seeds 11, 12 and 13, call the model once per cohort row through the upstream `ServiceProvider.call_api` (same system message, 4-shot template, temperature 0.6) with an Ollama client that sets a per-call seed derived from (seed, model, prompt) and caps completions at 512 tokens. Extract answers with upstream `extract_answer` and the upstream label regex. 18 blocks, 17,640 calls (scripts/run_extension.py, one gzip receipt per block).
2. Per seed and row, the tier-1 trio defers when its three answers are not identical or the shared answer is empty (upstream unanimity rule, threshold 1.0).
3. Complete accounting (src/abc_audit/accounting.py): 2-level C* = tau1 x (sum of the three tier-1 single-run costs) + released ABC 2-level cost; 3-level C* = tau1 x tier-1 sum + (w + delta) x tau2 x (sum of the three tier-2 single-run costs) + released ABC 3-level cost, with w = released ABC 2-level cost / Llama 3.1 70B single-run cost.
4. tau: for a random pair of distinct seeds, each tier-1 model's mean per-row difference in completion tokens, divided by that model's released tokens per row (cost / Table 1 price), plus 1, cost-weighted over the trio. Only completions differ between runs with identical prompts, so prompt tokens cancel. tau2 is an independent draw of the same quantity (tier 2 is not run locally).
5. delta ~ Normal(0, sqrt(2V)), V = sum over rows of (S/(S-1)) p_i(1-p_i) / N^2, where p_i is row i's deferral share over the S = 3 seeds: the variance between two independent runs' deferral rates on the same rows.
6. scripts/analyze_extension.py draws 20,000 times (numpy seed 295); each draw resamples cohort rows with replacement, recomputes V and tau1 and tau2, draws delta, and prices both depths for each of the 4 baselines.

## Control

- The paper's own accounting: released ratios recomputed from the CSVs (B1), the strongest equally informed comparison because it uses the same runs and prices.
- Positive control for the mechanism: the upstream EnsembleCascade on a no-network mock reports only the tier-2 cost, and the same code with `list(items)` reports tier-1 plus tier-2 (B2, results/baseline/b1b2.json).
- Neutral control inside the analysis: tau = 1 and delta = 0 give the scout point values exactly (tests/test_accounting.py).

## Primary endpoint

The 95% Monte Carlo interval of the OVERRULING 3-level FrugalGPT/ABC complete-accounting cost ratio. Target: interval inside (1, 12.93). Supported if inside; partly supported if the upper end is at or below 1; inconclusive if it contains 12.93; refuted if it reaches 25.86.

## Analysis plan

- Independent unit: the cohort row. The 9 calls per row (3 models x 3 seeds) are clustered within the row; every resample draws whole rows.
- Minimum detectable effect and sample size: from released numbers alone, the worst-case delta SD at N = 960 is 0.0193 and the primary interval with tau = 1 is [2.57, 2.98] (results/baseline/discriminating_power.json). The distance from the point 2.76 to 12.93 is about 50 times that half-width, and reaching 12.93 would need tau = 0.12, so the cohort size resolves the endpoint. For the 2-level FrugalGPT comparison on OVERRULING, parity needs tau = 0.757, so the local tau must resolve a 24% token drift; the development slice measures its spread.
- Discordant-pair floor: at least 20 cohort rows whose deferral status differs across seeds. Below that, V falls back to the worst case w(1-w)/N, reported as such.
- Equivalence margin for a tie: a 2-level ratio whose interval lies inside [0.9, 1.1] is reported as cost parity.
- Seeds: generation seeds 11, 12, 13; Monte Carlo seed 295; development seeds 1 and 2.
- Inconclusive: the primary interval contains 12.93; a secondary ratio's interval contains 1 (reported as "ABC neither cheaper nor dearer").
- Also reported, outside the interval: the ratios at tau1 = tau2 = 0.7 and 1.3 (a +/-30% token band for tokenizer and endpoint differences between Together and the local models).

## Secondary measures

- The other 15 OVERRULING and HEADLINES comparisons (4 baselines x 2 depths, minus the primary) with the same intervals; count of comparisons whose interval lies above 1.
- Local deferral rate per seed and its pairwise differences, against the released implied deferral share w (OVERRULING 0.234, HEADLINES 0.381).
- Per model and seed: accuracy against labels, empty-answer rate, truncation rate (done_reason "length"), completion tokens, wall time.
- Accuracy of unanimous tier-1 answers against the per-row majority of non-unanimous ones (Harsh's question 3: what decides which system answers a given question correctly).

## Costs

No money. Local compute: 17,640 generations; the per-call rate on this laptop is not yet measured (B3 unrun), so 0.3 to 1.0 s per call, about 1.5 to 5 hours, is an assumption. Blocks run OVERRULING first for each model. Analysis takes minutes. Downloads: three models of about 4.7 to 5.4 GB each, pulled and removed one at a time.

## Rerun tolerance

- Analysis rerun from the same blocks: identical output (fixed Monte Carlo seed), compared to 1e-9.
- Clean rerun of all 18 blocks with the same seeds: per-model answer agreement with the first run of at least 0.98 per block, and primary interval endpoints within 0.05. A larger difference is reported as rerun instability next to the result, not hidden.

## Failure handling

- A block that exits non-zero keeps its partial JSONL and receipt. The model's six blocks are rerun with `--attempt N+1`; the analysis uses the highest attempt whose block has one line per cohort row and lists the files it used.
- The shared Ollama server restarting mid-block counts as a failed block (handled as above).
- A model tag that cannot be pulled, a dataset or upstream hash mismatch, or any change to code, seeds, cohort or prompts needs AMENDMENT-<n>.md and a separate seal (`--out results/freeze-amendment-<n>.json`) before running.
- More than 10% empty answers for a model: the run is kept and analysed as specified (empty counts as disagreement) and the rate is reported beside the result.

## Validation scope

- Validates: the per-tier cost accounting of the released API results on OVERRULING and HEADLINES, and the size of run-to-run drift in tier-1 tokens and deferral rate for Q4 local copies of the three tier-1 models.
- Does not validate: Together's own endpoints (FP8 and int4 serving, a different tokenizer for token counts), tier-2 and tier-3 behaviour (no local 70B to 405B runs), GSM8K and CoQA (point ratios and the +/-30% band only), run-to-run variation of the baselines' own costs, or the image and GPU experiments of Sections 5.1 and 5.2.1 to 5.2.2.

## Unrun

Development-slice run B3 (Llama 3.1 8B, seeds 1 and 2, 40 + 40 training rows):

```
cd <workspace>/toolkit && python3 -m prt heavy -- env -i HOME=~ PATH=/usr/bin:/bin TOGETHER_NO_BANNER=1 HF_HUB_OFFLINE=1 ./.venv/bin/python ./scripts/run_baseline.py --part b3 --seeds 1 2
```

Everything in Methods. Exact commands, one model at a time (pull, run, then `ollama rm` the tag):

```
cd <workspace>/toolkit && python3 -m prt heavy -- env -i HOME=~ PATH=/usr/bin:/bin TOGETHER_NO_BANNER=1 HF_HUB_OFFLINE=1 ./.venv/bin/python ./scripts/run_extension.py --model meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo
cd <workspace>/toolkit && python3 -m prt heavy -- env -i HOME=~ PATH=/usr/bin:/bin TOGETHER_NO_BANNER=1 HF_HUB_OFFLINE=1 ./.venv/bin/python ./scripts/run_extension.py --model meta-llama/Meta-Llama-3-8B-Instruct-Lite
cd <workspace>/toolkit && python3 -m prt heavy -- env -i HOME=~ PATH=/usr/bin:/bin TOGETHER_NO_BANNER=1 HF_HUB_OFFLINE=1 ./.venv/bin/python ./scripts/run_extension.py --model google/gemma-2-9b-it
cd <workspace>/toolkit && python3 -m prt heavy -- env -i HOME=~ PATH=/usr/bin:/bin TOGETHER_NO_BANNER=1 HF_HUB_OFFLINE=1 ./.venv/bin/python ./scripts/analyze_extension.py
```
