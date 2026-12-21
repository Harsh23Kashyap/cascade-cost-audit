"""Per-example tier-1 calls through the upstream call_api and answer extraction, served by local Ollama models."""
import json
import os
import sys
import time

import datasets

from . import data, providers, upstream

TOOLKIT = "../../toolkit"
if TOOLKIT not in sys.path:
    sys.path.insert(0, TOOLKIT)
from prt import integrity  # noqa: E402


def task_object(up, task, rows):
    """A minimal stand-in for the upstream Dataset classes, holding only `rows`."""
    val = datasets.Dataset.from_dict({"q": [r["text"] for r in rows], "y": [r["label"] for r in rows]})

    class Task:
        query_column, label_column = "q", "y"
        label_regex = data.LABEL_REGEX[task]
        groundtruth_need_regex = False
        base_prompt = upstream.prompt_template(task)
        val_data = val
    return Task()


def run_rows(task, model, seed, rows, out_path, num_predict=512, progress=None):
    """One call per row for one model and seed. Writes JSONL to a file that must not exist yet."""
    up = upstream.load()
    client = providers.OllamaClient(base_seed=seed, num_predict=num_predict)
    provider = providers.make_provider(up, client, upstream.prompt_template(task))
    started = time.time()
    with integrity.open_new(out_path) as out:
        for i, row in enumerate(rows):
            content, total = provider.call_api(row["text"], model, 0.6)
            rec = dict(client.records[-1])
            ans = up.utils.extract_answer(content, data.LABEL_REGEX[task])[0]
            rec.update({"task": task, "id": row["id"], "label": row["label"], "base_seed": seed,
                        "answer": ans, "correct": ans.strip().lower() == row["label"].strip().lower(),
                        "upstream_total_tokens": total, "cost_together": provider.calculate_cost(model, total)})
            out.write(json.dumps(rec) + "\n")
            out.flush()
            if progress and (i + 1) % 50 == 0:
                integrity.append_progress(progress, {"task": task, "model": model, "seed": seed, "done": i + 1,
                                                     "of": len(rows), "seconds": round(time.time() - started, 1)})
    return time.time() - started


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def ollama_digests():
    import requests
    tags = requests.get(f"{providers.OLLAMA_URL}/api/tags", timeout=30).json().get("models", [])
    return {t["name"]: t.get("digest") for t in tags}


def output_name(task, model, seed):
    return f"{task}__{model.split('/')[-1]}__seed{seed}.jsonl"


def exists_any(paths):
    return [p for p in paths if os.path.exists(p)]
