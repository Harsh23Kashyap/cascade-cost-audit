"""Second implementation of the sealed complete-accounting analysis (PROTOCOL.md Methods 2 to 6).

Reads only raw tier-1 blocks, the released upstream CSVs, the pinned datasets, PROTOCOL.md values and the
paper's Table 1 prices. It does not import any module from src/ or scripts/. It recomputes every reported
count and ratio, checks identities, the cohort split and hashes, then plants corruptions and requires each
one to be rejected. Writes results/<name>-validation.json and refuses to overwrite."""
import argparse
import copy
import csv
import hashlib
import json
import os
import re
import sys

import numpy as np
import pandas as pd

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.environ.get("PRT_RESEARCH_ROOT", "../..")
UPSTREAM = os.path.join(ROOT, "cache", "src", "stevenkolawole__Agreement-Based-Cascading")
DATA = os.path.join(ROOT, "cache", "datasets", "hf-abc-cascade")

TASKS = {"overruling": 960, "headlines": 1000}
SEEDS = [11, 12, 13]
TIER1 = ["Meta-Llama-3-8B-Instruct-Lite", "Meta-Llama-3.1-8B-Instruct-Turbo", "gemma-2-9b-it"]
TIER2 = ["Qwen2-72B-Instruct", "gemma-2-27b-it", "Meta-Llama-3.1-70B-Instruct-Turbo"]
# Table 1 of the paper, USD per million tokens
PRICE = {"Meta-Llama-3-8B-Instruct-Lite": 0.10, "Meta-Llama-3.1-8B-Instruct-Turbo": 0.18, "gemma-2-9b-it": 0.30}
BASELINES = ["FrugalGPT", "AutoMix_T", "AutoMix_P", "MoT-LLM Cascade"]
# upstream dataloaders.py label regexes at commit 4c44c61
REGEX = {"overruling": r"Answer:\s*(\b[01]\b)", "headlines": r"Answer:\s*(\b(?:Negative|Positive|Neutral)\b)"}
RUN_DIRS = ["results/extension", "results/extension-a1", "results/extension-a2", "results/extension-a3"]
TARGET = (1.0, 12.93)
RELEASED_PRIMARY = 25.86
DRAWS = 20000
STREAM = 295
SEAL_FILES = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
              "results/freeze-amendment-3.json", "results/freeze-amendment-4.json"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pinned_hashes(rel, names):
    """Read pinned sha256 literals as text (no import of the producer module)."""
    text = open(os.path.join(PKG, rel)).read()
    out = {}
    for n in names:
        m = re.search(re.escape(n) + r'"\s*:\s*"([0-9a-f]{64})"', text)
        out[n] = m.group(1) if m else None
    return out


def block_name(task, model, seed):
    return f"{task}__{model}__seed{seed}.jsonl"


def find_block(task, model, seed, n):
    """First run directory, in the AMENDMENT-3 order, holding a block with one line per cohort row."""
    for d in RUN_DIRS:
        raw = os.path.join(PKG, d, "raw")
        if not os.path.isdir(raw):
            continue
        for a in sorted((x for x in os.listdir(raw) if x.startswith("attempt-")), key=lambda x: -int(x.split("-")[1])):
            p = os.path.join(raw, a, block_name(task, model, seed))
            if os.path.exists(p) and sum(1 for line in open(p) if line.strip()) == n:
                return os.path.relpath(p, PKG)
    return None


def load_rows(path):
    return [json.loads(line) for line in open(os.path.join(PKG, path)) if line.strip()]


def cohort():
    import datasets
    df = pd.read_csv(os.path.join(DATA, "overruling.csv"))
    df["_row"] = range(len(df))
    test = datasets.Dataset.from_pandas(df, preserve_index=False).train_test_split(test_size=.4, seed=0)["test"].to_pandas()
    ovr = [(f"ovr-test-{r}", str(lab)) for r, lab in zip(test["_row"], test["label"])]
    hl = pd.read_parquet(os.path.join(DATA, "headlines-test.parquet")).iloc[:1000]
    hls = [(f"hl-test-{i}", str(lab)) for i, lab in enumerate(hl["sentiment_label"])]
    return {"overruling": ovr, "headlines": hls}, len(df)


