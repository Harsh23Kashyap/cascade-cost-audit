"""Build the viewer from hash-pinned aggregates, with explicit verification scopes.

Default: also verify every historical validation input against the complete original package/cache.
--public-aggregates: verify public aggregate snapshots only. Neither mode executes model generation
or reruns the A6 filesystem-timeline checks. Every displayed value must remain in claims.json.
"""
import argparse
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")

TASKS = [("overruling", "OVERRULING"), ("headlines", "HEADLINES"), ("gsm8k", "GSM8K"), ("coqa", "CoQA")]
BASELINES = [("FrugalGPT", "FrugalGPT", "frugalgpt"), ("AutoMix_T", "AutoMix+T", "automix-t"),
             ("AutoMix_P", "AutoMix+P", "automix-p"), ("MoT-LLM Cascade", "MoT-LLM Cascade", "mot")]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def ratio(x):
    return f"{x:.2f}"


def cost(x):
    return f"{x:.4f}"


NAMES = {"Meta-Llama-3.1-70B-Instruct-Turbo": "Llama 3.1 70B alone", "Qwen2-72B-Instruct": "Qwen2 72B alone",
         "gemma-2-27b-it": "Gemma 2 27B alone", "AutoMix_P 3-level": "AutoMix+P, 3 levels", "ABC 3-level": "ABC, 3 levels",
         "ABC 2-level": "ABC, 2 levels"}
MODELS = {"Meta-Llama-3-8B-Instruct-Lite": "Llama 3 8B", "Meta-Llama-3.1-8B-Instruct-Turbo": "Llama 3.1 8B",
          "gemma-2-9b-it": "Gemma 2 9B"}
RULES = ("released", "complete", "cheapest_complete")
KEY = {label: key for key, label, _ in BASELINES}


def f3(x):
    return f"{x:.3f}"


def dominance(dom):
    out = []
    for e in dom["dominance"]:
        label = dict(TASKS)[e["task"]]
        out.append({
            "id": f"{e['task']}-{e['level']}", "task": e["task"], "task_label": label, "level": e["level"],
            "accuracy": f3(e["abc_accuracy"]), "accuracy_value": e["abc_accuracy"],
            "metric": "macro F1" if e["task"] == "coqa" else "accuracy",
            "cost": {r: f3(e["abc_cost"][r]) for r in RULES}, "cost_value": {r: e["abc_cost"][r] for r in RULES},
            "dominated": {r: e["dominated"][r] for r in RULES},
            "dominated_by": {r: [{"name": NAMES[b["config"]], "cost": f3(b["cost"]), "accuracy": f3(b["accuracy"]),
                                  "cost_value": b["cost"], "accuracy_value": b["accuracy"]} for b in e["dominated_by"][r]]
                             for r in RULES},
        })
    return out


def diagnostics(dom):
    out = []
    for key, d in dom["diagnostics"].items():
        task, model, seed = key.split("|")
        out.append({"task_label": dict(TASKS)[task], "model": MODELS[model], "seed": seed.replace("seed", ""),
                    "rows": f"{d['rows']:,}", "accuracy": f3(d["accuracy"]), "empty_rate": f3(d["empty_rate"]),
                    "truncation_rate": f3(d["truncation_rate"]), "tokens": f"{d['mean_completion_tokens']:.2f}"})
    return out


def thresholds(dom, task, key, level):
    t = next(x for x in dom["thresholds"] if x["task"] == task and x["baseline"] == key and x["level"] == level)
    out = {"w": f3(t["released_share_w"]), "w_star": {k: f3(v) for k, v in t["w_star"].items()},
           "w_star_value": t["w_star"]}
    if "ratio_share0" in t:
        out["bracket"] = [f"{t['ratio_share1']:.2f}", f"{t['ratio_share0']:.2f}"]
    if "ratio_at_local_rate_mean" in t:
        out["at_local_rate"] = f"{t['ratio_at_local_rate_mean']:.2f}"
    return out


def comparisons(table, tasks, dom):
    out = []
    for task, task_label in TASKS:
        for key, label, slug in BASELINES:
            for level in (2, 3):
                row = next(r for r in table if r["task"] == task and r["baseline"] == key and r["level"] == level)
                local = tasks.get(task, {}).get(key)
                ci = local["complete_ratio_ci95"][str(level)] if local else None
                band = local["token_band_30pct"][str(level)] if local else None
                side = "above" if (ci[0] if ci else row["complete_ratio"]) > 1 else "below" if (ci[1] if ci else row["complete_ratio"]) < 1 else "spans"
                out.append({
                    "id": f"{task}-{slug}-{level}", "task": task, "task_label": task_label, "baseline": label, "level": level,
                    "released_ratio": ratio(row["released_ratio"]), "complete_ratio": ratio(row["complete_ratio"]),
                    "released_ratio_value": row["released_ratio"], "complete_ratio_value": row["complete_ratio"],
                    "abc_released_cost": cost(row["abc_released_cost"]), "abc_complete_cost": cost(row["abc_complete_cost"]),
                    "baseline_cost": cost(row["baseline_cost"]),
                    "ci95": [ratio(ci[0]), ratio(ci[1])] if ci else None, "ci95_value": ci,
                    "band30": [ratio(band[0]), ratio(band[1])] if band else None,
                    "side": side,
                    "label": "actual local execution" if local else "released-output replay",
                    "thresholds": thresholds(dom, task, key, level),
                    "claim_ids": (["C19", "C30", "C28", "C1"] if (task, key, level) == ("overruling", "FrugalGPT", 3)
                                  else ["C19", "C30", "C28"]),
                })
    return out


