# IDEAS

## Candidates

1. Complete-accounting intervals for the API cost ratios (chosen). Add the tier-1 cost, and for 3 levels the tier-2 ensemble cost on deferred inputs, to the released ABC costs, then put 95% intervals on the corrected ratios using local tier-1 runs on the full OVERRULING and HEADLINES test sets: run-to-run drift in tier-1 tokens (tau) and in the deferral rate (delta) between independent seeds on the same inputs. Mechanism: the exhausted zip in base_cascade.py. Cost: about 17,640 local generations plus re-scoring.
2. Estimated threshold instead of unanimity. Appendix B estimates theta from about 100 held-out samples; the API runs use the fixed default of 1.0. With local tier-1 outputs, estimate theta per dataset and measure how the tier-1 exit rate and accuracy move. Weak here: tier-2 answers, which the safe-deferral rule needs as reference, cannot be produced locally.
3. Sequential versus parallel tier 1 under per-token pricing. Eq. 1 models ensemble cost as c0 k^(1-rho); under API pricing rho does not change the dollar cost at all, only latency. Measure local wall time for the trio run in parallel and in sequence. Interesting, but it addresses latency, not the price claim.
4. Unseeded OVERRULING split. Upstream draws the 960 test rows without a seed. Run the local trio on several seeded splits to measure how much single-model accuracy and the unanimity rate move with the split alone. Small and useful for the limits section; does not test the headline.
5. CoQA metric. Replace macro F1 over answer strings with SQuAD-style token F1 on the released predictions. Not possible from released outputs (the CSVs hold only aggregates), and CoQA tier-1 reruns are long.
6. Agreement as a correctness signal (Harsh's question 3). On local tier-1 outputs, measure accuracy of unanimous answers against non-unanimous ones, with intervals. Cheap once candidate 1 runs, so it is kept as a secondary measure rather than a separate study.

## Novelty check

Searched on 2026-12-09 for about 10 minutes: arXiv API queries "cascade AND agreement AND LLM", "LLM AND cascade AND cost AND ensemble", "cascade AND inference AND cost AND accounting", title "cascades AND LLM"; abstracts read for the closest six; the survey's HTML searched for "Kolawole", "Agreement-Based" and "ABC"; the repository's GitHub issues page (no API) checked.

- Soiffer, Kolawole, Smith, "Semantic Agreement Enables Efficient Open-Ended LLM Cascades", EMNLP 2025 Industry, https://arxiv.org/abs/2509.21837. Extends agreement deferral to free text; no released code; does not revisit the API cost accounting of ABC.
- Zellinger and Thomson, "Rational Tuning of LLM Cascades via Probabilistic Modeling", https://arxiv.org/abs/2501.09345. Models joint error rates of single-model cascades to tune thresholds; no ensembles and no ABC re-accounting.
- Zellinger, Liu, Thomson, "Cost-Saving LLM Cascades with Early Abstention", https://arxiv.org/abs/2502.09054. Abstention in single-model cascades.
- Bouchard, "Is Escalation Worth It? On the Depth of LLM Cascades", https://arxiv.org/abs/2605.06350. Optimality conditions for depth and thresholds of single-model cascades.
- Dekoninck, Baader, Vechev, "A Unified Approach to Routing and Cascading for LLMs", https://arxiv.org/abs/2410.10347. Cascade routing with optimality proofs; cost counted per model call.
- Chang, Kwon, Lee, Verma, "CascadeDebate: Multi-Agent Deliberation for Cost-Aware LLM Cascades", https://arxiv.org/abs/2604.12262. Uses ensembles at escalation boundaries; abstract does not discuss ABC's cost path.
- Moslem and Kelleher, "Dynamic Model Routing and Cascading for Efficient LLM Inference: A Survey", https://arxiv.org/abs/2603.04445. The HTML text has no match for "Kolawole", "Agreement-Based" or "ABC".
- github.com/stevenkolawole/Agreement-Based-Cascading/issues: "No results matched your search" for all issues on 2026-12-09.

Within this search, no paper or issue reports that the released ABC API costs omit ensemble tiers, and none puts intervals on the cost ratios. Only abstracts (and one survey's full text) were read, so a mention inside a paper body cannot be ruled out.

## Chosen hypothesis

Candidate 1. Mechanism: `_process_in_parallel` consumes `zip(models, tokens_list)` before `executor.map`, so ensemble tiers add 0 USD and a released ABC cost equals only the cost of the last tier reached.

Hypothesis: with complete accounting, the FrugalGPT/ABC cost ratio for OVERRULING at 3 levels (released 25.86) has a 95% interval that lies above 1 and below 12.93 (half the released value), when the interval combines example-bootstrap uncertainty in tau and delta measured from three seeds of the local tier-1 trio on the 960-row cohort.

Outcomes that can be told apart:
- Supported: interval inside (1, 12.93). The headline shrinks by more than half and ABC is still cheaper than FrugalGPT at 3 levels.
- Partly supported: interval inside (0, 1]. ABC costs as much or more than FrugalGPT at 3 levels once all tiers are paid.
- Inconclusive: interval contains 12.93.
- Refuted: interval reaches 25.86, or the mock run shows that the unmodified code already prices ensemble tiers.

Secondary, same design: the other 15 OVERRULING and HEADLINES comparisons (2 and 3 levels, 4 baselines); the 2-level FrugalGPT ratios against 1; a +/-30% token band as a sensitivity bound; local single-model accuracy, empty-answer and truncation rates; the local unanimity rate against the released implied deferral share; accuracy of unanimous against non-unanimous tier-1 answers.
