# AMENDMENT-1: re-send a local model request when the shared Ollama server restarts

Written 2026-12-09 09:10 +0530, before any cohort row had been sent to a model. The protocol seal (results/freeze.json) is unchanged and still checks; this amendment has its own seal, results/freeze-amendment-1.json.

## What happened

- The Ollama server on 127.0.0.1:11434 is shared with other studies on this laptop and is started by launchd. Another process stopped it twice this morning: it refused connections at 07:58:34 (back at 08:00:00) and at 08:36:51 (back at 08:39:01). Stage 8 also saw one restart.
- Each time, the sealed runner exited at its first request, before writing anything: `ConnectionRefusedError: [Errno 61]` from `tier1.ollama_digests()` (logs kept in results/logs/launch2-failed__ext-llama31-2.log and launch3-failed__ext-llama31-2.log). The development-slice run B3 failed the same way at 08:36 and kept four empty files and four receipts in results/baseline/dev/.
- `providers.OllamaClient` posts each request once. Under the sealed Failure handling, a restart inside a block fails the block and the model's six blocks start again under a new attempt. With restarts about 40 minutes apart and about 5,880 calls per model, a model may never finish.

## Change

1. scripts/a1_retry.py wraps `requests.post` for the block process. On a refused connection, a timeout or an HTTP 5xx it waits until `/api/version` answers (15 s polls) and re-sends the identical body: same tag, messages, per-call seed, temperature 0.6 and 512-token cap. It gives up after 30 minutes and the block then fails as before. Every retry is a line in the progress JSONL.
2. scripts/tier1_block_a1.py installs the wrapper, then runs the sealed scripts/tier1_block.py unchanged.
3. scripts/run_extension_a1.py checks both seals and writes to a new run directory, results/extension-a1/ (raw/attempt-N, receipts, progress.jsonl). It skips any block that already has a complete file under results/extension/raw (one line per cohort row) and runs the rest with the same seeds, cohort and prompts.
4. scripts/analyze_extension_a1.py runs the sealed analysis unchanged. For each task, model and seed it reads the complete sealed-run block when there is one, otherwise the highest complete attempt under results/extension-a1/raw. It writes results/extension-a1/analysis.json and results/extension-run.json. The blocks it used are listed in the output.
5. tests/test_a1_retry.py: the body is re-sent byte for byte after a refusal and a 503, and the wrapper stops after the wait limit.

## What does not change

Hypothesis, cohort, seeds 11 to 13, models and tags, prompts, sampling options, answer extraction, deferral rule, accounting, Monte Carlo seed 295 and 20,000 draws, primary endpoint and its decision rule, rerun tolerance. A request that failed returned no text, so the retry adds no output and drops none. A block that still fails after the 30-minute limit is handled as in the sealed Failure handling, with a new attempt number under results/extension-a1/raw.

## Order of runs

The sealed runner goes first for each model. When it exits non-zero, its partial file and receipt stay where they are and run_extension_a1.py runs that model's incomplete blocks. Models after that one also go through run_extension_a1.py.