REQUIRED_PUBLIC_INPUTS = {"claims.json", "results/baseline/b1b2.json",
                          "results/extension-a3/analysis.json", "results/amendment-5/dominance.json"}


def verify_public_inputs():
    inputs = load("PUBLIC_AGGREGATE_INPUTS.json")["inputs"]
    assert REQUIRED_PUBLIC_INPUTS <= set(inputs), "required public aggregate hashes missing"
    for rel, digest in inputs.items():
        assert sha256(os.path.join(PKG, rel)) == digest, f"public aggregate changed: {rel}"
    return len(inputs)


def verify_recorded_inputs(root):
    names = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    assert set(names) == {"extension-validation.json", "amendment-5-validation.json", "regen-a6-validation.json"}, "validation records differ"
    checked = 0
    for name in names:
        record = load(os.path.join("results", name))
        assert record["passed"] is True, f"historical validation record {name} did not pass"
        for rel, digest in record["inputs"].items():
            assert sha256(os.path.join(root, rel)) == digest, f"{rel} changed after {name}"
            checked += 1
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--public-aggregates", action="store_true", help="Build the public viewer from hash-pinned aggregates; not raw-output revalidation")
    mode.add_argument("--validated-input-root", help="Complete original package/cache layout for strict recorded-input hashes")
    args = parser.parse_args()
    public_count = verify_public_inputs()
    if args.public_aggregates:
        print(f"scope: public aggregate-only viewer build; {public_count} pinned files; no raw-output/timeline revalidation")
    else:
        root = os.path.abspath(args.validated_input_root or os.environ.get("ABC_VALIDATION_INPUT_ROOT") or PKG)
        try:
            count = verify_recorded_inputs(root)
        except (OSError, AssertionError) as exc:
            raise SystemExit(f"FAIL strict recorded-input integrity: {exc}. Supply the complete original package/cache with --validated-input-root; --public-aggregates builds only the public viewer.")
        print(f"scope: strict historical recorded-input integrity; {count} hashes match; not a newly executed A6 timeline check")
    claims = load("claims.json")["claims"]
    b1 = load("results/baseline/b1b2.json")["b1"]
    analysis = load("results/extension-a3/analysis.json")
    dom = load("results/amendment-5/dominance.json")
    rows = comparisons(b1["table"], analysis["tasks"], dom)
    by_id = {c["id"]: set(c["display_values"]) for c in claims}
    shown = {s for c in claims for s in c["display_values"]}
    for r in rows:
        values = [r[k] for k in ("released_ratio", "complete_ratio", "abc_released_cost", "abc_complete_cost", "baseline_cost")]
        values += (r["ci95"] or []) + (r["band30"] or [])
        missing = [v for v in values if v not in by_id["C19"]]
        th = r["thresholds"]
        missing += [v for v in [th["w"], *th["w_star"].values(), *th.get("bracket", []), th.get("at_local_rate", th["w"])]
                    if v not in by_id["C30"]]
        assert not missing, f"{r['id']}: {missing} not in claims.json display_values"
    dom_rows = dominance(dom)
    for d in dom_rows:
        values = [d["accuracy"], *d["cost"].values()] + [v for r in RULES for b in d["dominated_by"][r] for v in (b["cost"], b["accuracy"])]
        assert all(v in by_id["C28"] for v in values), f"{d['id']}: a value is not in C28"
    diag = diagnostics(dom)
    for d in diag:
        assert all(v in by_id["C29"] for v in (d["accuracy"], d["empty_rate"], d["truncation_rate"], d["tokens"], d["rows"].replace(",", ""))), d
    deferral = {}
    for task in ("overruling", "headlines"):
        e = analysis["tasks"][task]["FrugalGPT"]
        deferral[task] = {"local_by_seed": [f"{x:.3f}" for x in e["local_deferral_rate_by_seed"]],
                          "released": f"{e['released_deferral_share']:.3f}", "rows": f"{e['n_examples']:,}"}
        assert all(v in shown for v in deferral[task]["local_by_seed"] + [deferral[task]["released"], deferral[task]["rows"]])
    data = {
        "schema": 1, "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "label")} for c in claims],
        "comparisons": rows,
        "deferral": deferral,
        "dominance": dom_rows,
        "dominance_counts": {k: str(v) for k, v in dom["counts"].items()},
        "diagnostics": diag,
        "primary": {"point": ratio(analysis["primary"]["point"]), "ci95": [ratio(x) for x in analysis["primary"]["ci95"]],
                    "released": ratio(analysis["primary"]["released"])},
        "source": {"repository": "github.com/stevenkolawole/Agreement-Based-Cascading", "commit": "4c44c61",
                   "released_csv_sha256": b1["csv_sha256"]},
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print("wrote", os.path.relpath(OUT, PKG), len(rows), "comparisons")


if __name__ == "__main__":
    main()
