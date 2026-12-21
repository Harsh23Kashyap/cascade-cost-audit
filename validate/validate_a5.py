"""Second implementation of AMENDMENT-5 (dominance table, deferral-share thresholds, deterministic tie rule,
per-model diagnostics).

Reads the released upstream CSVs, the 18 raw tier-1 blocks, AMENDMENT-5.md's definitions and the paper's
Table 1 prices. Imports nothing from src/ or scripts/; shared readers come from validate/validate_abc.py.
Recomputes every value in results/amendment-5/dominance.json, checks identities, the cohort split and hashes,
then plants corruptions and requires each to be rejected. Writes a new results/<name>-validation.json."""
import argparse
import copy
import csv
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate_abc as V  # noqa: E402  (the earlier second implementation, not producer code)

PKG = V.PKG
ALL_TASKS = ["gsm8k", "coqa", "headlines", "overruling"]
LOCAL = list(V.TASKS)
SINGLES = V.TIER1 + V.TIER2 + ["Meta-Llama-3.1-405B-Instruct-Turbo"]
BASELINES = V.BASELINES
C70 = "Meta-Llama-3.1-70B-Instruct-Turbo"
TAUS = (1.0, 0.7, 1.3)
LOW_TAU = 0.7
BOOT = 10000
STREAM = 295
EXACT = 1e-9
SEALS = ["results/freeze.json"] + [f"results/freeze-amendment-{i}.json" for i in range(1, 7)]


def released_rows(task):
    path = os.path.join(V.UPSTREAM, "results", f"single_models_{task}.csv")
    with open(path) as f:
        return {r["model"]: {"accuracy": float(r["accuracy"]), "cost": float(r["cost"])} for r in csv.DictReader(f)}


# Dominance and thresholds, from released numbers only.

def sums(rows):
    t1 = sum(rows[m]["cost"] for m in V.TIER1)
    t2 = sum(rows[m]["cost"] for m in V.TIER2)
    return t1, t2, rows["CoE 2-level"]["cost"] / rows[C70]["cost"]


def abc_prices(rows):
    t1, t2, w = sums(rows)
    a2, a3 = rows["CoE 2-level"]["cost"], rows["CoE 3-level"]["cost"]
    return {"released": {2: a2, 3: a3},
            "complete": {2: t1 + a2, 3: t1 + w * t2 + a3},
            "cheapest_complete": {2: LOW_TAU * t1 + a2, 3: LOW_TAU * t1 + a3}}


def configs(rows, price):
    out = {m: (rows[m]["cost"], rows[m]["accuracy"]) for m in SINGLES}
    for b in BASELINES:
        for lvl in (2, 3):
            k = f"{b} {lvl}-level"
            out[k] = (rows[k]["cost"], rows[k]["accuracy"])
    for lvl in (2, 3):
        out[f"ABC {lvl}-level"] = (price[lvl], rows[f"CoE {lvl}-level"]["accuracy"])
    return out


def beats(y, x):
    return y[0] <= x[0] and y[1] >= x[1] and (y[0] < x[0] or y[1] > x[1])


def dominance(rel):
    table, frontier = [], {}
    for task in ALL_TASKS:
        rows = rel[task]
        prices = abc_prices(rows)
        cf = {p: configs(rows, prices[p]) for p in prices}
        frontier[task] = {p: sorted(k for k, x in c.items() if not any(beats(y, x) for j, y in c.items() if j != k))
                          for p, c in cf.items()}
        for lvl in (2, 3):
            me = f"ABC {lvl}-level"
            by = {p: sorted(k for k, y in c.items() if k != me and beats(y, c[me])) for p, c in cf.items()}
            dom = sorted(k for k, y in cf["complete"].items() if k != me and beats(cf["complete"][me], y))
            table.append({"task": task, "level": lvl, "abc_accuracy": rows[f"CoE {lvl}-level"]["accuracy"],
                          "abc_cost": {p: prices[p][lvl] for p in prices}, "dominated_by": by,
                          "by_detail": {p: {k: {"cost": cf[p][k][0], "accuracy": cf[p][k][1],
                                                "cost_saving": cf[p][me][0] - cf[p][k][0],
                                                "accuracy_gain": cf[p][k][1] - cf[p][me][1]} for k in by[p]} for p in by},
                          "dominated": {p: bool(v) for p, v in by.items()}, "robust": bool(by["cheapest_complete"]),
                          "dominates": dom})
    return table, frontier


