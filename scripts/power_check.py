"""Discriminating-power check before the seal, from released numbers only.

Worst-case run-to-run variance of the deferral share (all inputs share one deferral probability w) gives the
widest interval the sealed design can produce at the cohort size; the check asks whether that interval still
separates the complete-accounting ratio from 1, from 12.93 (half the headline) and from the released ratio.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))

from abc_audit import accounting as A, upstream  # noqa: E402
from abc_audit.tier1 import integrity  # noqa: E402

N = {"overruling": 960, "headlines": 1000}


def tau_to_reach(rows, baseline, level, target):
    """tau1 = tau2 at which the complete ratio equals target (delta = 0), solved on the linear cost."""
    base = rows[f"{baseline} {level}-level"]["cost"]
    t1 = sum(rows[m]["cost"] for m in A.TIER1)
    t2 = A.deferral_share(rows) * sum(rows[m]["cost"] for m in A.TIER2) if level == 3 else 0.0
    last = rows[f"CoE {level}-level"]["cost"]
    return (base / target - last) / (t1 + t2)


def main():
    rel = {t: A.read_released(upstream.released_csv(t)) for t in A.TASKS}
    ordering = [r for r in A.replay_table(rel) if r["released_ratio"] <= 1]
    out = {"released_ordering": {"comparisons": 32, "abc_not_cheaper": [(r["task"], r["level"], r["baseline"], r["released_ratio"]) for r in ordering]},
           "cohort": {}}
    for task, n in N.items():
        rows = rel[task]
        w = A.deferral_share(rows)
        sd = math.sqrt(2 * w * (1 - w) / n)
        for b in A.BASELINES:
            for level in (2, 3):
                point = A.complete_ratio(rows, b, level)
                lo = A.complete_ratio(rows, b, level, delta=1.96 * sd) if level == 3 else point
                hi = A.complete_ratio(rows, b, level, delta=-1.96 * sd) if level == 3 else point
                out["cohort"][f"{task}|{b}|{level}"] = {
                    "n": n, "w": w, "delta_sd_worst_case": sd, "point": point, "worst_case_ci95_tau1": [lo, hi],
                    "released": A.released_ratio(rows, b, level),
                    "tau_for_ratio_1": tau_to_reach(rows, b, level, 1.0),
                    "tau_for_half_headline": tau_to_reach(rows, b, level, 25.86 / 2),
                    "tau_for_released": tau_to_reach(rows, b, level, A.released_ratio(rows, b, level))}
    path = os.path.join(PKG, "results", "baseline", "discriminating_power.json")
    with integrity.open_new(path) as f:
        json.dump(out, f, indent=1)
    for k, v in out["cohort"].items():
        print(k, {x: (round(y, 4) if isinstance(y, float) else [round(z, 4) for z in y] if isinstance(y, list) else y)
                  for x, y in v.items() if x not in ("n",)})
    print(out["released_ordering"])


if __name__ == "__main__":
    main()
