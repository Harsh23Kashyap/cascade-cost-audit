"""AMENDMENT-5: dominance table under complete accounting, deferral-share thresholds, a deterministic tie rule
and per-model diagnostics, from the released CSVs and the 18 local blocks. CPU only, no model call.

`--driver` checks the seals, runs the analysis once under a gzip receipt and writes the run record.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, HERE)

from abc_audit import accounting as A, analysis, data, providers, tier1, upstream  # noqa: E402
from abc_audit.tier1 import integrity  # noqa: E402

OUT_DIR = os.path.join(PKG, "results", "amendment-5")
OUT = os.path.join(OUT_DIR, "dominance.json")
RECORD = os.path.join(OUT_DIR, "run-record.json")
RECEIPTS = os.path.join(OUT_DIR, "receipts")
SEAL4 = "results/freeze-amendment-4.json"
SEAL5 = "results/freeze-amendment-5.json"
SINGLES = A.TIER1 + A.TIER2 + ["Meta-Llama-3.1-405B-Instruct-Turbo"]
LOCAL_TASKS = ["overruling", "headlines"]
SEEDS = [11, 12, 13]
BOOT = 10000
RNG_SEED = 295
LOW_TAU, HIGH_TAU = 0.7, 1.3


def check_seals(pkg=PKG):
    import run_extension_a3 as R3
    problems = R3.check_seals(pkg)
    for seal in (SEAL4, SEAL5):
        if not os.path.exists(os.path.join(pkg, seal)):
            problems.append(f"no amendment seal: {seal} is missing")
        else:
            problems += integrity.check_seal(pkg, seal)
    return problems


def released():
    bad = upstream.verify()
    if bad:
        sys.exit(f"upstream files differ: {bad}")
    return {t: A.read_released(upstream.released_csv(t)) for t in A.TASKS}


def abc_cost(rows, level, tau1=1.0, tau2=1.0, share=None):
    """Complete ABC cost; `share` replaces the tier-2 share w at 3 levels (None keeps the released proxy)."""
    t1 = sum(rows[m]["cost"] for m in A.TIER1)
    if level == 2:
        return tau1 * t1 + rows["CoE 2-level"]["cost"]
    w = A.deferral_share(rows) if share is None else share
    t2 = sum(rows[m]["cost"] for m in A.TIER2)
    return tau1 * t1 + w * tau2 * t2 + rows["CoE 3-level"]["cost"]


def configs(rows, abc_price):
    """Every configuration on one task as (name, cost, accuracy); abc_price(level) prices ABC."""
    out = [(m, rows[m]["cost"], rows[m]["accuracy"]) for m in SINGLES]
    for level in (2, 3):
        out += [(f"{b} {level}-level", rows[f"{b} {level}-level"]["cost"], rows[f"{b} {level}-level"]["accuracy"])
                for b in A.BASELINES]
        out.append((f"ABC {level}-level", abc_price(level), rows[f"CoE {level}-level"]["accuracy"]))
    return out


def dominators(table, name):
    _, cx, ax = next(c for c in table if c[0] == name)
    return [{"config": n, "cost": c, "accuracy": a, "cost_saving": cx - c, "accuracy_gain": a - ax}
            for n, c, a in table if n != name and c <= cx and a >= ax and (c < cx or a > ax)]


def dominance(rel):
    prices = {
        "released": lambda rows: lambda lvl: rows[f"CoE {lvl}-level"]["cost"],
        "complete": lambda rows: lambda lvl: abc_cost(rows, lvl),
        "cheapest_complete": lambda rows: lambda lvl: abc_cost(rows, lvl, LOW_TAU, LOW_TAU, share=0.0),
    }
    out = []
    for task in A.TASKS:
        rows = rel[task]
        tables = {k: configs(rows, f(rows)) for k, f in prices.items()}
        for level in (2, 3):
            name = f"ABC {level}-level"
            entry = {"task": task, "level": level, "abc_accuracy": rows[f"CoE {level}-level"]["accuracy"],
                     "abc_cost": {k: next(c for n, c, _ in t if n == name) for k, t in tables.items()},
                     "dominated_by": {k: dominators(t, name) for k, t in tables.items()}}
            entry["dominated"] = {k: bool(v) for k, v in entry["dominated_by"].items()}
            entry["robust"] = entry["dominated"]["cheapest_complete"]
            # configurations that ABC itself dominates under complete accounting at the point
            entry["dominates"] = [n for n, _, _ in tables["complete"] if n != name and
                                  name in [d["config"] for d in dominators(tables["complete"], n)]]
            out.append(entry)
        # pareto set per price, for the redrawn figure
    frontier = {}
    for task in A.TASKS:
        rows = rel[task]
        for k, f in prices.items():
            t = configs(rows, f(rows))
            frontier.setdefault(task, {})[k] = sorted(n for n, _, _ in t if not dominators(t, n))
    return out, frontier


def threshold(rows, baseline, level, tau1=1.0, tau2=1.0):
    t1 = sum(rows[m]["cost"] for m in A.TIER1)
    b = rows[f"{baseline} {level}-level"]["cost"]
    if level == 2:
        return (b - tau1 * t1) / rows[A.TIER2_SINGLE]["cost"]
    t2 = sum(rows[m]["cost"] for m in A.TIER2)
    return (b - tau1 * t1 - rows["CoE 3-level"]["cost"]) / (tau2 * t2)


def thresholds(rel, local_rates):
    out = []
    for task in A.TASKS:
        rows = rel[task]
        w = A.deferral_share(rows)
        for level in (2, 3):
            for b in A.BASELINES:
                bc = rows[f"{b} {level}-level"]["cost"]
                e = {"task": task, "level": level, "baseline": b, "released_share_w": w,
                     "w_star": {str(t): threshold(rows, b, level, t, t) for t in (1.0, LOW_TAU, HIGH_TAU)},
                     "ratio_point": bc / abc_cost(rows, level)}
                e["abc_cheaper_at_w"] = w < e["w_star"]["1.0"]
                if level == 3:
                    e["ratio_share0"] = bc / abc_cost(rows, 3, share=0.0)
                    e["ratio_share1"] = bc / abc_cost(rows, 3, share=1.0)
                    if task in local_rates:
                        rates = local_rates[task]
                        e["local_row_rate_mean"] = float(np.mean(rates))
                        e["ratio_at_local_rate_mean"] = bc / abc_cost(rows, 3, share=float(np.mean(rates)))
                        e["ratio_at_local_rate_by_seed"] = [bc / abc_cost(rows, 3, share=r) for r in rates]
                out.append(e)
    return out


def load_blocks():
    import analyze_extension_a3 as AE3
    import run_extension as R
    ids, records, used = {}, {}, []
    for task in LOCAL_TASKS:
        ids[task] = [r["id"] for r in data.cohort(task)]
        recs = []
        for m in providers.TIER1:
            for s in SEEDS:
                path = AE3.complete_block(task, m, s, len(ids[task]))
                if path is None:
                    sys.exit(f"missing complete block: {task} {m} seed {s}")
                used.append(os.path.relpath(path, PKG))
                recs += tier1.read_jsonl(path)
        records[task] = recs
    assert R.SEEDS == SEEDS
    return ids, records, used


def vote(votes, rule):
    """Majority answer of three votes, or None. rule: 'order' (new), 'lexicographic', 'sealed' (hash order)."""
    if rule == "sealed":
        return max(set(votes), key=votes.count)
    for v in votes:
        if votes.count(v) >= 2:
            return v
    tied = [v for v in votes if v not in ("", None)]
    if not tied:
        return None
    return tied[0] if rule == "order" else sorted(tied)[0]


def norm(x):
    return x.strip().lower() if isinstance(x, str) else None


def tiebreak(ids, records, boot=BOOT):
    models = list(analysis.TIER1_FULL)
    out = {}
    for task in LOCAL_TASKS:
        answers, _ = analysis.arrays(records[task], SEEDS, ids[task])
        labels = {r["id"]: r["label"] for r in records[task]}
        n = len(ids[task])
        hits = {k: np.zeros(n) for k in ("order", "lexicographic", "sealed", "ties_wrong", "ties_right")}
        calls = np.zeros(n)
        unanimous_calls = ties = 0
        for s in SEEDS:
            for k, i in enumerate(ids[task]):
                votes = [answers[m][s][k] for m in models]
                if len(set(votes)) == 1 and votes[0] not in ("", None):
                    unanimous_calls += 1
                    continue
                calls[k] += 1
                gold = norm(labels[i])
                for rule in ("order", "lexicographic", "sealed"):
                    top = vote(votes, rule)
                    hits[rule][k] += float(top not in ("", None) and norm(top) == gold)
                is_tie = len(set(votes)) == 3
                ties += int(is_tie)
                maj = vote(votes, "order")
                base = float(maj not in ("", None) and norm(maj) == gold) if not is_tie else 0.0
                hits["ties_wrong"][k] += base
                hits["ties_right"][k] += base if not is_tie else float(any(norm(v) == gold for v in votes if v not in ("", None)))
        rng = np.random.default_rng(RNG_SEED)
        rows_used = np.flatnonzero(calls > 0)
        picks = rng.integers(0, len(rows_used), size=(boot, len(rows_used)))
        res = {"non_unanimous_calls": int(calls.sum()), "rows": int(len(rows_used)), "three_way_ties": ties,
               "unanimous_calls": unanimous_calls, "resamples": boot}
        for rule, h in hits.items():
            num, den = h[rows_used][picks].sum(axis=1), calls[rows_used][picks].sum(axis=1)
            res[rule] = {"correct": int(h.sum()), "accuracy": float(h.sum() / calls.sum()),
                         "ci95": [float(np.percentile(num / den, 2.5)), float(np.percentile(num / den, 97.5))]}
        out[task] = res
    return out


def diagnostics(records):
    out = {}
    for task in LOCAL_TASKS:
        for key, v in analysis.single_model_summary(records[task]).items():
            out[f"{task}|{key}"] = {"rows": v["n"], "accuracy": v["correct"] / v["n"], "empty_rate": v["empty"] / v["n"],
                                    "truncation_rate": v["truncated"] / v["n"],
                                    "mean_completion_tokens": v["eval_tokens"] / v["n"],
                                    "mean_seconds_per_call": v["seconds"] / v["n"]}
    return out


def local_deferral(ids, records):
    out = {}
    for task in LOCAL_TASKS:
        answers, _ = analysis.arrays(records[task], SEEDS, ids[task])
        D = analysis.deferral_matrix(answers, SEEDS, len(ids[task]))
        out[task] = D.mean(axis=1).tolist()
    return out


def tiebreak_child():
    ids, records, _ = load_blocks()
    t = tiebreak(ids, records, boot=200)
    print(json.dumps({task: {r: v[r]["correct"] for r in ("order", "lexicographic", "sealed")} for task, v in t.items()}))


def hash_check():
    runs = {}
    for seed in ("1", "2"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--tiebreak-child"], env=env,
                              capture_output=True, text=True, check=True)
        runs[seed] = json.loads(proc.stdout.strip().splitlines()[-1])
    return runs


def analyse():
    problems = check_seals()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    if os.path.exists(OUT):
        sys.exit(f"refusing to overwrite: {os.path.relpath(OUT, PKG)}")
    rel = released()
    ids, records, used = load_blocks()
    rates = local_deferral(ids, records)
    table, frontier = dominance(rel)
    tb = tiebreak(ids, records)
    children = hash_check()
    here = {task: {r: tb[task][r]["correct"] for r in ("order", "lexicographic", "sealed")} for task in LOCAL_TASKS}
    hc = {"parent_hashseed": os.environ.get("PYTHONHASHSEED", "unset"), "parent": here, "children": children,
          "order_rule_identical": all(children[s][t]["order"] == here[t]["order"] for s in children for t in LOCAL_TASKS),
          "lexicographic_rule_identical": all(children[s][t]["lexicographic"] == here[t]["lexicographic"]
                                              for s in children for t in LOCAL_TASKS),
          "sealed_rule_values": {t: sorted({here[t]["sealed"]} | {children[s][t]["sealed"] for s in children}) for t in LOCAL_TASKS}}
    result = {"amendment": "AMENDMENT-5.md", "label": "released-output replay (dominance, thresholds); actual local execution (tie rule, diagnostics)",
              "abc_price_rules": {"released": "as published", "complete": "tau1 = tau2 = 1, released share w",
                                  "cheapest_complete": f"tau1 = tau2 = {LOW_TAU}, tier-2 share 0 at 3 levels"},
              "dominance": table, "pareto_frontier": frontier, "thresholds": thresholds(rel, rates),
              "local_row_deferral_by_seed": rates, "tiebreak": tb, "hash_check": hc,
              "diagnostics": diagnostics(records), "blocks": used,
              "counts": {"abc_configs": len(table), "dominated_complete": sum(e["dominated"]["complete"] for e in table),
                         "dominated_released": sum(e["dominated"]["released"] for e in table),
                         "dominated_cheapest": sum(e["dominated"]["cheapest_complete"] for e in table)}}
    with integrity.open_new(OUT) as f:
        json.dump(result, f, indent=1)
    print(json.dumps(result["counts"]))


def driver(command):
    problems = check_seals()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    for p in (OUT, RECORD):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite: {os.path.relpath(p, PKG)}")
    started = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    receipt = os.path.join(RECEIPTS, "dominance_a5.receipt.json.gz")
    env = dict(os.environ, PYTHONHASHSEED="0")
    rec = integrity.run_with_receipt([sys.executable, os.path.abspath(__file__)], receipt, cwd=PKG, timeout=3600, env=env)
    outputs = [os.path.relpath(OUT, PKG)] if os.path.exists(OUT) else []
    record = {"ran": True, "command": command, "started": started,
              "finished": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
              "exit_code": rec["returncode"], "outputs": outputs, "receipts": 1, "seal_checked": True,
              "amendment": "AMENDMENT-5.md", "seconds": rec["seconds"]}
    if rec["returncode"] != 0:
        record["failure_kept"] = os.path.relpath(receipt, PKG)
    with integrity.open_new(RECORD) as f:
        json.dump(record, f, indent=1)
    print(rec["stdout"][-2000:], rec["stderr"][-2000:])
    sys.exit(rec["returncode"] or 0)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--driver", action="store_true")
    p.add_argument("--tiebreak-child", action="store_true")
    p.add_argument("--command", default="")
    a = p.parse_args()
    if a.tiebreak_child:
        tiebreak_child()
    elif a.driver:
        driver(a.command)
    else:
        analyse()