def thresholds(rel, rates):
    out = []
    for task in ALL_TASKS:
        rows = rel[task]
        t1, t2, w = sums(rows)
        a2, a3, c70 = rows["CoE 2-level"]["cost"], rows["CoE 3-level"]["cost"], rows[C70]["cost"]
        for lvl in (2, 3):
            for b in BASELINES:
                bc = rows[f"{b} {lvl}-level"]["cost"]
                if lvl == 2:
                    ws = {t: (bc - t * t1) / c70 for t in TAUS}
                    point = bc / (t1 + a2)
                else:
                    ws = {t: (bc - t * t1 - a3) / (t * t2) for t in TAUS}
                    point = bc / (t1 + w * t2 + a3)
                e = {"task": task, "level": lvl, "baseline": b, "w": w, "w_star": ws, "point": point,
                     "cheaper": w < ws[1.0]}
                if lvl == 3:
                    e["share0"] = bc / (t1 + a3)
                    e["share1"] = bc / (t1 + t2 + a3)
                    if task in rates:
                        r = float(np.mean(rates[task]))
                        e["local_mean"] = r
                        e["at_local_mean"] = bc / (t1 + r * t2 + a3)
                        e["at_local_by_seed"] = [bc / (t1 + x * t2 + a3) for x in rates[task]]
                out.append(e)
    return out


# Tie rule, deferral and diagnostics, from the raw blocks.

def votes_by_call(blocks, cohort_rows, task):
    """[(row index, label, [llama3, llama3.1, gemma answers])] for every (row, seed) call, in cohort order."""
    ids = [i for i, _ in cohort_rows[task]]
    lab = dict(cohort_rows[task])
    ans = {(m, s): {r["id"]: r["answer"] for r in blocks[task][(m, s)]} for m in V.TIER1 for s in V.SEEDS}
    calls = []
    for s in V.SEEDS:
        for k, i in enumerate(ids):
            calls.append((k, s, lab[i], [ans[(m, s)].get(i, "") for m in V.TIER1]))
    return ids, calls


def unanimous(v):
    return len(set(v)) == 1 and v[0] != ""


def winner(v, rule):
    counts = {a: v.count(a) for a in v}
    two = [a for a, c in counts.items() if c >= 2]
    if two:
        return two[0]
    if rule == "order":
        return next(a for a in v if a != "")
    if rule == "lexicographic":
        return min(a for a in v if a != "")
    if rule == "sealed":
        return max(set(v), key=v.count)
    raise ValueError(rule)


def ok(a, label):
    return a != "" and V.same(a, label)


def tie_counts(blocks, cohort_rows, rules=("order", "lexicographic", "sealed")):
    out = {}
    for task in LOCAL:
        _, calls = votes_by_call(blocks, cohort_rows, task)
        out[task] = {r: sum(ok(winner(v, r), lab) for _, _, lab, v in calls if not unanimous(v)) for r in rules}
    return out


