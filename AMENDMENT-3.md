# AMENDMENT-3: finish the Gemma 2 9B blocks on the shared Ollama server

Written 2026-12-13 21:30 +0530, after the 9 Dec interruption. The protocol seal and the AMENDMENT-1 and AMENDMENT-2 seals are unchanged and still check; this amendment has its own seal, results/freeze-amendment-3.json.

## What happened

- Under AMENDMENT-2, 13 of the 18 blocks are complete: all six Llama 3.1 8B blocks (results/extension-a1/raw/attempt-1, shared server), all six Llama 3 8B blocks and Gemma 2 9B OVERRULING seed 11 (results/extension-a2/raw/attempt-1, private server).
- Gemma 2 9B OVERRULING seed 12 stopped at 795 of 960 rows. Its progress lines end at row 750 at 19:29 on 9 Dec; the stage driver was terminated at 21:07 during the disk, swap and network stop that day, which also stopped the private server. That block has no receipt and no closing "block" line in results/extension-a2/progress.jsonl, because the runner process was killed before it could write them. The 795-row file is kept unchanged as a failed attempt.
- Not started: Gemma 2 9B OVERRULING seed 13 and HEADLINES seeds 11, 12 and 13. Remaining: 4 blocks plus the failed one, 4,920 calls.
- Since 9 Dec the study rules forbid a second Ollama server: every client uses the shared server at 127.0.0.1:11434, never starts, stops or restarts it, and asks for at most 8,192 tokens of context per request. The AMENDMENT-2 private server cannot be started again.

## Change

1. scripts/a3_shared.py points the client at the shared server (127.0.0.1:11434, the sealed default) and adds "num_ctx": 8192 to the options of every /api/chat request that does not set it. 8,192 is the context_length the private server reported for gemma2:9b-instruct-q4_K_M when it served the two earlier Gemma blocks (results/extension-a2/progress.jsonl, start event), so the context window of the Gemma blocks does not change.
2. scripts/tier1_block_a3.py installs that, then the AMENDMENT-1 retry, then runs the sealed scripts/tier1_block.py unchanged.
3. scripts/run_extension_a3.py checks the protocol seal and all three amendment seals, refuses to overwrite and writes to a new run directory, results/extension-a3/ (raw/attempt-N, receipts, progress.jsonl). It skips any block already complete under results/extension, results/extension-a1 or results/extension-a2. Before the first block it loads the model with an empty prompt and num_ctx 8192 (no generation), records server version, digest, loaded size and context_length, and stops before any cohort call if context_length is not 8192.
4. scripts/analyze_extension_a3.py runs the sealed analysis unchanged. For each block it reads the first complete file in this order: results/extension, results/extension-a1, results/extension-a2, results/extension-a3. Output: results/extension-a3/analysis.json. It then writes results/extension-run.json in the package standard form (ran, command, started, finished, exit_code, outputs, receipts) and results/extension-a3/server_check.json: per-row answer agreement between the new OVERRULING seed 12 block and the 795 rows of the failed private-server attempt, as a descriptive check of the private-versus-shared server difference named in AMENDMENT-2. It does not enter the primary endpoint.
5. tests/test_a3_shared.py: num_ctx is added and an explicit value is kept; the URL is the shared server; the lookup order covers four run directories; the server check counts agreement only on rows present in both files.
6. private/run_chain_5.sh runs the Gemma runner and then the analysis, both through `prt heavy` with PRT_SHARED_MODEL=1 and PRT_HEAVY_GB=8, detached from the stage, one model job at a time. It never starts, stops, pulls into or restarts any Ollama server.

## What does not change

Hypothesis, cohort, seeds 11 to 13, models, tags and their digests, prompts, sampling options (temperature 0.6, per-call seed, 512-token cap), answer extraction, deferral rule, accounting, Monte Carlo seed 295 and 20,000 draws, primary endpoint, decision rule and rerun tolerance. No complete block is rerun or replaced.

## Known differences

- The shared server keeps at most 2 models loaded for every study on this laptop. Another study's requests can evict Gemma between calls; that slows a block (as on 9 Dec) but does not change its text, since each request carries the same tag, seed and options.
- Gemma blocks now come from two server processes with the same binary (0.32.1), weights and context length. The server check in item 4 measures how often they agree on the 795 shared rows; the protocol's clean rerun remains the test of the 0.98 agreement tolerance.
- Llama 3.1 8B ran on the shared server without a num_ctx option (context_length 32,768); Llama 3 8B and Gemma 2 9B ran at 8,192. Prompts are under 1,000 tokens and completions are capped at 512, so no request reaches either limit; the difference is recorded, not assumed harmless, and the clean rerun compares it.
