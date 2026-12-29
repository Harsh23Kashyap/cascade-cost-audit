# ABC cost recount

[Open the website](https://harsh-cascade-cost-audit.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/cascade-cost-audit)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md)

A reproduction and cost audit of "Agreement-Based Cascading for Efficient Inference" (Kolawole, Dennis, Talwalkar, Smith; TMLR 2025; arXiv 2407.02348v4), run on one laptop from the authors' released code and results at commit 4c44c61 (MIT).

## The question

The paper's abstract reports a "2-25x reduction in average price per token/request" against other cascades. The top of that range, 25.86x, is ABC at 3 levels against FrugalGPT at 3 levels on OVERRULING. This study asks how large that saving is once every tier of the cascade is paid for.

## The finding

- Exact replay: from the released CSVs, FrugalGPT 3-level costs 1.6132 USD and ABC 3-level 0.0624 USD on OVERRULING, a ratio of 25.86, matching the paper. Across all 32 released comparisons (4 tasks, 4 baselines, 2 depths) the ratios run from 0.94 to 25.86, and 30 of 32 favour ABC, as in the paper.
- The accounting-code check: `base_cascade._process_in_parallel` calls `len(list(items))` on a `zip` before `executor.map`. That empties the iterator, so the ensemble tier's cost list is `[]` and the ensemble tier is priced at 0 USD. `tests/test_cost_path.py` shows it in 10 lines.
- Mock control: on a no-network mock API the unmodified upstream `EnsembleCascade` reports 0.00352 USD (tier 2 alone); with `list(items)` in place of the zip it reports 0.00488 USD (tier 1 at 0.00136 plus tier 2). Both versions make 34 calls and give the same accuracy, so the bug changes the cost total only.
- CSV fingerprint: ABC 3-level on OVERRULING (0.0624 USD) costs less than ABC 2-level (0.0916 USD) and less than one pass of the three tier-1 models over the same 960 rows (0.254 USD). The released CSVs are consistent with the bug having produced them; run.py at the audited commit raises TypeError before any API call, so only the authors can confirm the exact script.
- Dominance under complete accounting (new lead result, from released CSVs, no model call): with every tier paid for, 6 of the 8 ABC configurations (4 tasks, 2 depths) are matched or beaten on both cost and released accuracy by another released configuration, against 2 of 8 as released. On OVERRULING 3-level, Qwen2 72B alone costs 0.395 USD at 0.9625 against ABC's 0.584 USD at 0.9604. At the cheapest price the accounting allows (tokens at 0.7 of released, tier-2 share 0), 3 of 8 are dominated. Accuracies are single released values with no interval.
- Reconstructed ratio: under named assumptions (tau = 1, delta = 0, the released cost-weighted deferral share), ABC 3-level is 2.76 times cheaper than FrugalGPT 3-level on OVERRULING, against 25.86 released. Local tier-1 seed drift alone gives a conditional interval of 2.67 to 2.86 (20,000 draws over 960 cohort rows; three local tier-1 models with three generation seeds each). With the tier-2 share anywhere from 0 to 1 the ratio runs from 1.11 to 5.09; at the local row deferral rate (0.120) it is 3.55; a plus or minus 30% token band gives 2.18 to 3.77.
- The deferral share w (0.234 on OVERRULING, 0.381 on HEADLINES) is a cost-weighted proxy, equal to a row deferral rate only if deferred rows carry average tier-2 tokens. FrugalGPT at 2 levels reaches parity at a share of 0.076 on OVERRULING and 0.152 on HEADLINES; at tau 0.7 the OVERRULING parity share (0.272) is above 0.234, so that reversal crosses parity inside the token band.

This is a difference in cost accounting; ABC's released accuracies are not in question. FINDINGS.md has the full tables, the per-model and per-seed diagnostics and the errata for sentences in the sealed files; CLAIMS.md and claims.json tie every number to its result file.

## What was reproduced, extended and measured

- Reproduced (released-output replay): the 32 released cost ratios, including 25.86 (B1).
- Mechanism control (actual local execution): the upstream `EnsembleCascade` on a mock API, with and without the one-line change (B2).
- Extension (actual local execution, locally hash-sealed analysis plans written after the bug was found): 18 generation blocks, Llama 3 8B, Llama 3.1 8B and Gemma 2 9B as 4-bit local copies through Ollama, seeds 11 to 13, on 960 OVERRULING rows and the first 1,000 HEADLINES test rows (17,640 calls). They give tier-1 completion-token drift and deferral-rate drift. AMENDMENT-5 adds the dominance table, the parity shares against every baseline and a deterministic tie rule for the HEADLINES majority accuracy (295 of 685, 0.431, 95% interval 0.377 to 0.484).
- Second implementations (separately implemented local validation): `validate/validate_abc.py` (393 of 393 checks, 13 of 13 planted corruptions rejected) `validate/validate_a5.py` for AMENDMENT-5 (793 of 793 checks, 20 of 20 planted corruptions rejected) and `validate/validate_a6.py` for AMENDMENT-6, read from the raw first and regenerated files (883 of 883 checks, 17 of 17 planted corruptions rejected). None imports `src/` or `scripts/`.
- Clean reruns (clean rerun): fresh venvs from `environment/uv.lock`; the analysis and controls matched at 1e-9 (results/rerun.json), and AMENDMENT-5 matched on 826 fields with 0 differences (results/rerun-a5.json).
- Regeneration of every model-output block (clean rerun, AMENDMENT-6): all 18 blocks (17,640 calls) were generated again from a fresh venv built from `environment/uv.lock`, into a new run directory, on 14 Dec. Answer agreement with the first run is 1.0 in each of the 18 blocks against the sealed floor of 0.98, and all 17,640 rows are identical to the first run in every field except wall time. The conditional interval regenerates as 2.6734 to 2.8563, a difference of 0.0 at both ends against the sealed 0.05. So the same seeds give the same output through this pipeline. That is not a measure of run-to-run noise; the three seeds supply that. A clean rerun of that comparison matched on every cost and interval field and did not match on one field, the sealed hash-order tie rule's HEADLINES majority (290 against 294 of 685), the dependence the deterministic tie rule above replaces (results/rerun-a6-disposition.json).
- The website (`website/`) shows the replay, the bug, the dominance panels, the recount and a tool that lets a reader pick task, baseline and depth and export the case.

## Original experiment runbook

This section describes the complete original research environment and private inputs. Its expected validation counts are historical, not a claim that the extracted archive now passes every timeline check. Use the public-release commands below for a standalone viewer build.

### Install and run

Setup on a fresh machine is in `environment/README.md` (upstream clone at the audited commit, two datasets at pinned revisions, `uv sync --frozen`, Ollama on 127.0.0.1).

```
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python -m pytest -q tests
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python validate/validate_abc.py --out "$(mktemp -d)/validation.json"
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python validate/validate_a5.py --out "$(mktemp -d)/a5-validation.json"
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python validate/validate_a6.py --out "$(mktemp -d)/a6-validation.json"
python3 validate/check_claims.py
```

Expected: 26 tests pass; the first validator prints `"passed": true` with 393/393 checks and 13/13 corruptions rejected, the second 793/793 and 20/20, the third 883/883 and 17/17 (about 40 s); the claims checker prints `PASS check_claims: 703 of 703 checked values match`. The scripts that write into `results/` refuse to overwrite an existing output, so a rerun writes to a new path or a new attempt number.

The generation blocks run with `scripts/run_extension_a3.py --model <model> --attempt <n>` against a local Ollama server, then `scripts/analyze_extension_a3.py`; the dominance analysis is `scripts/dominance_a5.py`; the regeneration is `scripts/regen_a6.py` and `scripts/compare_a6.py`. PROTOCOL.md and AMENDMENT-1.md to AMENDMENT-6.md give the exact commands and the reason for each amendment. The clean reruns are `validate/rerun_clean.py`, `validate/rerun_a5.py` and `validate/rerun_a6.py`.

Website:

```
cd website
npm ci
npm run build
npm run check
npm run preview
```

## Evidence labels

`released-output replay` (B1, the 32 released ratios and the dominance table), `actual local execution` (B2 and the first run of the 18 generation blocks), `locally frozen` (results/freeze.json and six sealed amendments), `separately implemented local validation` (validate/validate_abc.py, validate/validate_a5.py, validate/validate_a6.py), `clean rerun` (analysis, controls, AMENDMENT-5 and the AMENDMENT-6 regeneration of the 18 blocks), `locally QA checked` (the website), `unrun` (the B3 development slice).

## Limits

- The seal (results/freeze.json) came after the bug and the point 2.76 were known, so it is a post-discovery analysis plan; meeting its target is not evidence.
- Tier 1 ran as local 4-bit copies, not on Together's endpoints, so local token counts and deferral rates set only drift around the released values. Tiers 2 and 3 were not run; tier-2 drift is drawn from the tier-1 drift distribution.
- The baselines' costs and every accuracy are held at their released values; the dominance table has no accuracy interval because no per-row released outputs exist.
- GSM8K 2-level dominance does not survive the token band (0.646 USD at the cheapest price, not dominated).
- The released OVERRULING split is unseeded upstream; this study fixed one split, so its 960 rows need not be the paper's 960.
- The regeneration repeated the first run with the same seeds and model digests, so it checks the pipeline, not run-to-run noise.

## Licences and credits

- Code in this repository: MIT (LICENSE).
- Upstream code and released CSVs: github.com/stevenkolawole/Agreement-Based-Cascading, MIT. The site quotes seven lines of `src/methods/base_cascade.py` with attribution.
- Data, models and website components: DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md. OVERRULING and HEADLINES carry no licence on their dataset cards, so no rows are redistributed here.

Study results were produced by the scripts and checked against their result files. This is an independent study, not affiliated with, reviewed by or endorsed by the paper's authors or their institutions.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.

## Public release and current verification

The public source excludes dataset rows, gold labels, model response text, progress streams, receipts and rerun workspaces. The received public copy contained some of those files; originals remain intact privately. The released aggregate CSVs are MIT and copied with their license into `vendor/released-results/`. Derived aggregate result and claim files retain their recorded values. No new model generation runs for this release.

Build the public viewer explicitly:

```
cd website
npm ci
npm run build:public
npm run check
```

`build:public` checks the 17 pinned public aggregate inputs and claim values. It does not revalidate private raw model-output blocks or filesystem-timeline evidence. The original strict mode remains separate: from the website directory, set `ABC_VALIDATION_INPUT_ROOT` to the complete original package with its matching relative cache layout, then run `npm run build`. All 90 historical input hashes were checked in this mode; both modes produce the same data.json bytes. Missing or changed original inputs cause the strict mode to fail; it does not silently fall back to the public mode.

From the repository root, `python3 validate/check_public_replay.py` independently recounts the 32 comparisons and eight dominance configurations under all three price rules from the pinned MIT CSVs, with no producer imports or dataset rows. It passes 248 checks. These are historical released cost and accuracy points, not current provider prices or new accuracy estimates.

The retained extracted-archive A6 audit passes 865 of 883 checks. Eighteen checks compare copied file modification times with the historical generation window and remain failed. No timestamps were rewritten, and the old 883/883 saved record is preserved as a historical record. The website exposes the current distinction. The claim that raw regenerated outputs match concerns the recorded numerical values; it does not turn the failed timestamp checks into passes.

The export checker rejects malformed records, incomplete evidence-ID unions and changed ratio definitions. Current hosted/publication checks are recorded separately. Full original-file reading, spoken screen-reader, OS-level motion and independent usability reviews remain open.