def tiebreak(blocks, cohort_rows):
    out = {}
    for task in LOCAL:
        ids, calls = votes_by_call(blocks, cohort_rows, task)
        nu = [(k, lab, v) for k, _, lab, v in calls if not unanimous(v)]
        rows = sorted({k for k, _, _ in nu})
        pos = {k: j for j, k in enumerate(rows)}
        ties = [x for x in nu if len(set(x[2])) == 3]
        res = {"non_unanimous_calls": len(nu), "rows": len(rows), "three_way_ties": len(ties),
               "unanimous_calls": len(calls) - len(nu)}
        n = np.zeros(len(rows))
        for k, _, _ in nu:
            n[pos[k]] += 1
        rng = np.random.default_rng(STREAM)
        idx = rng.integers(0, len(rows), size=(BOOT, len(rows)))
        nsum = n[idx].sum(axis=1)
        scorers = {r: (lambda lab, v, r=r: ok(winner(v, r), lab)) for r in ("order", "lexicographic", "sealed")}
        scorers["ties_wrong"] = lambda lab, v: len(set(v)) < 3 and ok(winner(v, "order"), lab)
        scorers["ties_right"] = lambda lab, v: (ok(winner(v, "order"), lab) if len(set(v)) < 3
                                                else any(ok(a, lab) for a in v))
        for name, fn in scorers.items():
            c = np.zeros(len(rows))
            for k, lab, v in nu:
                c[pos[k]] += bool(fn(lab, v))
            boot = c[idx].sum(axis=1) / nsum
            res[name] = {"correct": int(c.sum()), "accuracy": float(c.sum() / len(nu)),
                         "ci95": [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))]}
        out[task] = res
    return out


def deferral(blocks, cohort_rows):
    out = {}
    for task in LOCAL:
        ids, calls = votes_by_call(blocks, cohort_rows, task)
        n = len(ids)
        out[task] = [sum(not unanimous(v) for k, s, _, v in calls if s == seed) / n for seed in V.SEEDS]
    return out


def diagnostics(blocks):
    out = {}
    for task in LOCAL:
        for m in V.TIER1:
            for s in V.SEEDS:
                rows = blocks[task][(m, s)]
                n = len(rows)
                if not n:
                    out[f"{task}|{m}|seed{s}"] = {"rows": 0}
                    continue
                out[f"{task}|{m}|seed{s}"] = {
                    "rows": n, "accuracy": sum(bool(r["correct"]) for r in rows) / n,
                    "empty_rate": sum(r["answer"] == "" for r in rows) / n,
                    "truncation_rate": sum(r.get("done_reason") == "length" for r in rows) / n,
                    "mean_completion_tokens": sum(r["eval_count"] for r in rows) / n,
                    "mean_seconds_per_call": sum(r["seconds"] for r in rows) / n}
    return out


# Comparison with the reported values.

