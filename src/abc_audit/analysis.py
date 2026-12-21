"""Intervals on the complete-accounting cost ratios from per-example local tier-1 runs.

Two quantities come from the local runs, both measured between independent seeds on the same examples:
  tau:   how far one run's tier-1 tokens drift from another run's for identical prompts (only completions differ)
  delta: how far one run's deferral rate drifts from another run's (Var = 2 * sum_i p_i(1-p_i) / N^2)
Each Monte Carlo draw resamples examples with replacement, recomputes both, and prices the cascade with the
released single-run costs.
"""
import itertools
import math

import numpy as np

from . import accounting as A

TIER1_FULL = {
    "Meta-Llama-3-8B-Instruct-Lite": "meta-llama/Meta-Llama-3-8B-Instruct-Lite",
    "Meta-Llama-3.1-8B-Instruct-Turbo": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
    "gemma-2-9b-it": "google/gemma-2-9b-it",
}
DISCORDANT_FLOOR = 20
DRAWS = 20000
MC_SEED = 295


def arrays(records, seeds, ids):
    """answers[model][seed] -> list aligned to ids; completions[model][seed] -> np.array of eval_count."""
    idx = {i: k for k, i in enumerate(ids)}
    answers, completions = {}, {}
    for r in records:
        m = r["model"].split("/")[-1]
        answers.setdefault(m, {s: [None] * len(ids) for s in seeds})
        completions.setdefault(m, {s: np.zeros(len(ids)) for s in seeds})
        k = idx[r["id"]]
        answers[m][r["base_seed"]][k] = r["answer"]
        completions[m][r["base_seed"]][k] = r["eval_count"] or 0
    return answers, completions


def deferral_matrix(answers, seeds, n):
    """D[s, i] = 1 when the three tier-1 answers are not unanimous or the shared answer is empty."""
    models = list(TIER1_FULL)
    D = np.zeros((len(seeds), n))
    for a, s in enumerate(seeds):
        for i in range(n):
            votes = [answers[m][s][i] for m in models]
            D[a, i] = 0.0 if (len(set(votes)) == 1 and votes[0] not in ("", None)) else 1.0
    return D


def run_variance(D):
    """Per-run variance of the deferral rate with examples fixed: sum_i S/(S-1) p_i(1-p_i) / N^2."""
    S, n = D.shape
    p = D.mean(axis=0)
    return float((S / (S - 1) * p * (1 - p)).sum() / n ** 2)


def tau_draw(completions, rows, seeds, idx, rng, n_cohort):
    """Cost-weighted tier-1 token ratio between two distinct seeds, on resampled examples idx."""
    s1, s2 = rng.choice(seeds, size=2, replace=False)
    num = den = 0.0
    for m in TIER1_FULL:
        per_example = rows[m]["cost"] / A.PRICE_PER_M[m] * 1e6 / n_cohort
        diff = (completions[m][s1][idx] - completions[m][s2][idx]).mean()
        num += rows[m]["cost"] * (1 + diff / per_example)
        den += rows[m]["cost"]
    return num / den


def intervals(rows, records, seeds, ids, draws=DRAWS, seed=MC_SEED, baseline="FrugalGPT"):
    n = len(ids)
    answers, completions = arrays(records, seeds, ids)
    D = deferral_matrix(answers, seeds, n)
    discordant = int(((D.mean(axis=0) > 0) & (D.mean(axis=0) < 1)).sum())
    w = A.deferral_share(rows)
    conservative = discordant < DISCORDANT_FLOOR
    rng = np.random.default_rng(seed)
    r2, r3, t1s, deltas = [], [], [], []
    for _ in range(draws):
        idx = rng.integers(0, n, n)
        var = w * (1 - w) / n if conservative else run_variance(D[:, idx])
        delta = rng.normal(0.0, math.sqrt(2 * var))
        tau1 = tau_draw(completions, rows, seeds, idx, rng, n)
        tau2 = tau_draw(completions, rows, seeds, rng.integers(0, n, n), rng, n)
        r2.append(A.complete_ratio(rows, baseline, 2, tau1=tau1))
        r3.append(A.complete_ratio(rows, baseline, 3, tau1=tau1, tau2=tau2, delta=delta))
        t1s.append(tau1)
        deltas.append(delta)

    def ci(x):
        return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]

    local_rates = D.mean(axis=1).tolist()
    return {
        "n_examples": n, "seeds": list(seeds), "draws": draws, "baseline": baseline,
        "discordant_examples": discordant, "variance_rule": "conservative w(1-w)/N" if conservative else "per-example",
        "released_ratio": {"2": A.released_ratio(rows, baseline, 2), "3": A.released_ratio(rows, baseline, 3)},
        "complete_ratio_point": {"2": A.complete_ratio(rows, baseline, 2), "3": A.complete_ratio(rows, baseline, 3)},
        "complete_ratio_ci95": {"2": ci(r2), "3": ci(r3)},
        "tau1_ci95": ci(t1s), "delta_ci95": ci(deltas),
        "token_band_30pct": {lvl: [A.complete_ratio(rows, baseline, int(lvl), tau1=t, tau2=t) for t in (1.3, 0.7)]
                             for lvl in ("2", "3")},
        "local_deferral_rate_by_seed": local_rates, "released_deferral_share": w,
        "pairwise_rate_differences": [abs(a - b) for a, b in itertools.combinations(local_rates, 2)],
    }


def single_model_summary(records):
    out = {}
    for r in records:
        key = (r["model"].split("/")[-1], r["base_seed"])
        s = out.setdefault(key, {"n": 0, "correct": 0, "empty": 0, "truncated": 0, "eval_tokens": 0, "seconds": 0.0})
        s["n"] += 1
        s["correct"] += int(r["correct"])
        s["empty"] += int(r["answer"] == "")
        s["truncated"] += int(r.get("done_reason") == "length")
        s["eval_tokens"] += r["eval_count"] or 0
        s["seconds"] += r["seconds"]
    return {f"{m}|seed{s}": v for (m, s), v in out.items()}


def agreement_accuracy(records, seeds, ids, draws=2000, seed=MC_SEED):
    """Accuracy of the trio's answer when unanimous against the majority answer when not, pooled over seeds."""
    labels = {r["id"]: r["label"] for r in records}
    answers, _ = arrays(records, seeds, ids)
    models = list(TIER1_FULL)
    unanimous, split = [], []
    for s in seeds:
        for k, i in enumerate(ids):
            votes = [answers[m][s][k] for m in models]
            top = max(set(votes), key=votes.count)
            hit = float(top not in ("", None) and top.strip().lower() == labels[i].strip().lower())
            (unanimous if len(set(votes)) == 1 and top not in ("", None) else split).append((k, hit))
    rng = np.random.default_rng(seed)
    n = len(ids)

    def boot(group):
        if not group:
            return None
        by_row = {}
        for k, hit in group:
            by_row.setdefault(k, []).append(hit)
        rows = list(by_row)
        est = []
        for _ in range(draws):
            pick = rng.choice(len(rows), len(rows))
            vals = [h for j in pick for h in by_row[rows[j]]]
            est.append(sum(vals) / len(vals))
        return {"accuracy": sum(h for _, h in group) / len(group), "calls": len(group), "rows": len(rows),
                "ci95": [float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))]}
    return {"n_rows": n, "unanimous": boot(unanimous), "not_unanimous_majority": boot(split)}
