"""Sealed analysis: complete-accounting cost ratios with 95% intervals from the local tier-1 blocks."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, HERE)

from abc_audit import accounting as A, analysis, data, providers, tier1, upstream  # noqa: E402
from abc_audit.tier1 import integrity  # noqa: E402
import run_extension as R  # noqa: E402

OUT = os.path.join(PKG, "results", "extension", "analysis.json")
RUN = os.path.join(PKG, "results", "extension-run.json")
HALF_HEADLINE = 25.86 / 2


def main():
    problems = R.check_seal()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    cohorts = {t: [r["id"] for r in data.cohort(t)] for t in R.TASKS}
    chosen = {(t, m, s): R.complete_block(t, m, s, len(cohorts[t])) for t in R.TASKS for m in providers.TIER1 for s in R.SEEDS}
    missing = [f"{t} {m} seed {s}" for (t, m, s), path in chosen.items() if path is None]
    if missing:
        sys.exit("missing complete blocks: " + ", ".join(missing))
    blocks = list(chosen.values())
    result = {"tasks": {}, "blocks": [os.path.relpath(b, PKG) for b in blocks]}
    for task in R.TASKS:
        ids = cohorts[task]
        records = [rec for m in providers.TIER1 for s in R.SEEDS for rec in tier1.read_jsonl(chosen[(task, m, s)])]
        rows = A.read_released(upstream.released_csv(task))
        res = {b: analysis.intervals(rows, records, R.SEEDS, ids, baseline=b) for b in A.BASELINES}
        res["single_models"] = analysis.single_model_summary(records)
        res["agreement_accuracy"] = analysis.agreement_accuracy(records, R.SEEDS, ids)
        result["tasks"][task] = res
    primary = result["tasks"]["overruling"]["FrugalGPT"]
    lo, hi = primary["complete_ratio_ci95"]["3"]
    result["primary"] = {"endpoint": "OVERRULING 3-level FrugalGPT/ABC complete-accounting cost ratio",
                         "point": primary["complete_ratio_point"]["3"], "ci95": [lo, hi], "released": primary["released_ratio"]["3"],
                         "supported": hi < HALF_HEADLINE and lo > 1.0,
                         "refuted": hi >= 25.86, "inconclusive": lo <= HALF_HEADLINE <= hi}
    with integrity.open_new(OUT) as f:
        json.dump(result, f, indent=1)
    with integrity.open_new(RUN) as f:
        json.dump({"ran": True, "exit_code": 0, "outputs": [os.path.relpath(OUT, PKG)] + [os.path.relpath(b, PKG) for b in blocks],
                   "seal_checked": True}, f, indent=1)
    print(json.dumps(result["primary"], indent=1))


if __name__ == "__main__":
    main()
