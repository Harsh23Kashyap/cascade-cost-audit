# GAP

Paper: Kolawole, Dennis, Talwalkar, Smith, "Agreement-Based Cascading for Efficient Inference", TMLR 2025, arXiv 2407.02348 v4. Code: github.com/stevenkolawole/Agreement-Based-Cascading at commit 4c44c61 (MIT).

## Demonstrated

- An agreement-based cascade (ABC) runs an ensemble of cheap models first and defers an input to the next tier only when the ensemble disagrees (Algorithm 1, page 5). Proposition 4.1 bounds its risk by the larger model's risk plus epsilon under a safe deferral rule.
- Image and text classification (CIFAR-10, ImageNet-1K, SWAG, SST-2): ABC sits on or above the Wisdom-of-Committees Pareto curve of accuracy against FLOPs (Figure 2), with "a 1-2 point increase in accuracy" in places.
- Edge-to-cloud and heterogeneous-GPU settings: 5x to 14x lower communication cost and at least 3x lower GPU dollar cost for image tasks (Section 5.2, Figure 4, Table 5).
- Black-box APIs (Section 5.2.3, Figure 5): on GSM8K, CoQA, OVERRULING and HEADLINES, with Together.ai prices (Table 1), 7 single models and 4 prior cascades (FrugalGPT, AutoMix+T, AutoMix+P, MoT-LLM Cascade) at 2 and 3 levels. The abstract claims a "2-25x reduction in average price per token/request". The 25x end is OVERRULING at 3 levels: FrugalGPT 1.6132 USD against ABC 0.0624 USD for the test set, ratio 25.86, in the released results CSV.
- Assumptions stated by the paper: tier-1 models run in parallel; setup costs of FrugalGPT and AutoMix are not counted (Figure 5 caption); open-ended generation is out of scope (page 9).

## Reproducible here

- Exactly: the released results CSVs (17 rows per dataset) re-score in seconds, so every Figure 5 point and the 2-25x range can be recomputed without any API call.
- Exactly: the paper's own cascade code runs offline with a mocked, no-network client, so the cost each code path records can be checked against what Section 4.4 says the cascade pays.
- Approximately: the three tier-1 models (Llama 3 8B Instruct, Llama 3.1 8B Instruct, Gemma 2 9B Instruct) have open weights and run locally through Ollama in Q4_K_M quantization, on the full OVERRULING (960 rows) and HEADLINES (1,000 rows) test sets, at about the paper's scale for tier 1.
- Not here: tier 2 (70B to 72B models) and tier 3 (Llama 3.1 405B), which need the paid Together API or far more memory than this laptop has; GSM8K and CoQA tier-1 reruns, whose long completions would take several more hours.

## Weakness

- In base_cascade.generate_inference, the ensemble branch builds `zip(models, tokens_list)` and passes it to `_process_in_parallel`, which calls `len(list(items))` to size the thread pool. That call consumes the zip, `executor.map` then sees no items, and the cost list is empty. Tokens are still summed. A tier that is an ensemble therefore adds 0 USD, while single-model tiers and MoT tiers (one model at three temperatures) take other branches and are priced. The released ABC costs thus count only the last tier each run reached.
- Fingerprint in the released CSVs: every ABC cost is lower than the sum of its own tier-1 single-run costs, which a cascade that runs all of tier 1 on every input cannot be. On OVERRULING the ABC 2-level cost is 0.0916 USD and the tier-1 single runs sum to 0.2544 USD.
- A scout replay that adds the tier-1 costs back (and for 3 levels the tier-2 ensemble on deferred inputs) gives baseline/ABC ratios from 0.30 to 6.32 over the 32 comparisons, against 0.94 to 25.86 as released; the headline 25.86 becomes 2.76. That replay rests on two stand-ins the released data cannot check: that an ensemble run's tier-1 tokens equal the single runs' tokens, and that the 3-level run defers the same share of inputs as the 2-level run. Neither has an interval.
- Smaller points kept for the limits section: run.py passes four arguments to a three-parameter function; the OVERRULING split is unseeded; CoQA "F1" is macro F1 over answer strings; the API runs fix the agreement threshold at 1.0 rather than estimating it as in Appendix B; Eq. 1 writes k^(1-rho) while Proposition 4.1 writes k^rho.

## Prior work

- The paper itself: Section 4.4 states the worst case, "(k + 1) times the cost of the larger model", and that hard inputs pay for "both H1k(x) and h2(x)"; the Conclusion says the ensemble "may not lead to savings in all inference scenarios". It does not report per-tier API costs for Figure 5.
- The repository's issues page showed no issues on 2026-12-09, and the 2026 survey of routing and cascading (Moslem and Kelleher, arXiv 2603.04445) does not name this paper in its HTML text. The closest later papers (IDEAS.md, Novelty check) tune or analyse cascades but do not re-account ABC's API costs.
- The open-ended follow-up by the same group (Soiffer, Kolawole, Smith, EMNLP 2025 Industry, arXiv 2509.21837) extends agreement to free text and has no released code.

## Outcomes

- Useful: the complete-accounting ratio for the headline comparison (OVERRULING, 3 levels, FrugalGPT over ABC) has a 95% interval whose upper end is below half of 25.86, measured with local tier-1 data on the full 960-row cohort, plus the same interval for the other 15 OVERRULING and HEADLINES comparisons. This tells a reader how much of the 2-25x claim survives when every tier is paid for, and how sure that number is.
- Tie: the interval straddles 12.93; the accounting difference is then real but its size is not pinned down by the local data.
- Failure: the unmodified upstream code, run against the mock client, records tier-1 cost after all (the scout reading is wrong), or the interval reaches 25.86. Either would end the claim that the released ratios omit tier-1 cost.
