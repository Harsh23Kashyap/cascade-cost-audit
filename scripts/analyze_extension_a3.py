"""AMENDMENT-3 analysis: the sealed analyze_extension.py, reading each block from the first run directory
where it is complete, in the order results/extension, -a1, -a2, -a3 (highest complete attempt inside each).
Writes results/extension-a3/analysis.json, results/extension-a3/server_check.json and results/extension-run.json."""
import argparse
import datetime
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, HERE)

from abc_audit import tier1  # noqa: E402
from abc_audit.tier1 import integrity  # noqa: E402
import analyze_extension as AE  # noqa: E402
import analyze_extension_a2 as AA2  # noqa: E402
import run_extension as R  # noqa: E402
import run_extension_a2 as R2  # noqa: E402
import run_extension_a3 as R3  # noqa: E402

_earlier = AA2.complete_block
GEMMA = "google/gemma-2-9b-it"
FAILED_PRIVATE = os.path.join(R2.RAW, "attempt-1", tier1.output_name("overruling", GEMMA, 12))
SERVER_CHECK = os.path.join(R3.RUN_DIR, "server_check.json")
RUN_RECORD = os.path.join(PKG, "results", "extension-run.json")


def complete_block(task, model, seed, n_rows):
    path = _earlier(task, model, seed, n_rows)
    if path or not os.path.isdir(R3.RAW):
        return path
    attempts = sorted((int(d.split("-")[1]) for d in os.listdir(R3.RAW) if d.startswith("attempt-")), reverse=True)
    for a in attempts:
        p = R3.block_path(task, model, seed, a)
        if os.path.exists(p) and sum(1 for line in open(p) if line.strip()) == n_rows:
            return p
    return None


def server_check(first_path, second_path):
    """Per-row agreement on the ids present in both files (descriptive; not part of the primary endpoint)."""
    a = {r["id"]: r for r in tier1.read_jsonl(first_path)}
    b = {r["id"]: r for r in tier1.read_jsonl(second_path)}
    ids = [i for i in a if i in b]
    n = len(ids)
    same = lambda k: sum(1 for i in ids if a[i].get(k) == b[i].get(k))  # noqa: E731
    return {"first": os.path.relpath(first_path, PKG), "second": os.path.relpath(second_path, PKG),
            "rows_first": len(a), "rows_second": len(b), "rows_compared": n,
            "answer_agree": same("answer"), "content_identical": same("content"), "eval_count_equal": same("eval_count"),
            "answer_agree_share": (same("answer") / n) if n else None,
            "content_identical_share": (same("content") / n) if n else None}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--command", default="")
    a = p.parse_args(argv)
    problems = R3.check_seals()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    for path in (os.path.join(R3.RUN_DIR, "analysis.json"), os.path.join(R3.RUN_DIR, "sealed-run-record.json"),
                 SERVER_CHECK, RUN_RECORD):
        if os.path.exists(path):
            sys.exit(f"refusing to overwrite: {os.path.relpath(path, PKG)}")
    R.complete_block = complete_block
    AE.OUT = os.path.join(R3.RUN_DIR, "analysis.json")
    AE.RUN = os.path.join(R3.RUN_DIR, "sealed-run-record.json")
    AE.main()
    used = json.load(open(AE.OUT))["blocks"]
    new12 = R3.block_path("overruling", GEMMA, 12)
    outputs = [os.path.relpath(AE.OUT, PKG), os.path.relpath(AE.RUN, PKG)]
    if os.path.exists(FAILED_PRIVATE) and os.path.exists(new12):
        with integrity.open_new(SERVER_CHECK) as f:
            json.dump(server_check(FAILED_PRIVATE, new12), f, indent=1)
        outputs.append(os.path.relpath(SERVER_CHECK, PKG))
    receipts = sorted(glob.glob(os.path.join(PKG, "results", "extension*", "receipts", "*.receipt.json.gz")))
    progress = sorted(glob.glob(os.path.join(PKG, "results", "extension*", "progress.jsonl")))
    launches = sorted(open(s).read().strip() for s in glob.glob(os.path.join(PKG, "results", "logs", "extension-*.started")))
    rec = {"ran": True, "command": a.command, "started": launches[0] if launches else None,
           "finished": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "exit_code": 0,
           "outputs": outputs + used + [os.path.relpath(x, PKG) for x in progress],
           "receipts": len(receipts), "launches": launches, "seal_checked": True,
           "amendments": ["AMENDMENT-1.md", "AMENDMENT-2.md", "AMENDMENT-3.md"]}
    with integrity.open_new(RUN_RECORD) as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"receipts": rec["receipts"], "blocks": len(used)}))


if __name__ == "__main__":
    main()
