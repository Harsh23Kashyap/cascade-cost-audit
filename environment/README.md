# Environment setup on a fresh machine

Needs macOS or Linux, uv 0.11 or later, Ollama 0.32 or later, about 6 GB free per local model, and no accounts or API keys.

1. Clone the upstream code at the audited commit into the shared cache:

```
git clone https://github.com/stevenkolawole/Agreement-Based-Cascading cache/src/stevenkolawole__Agreement-Based-Cascading
git -C cache/src/stevenkolawole__Agreement-Based-Cascading checkout 4c44c6110a92aef067df0006253b7ae20dea3ae4
```

(A shallow clone of the default branch works while that commit is the head.) Set ABC_UPSTREAM_ROOT if the clone lives elsewhere. src/abc_audit/upstream.py refuses to load if any of the 11 pinned files differs.

2. Download the two datasets at their pinned revisions into one folder and set ABC_DATA_DIR to it if it is not the default:

```
curl -L -o overruling.csv https://huggingface.co/datasets/LawInformedAI/overruling/resolve/5d8dc61d7a9c38afd76374610bee4760551c88fb/overruling.csv
curl -L -o headlines-train.parquet https://huggingface.co/datasets/steve1989/financial_news_headlines/resolve/56ac3466432ce4caad0f608d29690feb218b5494/data/train-00000-of-00001.parquet
curl -L -o headlines-test.parquet https://huggingface.co/datasets/steve1989/financial_news_headlines/resolve/56ac3466432ce4caad0f608d29690feb218b5494/data/test-00000-of-00001.parquet
```

The sha256 values are in FEASIBILITY.md and src/abc_audit/data.py; tier1_block.py checks them before each block.

3. Build the Python environment from the lockfile:

```
cd environment
UV_PROJECT_ENVIRONMENT=../.venv uv sync --frozen --python 3.12
cd ..
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python -m pytest -q tests
```

4. Start Ollama on 127.0.0.1 only and pull one tier-1 model at a time:

```
OLLAMA_HOST=127.0.0.1:11434 ollama serve
OLLAMA_HOST=127.0.0.1:11434 ollama pull llama3:8b-instruct-q4_K_M
```

The other two tags are llama3.1:8b-instruct-q4_K_M and gemma2:9b-instruct-q4_K_M.
