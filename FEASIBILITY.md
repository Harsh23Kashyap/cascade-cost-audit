# FEASIBILITY

Checked 2026-12-09 on an Apple M4 Pro (14 cores, 48 GB unified memory), macOS, no CUDA. No account, key or paid API is used; every run has no credentials in its environment (`env -i` with HOME and PATH only).

## Tools

- uv 0.11.31 (Homebrew), CPython 3.12.13 managed by uv.
- Ollama 0.32.1, server on 127.0.0.1:11434 with OLLAMA_MODELS in the shared cache (cache/ollama-models). The server is shared with other work on this laptop and was restarted by another process once during this stage, which cut one model download (log kept in results/logs/pull-llama3.1.log, "Error: unexpected EOF"; the retry resumed it).
- Python packages pinned in environment/pyproject.toml and locked in environment/uv.lock (75 packages; sha256 c6ec8f45e5bdad26d2d3df560c451f3d3ba4ce370be02973f8bf8942f104e169): numpy 1.26.4, pandas 2.2.3, scipy 1.13.1, scikit-learn 1.5.2, nltk 3.9.1, datasets 3.6.0, pyarrow 17.0.0, openai 1.109.1, together 1.5.35, requests 2.32.5, pytest 8.3.5. pyarrow is pinned to 17.0.0 because the resolver's first choice (26.0.1) refuses numpy below 2.0, which the upstream requirements cap.
- torch, transformers and torchvision from the upstream requirements are not installed: they serve only FrugalGPT's scorer, and src/abc_audit/upstream.py imports the cascade modules directly without running src/methods/__init__.py.

Install commands run in this stage:

```
cd environment
UV_PROJECT_ENVIRONMENT=../.venv uv lock --python 3.12
UV_PROJECT_ENVIRONMENT=../.venv uv sync --frozen --python 3.12
OLLAMA_HOST=127.0.0.1:11434 ollama pull llama3.1:8b-instruct-q4_K_M
```

## Pinned inputs

- Upstream code and released outputs: github.com/stevenkolawole/Agreement-Based-Cascading at 4c44c6110a92aef067df0006253b7ae20dea3ae4 (MIT), shallow clone in cache/src/stevenkolawole__Agreement-Based-Cascading. The sha256 of the 11 files used (5 modules, 2 prompt templates, 4 results CSVs) are pinned in src/abc_audit/upstream.py and checked before every import.
- OVERRULING: huggingface.co/datasets/LawInformedAI/overruling at 5d8dc61d7a9c38afd76374610bee4760551c88fb, overruling.csv, 2,400 rows, sha256 17a083b8375d7a800b8da7577b269b5517a3503af80d22ded489db1d5113742a. No license on the card: kept in cache/datasets/hf-abc-cascade, never copied into the package.
- HEADLINES: huggingface.co/datasets/steve1989/financial_news_headlines at 56ac3466432ce4caad0f608d29690feb218b5494, data/train-00000-of-00001.parquet sha256 18b5692cfe73996c955c3eb37d817b77f1edb76374976750ecd3f3071b36d033 and data/test-00000-of-00001.parquet sha256 bd12846a29dcd91cf29350d6ffe68cc18b0a6201dbec75a54da832d97f40bbcb. No license on the card: same handling.
- Local models (Ollama library tags, Q4_K_M GGUF): llama3:8b-instruct-q4_K_M, llama3.1:8b-instruct-q4_K_M, gemma2:9b-instruct-q4_K_M, each under its own license (Meta Llama 3 and Llama 3.1 community licenses, Gemma terms). The runner records each tag's digest from /api/tags before it starts.

## Preflight results

- Test suite: 14 tests passed in 18 s with no credentials in the environment (tests/; a first run of 12 of them took 103 s while the shared machine was loaded).
- B1 and B2 baseline parts ran in seconds (results/baseline/b1b2.json, log in results/baseline/logs/b1b2.log).
- Discriminating-power check from released numbers ran in seconds (results/baseline/discriminating_power.json).
- Network: model downloads ran at 0.8 to 6.4 MB/s during this stage; the 4.9 GB Llama 3.1 8B pull had not finished after about 35 minutes. The heavy-job queue (four shared slots) was full during this stage.

## Compute and disk plan for the extension

- 3 models x (960 + 1,000) rows x 3 seeds = 17,640 local generations. The per-call time was not measured in this stage (B3 unrun, BASELINE_FIDELITY.md Verdict); the plan assumes 0.3 to 1.0 s per call, about 1.5 to 5 hours, run one model at a time.
- Disk: the shared cache held 9.0 GB of its 18 GB cap before this stage. Each model is pulled, run on all six blocks, then removed (except the last, if the next stage needs it). Package working data stays under 50 MB (JSONL blocks and gzip receipts).