def compare(ch, mine, rep, primary):
    table, frontier, th, rates, tb, diag = mine
    ch.add("dominance: 8 ABC configurations in task and depth order",
           [(e["task"], e["level"]) for e in rep["dominance"]] == [(e["task"], e["level"]) for e in table],
           [(e["task"], e["level"]) for e in rep["dominance"]])
    for a, b in zip(table, rep["dominance"]):
        tag = f"dominance {a['task']} {a['level']}-level"
        ch.close(f"{tag}: ABC accuracy", a["abc_accuracy"], b["abc_accuracy"], EXACT)
        for p in ("released", "complete", "cheapest_complete"):
            ch.close(f"{tag}: ABC cost {p}", a["abc_cost"][p], b["abc_cost"][p], EXACT)
            got = sorted(x["config"] for x in b["dominated_by"][p])
            ch.add(f"{tag}: dominated_by {p}", got == a["dominated_by"][p], f"recomputed {a['dominated_by'][p]} reported {got}")
            for x in b["dominated_by"][p]:
                d = a["by_detail"][p].get(x["config"])
                good = d is not None and all(abs(d[f] - x[f]) <= EXACT for f in ("cost", "accuracy", "cost_saving", "accuracy_gain"))
                ch.add(f"{tag}: {p} dominator {x['config']} values", good, f"recomputed {d} reported {x}")
            ch.add(f"{tag}: dominated flag {p}", b["dominated"][p] == a["dominated"][p], f"{a['dominated'][p]} vs {b['dominated'][p]}")
        ch.add(f"{tag}: robust flag", b["robust"] == a["robust"], f"{a['robust']} vs {b['robust']}")
        ch.add(f"{tag}: dominates (complete price)", sorted(b["dominates"]) == a["dominates"], f"{a['dominates']} vs {b['dominates']}")
    for task in ALL_TASKS:
        for p in ("released", "complete", "cheapest_complete"):
            got = sorted(rep["pareto_frontier"][task][p])
            ch.add(f"pareto {task} {p}", got == frontier[task][p], f"recomputed {frontier[task][p]} reported {got}")
    cnt = rep["counts"]
    want = {"abc_configs": len(table), "dominated_complete": sum(e["dominated"]["complete"] for e in table),
            "dominated_released": sum(e["dominated"]["released"] for e in table),
            "dominated_cheapest": sum(e["dominated"]["cheapest_complete"] for e in table)}
    for k, v in want.items():
        ch.add(f"counts {k}", cnt.get(k) == v, f"recomputed {v} reported {cnt.get(k)}")
    ch.add("thresholds: 32 entries in task, depth, baseline order",
           [(e["task"], e["level"], e["baseline"]) for e in rep["thresholds"]] == [(e["task"], e["level"], e["baseline"]) for e in th], "")
    for a, b in zip(th, rep["thresholds"]):
        tag = f"threshold {a['task']} {a['level']}-level {a['baseline']}"
        ch.close(f"{tag}: w", a["w"], b["released_share_w"], EXACT)
        for t in TAUS:
            ch.close(f"{tag}: w* at tau {t}", a["w_star"][t], b["w_star"][str(t)], EXACT)
        ch.close(f"{tag}: ratio at the point", a["point"], b["ratio_point"], EXACT)
        ch.add(f"{tag}: cheaper flag", a["cheaper"] == b["abc_cheaper_at_w"], f"{a['cheaper']} vs {b['abc_cheaper_at_w']}")
        if a["level"] == 3:
            ch.close(f"{tag}: ratio at share 0", a["share0"], b.get("ratio_share0"), EXACT)
            ch.close(f"{tag}: ratio at share 1", a["share1"], b.get("ratio_share1"), EXACT)
            ch.add(f"{tag}: bracket identity share1 <= point <= share0", a["share1"] <= a["point"] <= a["share0"], "")
            if "local_mean" in a:
                ch.close(f"{tag}: local row rate mean", a["local_mean"], b.get("local_row_rate_mean"), EXACT)
                ch.close(f"{tag}: ratio at local rate mean", a["at_local_mean"], b.get("ratio_at_local_rate_mean"), EXACT)
                for j in range(3):
                    ch.close(f"{tag}: ratio at local rate seed {V.SEEDS[j]}", a["at_local_by_seed"][j],
                             (b.get("ratio_at_local_rate_by_seed") or [None] * 3)[j], EXACT)
        # identity: w below w* exactly when the complete-accounting ratio is above 1
        ch.add(f"{tag}: identity (w < w*) == (ratio > 1)", a["cheaper"] == (a["point"] > 1), "")
    p = next(e for e in th if e["task"] == "overruling" and e["level"] == 3 and e["baseline"] == "FrugalGPT")
    ch.close("identity: OVERRULING 3-level FrugalGPT point equals the sealed primary point", p["point"], primary, EXACT)
    for task in LOCAL:
        for j in range(3):
            ch.close(f"{task}: row deferral seed {V.SEEDS[j]}", rates[task][j], rep["local_row_deferral_by_seed"][task][j], EXACT)
        a, b = tb[task], rep["tiebreak"][task]
        for f in ("non_unanimous_calls", "rows", "three_way_ties", "unanimous_calls"):
            ch.add(f"tiebreak {task}: {f}", a[f] == b[f], f"recomputed {a[f]} reported {b[f]}")
        ch.add(f"tiebreak {task}: identity unanimous + non-unanimous = 3 x cohort",
               a["unanimous_calls"] + a["non_unanimous_calls"] == 3 * V.TASKS[task], "")
        ch.add(f"tiebreak {task}: identity non-unanimous calls = sum of seed deferral x cohort",
               abs(a["non_unanimous_calls"] - sum(rates[task]) * V.TASKS[task]) < 1e-6, "")
        ch.add(f"tiebreak {task}: resamples", b["resamples"] == BOOT, b["resamples"])
        for r in ("order", "lexicographic", "sealed", "ties_wrong", "ties_right"):
            ch.add(f"tiebreak {task} {r}: correct", a[r]["correct"] == b[r]["correct"], f"recomputed {a[r]['correct']} reported {b[r]['correct']}")
            ch.close(f"tiebreak {task} {r}: accuracy", a[r]["accuracy"], b[r]["accuracy"], EXACT)
            lo, hi = b[r]["ci95"]
            tol = V.interval_tol(lo, hi, b[r]["accuracy"])
            for e in range(2):
                ch.close(f"tiebreak {task} {r}: 95% interval end {e}", a[r]["ci95"][e], b[r]["ci95"][e], tol)
        ch.add(f"tiebreak {task}: bounds ties_wrong <= order, lexicographic <= ties_right",
               a["ties_wrong"]["correct"] <= min(a["order"]["correct"], a["lexicographic"]["correct"])
               and max(a["order"]["correct"], a["lexicographic"]["correct"]) <= a["ties_right"]["correct"], "")
    for k, a in diag.items():
        b = rep["diagnostics"].get(k, {})
        for f, v in a.items():
            ch.close(f"diagnostics {k}: {f}", v, b.get(f), EXACT)
    ch.add("diagnostics: 18 entries", len(diag) == 18 and set(diag) == set(rep["diagnostics"]), len(rep["diagnostics"]))