def released(task):
    with open(os.path.join(UPSTREAM, "results", f"single_models_{task}.csv")) as f:
        return {r["model"]: float(r["cost"]) for r in csv.DictReader(f)}


def extract(content, task):
    m = re.findall(REGEX[task], content or "")
    return m[-1] if m else ""


def same(a, b):
    return a.strip().lower() == str(b).strip().lower()


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})

    def close(self, name, got, want, tol):
        ok = got is not None and want is not None and abs(got - want) <= tol
        self.add(name, ok, f"recomputed {got!r} reported {want!r} tol {tol:g}")

    @property
    def passed(self):
        return all(i["ok"] for i in self.items)


def interval_tol(lo, hi, point):
    """AMENDMENT-4: endpoints of two Monte Carlo implementations agree within 10% of the width plus 1e-4 x point.
    The 1e-4 floor covers near-degenerate intervals whose endpoint jumps between discrete token levels."""
    return 0.10 * abs(hi - lo) + 1e-4 * abs(point)


def monte_carlo(E, D, cost, n_rel, T1, T2, w, abc2, abc3, base, rng):
    """E[m]: (N,S) completion tokens; D: (N,S) deferral. Returns per-draw tau1, tau2, delta, ratios."""
    N, S = D.shape
    p = D.mean(axis=1)
    q = (S / (S - 1)) * p * (1 - p)
    pairs = [(a, b) for a in range(S) for b in range(S) if a != b]
    diffs = {m: np.stack([E[m][:, a] - E[m][:, b] for a, b in pairs], axis=1) for m in TIER1}
    tokens_per_row = {m: cost[m] / (PRICE[m] / 1e6) / n_rel for m in TIER1}
    wsum = sum(cost[m] for m in TIER1)
    tau1 = np.empty(DRAWS)
    tau2 = np.empty(DRAWS)
    delta = np.empty(DRAWS)
    batch = 2000
    for s in range(0, DRAWS, batch):
        b = min(batch, DRAWS - s)
        idx = rng.integers(0, N, size=(b, N))
        V = q[idx].sum(axis=1) / N ** 2
        taus = []
        for _ in range(2):
            k = rng.integers(0, len(pairs), size=b)
            t = np.zeros(b)
            for m in TIER1:
                d = diffs[m][idx, k[:, None]].mean(axis=1)
                t += cost[m] * (1 + d / tokens_per_row[m])
            taus.append(t / wsum)
        tau1[s:s + b], tau2[s:s + b] = taus
        delta[s:s + b] = rng.normal(0.0, np.sqrt(2 * V))
    c2 = tau1 * T1 + abc2
    c3 = tau1 * T1 + (w + delta) * tau2 * T2 + abc3
    ratios = {bl: {"2": base[bl]["2"] / c2, "3": base[bl]["3"] / c3} for bl in BASELINES}
    return tau1, tau2, delta, ratios


def q95(x):
    return [float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))]


