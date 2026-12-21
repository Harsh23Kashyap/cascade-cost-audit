"""AMENDMENT-1 runner: the sealed run_extension.py logic with retrying blocks, in a new run directory.

Checks the protocol seal and the amendment seal, refuses to overwrite, keeps one gzip receipt per block.
Blocks that already have a complete sealed-run file (results/extension/raw) are skipped, not rerun.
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
import run_extension as R  # noqa: E402

RUN_DIR = os.path.join(PKG, "results", "extension-a1")
RAW = os.path.join(RUN_DIR, "raw")
RECEIPTS = os.path.join(RUN_DIR, "receipts")
PROGRESS = os.path.join(RUN_DIR, "progress.jsonl")
SEAL = "results/freeze-amendment-1.json"


def check_seals(pkg=PKG):
    problems = R.check_seal(pkg)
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
    n_rows = {t: len(data.cohort(t)) for t in R.TASKS}
    todo = [(t, s) for t in R.TASKS for s in R.SEEDS if R.complete_block(t, a.model, s, n_rows[t]) is None]
    existing = tier1.exists_any([block_path(t, a.model, s, a.attempt) for t, s in todo])
    if existing:
        sys.exit("refusing to overwrite: " + ", ".join(os.path.relpath(e, PKG) for e in existing))
    tag = providers.LOCAL_TAGS[a.model]
    digests = tier1.ollama_digests()
    if tag not in digests:
        sys.exit(f"local model {tag} is not pulled")
    os.makedirs(RUN_DIR, exist_ok=True)
    integrity.append_progress(PROGRESS, {"event": "start", "model": a.model, "tag": tag, "digest": digests[tag],
                                         "attempt": a.attempt, "amendment": 1, "blocks_to_run": len(todo)})
    for task, seed in todo:
        out = block_path(task, a.model, seed, a.attempt)
        cmd = [sys.executable, os.path.join(HERE, "tier1_block_a1.py"), "--task", task, "--model", a.model,
               "--seed", str(seed), "--rows", "cohort", "--out", out, "--progress", PROGRESS]
        name = f"attempt-{a.attempt}__{os.path.basename(out)}"
        rec = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, name + ".receipt.json.gz"), cwd=PKG, timeout=6 * 3600)
        integrity.append_progress(PROGRESS, {"event": "block", "model": a.model, "task": task, "seed": seed, "attempt": a.attempt,
                                             "returncode": rec["returncode"], "seconds": rec["seconds"], "amendment": 1})
        if rec["returncode"] != 0:
            sys.exit(f"block failed, kept its receipt: {name}")
    print(json.dumps({"model": a.model, "tag": tag, "digest": digests[tag], "blocks_run": len(todo)}))


if __name__ == "__main__":
    main()
