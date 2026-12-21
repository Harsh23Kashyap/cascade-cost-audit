# SELECTION: Virginia Smith (Carnegie Mellon University)

Checked 2026-12-09. Candidates are papers from 2023 on that list Virginia Smith as an author on her CMU home page (https://www.cs.cmu.edu/~smithv/) and on the arXiv record. The machine is an Apple laptop with no CUDA; only free tools and local open-weight models are allowed.

Gate columns: authorship, open access, released artifact, data and license, compute fit, scale where the effect still shows. Substance scores: scientific value (30), centrality to her work (25), headroom for one new result (20), scale invariance (15), application and fit (10), total out of 100.

## 1. Agreement-Based Cascading for Efficient Inference (chosen)

- Venue and year: Transactions on Machine Learning Research (TMLR), July 2025. arXiv 2407.02348 v4 (24 Sep 2025). OpenReview forum jn9B7LMlzk.
- Authors: Steven Kolawole*, Don Dennis*, Ameet Talwalkar, Virginia Smith (last of 4; * equal contribution). All four list Carnegie Mellon University on page 1.
- Open access: https://arxiv.org/abs/2407.02348
- Code: https://github.com/stevenkolawole/Agreement-Based-Cascading, commit 4c44c6110a92aef067df0006253b7ae20dea3ae4 (27 Oct 2026). LICENSE file read: MIT, "Copyright (c) 2026 Steven Kolawole". Zenodo releases v1.0.0 (10.5281/zenodo.23600474) and v1.0.1 (10.5281/zenodo.23712393), both MIT.
- Released outputs: results/single_models_{gsm8k,coqa,headlines,overruling}.csv, 17 rows each (7 single models, ABC "CoE" and three baselines at 2 and 3 levels). These are the points plotted in Figure 5 (cost axis is the CSV cost times 1,000).
- Data: GSM8K (openai/gsm8k, MIT), CoQA (stanfordnlp/coqa, license "other" on the card), OVERRULING (LawInformedAI/overruling, no license on the card), HEADLINES (steve1989/financial_news_headlines, no license on the card). Two of four datasets have no stated license, so they are used locally only and never redistributed.
- Gate: authorship pass; access pass; artifact pass (MIT code plus released per-method cost and accuracy table); data pass for local use; compute pass (the released table re-scores in seconds; the cascade code runs offline against a mocked API; the three tier-1 models are 8B to 9B open-weight models that run locally through Ollama); scale pass (the API experiments use 960 to 1,000 test examples, and local tier-1 runs at that size fit in hours). Reruns of the paper's own API calls need a paid Together.ai key and are out of scope.
- Substance: scientific value 26, centrality 23, headroom 19, scale invariance 14, application and fit 9. Total 91.
- Headroom: the released code computes the per-tier API cost of ensemble tiers and of single-model tiers through different code paths, and the released table can be re-scored under an explicit per-tier accounting. Local tier-1 runs give tokens per example and the unanimity rate with sampling intervals, which the paper does not report.

## 2. Semantic Agreement Enables Efficient Open-Ended LLM Cascades

- Venue and year: EMNLP 2025 Industry Track. arXiv 2509.21837 v3 (27 Oct 2025).
- Authors: Duncan Soiffer, Steven Kolawole, Virginia Smith (last of 3), Carnegie Mellon University.
- Open access: https://arxiv.org/abs/2509.21837 (40 pages).
- Code: none linked in the paper or on her page as of this check. Data: public Hugging Face benchmarks named in the paper.
- Gate: authorship pass; access pass; artifact fail (no code or released outputs, so any study would rest on my own reimplementation); compute partial (500M to 70B models; the small end runs locally).
- Substance: scientific value 24, centrality 22, headroom 14, scale invariance 10, application and fit 9. Total 79.

## 3. PARALLELPROMPT: Extracting Parallelism from Large Language Model Queries

- Venue and year: NeurIPS 2025 Datasets and Benchmarks Track. arXiv 2506.18728 v3.
- Authors: Steven Kolawole, Keshav Santhanam, Virginia Smith (3 of 4), Pratiksha Thaker; Carnegie Mellon University.
- Open access: https://arxiv.org/abs/2506.18728
- Code: https://github.com/stevenkolawole/ParallelPrompt, LICENSE read: Apache 2.0. Data: forgelab/ParallelPrompt on Hugging Face, tagged apache-2.0, built from WildChat-1M (ODC-By, per the paper).
- Gate: authorship pass; access pass; artifact pass; data pass; compute partial; scale fail for the headline, which is a wall-clock latency speedup in LLM serving and would not transfer to a shared laptop.
- Substance: scientific value 21, centrality 18, headroom 12, scale invariance 6, application and fit 7. Total 64.

## 4. RefusalBench: Generative Evaluation of Selective Refusal in Grounded Language Models

- Venue and year: EACL 2026. arXiv 2510.10390 v1.
- Authors: Aashiq Muhamed, Leonardo F. R. Ribeiro, Markus Dreyer, Virginia Smith (4 of 5), Mona T. Diab; Carnegie Mellon University and Amazon.
- Open access: https://arxiv.org/abs/2510.10390 (44 pages).
- Code and data: the paper says the benchmarks and generation framework will be released on publication, with part of the data under CC-BY-NC-4.0. No repository was found in this check; a Hugging Face dataset with the same name belongs to a different project.
- Gate: authorship pass; access pass; artifact not confirmed; compute partial (generation plus LLM judging).
- Substance: scientific value 23, centrality 17, headroom 13, scale invariance 9, application and fit 8. Total 70.

## 5. Position: LLM Unlearning Benchmarks are Weak Measures of Progress

- Venue and year: IEEE SaTML 2025. arXiv 2410.02879 v2.
- Authors: Pratiksha Thaker, Shengyuan Hu, Neil Kale, Yash Maurya, Zhiwei Steven Wu, Virginia Smith (last of 6); Carnegie Mellon University.
- Open access: https://arxiv.org/abs/2410.02879
- Code: none linked in the paper. Data: forgelab/tofu-pair (MIT on the card) and forgelab/wmdp-swap.
- Gate: authorship pass; access pass; artifact partial (data only); compute fail at the paper's scale (unlearning finetunes of 7B models).
- Substance: scientific value 22, centrality 20, headroom 12, scale invariance 6, application and fit 6. Total 66.

## 6. Unlearning or Obfuscating? Jogging the Memory of Unlearned LLMs via Benign Relearning

- Venue and year: ICLR 2025. arXiv 2406.13356 v4.
- Authors: Shengyuan Hu, Yiwei Fu, Zhiwei Steven Wu, Virginia Smith (last of 4); Carnegie Mellon University.
- Open access: https://arxiv.org/abs/2406.13356
- Code: https://github.com/s-huu/jog_llm_memory, LICENSE read: Apache 2.0. Data: TOFU (locuslab/TOFU) and the WMDP and Harry Potter setups named in the paper.
- Gate: authorship pass; access pass; artifact pass; compute fail at scale (unlearning then relearning finetunes of 7B models need CUDA-class GPUs).
- Substance: scientific value 23, centrality 20, headroom 11, scale invariance 6, application and fit 5. Total 65.

## 7. No Free Lunch in LLM Watermarking: Trade-offs in Watermarking Design Choices

- Venue and year: NeurIPS 2024. arXiv 2402.16187 v3.
- Authors: Qi Pang, Shengyuan Hu, Wenting Zheng, Virginia Smith (last of 4); Carnegie Mellon University.
- Open access: https://arxiv.org/abs/2402.16187
- Code: https://github.com/Qi-Pang/LLM-Watermark-Attacks, LICENSE read: MIT.
- Gate: authorship pass; access pass; artifact pass; compute partial (watermarked generation needs logits from open models; the small models run locally, the spoofing attack needs about 2.2 million tokens per the README).
- Substance: scientific value 21, centrality 15, headroom 12, scale invariance 9, application and fit 5. Total 62.

## 8. Everybody Prune Now: Structured Pruning of LLMs with only Forward Passes

- Venue and year: arXiv 2402.05406 v4 (22 Jan 2026); no venue is listed on her page.
- Authors: Steven Kolawole, Lucio Dery, Jean-François Kagy, Virginia Smith (4 of 6), Graham Neubig, Ameet Talwalkar; Carnegie Mellon University and Google.
- Open access: https://arxiv.org/abs/2402.05406
- Code: https://github.com/ldery/Bonsai (the README links this paper and says "Still Under Construction"), LICENSE read: Apache 2.0.
- Gate: authorship pass; access pass; artifact partial; compute fail (the README runs pruning with CUDA_VISIBLE_DEVICES on 7B-class models).
- Substance: scientific value 20, centrality 14, headroom 9, scale invariance 5, application and fit 4. Total 52.

## Chosen paper

Chosen: Agreement-Based Cascading for Efficient Inference (TMLR 2025), 91 of 100. It is the only candidate that passes every gate and has a released per-method result table that this laptop can re-score exactly, a small MIT code base (1,281 lines in the .py, prompt, requirements and CSV files) that runs offline against a mocked API, and tier-1 models small enough to rerun locally for a sampling interval. The open-ended follow-up (candidate 2) scores well on substance but has no released code or outputs.

Not done in this stage: no rerun of the Together.ai experiments (paid key), and no download of the four datasets yet.