def analyse(blocks, rel_costs, cohort_rows, rng_seed):
    """Recompute everything the analysis reports, from loaded blocks. blocks[task][(model, seed)] = rows."""
    out = {}
    rng = np.random.default_rng(rng_seed)
    for task, n in TASKS.items():
        cost = rel_costs[task]
        T1 = sum(cost[m] for m in TIER1)
        T2 = sum(cost[m] for m in TIER2)
        abc2, abc3 = cost["CoE 2-level"], cost["CoE 3-level"]
        w = abc2 / cost["Meta-Llama-3.1-70B-Instruct-Turbo"]
        base = {bl: {"2": cost[f"{bl} 2-level"], "3": cost[f"{bl} 3-level"]} for bl in BASELINES}
        ids = [i for i, _ in cohort_rows[task]]
        pos = {i: k for k, i in enumerate(ids)}
        N = len(ids)
        A = {m: [[""] * len(SEEDS) for _ in range(N)] for m in TIER1}
        E = {m: np.zeros((N, len(SEEDS))) for m in TIER1}
        single = {}
        for m in TIER1:
            for j, s in enumerate(SEEDS):
                rows = blocks[task][(m, s)]
                st = {"n": len(rows), "correct": 0, "empty": 0, "truncated": 0, "eval_tokens": 0}
                for r in rows:
                    k = pos.get(r["id"])
                    if k is None:
                        continue
                    A[m][k][j] = r["answer"]
                    E[m][k, j] = r["eval_count"]
                    st["correct"] += bool(r["correct"])
                    st["empty"] += r["answer"] == ""
                    st["truncated"] += r.get("done_reason") == "length"
                    st["eval_tokens"] += int(r["eval_count"])
                single[f"{m}|seed{s}"] = st
        D = np.zeros((N, len(SEEDS)))
        labels = dict(cohort_rows[task])
        un_calls = un_ok = nu_calls = nu_ok_lo = nu_ok_hi = 0
        un_rows, nu_rows = set(), set()
        un_row_ok, nu_row_ok = np.zeros(N), np.zeros(N)
        un_row_n, nu_row_n = np.zeros(N), np.zeros(N)
        nu_row_lo = np.zeros(N)
        ties = 0
        for k, i in enumerate(ids):
            for j in range(len(SEEDS)):
                ans = [A[m][k][j] for m in TIER1]
                unanimous = len(set(ans)) == 1 and ans[0] != ""
                D[k, j] = 0.0 if unanimous else 1.0
                if unanimous:
                    ok = same(ans[0], labels[i])
                    un_calls += 1; un_ok += ok; un_rows.add(i); un_row_ok[k] += ok; un_row_n[k] += 1
                else:
                    counts = {a: ans.count(a) for a in set(ans)}
                    top = max(counts.values())
                    winners = [a for a, c in counts.items() if c == top]
                    ok_hi = any(same(a, labels[i]) for a in winners)
                    ok_lo = ok_hi and len(winners) == 1
                    nu_calls += 1; nu_ok_lo += ok_lo; nu_ok_hi += ok_hi; nu_rows.add(i)
                    nu_row_ok[k] += ok_hi; nu_row_lo[k] += ok_lo; nu_row_n[k] += 1
                    ties += len(winners) > 1
        rates = D.mean(axis=0)
        pairwise = [abs(rates[a] - rates[b]) for a in range(3) for b in range(a + 1, 3)]
        discordant = int(((D.min(axis=1) == 0) & (D.max(axis=1) == 1)).sum())
        tau1, tau2, delta, ratios = monte_carlo(E, D, cost, n, T1, T2, w, abc2, abc3, base, rng)
        comp = {}
        for bl in BASELINES:
            point = {"2": base[bl]["2"] / (T1 + abc2), "3": base[bl]["3"] / (T1 + w * T2 + abc3)}
            band = {}
            for lvl in ("2", "3"):
                vals = []
                for t in (0.7, 1.3):
                    c = t * T1 + abc2 if lvl == "2" else t * T1 + w * t * T2 + abc3
                    vals.append(base[bl][lvl] / c)
                band[lvl] = sorted(vals)
            comp[bl] = {"released_ratio": {lvl: base[bl][lvl] / (abc2 if lvl == "2" else abc3) for lvl in ("2", "3")},
                        "complete_ratio_point": point, "complete_ratio_ci95": {lvl: q95(ratios[bl][lvl]) for lvl in ("2", "3")},
                        "token_band_30pct": band}
        boot = np.random.default_rng(rng_seed + 1)
        idx = boot.integers(0, N, size=(4000, N))
        def cl(okv, nv):
            return q95(okv[idx].sum(axis=1) / np.maximum(nv[idx].sum(axis=1), 1))
        out[task] = {"comparisons": comp, "single_models": single, "discordant_examples": discordant,
                     "local_deferral_rate_by_seed": rates.tolist(), "pairwise_rate_differences": pairwise,
                     "released_deferral_share": w, "tau1_ci95": q95(tau1), "delta_ci95": q95(delta),
                     "unanimous": {"calls": un_calls, "rows": len(un_rows), "accuracy": un_ok / un_calls,
                                   "ci95": cl(un_row_ok, un_row_n)},
                     "not_unanimous": {"calls": nu_calls, "rows": len(nu_rows), "accuracy_low": nu_ok_lo / nu_calls,
                                       "accuracy_high": nu_ok_hi / nu_calls, "ci95_ties_correct": cl(nu_row_ok, nu_row_n),
                                       "ci95_ties_wrong": cl(nu_row_lo, nu_row_n), "tied_calls": ties},
                     "D": D}
    return out


