"""AMENDMENT-3 runner: the remaining tier-1 blocks on the shared Ollama server, in a new run directory.

Checks the protocol seal and the three amendment seals, refuses to overwrite, keeps one gzip receipt per block.
Blocks already complete in results/extension, results/extension-a1 or results/extension-a2 are skipped.
Before the first block it loads the model at num_ctx 8192 with an empty prompt (no generation), records the
server version, digest, loaded size and context_length, and stops if context_length is not 8192.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, HERE)

from abc_audit import data, providers, tier1  # noqa: E402
from abc_audit.tier1 import integrity  # noqa: E402
import a3_shared  # noqa: E402
import analyze_extension_a2 as AA2  # noqa: E402
import run_extension as R  # noqa: E402
import run_extension_a2 as R2  # noqa: E402

RUN_DIR = os.path.join(PKG, "results", "extension-a3")
RAW = os.path.join(RUN_DIR, "raw")
RECEIPTS = os.path.join(RUN_DIR, "receipts")
PROGRESS = os.path.join(RUN_DIR, "progress.jsonl")
SEAL = "results/freeze-amendment-3.json"


def check_seals(pkg=PKG):
    problems = R2.check_seals(pkg)
    if not os.path.exists(os.path.join(pkg, SEAL)):
        return problems + [f"no amendment seal: {SEAL} is missing"]
    return problems + integrity.check_seal(pkg, SEAL)


def block_path(task, model, seed, attempt=1):
    return os.path.join(RAW, f"attempt-{attempt}", tier1.output_name(task, model, seed))


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, choices=providers.TIER1)
    p.add_argument("--attempt", type=int, default=1)
    a = p.parse_args(argv)
    problems = check_seals()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    a3_shared.install(providers)
    n_rows = {t: len(data.cohort(t)) for t in R.TASKS}
    todo = [(t, s) for t in R.TASKS for s in R.SEEDS if AA2.complete_block(t, a.model, s, n_rows[t]) is None]
    existing = tier1.exists_any([block_path(t, a.model, s, a.attempt) for t, s in todo])
    if existing:
        sys.exit("refusing to overwrite: " + ", ".join(os.path.relpath(e, PKG) for e in existing))
    tag = providers.LOCAL_TAGS[a.model]
    digests = tier1.ollama_digests()
    if tag not in digests:
        sys.exit(f"local model {tag} is not pulled")
    os.makedirs(RUN_DIR, exist_ok=True)
    start = {"event": "start", "model": a.model, "tag": tag, "digest": digests[tag], "attempt": a.attempt,
             "amendment": 3, "server": providers.OLLAMA_URL, "num_ctx": a3_shared.NUM_CTX, "blocks_to_run": len(todo),
             "blocks": [f"{t} seed {s}" for t, s in todo]}
    if todo:
        entry, version = a3_shared.load_and_describe(tag)
        start.update({"ollama_version": version, "context_length": (entry or {}).get("context_length"),
                      "loaded_size": (entry or {}).get("size")})
    integrity.append_progress(PROGRESS, start)
    if todo and start["context_length"] != a3_shared.NUM_CTX:
        sys.exit(f"context_length {start['context_length']} is not {a3_shared.NUM_CTX}")
    for task, seed in todo:
        out = block_path(task, a.model, seed, a.attempt)
        cmd = [sys.executable, os.path.join(HERE, "tier1_block_a3.py"), "--task", task, "--model", a.model,
               "--seed", str(seed), "--rows", "cohort", "--out", out, "--progress", PROGRESS]
        name = f"attempt-{a.attempt}__{os.path.basename(out)}"
        rec = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, name + ".receipt.json.gz"), cwd=PKG, timeout=8 * 3600)
        integrity.append_progress(PROGRESS, {"event": "block", "model": a.model, "task": task, "seed": seed, "attempt": a.attempt,
                                             "returncode": rec["returncode"], "seconds": rec["seconds"], "amendment": 3})
        if rec["returncode"] != 0:
            sys.exit(f"block failed, kept its receipt: {name}")
    print(json.dumps({"model": a.model, "tag": tag, "digest": digests[tag], "blocks_run": len(todo)}))


if __name__ == "__main__":
    main()
