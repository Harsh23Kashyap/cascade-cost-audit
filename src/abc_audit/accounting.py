"""Released-cost replay and complete per-tier accounting for the ABC API experiments.

Released ABC ("CoE") costs count only the last tier that a run reached, because the ensemble branch of
base_cascade.generate_inference prices an exhausted zip. Complete accounting adds what every input pays at
tier 1 and what deferred inputs pay at the tier-2 ensemble.

  2-level: C* = tau1 * sum(C_tier1 singles) + C_released_2level
  3-level: C* = tau1 * sum(C_tier1 singles) + (w + delta) * tau2 * sum(C_tier2 singles) + C_released_3level
           with w = C_released_2level / C(Llama 3.1 70B alone), the share of tier-2 tokens that deferred inputs
           carry, read from the 2-level run.

tau is the ratio of an ensemble run's tokens to a single run's tokens for the same prompts (1 when equal);
delta is the difference in deferral share between the 3-level run and the 2-level run (0 when equal).
"""
import csv

TASKS = ["gsm8k", "coqa", "headlines", "overruling"]
TIER1 = ["Meta-Llama-3-8B-Instruct-Lite", "Meta-Llama-3.1-8B-Instruct-Turbo", "gemma-2-9b-it"]
TIER2 = ["Qwen2-72B-Instruct", "gemma-2-27b-it", "Meta-Llama-3.1-70B-Instruct-Turbo"]
TIER2_SINGLE = "Meta-Llama-3.1-70B-Instruct-Turbo"
BASELINES = ["FrugalGPT", "AutoMix_T", "AutoMix_P", "MoT-LLM Cascade"]
PRICE_PER_M = {"Meta-Llama-3-8B-Instruct-Lite": 0.10, "Meta-Llama-3.1-8B-Instruct-Turbo": 0.18, "gemma-2-9b-it": 0.30}


def read_released(path):
    with open(path) as f:
        return {r["model"]: {"accuracy": float(r["accuracy"]), "cost": float(r["cost"])} for r in csv.DictReader(f)}


def released_ratio(rows, baseline, level):
    return rows[f"{baseline} {level}-level"]["cost"] / rows[f"CoE {level}-level"]["cost"]


def deferral_share(rows):
    return rows["CoE 2-level"]["cost"] / rows[TIER2_SINGLE]["cost"]


def complete_cost(rows, level, tau1=1.0, tau2=1.0, delta=0.0):
    t1 = sum(rows[m]["cost"] for m in TIER1)
    if level == 2:
        return tau1 * t1 + rows["CoE 2-level"]["cost"]
    t2 = sum(rows[m]["cost"] for m in TIER2)
    return tau1 * t1 + (deferral_share(rows) + delta) * tau2 * t2 + rows["CoE 3-level"]["cost"]


def complete_ratio(rows, baseline, level, **kw):
    return rows[f"{baseline} {level}-level"]["cost"] / complete_cost(rows, level, **kw)


def tier1_tokens(rows):
    """Total tokens of each tier-1 single run, recovered from its released cost and Table 1 price."""
    return {m: rows[m]["cost"] / PRICE_PER_M[m] * 1e6 for m in TIER1}


def replay_table(released_by_task):
    out = []
    for task in TASKS:
        rows = released_by_task[task]
        for level in (2, 3):
            for b in BASELINES:
                out.append({"task": task, "level": level, "baseline": b,
                            "released_ratio": released_ratio(rows, b, level),
                            "complete_ratio": complete_ratio(rows, b, level),
                            "abc_released_cost": rows[f"CoE {level}-level"]["cost"],
                            "abc_complete_cost": complete_cost(rows, level),
                            "baseline_cost": rows[f"{b} {level}-level"]["cost"]})
    return out
