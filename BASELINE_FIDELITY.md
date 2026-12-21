# BASELINE_FIDELITY

Reported, Ours and Tolerance were written on 2026-12-09 before any baseline command ran. Verdict was filled after.

## Reported

- B1, headline ratio. Abstract: "2-25x reduction in average price per token/request" against prior LLM cascades. The top of that range is OVERRULING at 3 levels: FrugalGPT 3-level cost 1.6132 USD over ABC ("CoE") 3-level cost 0.0624 USD in results/single_models_overruling.csv, ratio 25.86. Figure 5 (page 12) plots these CSV costs times 1,000. Across the 32 comparisons (4 datasets, 2 depths, 4 baselines), the released CSVs give ratios from 0.94 to 25.86.
- B2, cost path. The paper prices every model call at the Table 1 Together rates (page 12) and Section 4.4 states that the cascade "pays the cost of evaluating both H1k(x) and h2(x)" on deferred inputs. So a 2-level ABC run should cost the tier-1 trio on every input plus the tier-2 model on deferred inputs.
- B3, tier-1 single models. Released single-run accuracy and cost on the 960 OVERRULING test rows: Llama 3 8B Lite 0.886 (0.0425 USD), Llama 3.1 8B Turbo 0.911 (0.0799 USD), Gemma 2 9B 0.845 (0.1320 USD); on the 1,000 HEADLINES test rows: 0.606, 0.539, 0.514 (0.0225, 0.0441, 0.0704 USD). Implied tokens per example from cost and price: OVERRULING 442, 462, 458; HEADLINES 225, 245, 235.

## Ours

- B1: re-score the four released CSVs at commit 4c44c61 with src/abc_audit/accounting.py. No setting difference; this is exact re-scoring of released outputs.
- B2: run the unmodified upstream EnsembleCascade (src/methods/coe.py and base_cascade.py at commit 4c44c61) with a no-network mock client: 10 prompts, tier-1 trio at 100, 200 and 300 tokens per call, Llama 3.1 70B at 1,000 tokens, tier 1 unanimous on 6 of 10 prompts, prices from the upstream TogetherAIAPI.calculate_cost. Then the same run with one change, `_process_in_parallel(list(items), ...)`. Differences from the paper: mock answers and token counts instead of Together calls; the cost code is the paper's own.
- B3: Llama 3.1 8B Instruct, Q4_K_M GGUF through Ollama on this laptop (the paper used Together's FP8 "Turbo" endpoint), through the upstream call_api prompt and extract_answer, temperature 0.6 as upstream, two seeds, on a development slice of 40 OVERRULING rows from the seeded training portion and 40 HEADLINES training rows. Completion length capped at 512 tokens (upstream asks for 4,096). If that model's download does not finish inside this stage, the same pipeline runs on a different local 7B model for timing only and B3 fidelity stays unrun.

## Tolerance

- B1: the recomputed headline ratio equals 25.86 to two decimals and every CSV cost matches its file value exactly. Any other value is a failure of the replay code, not a finding.
- B2: the unmodified run's reported cost equals the tier-2 cost alone (4 deferred prompts x 1,000 tokens x 0.88 USD per million) to within 1e-12, and the patched run's cost equals tier-1 plus tier-2 cost to within 1e-12. If the unmodified run reports the complete cost, the scout's reading of the code is wrong and the study stops.
- B3: single-model accuracy within 0.15 absolute of the released value on each dataset (a 40-row slice has a binomial standard error near 0.06, and the local model is quantized); fewer than 10% of answers empty after extraction; completion tokens per example under 50 on both datasets, so that completion-length drift between runs is small next to the 225 to 462 prompt-dominated tokens per example. Local token counts are not compared with Together's (different tokenizer and server prompt caching).

## Verdict

Filled 2026-12-09 after the runs below (results/baseline/b1b2.json, log results/baseline/logs/b1b2.log).

- B1, within tolerance (released-output replay). Recomputed headline 1.61323104 / 0.062385 = 25.859, which rounds to 25.86. Released ratios over the 32 comparisons span 0.939 to 25.859, matching the scout reading; ABC is cheaper in 30 of 32 (the two exceptions are MoT-LLM Cascade at 3 levels on CoQA, 0.939, and HEADLINES, 0.995). The CSV sha256 values match the pins in src/abc_audit/upstream.py.
- B2, within tolerance (actual local execution of the upstream code on a no-network mock). The unmodified EnsembleCascade reported 0.00352 USD for the 10 prompts, which equals the tier-2 cost alone (4 deferred prompts x 1,000 tokens x 0.88 USD per million); the tier-1 cost of 0.00136 USD (10 prompts x the trio) was not counted, although 34 calls were made and 10,000 tokens were summed. With the single change `list(items)` the same run reported 0.00488 USD, tier 1 plus tier 2. `_process_in_parallel(zip(...))` returned [] and the same pairs as a list returned [1, 2, 3]. The scout reading of the code holds.
- B3, unrun. The Llama 3.1 8B download ran at 0.8 to 6.4 MB/s, was cut once when the shared Ollama server restarted (results/logs/pull-llama3.1.log), and stood at about 3.8 of 4.9 GB at the end of this stage. A timing-only fallback on a different local 7B model waited in the shared heavy-job queue for 17 minutes without a slot and was cancelled before it produced any output. The exact command is in PROTOCOL.md under Unrun. Consequence: the per-call rate and the local completion-token spread are not yet measured, so the extension's run time is an assumption, and the 2-level secondary comparisons (parity needs tau = 0.757 on OVERRULING) depend on a tau the development slice has not yet checked.
- Discriminating power (released numbers only, results/baseline/discriminating_power.json). The replay reproduces the paper's ordering exactly (30 of 32). At the cohort size, the worst-case deferral-rate drift gives an interval of [2.57, 2.98] for the primary endpoint with tau = 1, and reaching 12.93 would need tau = 0.12, so the design can resolve the primary endpoint. No design change was needed.
