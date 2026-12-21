# AMENDMENT-2: a private Ollama server for this study's tier-1 calls

Written 2026-12-09 13:25 +0530, during the AMENDMENT-1 run. The protocol seal and the AMENDMENT-1 seal are unchanged and still check; this amendment has its own seal, results/freeze-amendment-2.json.

## What happened

- Under AMENDMENT-1 the Llama 3.1 8B blocks ran on the shared server at 1.1 to 2.4 s per call: OVERRULING seeds 11, 12 and 13 (960 rows each) and HEADLINES seeds 11 and 12 (1,000 rows each) finished between 10:38 and 12:38.
- From about 12:40 two other studies sent requests for other models to the same server, which keeps at most 2 models loaded (OLLAMA_MAX_LOADED_MODELS=2). The server then unloaded and reloaded models between calls. HEADLINES seed 13 went from rows 450 to 550 in 1,150 s, with single calls taking 53 to 141 s, against about 1 s before. At that rate the remaining 11,760 calls for the other two models would take more than a week.

## Change

1. The stage driver starts a second Ollama server for this study only, from the same binary (/opt/homebrew/bin/ollama, version 0.32.1) and the same model store, with the shared server's settings: OLLAMA_NUM_PARALLEL=2 and OLLAMA_KEEP_ALIVE=30m. Two settings differ: OLLAMA_HOST=127.0.0.1:11435 (loopback only) and OLLAMA_MAX_LOADED_MODELS=1. The driver stops this server when the chain ends or fails.
2. scripts/a2_private.py sets providers.OLLAMA_URL to http://127.0.0.1:11435. Before a model's first block it loads the model with an empty prompt, which generates nothing, and records the server version, digest, loaded size and context_length in the progress JSONL.
3. scripts/run_extension_a2.py stops before any cohort call if context_length differs from the shared server's value for the same tag. Only Llama 3.1 8B (32,768) was loaded there; for Llama 3 8B and Gemma 2 9B the value is recorded, not checked. It writes to a new run directory, results/extension-a2/. It skips any block that is already complete under results/extension/raw or results/extension-a1/raw. Blocks go through scripts/tier1_block_a2.py: the sealed tier1_block.py with the AMENDMENT-1 retry.
4. scripts/analyze_extension_a2.py runs the sealed analysis unchanged. For each block it reads the first complete file in this order: the sealed run directory, then AMENDMENT-1, then AMENDMENT-2. Output goes to results/extension-a2/analysis.json and results/extension-run.json.
5. tests/test_a2_private.py checks the URL switch and that lookup order.
6. Pulls and removals of the next two tags go through the private server. It uses the same model store, so this changes nothing on disk.

## What does not change

Hypothesis, cohort, seeds, models, tags and their digests, prompts, sampling options (temperature 0.6, per-call seed, 512-token cap), answer extraction, deferral rule, accounting, Monte Carlo seed and draws, primary endpoint, decision rule and rerun tolerance. The HEADLINES seed 13 block for Llama 3.1 8B finishes on the shared server under AMENDMENT-1 as it started. If it fails, this amendment reruns it.

## Known difference

The server process is different, but the binary, weights and settings are the same, so the same request should give the same text. The clean rerun in the protocol (per-block answer agreement of at least 0.98) is what tests this. The Llama 3.1 blocks served by the shared server and any blocks served here are compared there, not assumed equal.
