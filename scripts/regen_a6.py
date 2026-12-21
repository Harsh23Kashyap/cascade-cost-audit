"""AMENDMENT-6 runner: regenerate one model's six tier-1 blocks in results/regen-a6 from the fresh venv.

Checks every seal, refuses to overwrite, keeps one gzip receipt per block, skips only blocks complete in
results/regen-a6, and stops before any cohort call if the digest or context length differs from the first run.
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
import dominance_a5  # noqa: E402
import run_extension as R  # noqa: E402

RUN_DIR = os.path.join(PKG, "results", "regen-a6")
RAW = os.path.join(RUN_DIR, "raw")
RECEIPTS = os.path.join(RUN_DIR, "receipts")
PROGRESS = os.path.join(RUN_DIR, "progress.jsonl")
SEAL6 = "results/freeze-amendment-6.json"
VENV = os.path.join(PKG, ".venv-regen")
FIRST_DIGESTS = {
    "llama3:8b-instruct-q4_K_M": "9b8f3f3385bff4774daf0f2689af7563cc9cd7f9571ffa8aafbc2cc53ff3cb86",
    "llama3.1:8b-instruct-q4_K_M": "46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e",
    "gemma2:9b-instruct-q4_K_M": "c20bec88025f3aefa420efd64dca0ee4abc8e36078d6b74b0f660cdcbd5d1982",
}


def check_seals(pkg=PKG):
    problems = dominance_a5.check_seals(pkg)
    if not os.path.exists(os.path.join(pkg, SEAL6)):
        return problems + [f"no amendment seal: {SEAL6} is missing"]
    return problems + integrity.check_seal(pkg, SEAL6)


def block_path(task, model, seed, attempt):
    return os.path.join(RAW, f"attempt-{attempt}", tier1.output_name(task, model, seed))


def complete_regen(task, model, seed, n_rows):
    """Highest attempt under results/regen-a6 whose block has one line per cohort row, or None."""
    if not os.path.isdir(RAW):
        return None
    attempts = sorted((int(d.split("-")[1]) for d in os.listdir(RAW) if d.startswith("attempt-")), reverse=True)
    for a in attempts:
        p = block_path(task, model, seed, a)
        if os.path.exists(p) and sum(1 for line in open(p) if line.strip()) == n_rows:
            return p
    return None


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, choices=providers.TIER1)
    p.add_argument("--attempt", type=int, required=True)
    a = p.parse_args(argv)
    if os.path.realpath(sys.prefix) != os.path.realpath(VENV):
        sys.exit(f"must run under the fresh venv {VENV}, not {sys.prefix}")
    problems = check_seals()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    a3_shared.install(providers)
    n_rows = {t: len(data.cohort(t)) for t in R.TASKS}
    todo = [(t, s) for t in R.TASKS for s in R.SEEDS if complete_regen(t, a.model, s, n_rows[t]) is None]
    existing = tier1.exists_any([block_path(t, a.model, s, a.attempt) for t, s in todo])
    if existing:
        sys.exit("refusing to overwrite: " + ", ".join(os.path.relpath(e, PKG) for e in existing))
    tag = providers.LOCAL_TAGS[a.model]
    digests = tier1.ollama_digests()
    if tag not in digests:
        sys.exit(f"local model {tag} is not pulled")
    os.makedirs(RUN_DIR, exist_ok=True)
    start = {"event": "start", "model": a.model, "tag": tag, "digest": digests[tag], "first_run_digest": FIRST_DIGESTS[tag],
             "attempt": a.attempt, "amendment": 6, "server": providers.OLLAMA_URL, "num_ctx": a3_shared.NUM_CTX,
             "python": sys.executable, "blocks_to_run": len(todo), "blocks": [f"{t} seed {s}" for t, s in todo]}
    if todo:
        entry, version = a3_shared.load_and_describe(tag)
        start.update({"ollama_version": version, "context_length": (entry or {}).get("context_length"),
                      "loaded_size": (entry or {}).get("size")})
    integrity.append_progress(PROGRESS, start)
    if digests[tag] != FIRST_DIGESTS[tag]:
        sys.exit(f"digest of {tag} differs from the first run: {digests[tag]}")
    if todo and start["context_length"] != a3_shared.NUM_CTX:
        sys.exit(f"context_length {start['context_length']} is not {a3_shared.NUM_CTX}")
    for task, seed in todo:
        out = block_path(task, a.model, seed, a.attempt)
        cmd = [sys.executable, os.path.join(HERE, "tier1_block_a3.py"), "--task", task, "--model", a.model,
               "--seed", str(seed), "--rows", "cohort", "--out", out, "--progress", PROGRESS]
        name = f"attempt-{a.attempt}__{os.path.basename(out)}"
        rec = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, name + ".receipt.json.gz"), cwd=PKG, timeout=10 * 3600)
        integrity.append_progress(PROGRESS, {"event": "block", "model": a.model, "task": task, "seed": seed, "attempt": a.attempt,
                                             "returncode": rec["returncode"], "seconds": rec["seconds"], "amendment": 6})
        if rec["returncode"] != 0:
            sys.exit(f"block failed, kept its receipt: {name}")
    print(json.dumps({"model": a.model, "tag": tag, "digest": digests[tag], "blocks_run": len(todo)}))


if __name__ == "__main__":
    main()
