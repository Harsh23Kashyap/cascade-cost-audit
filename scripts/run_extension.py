"""Sealed extension runner: the tier-1 trio on the full OVERRULING and HEADLINES cohorts, three seeds each.

Refuses to start unless results/freeze.json matches every sealed file, and refuses to overwrite any block.
Run once per model (pull, run, remove), for example:
  python3 scripts/run_extension.py --model meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))

from abc_audit import providers, tier1  # noqa: E402
from abc_audit.tier1 import integrity  # noqa: E402

TASKS = ["overruling", "headlines"]
SEEDS = [11, 12, 13]
RAW = os.path.join(PKG, "results", "extension", "raw")
RECEIPTS = os.path.join(PKG, "results", "extension", "receipts")
PROGRESS = os.path.join(PKG, "results", "extension", "progress.jsonl")


def check_seal(pkg=PKG):
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        return ["no seal: results/freeze.json is missing"]
    return integrity.check_seal(pkg)


def block_path(task, model, seed, attempt=1):
    return os.path.join(RAW, f"attempt-{attempt}", tier1.output_name(task, model, seed))


def planned_outputs(model, attempt=1):
    return [block_path(t, model, s, attempt) for t in TASKS for s in SEEDS]


def complete_block(task, model, seed, n_rows):
    """Highest attempt whose block file has one line per cohort row, or None."""
    attempts = sorted((int(d.split("-")[1]) for d in os.listdir(RAW) if d.startswith("attempt-")), reverse=True) if os.path.isdir(RAW) else []
    for a in attempts:
        path = block_path(task, model, seed, a)
        if os.path.exists(path) and sum(1 for line in open(path) if line.strip()) == n_rows:
            return path
    return None


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, choices=providers.TIER1)
    p.add_argument("--attempt", type=int, default=1, help="new attempt number after a failed block (see PROTOCOL.md)")
    a = p.parse_args(argv)
    problems = check_seal()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    existing = tier1.exists_any(planned_outputs(a.model, a.attempt))
    if existing:
        sys.exit("refusing to overwrite: " + ", ".join(os.path.relpath(e, PKG) for e in existing))
    tag = providers.LOCAL_TAGS[a.model]
    digests = tier1.ollama_digests()
    if tag not in digests:
        sys.exit(f"local model {tag} is not pulled")
    integrity.append_progress(PROGRESS, {"event": "start", "model": a.model, "tag": tag, "digest": digests[tag], "attempt": a.attempt})
    for task in TASKS:
        for seed in SEEDS:
            out = block_path(task, a.model, seed, a.attempt)
            cmd = [sys.executable, os.path.join(HERE, "tier1_block.py"), "--task", task, "--model", a.model,
                   "--seed", str(seed), "--rows", "cohort", "--out", out, "--progress", PROGRESS]
            name = f"attempt-{a.attempt}__{os.path.basename(out)}"
            rec = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, name + ".receipt.json.gz"), cwd=PKG, timeout=6 * 3600)
            integrity.append_progress(PROGRESS, {"event": "block", "model": a.model, "task": task, "seed": seed, "attempt": a.attempt,
                                                 "returncode": rec["returncode"], "seconds": rec["seconds"]})
            if rec["returncode"] != 0:
                sys.exit(f"block failed, kept its receipt: {name}")
    print(json.dumps({"model": a.model, "tag": tag, "digest": digests[tag], "blocks": len(TASKS) * len(SEEDS)}))


if __name__ == "__main__":
    main()