def hash_children():
    """Tie counts under PYTHONHASHSEED 0, 1 and 2, each in a fresh interpreter."""
    out = {}
    for seed in ("0", "1", "2"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        p = subprocess.run([sys.executable, os.path.abspath(__file__), "--child"], env=env, capture_output=True, text=True, check=True)
        out[seed] = json.loads(p.stdout.strip().splitlines()[-1])
    return out


def check_hash(ch, kids, rep):
    hc = rep["hash_check"]
    for t in LOCAL:
        for r in ("order", "lexicographic"):
            vals = {kids[s][t][r] for s in kids}
            ch.add(f"hash check {t} {r}: same under PYTHONHASHSEED 0, 1, 2", len(vals) == 1, sorted(vals))
        ch.add(f"hash check {t}: parent (seed 0) values", hc["parent"][t] == kids["0"][t], f"recomputed {kids['0'][t]} reported {hc['parent'][t]}")
        for s in ("1", "2"):
            ch.add(f"hash check {t}: child seed {s}", hc["children"][s][t] == kids[s][t], f"recomputed {kids[s][t]} reported {hc['children'][s][t]}")
        got = sorted({kids[s][t]["sealed"] for s in kids})
        ch.add(f"hash check {t}: sealed-rule values", hc["sealed_rule_values"][t] == got, f"recomputed {got} reported {hc['sealed_rule_values'][t]}")
    ch.add("hash check: order rule identical flag", hc["order_rule_identical"] is all(
        len({kids[s][t]["order"] for s in kids}) == 1 for t in LOCAL), "")
    ch.add("hash check: lexicographic rule identical flag", hc["lexicographic_rule_identical"] is all(
        len({kids[s][t]["lexicographic"] for s in kids}) == 1 for t in LOCAL), "")


def run_all(blocks, rel, rep, primary, cohort_rows, paths, pre, kids):
    ch = V.Checks()
    for name, good, detail in pre:
        ch.add(name, good, detail)
    V.block_checks(ch, blocks, cohort_rows, paths)
    ch.add("dominance.json lists the blocks the validator found", rep.get("blocks") == paths, "")
    mine = None
    try:
        table, frontier = dominance(rel)
        rates = deferral(blocks, cohort_rows)
        mine = (table, frontier, thresholds(rel, rates), rates, tiebreak(blocks, cohort_rows), diagnostics(blocks))
        compare(ch, mine, rep, primary)
        check_hash(ch, kids, rep)
    except Exception as exc:  # a corruption that breaks recomputation counts as a rejection
        ch.add("recomputation ran", False, repr(exc))
    return ch, mine


def corruptions(blocks, rel, rep, primary):
    out = []

    def blk(fn):
        b = copy.deepcopy(blocks)
        fn(b)
        return b, rel, rep, primary

    def rp(fn):
        r = copy.deepcopy(rep)
        fn(r)
        return blocks, rel, r, primary

    def cs(fn):
        c = copy.deepcopy(rel)
        fn(c)
        return blocks, c, rep, primary

    hg = ("gemma-2-9b-it", 12)

    def swap_rows(b):
        r = b["headlines"][hg]
        r[3], r[4] = r[4], r[3]
    out.append(("reorder: swap two rows in a HEADLINES block", blk(swap_rows)))

    def swap_dom(r):
        r["dominance"][0], r["dominance"][1] = r["dominance"][1], r["dominance"][0]
    out.append(("reorder: swap two entries of the dominance table", rp(swap_dom)))

    def swap_th(r):
        r["thresholds"][28], r["thresholds"][29] = r["thresholds"][29], r["thresholds"][28]
    out.append(("reorder: swap two threshold entries", rp(swap_th)))

    def acc70(c):
        c["gsm8k"][C70]["accuracy"] = 0.930
    out.append(("score change: released GSM8K Llama 3.1 70B accuracy 0.933 to 0.930", cs(acc70)))

    def cost3(c):
        c["overruling"]["CoE 3-level"]["cost"] *= 1.05
    out.append(("score change: released OVERRULING ABC 3-level cost x 1.05", cs(cost3)))

    def domcost(r):
        r["dominance"][7]["abc_cost"]["complete"] += 0.001
    out.append(("score change: reported OVERRULING 3-level complete cost +0.001", rp(domcost)))

    def wstar(r):
        r["thresholds"][28]["w_star"]["1.0"] += 0.01
    out.append(("score change: reported OVERRULING 3-level FrugalGPT w* +0.01", rp(wstar)))

    def tiec(r):
        r["tiebreak"]["headlines"]["order"]["correct"] += 1
    out.append(("score change: reported HEADLINES order-rule correct +1", rp(tiec)))

    def tieci(r):
        r["tiebreak"]["headlines"]["order"]["ci95"][1] += 0.02
    out.append(("score change: reported HEADLINES order-rule interval upper end +0.02", rp(tieci)))

    def diag(r):
        r["diagnostics"]["overruling|gemma-2-9b-it|seed11"]["accuracy"] += 0.001
    out.append(("score change: one reported diagnostic accuracy +0.001", rp(diag)))

    def tokens(b):
        b["overruling"][("Meta-Llama-3.1-8B-Instruct-Turbo", 13)][40]["eval_count"] += 2
    out.append(("score change: add 2 completion tokens to one raw row", blk(tokens)))

    def drop(b):
        del b["headlines"][("Meta-Llama-3-8B-Instruct-Lite", 13)][-1]
    out.append(("membership change: drop the last row of a HEADLINES block", blk(drop)))

    def member(b):
        b["overruling"][("gemma-2-9b-it", 11)][2]["id"] = "ovr-test-999999"
    out.append(("membership change: replace one cohort id", blk(member)))

    def dom_add(r):
        r["dominance"][1]["dominated_by"]["complete"].append(
            {"config": "FrugalGPT 3-level", "cost": 0.0, "accuracy": 1.0, "cost_saving": 0.0, "accuracy_gain": 0.0})
    out.append(("membership change: add a configuration to GSM8K 3-level dominated_by", rp(dom_add)))

    def front(r):
        r["pareto_frontier"]["overruling"]["complete"].remove("Qwen2-72B-Instruct")
    out.append(("membership change: remove Qwen2 72B from the OVERRULING frontier", rp(front)))

    def csv_drop(c):
        c["coqa"]["gemma-2-27b-it"]["accuracy"] = 0.0
    out.append(("membership change: Gemma 2 27B removed from CoQA (accuracy set to 0)", cs(csv_drop)))

    def flip_label(b):
        tie_row = None
        for k, r in enumerate(b["headlines"][hg]):
            if r["answer"] not in ("", r["label"]):
                tie_row = k
                break
        r = b["headlines"][hg][tie_row]
        r["label"] = r["answer"]
        r["correct"] = True
    out.append(("label flip: set one HEADLINES label to the model's answer, correct flag consistent", blk(flip_label)))

    def flip_answer(b):
        for r in b["overruling"][("Meta-Llama-3-8B-Instruct-Lite", 12)]:
            if r["answer"] in ("0", "1"):
                r["answer"] = "0" if r["answer"] == "1" else "1"
                r["content"] = f"Answer: {r['answer']}"
                r["correct"] = V.same(r["answer"], r["label"])
                break
    out.append(("label flip: flip one raw answer with content and correct flag consistent", blk(flip_answer)))

    def robust(r):
        r["dominance"][0]["robust"] = True
    out.append(("label flip: GSM8K 2-level robust flag false to true", rp(robust)))

    def hashflag(r):
        r["hash_check"]["sealed_rule_values"]["headlines"] = [294]
    out.append(("label flip: sealed-rule hash values collapsed to one value", rp(hashflag)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", default="results/amendment-5/dominance.json")
    ap.add_argument("--out", default="results/amendment-5-validation.json")
    ap.add_argument("--child", action="store_true")
    a = ap.parse_args(argv)
    if not a.child and os.environ.get("PYTHONHASHSEED") != "0":
        # the sealed rule's three-way ties follow string hash order; the producer's analysis ran under seed 0
        os.execve(sys.executable, [sys.executable, os.path.abspath(__file__)] + (argv if argv is not None else sys.argv[1:]),
                  dict(os.environ, PYTHONHASHSEED="0"))
    cohort_rows, n_all = V.cohort()
    blocks, paths = {}, []
    for task, n in V.TASKS.items():
        blocks[task] = {}
        for m in V.TIER1:
            for s in V.SEEDS:
                p = V.find_block(task, m, s, n)
                paths.append(p)
                blocks[task][(m, s)] = V.load_rows(p) if p else []
    if a.child:
        print(json.dumps(tie_counts(blocks, cohort_rows)))
        return
    out_path = os.path.join(PKG, a.out)
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {a.out}")
    sys.path.insert(0, os.path.join(V.ROOT, "toolkit"))
    from prt import integrity

    pre = []
    pins = V.pinned_hashes("src/abc_audit/upstream.py", [f"results/single_models_{t}.csv" for t in ALL_TASKS])
    for n, d in pins.items():
        got = V.sha256(os.path.join(V.UPSTREAM, n))
        pre.append((f"released csv sha256 {n}", got == d, got[:16]))
    pins = V.pinned_hashes("src/abc_audit/data.py", ["overruling.csv", "headlines-test.parquet"])
    for n, d in pins.items():
        got = V.sha256(os.path.join(V.DATA, n))
        pre.append((f"dataset sha256 {n}", got == d, got[:16]))
    for s in SEALS:
        bad = integrity.check_seal(PKG, s)
        pre.append((f"seal intact {s}", not bad, bad[:3]))
    pre.append(("OVERRULING source rows 2,400 and test split 960", n_all == 2400 and len(cohort_rows["overruling"]) == 960, n_all))
    rel = {t: released_rows(t) for t in ALL_TASKS}
    for t in ALL_TASKS:
        pre.append((f"released csv {t}: 7 singles, 4 baselines and ABC at 2 and 3 levels present",
                    all(m in rel[t] for m in SINGLES) and all(f"{b} {l}-level" in rel[t] for b in BASELINES + ["CoE"] for l in (2, 3)),
                    sorted(rel[t])))
    rep_path = os.path.join(PKG, a.report)
    rep = json.load(open(rep_path))
    primary = json.load(open(os.path.join(PKG, "results/extension-a3/analysis.json")))["primary"]["point"]
    kids = hash_children()

    ch, mine = run_all(blocks, rel, rep, primary, cohort_rows, paths, pre, kids)
    tests = []
    for name, args in corruptions(blocks, rel, rep, primary):
        cch, _ = run_all(*args, cohort_rows, paths, pre, kids)
        failed = [i["name"] for i in cch.items if not i["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    inputs = {p: V.sha256(os.path.join(PKG, p)) for p in paths if p}
    inputs[a.report] = V.sha256(rep_path)
    inputs["results/extension-a3/analysis.json"] = V.sha256(os.path.join(PKG, "results/extension-a3/analysis.json"))
    for t in ALL_TASKS:
        p = os.path.join(V.UPSTREAM, "results", f"single_models_{t}.csv")
        inputs[os.path.relpath(p, PKG)] = V.sha256(p)
    recomputed = {}
    if mine:
        table, frontier, th, rates, tb, _ = mine
        prim = next(e for e in th if e["task"] == "overruling" and e["level"] == 3 and e["baseline"] == "FrugalGPT")
        recomputed = {
            "primary_endpoint": prim["point"],
            "dominated": {e["task"] + f" {e['level']}-level": e["dominated_by"] for e in table},
            "counts": {"abc_configs": len(table), "dominated_released": sum(e["dominated"]["released"] for e in table),
                       "dominated_complete": sum(e["dominated"]["complete"] for e in table),
                       "dominated_cheapest": sum(e["dominated"]["cheapest_complete"] for e in table)},
            "overruling_3_frugalgpt": {"w": prim["w"], "w_star_tau1": prim["w_star"][1.0], "share0": prim["share0"],
                                       "share1": prim["share1"], "at_local_mean": prim["at_local_mean"]},
            "tiebreak": {t: {r: {k: tb[t][r][k] for k in ("correct", "accuracy", "ci95")}
                             for r in ("order", "lexicographic", "sealed", "ties_wrong", "ties_right")}
                         | {"non_unanimous_calls": tb[t]["non_unanimous_calls"], "three_way_ties": tb[t]["three_way_ties"]}
                         for t in LOCAL},
            "hash_children": kids, "resampling_stream": STREAM, "resamples": BOOT,
        }
    record = {
        "validator": "validate/validate_a5.py",
        "label": "second implementation of AMENDMENT-5",
        "amendment": "AMENDMENT-5.md",
        "inputs": inputs,
        "tolerances": {"deterministic values": EXACT, "bootstrap interval ends": "AMENDMENT-4 rule: 10% of the reported width plus 1e-4 x point",
                       "counts and lists": "exact"},
        "passed": ch.passed and all(t["rejected"] for t in tests),
        "n_checks": len(ch.items), "n_checks_ok": sum(i["ok"] for i in ch.items),
        "checks": ch.items,
        "corruption_tests": tests,
        "recomputed": recomputed,
    }
    with integrity.open_new(out_path) as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": record["passed"], "checks": f"{record['n_checks_ok']}/{record['n_checks']}",
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)}/{len(tests)}",
                      "failed": [i["name"] for i in ch.items if not i["ok"]][:12]}))


if __name__ == "__main__":
    main()