def block_checks(ch, blocks, cohort_rows, paths):
    for task, n in TASKS.items():
        want = cohort_rows[task]
        want_ids = [i for i, _ in want]
        lab = dict(want)
        prompts = {}
        for m in TIER1:
            for s in SEEDS:
                rows = blocks[task][(m, s)]
                tag = f"{task} {m} seed {s}"
                ch.add(f"{tag}: rows", len(rows) == n, f"{len(rows)} of {n}")
                ch.add(f"{tag}: cohort ids in split order, no duplicates", [r["id"] for r in rows] == want_ids,
                       "order or membership differs" if [r["id"] for r in rows] != want_ids else "")
                bad_lab = [r["id"] for r in rows if r["id"] in lab and str(r["label"]) != lab[r["id"]]]
                ch.add(f"{tag}: labels equal dataset labels", not bad_lab, bad_lab[:3])
                bad_seed = [r["id"] for r in rows if r.get("base_seed") != s or not r["model"].endswith(m)]
                ch.add(f"{tag}: base_seed and model match file name", not bad_seed, bad_seed[:3])
                bad_ext = [r["id"] for r in rows if extract(r.get("content"), task) != r["answer"]]
                ch.add(f"{tag}: answer re-extracted from content with upstream regex", not bad_ext, bad_ext[:3])
                bad_cor = [r["id"] for r in rows if bool(r["correct"]) != (r["answer"] != "" and same(r["answer"], r["label"]))]
                ch.add(f"{tag}: correct == (answer matches label)", not bad_cor, bad_cor[:3])
                bad_tok = [r["id"] for r in rows if r["upstream_total_tokens"] != r["prompt_eval_count"] + r["eval_count"]]
                ch.add(f"{tag}: total tokens = prompt + completion", not bad_tok, bad_tok[:3])
                bad_cost = [r["id"] for r in rows if abs(r["cost_together"] - r["upstream_total_tokens"] * PRICE[m] / 1e6) > 1e-12]
                ch.add(f"{tag}: cost = tokens x Table 1 price", not bad_cost, bad_cost[:3])
                for r in rows:
                    prompts.setdefault((m, r["id"]), set()).add(r["prompt_sha256"])
        varied = [k for k, v in prompts.items() if len(v) != 1]
        ch.add(f"{task}: prompt sha256 identical across seeds per model and row", not varied, varied[:3])


