"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
KEYS = {"FrugalGPT": "FrugalGPT", "AutoMix+T": "AutoMix_T", "AutoMix+P": "AutoMix_P", "MoT-LLM Cascade": "MoT-LLM Cascade"}


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def main():
    with open(DIST) as f:
        data = json.load(f)
    problems = []
    claims = {c["id"]: c for c in load("claims.json")["claims"]}
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif any(src[k] != c[k] for k in ("text", "label")):
            problems.append(f"claim {c['id']} differs from claims.json")
    if len(data["claims"]) != len(claims):
        problems.append("claim count differs")
    table = load("results/baseline/b1b2.json")["b1"]["table"]
    analysis = load("results/extension-a3/analysis.json")
    if len(data["comparisons"]) != len(table):
        problems.append("comparison count differs from the released table")
    for r in data["comparisons"]:
        key = KEYS[r["baseline"]]
        src = next((t for t in table if t["task"] == r["task"] and t["baseline"] == key and t["level"] == r["level"]), None)
        if src is None:
            problems.append(f"{r['id']}: no released row")
            continue
        for field, dec in (("released_ratio", 2), ("complete_ratio", 2), ("abc_released_cost", 4), ("abc_complete_cost", 4), ("baseline_cost", 4)):
            if r[field] != f"{src[field]:.{dec}f}":
                problems.append(f"{r['id']}: {field} {r[field]} != {src[field]:.{dec}f}")
        if r["released_ratio_value"] != src["released_ratio"] or r["complete_ratio_value"] != src["complete_ratio"]:
            problems.append(f"{r['id']}: chart position differs")
        local = analysis["tasks"].get(r["task"], {}).get(key)
        if local:
            ci = local["complete_ratio_ci95"][str(r["level"])]
            band = local["token_band_30pct"][str(r["level"])]
            if r["ci95_value"] != ci or r["ci95"] != [f"{ci[0]:.2f}", f"{ci[1]:.2f}"]:
                problems.append(f"{r['id']}: interval differs")
            if r["band30"] != [f"{band[0]:.2f}", f"{band[1]:.2f}"]:
                problems.append(f"{r['id']}: token band differs")
            if r["label"] != "actual local execution":
                problems.append(f"{r['id']}: label differs")
        elif r["ci95"] is not None or r["label"] != "released-output replay":
            problems.append(f"{r['id']}: an interval or label where no local run exists")
        shown = set(claims["C19"]["display_values"])
        for v in [r["released_ratio"], r["complete_ratio"], r["abc_released_cost"], r["abc_complete_cost"], r["baseline_cost"]] + (r["ci95"] or []) + (r["band30"] or []):
            if v not in shown:
                problems.append(f"{r['id']}: {v} not in C19 display_values")
    for task, d in data["deferral"].items():
        e = analysis["tasks"][task]["FrugalGPT"]
        if d["local_by_seed"] != [f"{x:.3f}" for x in e["local_deferral_rate_by_seed"]] or d["released"] != f"{e['released_deferral_share']:.3f}":
            problems.append(f"deferral {task} differs")
    dom = load("results/amendment-5/dominance.json")
    rules = ("released", "complete", "cheapest_complete")
    if len(data["dominance"]) != len(dom["dominance"]):
        problems.append("dominance count differs")
    for d, e in zip(data["dominance"], dom["dominance"]):
        if (d["task"], d["level"]) != (e["task"], e["level"]) or d["accuracy"] != f"{e['abc_accuracy']:.3f}":
            problems.append(f"dominance {d['id']}: configuration or accuracy differs")
        for r in rules:
            if d["cost"][r] != f"{e['abc_cost'][r]:.3f}" or d["cost_value"][r] != e["abc_cost"][r] or d["dominated"][r] != e["dominated"][r]:
                problems.append(f"dominance {d['id']}: {r} cost or flag differs")
            got = [(b["cost"], b["accuracy"]) for b in d["dominated_by"][r]]
            want = [(f"{b['cost']:.3f}", f"{b['accuracy']:.3f}") for b in e["dominated_by"][r]]
            if got != want:
                problems.append(f"dominance {d['id']}: {r} dominators differ")
            shown28 = set(claims["C28"]["display_values"])
            if any(v not in shown28 for pair in got for v in pair) or d["cost"][r] not in shown28:
                problems.append(f"dominance {d['id']}: a value is not in C28 display_values")
    if data["dominance_counts"] != {k: str(v) for k, v in dom["counts"].items()}:
        problems.append("dominance counts differ")
    if len(data["diagnostics"]) != len(dom["diagnostics"]):
        problems.append("diagnostics count differs")
    for d, (key, e) in zip(data["diagnostics"], dom["diagnostics"].items()):
        want = (f"{e['accuracy']:.3f}", f"{e['empty_rate']:.3f}", f"{e['truncation_rate']:.3f}", f"{e['mean_completion_tokens']:.2f}")
        if (d["accuracy"], d["empty_rate"], d["truncation_rate"], d["tokens"]) != want or key.split("|")[2] != "seed" + d["seed"]:
            problems.append(f"diagnostics {key} differs")
    for r in data["comparisons"]:
        t = next(x for x in dom["thresholds"] if x["task"] == r["task"] and x["baseline"] == KEYS[r["baseline"]] and x["level"] == r["level"])
        th = r["thresholds"]
        if th["w"] != f"{t['released_share_w']:.3f}" or th["w_star"] != {k: f"{v:.3f}" for k, v in t["w_star"].items()}:
            problems.append(f"{r['id']}: parity shares differ")
        if ("bracket" in th) != ("ratio_share0" in t) or ("bracket" in th and th["bracket"] != [f"{t['ratio_share1']:.2f}", f"{t['ratio_share0']:.2f}"]):
            problems.append(f"{r['id']}: share bracket differs")
        if th.get("at_local_rate") != (f"{t['ratio_at_local_rate_mean']:.2f}" if "ratio_at_local_rate_mean" in t else None):
            problems.append(f"{r['id']}: ratio at the local rate differs")
    p = analysis["primary"]
    if data["primary"] != {"point": f"{p['point']:.2f}", "ci95": [f"{x:.2f}" for x in p["ci95"]], "released": f"{p['released']:.2f}"}:
        problems.append("primary differs")
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the file body")
    for line in problems:
        print("FAIL", line)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['comparisons'])} comparisons, {len(data['claims'])} claims)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
