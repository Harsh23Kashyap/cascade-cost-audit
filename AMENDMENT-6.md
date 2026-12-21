# AMENDMENT-6: regenerate all 18 tier-1 blocks in a fresh environment and test the rerun tolerance

Written 2026-12-14 by the experimenter stage of fix round 1. The protocol seal and the AMENDMENT-1 to 5 seals are unchanged; this amendment has its own seal, results/freeze-amendment-6.json, taken before the run starts.

## Why

PROTOCOL.md "Rerun tolerance" asks for a clean rerun of all 18 blocks with the same seeds: per-block answer agreement with the first run of at least 0.98, and primary interval endpoints within 0.05. Only the analysis and controls were rerun so far (results/rerun.json). The first-run blocks came from a shared server and a private server, two num_ctx settings, retries and one interrupted Gemma block, so the tolerance is the check that matters.

## Change

1. Fresh environment: a new venv at .venv-regen built from environment/uv.lock with `uv sync --frozen --python 3.12 --no-cache` (UV_PROJECT_ENVIRONMENT set to that path). Every regeneration call and the comparison run with that venv's Python; scripts/regen_a6.py refuses to start under any other interpreter.
2. scripts/regen_a6.py runs, for one model at a time, the six blocks (OVERRULING then HEADLINES, seeds 11, 12, 13) through the sealed block script scripts/tier1_block_a3.py: the sealed tier1_block.py with the AMENDMENT-1 retry, on the shared server at 127.0.0.1:11434 with num_ctx 8192. It writes to a new run directory, results/regen-a6/ (raw/attempt-N, receipts with one gzip receipt per block, progress.jsonl). It skips only blocks already complete under results/regen-a6, so a stopped run resumes with the next attempt number. It never reads or writes a first-run block.
3. Before any cohort call for a model, regen_a6.py loads the model with an empty prompt, records server version, digest, loaded size and context_length, and stops for that model if the digest differs from the first run's (results/extension-a1, -a2 and -a3 progress start events) or the context_length is not 8192.
4. Model tags: gemma2:9b-instruct-q4_K_M is on the shared server. llama3:8b-instruct-q4_K_M and llama3.1:8b-instruct-q4_K_M are pulled again into the shared server's store, each only after the free disk is at least 25 GB (checked by the driver). The pull does not start, stop or restart the server.
5. scripts/compare_a6.py, after all 18 blocks exist: per block, the share of rows whose answer, full text and eval_count equal the first run's (first-run block chosen by the sealed lookup in scripts/analyze_extension_a3.py); then the sealed analysis (src/abc_audit/analysis.py, Monte Carlo seed 295, 20,000 draws) on the regenerated blocks into results/regen-a6/analysis.json; then the protocol tolerances: every block's answer agreement at least 0.98, and both primary endpoints within 0.05 of the first run's. It writes results/regen-a6/compare.json, results/regen-a6/rerun-generation.json (the package rerun format) and results/regen-a6/run-record.json. A non-match is reported as rerun instability beside the result and is never retried until it matches.
6. private/run_chain_6.sh builds the venv (through `prt heavy`, PRT_HEAVY_GB=2), then runs each model (through `prt heavy`, PRT_SHARED_MODEL=1, PRT_HEAVY_GB=8, up to three attempts) and the comparison (PRT_HEAVY_GB=2). It is started detached and is resumable: rerunning it skips the venv build if the venv's Python exists and skips complete blocks.

## Known differences from the first run

- Llama 3.1 8B first ran without a num_ctx option (context_length 32,768). Under the shared-server rule every request now asks for 8,192, so its six blocks run at a different context length; prompts are under 1,000 tokens and completions are capped at 512, so no request reaches either limit. The comparison measures whether outputs change.
- Llama 3 8B and two Gemma 2 9B blocks first ran on the AMENDMENT-2 private server; all regenerated blocks run on the shared server.
- The shared server is used by other studies and may evict a model between calls; that slows a block but each request carries the same tag, seed and options.

## What does not change

Hypothesis, cohort, seeds, models and digests, prompts, sampling options (temperature 0.6, per-call seed, 512-token cap), answer extraction, deferral rule, accounting, Monte Carlo seed and draws, primary endpoint and every first-run file.