def compare(ch, rec, rep):
    for task in TASKS:
        r, a = rec[task], rep["tasks"][task]
        for key, st in r["single_models"].items():
            got = a["single_models"].get(key, {})
            for f in ("n", "correct", "empty", "truncated", "eval_tokens"):
                ch.add(f"{task} {key}: {f}", got.get(f) == st[f], f"recomputed {st[f]} reported {got.get(f)}")
        first = a["FrugalGPT"]
        ch.add(f"{task}: discordant rows", first["discordant_examples"] == r["discordant_examples"],
               f"recomputed {r['discordant_examples']} reported {first['discordant_examples']}")
        for j, s in enumerate(SEEDS):
            ch.close(f"{task}: deferral rate seed {s}", r["local_deferral_rate_by_seed"][j], first["local_deferral_rate_by_seed"][j], 1e-12)
        ch.close(f"{task}: released deferral share w", r["released_deferral_share"], first["released_deferral_share"], 1e-12)
        for bl in BASELINES:
            c, g = r["comparisons"][bl], a[bl]
            for lvl in ("2", "3"):
                ch.close(f"{task} {bl} {lvl}-level: released ratio", c["released_ratio"][lvl], g["released_ratio"][lvl], 1e-9)
                ch.close(f"{task} {bl} {lvl}-level: complete point", c["complete_ratio_point"][lvl], g["complete_ratio_point"][lvl], 1e-9)
                for e in range(2):
                    ch.close(f"{task} {bl} {lvl}-level: token band end {e}", c["token_band_30pct"][lvl][e], g["token_band_30pct"][lvl][e], 1e-9)
                lo, hi = g["complete_ratio_ci95"][lvl]
                tol = interval_tol(lo, hi, g["complete_ratio_point"][lvl])
                for e in range(2):
                    ch.close(f"{task} {bl} {lvl}-level: 95% interval end {e}", c["complete_ratio_ci95"][lvl][e], g["complete_ratio_ci95"][lvl][e], tol)
        for e in range(2):
            lo, hi = first["delta_ci95"]
            ch.close(f"{task}: delta interval end {e}", r["delta_ci95"][e], first["delta_ci95"][e], interval_tol(lo, hi, 0))
            lo, hi = first["tau1_ci95"]
            ch.close(f"{task}: tau1 interval end {e}", r["tau1_ci95"][e], first["tau1_ci95"][e], interval_tol(lo, hi, 1))
        ag = a["agreement_accuracy"]
        for f in ("calls", "rows"):
            ch.add(f"{task}: unanimous {f}", ag["unanimous"][f] == r["unanimous"][f], f"{r['unanimous'][f]} vs {ag['unanimous'][f]}")
            ch.add(f"{task}: not unanimous {f}", ag["not_unanimous_majority"][f] == r["not_unanimous"][f],
                   f"{r['not_unanimous'][f]} vs {ag['not_unanimous_majority'][f]}")
        ch.close(f"{task}: unanimous accuracy", r["unanimous"]["accuracy"], ag["unanimous"]["accuracy"], 1e-12)
        nu = ag["not_unanimous_majority"]["accuracy"]
        ch.add(f"{task}: not unanimous majority accuracy within tie-break bounds",
               r["not_unanimous"]["accuracy_low"] - 1e-12 <= nu <= r["not_unanimous"]["accuracy_high"] + 1e-12,
               f"bounds [{r['not_unanimous']['accuracy_low']}, {r['not_unanimous']['accuracy_high']}] reported {nu}")
        for e in range(2):
            ch.close(f"{task}: unanimous accuracy interval end {e}", r["unanimous"]["ci95"][e], ag["unanimous"]["ci95"][e], 0.01)
            lo_b = r["not_unanimous"]["ci95_ties_wrong"][e] - 0.015
            hi_b = r["not_unanimous"]["ci95_ties_correct"][e] + 0.015
            got = ag["not_unanimous_majority"]["ci95"][e]
            ch.add(f"{task}: not unanimous accuracy interval end {e} within tie-break bounds", lo_b <= got <= hi_b,
                   f"reported {got} bounds [{lo_b}, {hi_b}]; {r['not_unanimous']['tied_calls']} tied calls")
    pr = rep["primary"]
    c = rec["overruling"]["comparisons"]["FrugalGPT"]
    ch.close("primary point", c["complete_ratio_point"]["3"], pr["point"], 1e-9)
    lo, hi = pr["ci95"]
    for e in range(2):
        ch.close(f"primary interval end {e}", c["complete_ratio_ci95"]["3"][e], pr["ci95"][e], interval_tol(lo, hi, pr["point"]))
    mine = c["complete_ratio_ci95"]["3"]
    supported = TARGET[0] < mine[0] and mine[1] < TARGET[1]
    ch.add("primary verdict recomputed (supported if inside (1, 12.93))", supported == pr["supported"] and not pr["refuted"]
           and pr["inconclusive"] == (mine[0] <= TARGET[1] <= mine[1]), f"recomputed interval {mine}, supported {supported}")
    ch.close("primary released ratio", c["released_ratio"]["3"], pr["released"], 1e-9)
    ch.close("released headline rounds to 25.86", round(c["released_ratio"]["3"], 2), RELEASED_PRIMARY, 1e-9)


def run_all(blocks, rep, rel_costs, cohort_rows, paths, hashes_ok):
    ch = Checks()
    for name, ok, detail in hashes_ok:
        ch.add(name, ok, detail)
    block_checks(ch, blocks, cohort_rows, paths)
    try:
        rec = analyse(blocks, rel_costs, cohort_rows, STREAM)
        compare(ch, rec, rep)
    except Exception as exc:  # a corrupted input that breaks recomputation is a rejection
        ch.add("recomputation ran", False, repr(exc))
        rec = None
    ch.add("analysis lists the blocks the validator found", rep.get("blocks") == paths,
           "block list differs" if rep.get("blocks") != paths else "")
    return ch, rec


