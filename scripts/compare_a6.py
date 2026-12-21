"""AMENDMENT-6 comparison: regenerated blocks against the first run, the sealed analysis on the regenerated
blocks, and the protocol rerun tolerances (answer agreement >= 0.98 per block, primary endpoints within 0.05)."""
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

from abc_audit import accounting as A, analysis, data, providers, tier1, upstream  # noqa: E402
from abc_audit.tier1 import integrity  # noqa: E402
import analyze_extension_a3 as AE3  # noqa: E402
import regen_a6 as G  # noqa: E402
import run_extension as R  # noqa: E402

AGREE_MIN = 0.98
ENDPOINT_TOL = 0.05
FIRST = os.path.join(PKG, "results", "extension-a3", "analysis.json")
OUT_ANALYSIS = os.path.join(G.RUN_DIR, "analysis.json")
OUT_COMPARE = os.path.join(G.RUN_DIR, "compare.json")
OUT_RERUN = os.path.join(G.RUN_DIR, "rerun-generation.json")
OUT_RECORD = os.path.join(G.RUN_DIR, "run-record.json")


def block_compare(first, second):
    a = {r["id"]: r for r in tier1.read_jsonl(first)}
    b = {r["id"]: r for r in tier1.read_jsonl(second)}
    ids = [i for i in a if i in b]
    n = len(ids)
    same = lambda k: sum(1 for i in ids if a[i].get(k) == b[i].get(k))  # noqa: E731
    return {"first": os.path.relpath(first, PKG), "regenerated": os.path.relpath(second, PKG), "rows": n,
            "rows_first": len(a), "rows_regenerated": len(b),
            "answer_agree": same("answer") / n, "content_identical": same("content") / n,
            "eval_count_equal": same("eval_count") / n, "correct_agree": same("correct") / n}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--command", default="")
    p.add_argument("--started", default="")
    a = p.parse_args(argv)
    problems = G.check_seals()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    for path in (OUT_ANALYSIS, OUT_COMPARE, OUT_RERUN, OUT_RECORD):
        if os.path.exists(path):
            sys.exit(f"refusing to overwrite: {os.path.relpath(path, PKG)}")
    cohorts = {t: [r["id"] for r in data.cohort(t)] for t in R.TASKS}
    keys = [(t, m, s) for t in R.TASKS for m in providers.TIER1 for s in R.SEEDS]
    regen = {k: G.complete_regen(k[0], k[1], k[2], len(cohorts[k[0]])) for k in keys}
    missing = [f"{t} {m} seed {s}" for (t, m, s), v in regen.items() if v is None]
    if missing:
        sys.exit("missing regenerated blocks: " + ", ".join(missing))
    first = {k: AE3.complete_block(k[0], k[1], k[2], len(cohorts[k[0]])) for k in keys}
    blocks = [dict(block_compare(first[k], regen[k]), task=k[0], model=k[1], seed=k[2]) for k in keys]
    result = {"tasks": {}, "blocks": [os.path.relpath(regen[k], PKG) for k in keys]}
    for task in R.TASKS:
        records = [rec for m in providers.TIER1 for s in R.SEEDS for rec in tier1.read_jsonl(regen[(task, m, s)])]
        rows = A.read_released(upstream.released_csv(task))
        res = {b: analysis.intervals(rows, records, R.SEEDS, cohorts[task], baseline=b) for b in A.BASELINES}
        res["single_models"] = analysis.single_model_summary(records)
        res["agreement_accuracy"] = analysis.agreement_accuracy(records, R.SEEDS, cohorts[task])
        result["tasks"][task] = res
    prim = result["tasks"]["overruling"]["FrugalGPT"]
    result["primary"] = {"endpoint": "OVERRULING 3-level FrugalGPT/ABC complete-accounting cost ratio",
                         "point": prim["complete_ratio_point"]["3"], "ci95": prim["complete_ratio_ci95"]["3"]}
    with integrity.open_new(OUT_ANALYSIS) as f:
        json.dump(result, f, indent=1)
    old = json.load(open(FIRST))
    endpoint_diffs = []
    for task in R.TASKS:
        for b in A.BASELINES:
            for lvl in ("2", "3"):
                o = old["tasks"][task][b]["complete_ratio_ci95"][lvl]
                n = result["tasks"][task][b]["complete_ratio_ci95"][lvl]
                endpoint_diffs.append({"task": task, "baseline": b, "level": lvl, "first": o, "regenerated": n,
                                       "abs_diff": [abs(n[0] - o[0]), abs(n[1] - o[1])]})
    p_old, p_new = old["primary"]["ci95"], result["primary"]["ci95"]
    primary_diff = [abs(p_new[0] - p_old[0]), abs(p_new[1] - p_old[1])]
    agree_ok = all(b["answer_agree"] >= AGREE_MIN for b in blocks)
    endpoint_ok = max(primary_diff) <= ENDPOINT_TOL
    compare = {"amendment": "AMENDMENT-6.md", "tolerances": {"answer_agree_min_per_block": AGREE_MIN, "primary_endpoint_abs": ENDPOINT_TOL},
               "blocks": blocks, "primary_first": p_old, "primary_regenerated": p_new, "primary_abs_diff": primary_diff,
               "all_endpoint_diffs": endpoint_diffs, "answer_agreement_ok": agree_ok, "primary_endpoint_ok": endpoint_ok,
               "matched": agree_ok and endpoint_ok,
               "deferral_rate_by_seed": {t: {"first": old["tasks"][t]["FrugalGPT"]["local_deferral_rate_by_seed"],
                                             "regenerated": result["tasks"][t]["FrugalGPT"]["local_deferral_rate_by_seed"]}
                                         for t in R.TASKS}}
    with integrity.open_new(OUT_COMPARE) as f:
        json.dump(compare, f, indent=1)
    differences = [f"{b['task']} {b['model']} seed {b['seed']}: answer agreement {b['answer_agree']:.4f}"
                   for b in blocks if b["answer_agree"] < AGREE_MIN]
    if not endpoint_ok:
        differences.append(f"primary endpoints moved by {primary_diff[0]:.4f} and {primary_diff[1]:.4f}")
    rerun = {"label": "clean rerun", "environment": "fresh venv .venv-regen from environment/uv.lock (uv sync --frozen --no-cache, Python 3.12); shared Ollama 127.0.0.1:11434, num_ctx 8192",
             "commands": [a.command], "compared": ["per-block answer", "per-block content", "per-block eval_count", "tasks/*/*/complete_ratio_ci95"],
             "excluded_fields": ["seconds", "timestamps", "total_duration"], "tolerances": compare["tolerances"],
             "matched": compare["matched"], "differences": differences}
    with integrity.open_new(OUT_RERUN) as f:
        json.dump(rerun, f, indent=1)
    receipts = sorted(glob.glob(os.path.join(G.RECEIPTS, "*.receipt.json.gz")))
    record = {"ran": True, "command": a.command, "started": a.started or None,
              "finished": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "exit_code": 0,
              "outputs": [os.path.relpath(x, PKG) for x in (OUT_ANALYSIS, OUT_COMPARE, OUT_RERUN, G.PROGRESS)] + result["blocks"],
              "receipts": len(receipts), "seal_checked": True, "amendment": "AMENDMENT-6.md"}
    with integrity.open_new(OUT_RECORD) as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"matched": compare["matched"], "primary_regenerated": p_new, "primary_abs_diff": primary_diff,
                      "min_answer_agree": min(b["answer_agree"] for b in blocks)}))


if __name__ == "__main__":
    main()