def server_check(rep_check):
    a = {r["id"]: r for r in load_rows(rep_check["first"])}
    b = {r["id"]: r for r in load_rows(rep_check["second"])}
    ids = [i for i in a if i in b]
    got = {"rows_compared": len(ids), "answer_agree": sum(a[i]["answer"] == b[i]["answer"] for i in ids),
           "content_identical": sum(a[i]["content"] == b[i]["content"] for i in ids),
           "eval_count_equal": sum(a[i]["eval_count"] == b[i]["eval_count"] for i in ids)}
    return got


def corruptions(blocks, rep, rel_costs):
    g13 = ("gemma-2-9b-it", 13)
    out = []

    def blk(fn):
        b = copy.deepcopy(blocks)
        fn(b)
        return b, rep, rel_costs

    def rp(fn):
        r = copy.deepcopy(rep)
        fn(r)
        return blocks, r, rel_costs

    def swap(b):
        rows = b["overruling"][g13]
        rows[10], rows[11] = rows[11], rows[10]
    out.append(("reorder: swap two rows in one block", blk(swap)))

    def score(b):
        r = b["overruling"][g13][5]
        r["correct"] = not r["correct"]
    out.append(("score change: flip one row's correct flag", blk(score)))

    def tokens(b):
        b["headlines"][("Meta-Llama-3-8B-Instruct-Lite", 12)][7]["eval_count"] += 3
    out.append(("score change: add 3 completion tokens to one row", blk(tokens)))

    def member(b):
        b["overruling"][("Meta-Llama-3.1-8B-Instruct-Turbo", 11)][0]["id"] = "ovr-test-999999"
    out.append(("membership change: replace one cohort id", blk(member)))

    def drop(b):
        del b["headlines"][("gemma-2-9b-it", 11)][-1]
    out.append(("membership change: drop the last row of one block", blk(drop)))

    def flip(b):
        r = b["overruling"][g13][20]
        r["label"] = "0" if r["label"] == "1" else "1"
        r["correct"] = r["answer"] != "" and same(r["answer"], r["label"])
    out.append(("label flip: flip one label and its correct flag consistently", blk(flip)))

    def answer(b):
        r = b["overruling"][("Meta-Llama-3-8B-Instruct-Lite", 11)][30]
        r["answer"] = "0" if r["answer"] == "1" else "1"
        r["correct"] = same(r["answer"], r["label"])
    out.append(("answer change: flip one answer and its correct flag consistently", blk(answer)))

    def seedswap(b):
        b["headlines"][("gemma-2-9b-it", 13)] = copy.deepcopy(b["headlines"][("gemma-2-9b-it", 12)])
    out.append(("seed swap: seed 12 block under the seed 13 name", blk(seedswap)))

    def ppoint(r):
        r["primary"]["point"] += 0.01
    out.append(("analysis: primary point +0.01", rp(ppoint)))

    def pci(r):
        r["tasks"]["overruling"]["FrugalGPT"]["complete_ratio_ci95"]["3"][1] += 0.2
    out.append(("analysis: primary interval upper end +0.2", rp(pci)))

    def released_c(r):
        r["tasks"]["headlines"]["AutoMix_T"]["released_ratio"]["3"] *= 1.001
    out.append(("analysis: one released ratio x 1.001", rp(released_c)))

    def acc(r):
        r["tasks"]["headlines"]["agreement_accuracy"]["unanimous"]["calls"] += 1
    out.append(("analysis: unanimous call count +1", rp(acc)))

    def csvc():
        c = copy.deepcopy(rel_costs)
        c["overruling"]["CoE 3-level"] *= 1.05
        return blocks, rep, c
    out.append(("released CSV: ABC 3-level cost x 1.05", csvc()))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default="results/extension-a3/analysis.json")
    ap.add_argument("--out", default="results/extension-validation.json")
    a = ap.parse_args(argv)
    out_path = os.path.join(PKG, a.out)
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {a.out}")
    sys.path.insert(0, os.path.join(ROOT, "toolkit"))
    from prt import integrity

    hashes = []
    pins = pinned_hashes("src/abc_audit/data.py", ["overruling.csv", "headlines-train.parquet", "headlines-test.parquet"])
    for n, d in pins.items():
        got = sha256(os.path.join(DATA, n))
        hashes.append((f"dataset sha256 {n}", got == d, got[:16]))
    pins = pinned_hashes("src/abc_audit/upstream.py", [f"results/single_models_{t}.csv" for t in TASKS])
    for n, d in pins.items():
        got = sha256(os.path.join(UPSTREAM, n))
        hashes.append((f"released csv sha256 {n}", got == d, got[:16]))
    for s in SEAL_FILES:
        if os.path.exists(os.path.join(PKG, s)):
            bad = integrity.check_seal(PKG, s)
            hashes.append((f"seal intact {s}", not bad, bad[:3]))

    cohort_rows, n_all = cohort()
    hashes.append(("OVERRULING source rows 2,400", n_all == 2400, n_all))
    hashes.append(("OVERRULING test split 960 rows", len(cohort_rows["overruling"]) == 960, len(cohort_rows["overruling"])))
    rel_costs = {t: released(t) for t in TASKS}
    blocks, paths = {}, []
    for task, n in TASKS.items():
        blocks[task] = {}
        for m in TIER1:
            for s in SEEDS:
                p = find_block(task, m, s, n)
                paths.append(p)
                blocks[task][(m, s)] = load_rows(p) if p else []
    rep_path = os.path.join(PKG, a.analysis)
    rep = json.load(open(rep_path))
    ch, rec = run_all(blocks, rep, rel_costs, cohort_rows, paths, hashes)
    sc_path = os.path.join(PKG, "results/extension-a3/server_check.json")
    sc = json.load(open(sc_path))
    got = server_check(sc)
    for k, v in got.items():
        ch.add(f"server check {k}", sc.get(k) == v, f"recomputed {v} reported {sc.get(k)}")

    tests = []
    for name, (b, r, c) in corruptions(blocks, rep, rel_costs):
        cch, _ = run_all(b, r, c, cohort_rows, paths, hashes)
        failed = [i["name"] for i in cch.items if not i["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    prim = rec["overruling"]["comparisons"]["FrugalGPT"] if rec else {}
    inputs = {p: sha256(os.path.join(PKG, p)) for p in paths if p}
    inputs[a.analysis] = sha256(rep_path)
    inputs["results/extension-a3/server_check.json"] = sha256(sc_path)
    for t in TASKS:
        inputs[os.path.relpath(os.path.join(UPSTREAM, "results", f"single_models_{t}.csv"), PKG)] = sha256(
            os.path.join(UPSTREAM, "results", f"single_models_{t}.csv"))
    summary = {}
    if rec:
        for t in TASKS:
            summary[t] = {bl: {lvl: {"point": rec[t]["comparisons"][bl]["complete_ratio_point"][lvl],
                                     "ci95": rec[t]["comparisons"][bl]["complete_ratio_ci95"][lvl]} for lvl in ("2", "3")}
                          for bl in BASELINES}
    record = {
        "validator": "validate/validate_abc.py",
        "label": "separately implemented local validation",
        "amendment": "AMENDMENT-4.md",
        "inputs": inputs,
        "passed": ch.passed and all(t["rejected"] for t in tests),
        "n_checks": len(ch.items), "n_checks_ok": sum(i["ok"] for i in ch.items),
        "checks": ch.items,
        "corruption_tests": tests,
        "recomputed": {
            "primary_endpoint": prim.get("complete_ratio_point", {}).get("3"),
            "primary_ci95": prim.get("complete_ratio_ci95", {}).get("3"),
            "primary_released": prim.get("released_ratio", {}).get("3"),
            "resampling_stream": STREAM, "draws": DRAWS,
            "comparisons": summary,
            "agreement": {t: {"unanimous": rec[t]["unanimous"], "not_unanimous": rec[t]["not_unanimous"]} for t in TASKS} if rec else {},
        },
    }
    with integrity.open_new(out_path) as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": record["passed"], "checks": f"{record['n_checks_ok']}/{record['n_checks']}",
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)}/{len(tests)}",
                      "primary": record["recomputed"]["primary_endpoint"], "ci95": record["recomputed"]["primary_ci95"]}))


if __name__ == "__main__":
    main()
