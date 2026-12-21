"""Add the three claims that back the values the application shows from AMENDMENT-5 (C28 dominance per ABC
configuration, C29 per-block diagnostics, C30 parity shares per comparison) to claims.json and CLAIMS.md.
Idempotent: a rerun replaces the three entries. Every value gets its own JSON pointer, re-read by
validate/check_claims.py."""
import json
import os
import re

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOM = "results/amendment-5/dominance.json"
RULES = ("released", "complete", "cheapest_complete")


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def fmt(x, d):
    return f"{x:.{d}f}"


def esc(key):
    return key.replace("~", "~0").replace("/", "~1")


def c28(dom):
    checks = []
    for i, e in enumerate(dom["dominance"]):
        base = f"{DOM}#/dominance/{i}"
        checks.append([f"{base}/abc_accuracy", 3, fmt(e["abc_accuracy"], 3)])
        for rule in RULES:
            checks.append([f"{base}/abc_cost/{rule}", 3, fmt(e["abc_cost"][rule], 3)])
            for j, by in enumerate(e["dominated_by"][rule]):
                checks.append([f"{base}/dominated_by/{rule}/{j}/cost", 3, fmt(by["cost"], 3)])
                checks.append([f"{base}/dominated_by/{rule}/{j}/accuracy", 3, fmt(by["accuracy"], 3)])
    return {
        "id": "C28",
        "text": "For each of the 8 ABC configurations (4 tasks, 2 depths) the application shows ABC's released accuracy "
                "(macro F1 on CoQA) and its cost in USD under three price rules (as released, every tier billed at tau 1 "
                "and the released share, and the cheapest the package allows), and every released configuration that "
                "dominates it under each rule, with that configuration's cost and accuracy.",
        "label": "released-output replay",
        "evidence": [f"{DOM}#/dominance"],
        "display_values": sorted({c[2] for c in checks}),
        "checks": checks,
    }


def c29(dom):
    checks = []
    for key, d in dom["diagnostics"].items():
        base = f"{DOM}#/diagnostics/{esc(key)}"
        checks += [[f"{base}/accuracy", 3, fmt(d["accuracy"], 3)], [f"{base}/empty_rate", 3, fmt(d["empty_rate"], 3)],
                   [f"{base}/truncation_rate", 3, fmt(d["truncation_rate"], 3)],
                   [f"{base}/mean_completion_tokens", 2, fmt(d["mean_completion_tokens"], 2)],
                   [f"{base}/rows", 0, fmt(d["rows"], 0)]]
    return {
        "id": "C29",
        "text": "For each of the 18 local tier-1 blocks (2 tasks, 3 models, 3 generation seeds) the page shows accuracy, "
                "empty-answer rate, truncation rate at the 512-token cap and mean completion tokens over its rows.",
        "label": "actual local execution",
        "evidence": [f"{DOM}#/diagnostics"],
        "display_values": sorted({c[2] for c in checks}),
        "checks": checks,
    }


def c30(dom):
    checks = []
    for i, t in enumerate(dom["thresholds"]):
        base = f"{DOM}#/thresholds/{i}"
        checks.append([f"{base}/released_share_w", 3, fmt(t["released_share_w"], 3)])
        for tau in ("1.0", "0.7", "1.3"):
            checks.append([f"{base}/w_star/{tau}", 3, fmt(t["w_star"][tau], 3)])
        for k in ("ratio_share0", "ratio_share1", "ratio_at_local_rate_mean"):
            if k in t:
                checks.append([f"{base}/{k}", 2, fmt(t[k], 2)])
    return {
        "id": "C30",
        "text": "For each of the 32 comparisons the application shows the cost-weighted share w implied by the released "
                "costs and the parity share at which ABC stops being cheaper at tau 1, 0.7 and 1.3; for the 16 "
                "3-level comparisons it also shows the ratio at a tier-2 share of 0 and of 1, and for the 8 OVERRULING "
                "and HEADLINES 3-level comparisons the ratio at the mean local row deferral rate.",
        "label": "released-output replay",
        "label_detail": "released-output replay for w, the parity shares and the share-0 and share-1 ratios; the local "
                        "row deferral rate that the last ratio substitutes is actual local execution",
        "evidence": [f"{DOM}#/thresholds"],
        "display_values": sorted({c[2] for c in checks}),
        "checks": checks,
    }


def section(c):
    label = c.get("label_detail", c["label"])
    return (f"## {c['id']}\n\n{c['text']}\n\n- Label: {label}\n- Evidence: " + "; ".join(f"`{e}`" for e in c["evidence"])
            + f"\n- Display values: {len(c['display_values'])} strings, one per rounded value, each re-read by "
              f"`validate/check_claims.py` from its own pointer ({len(c['checks'])} checks)\n")


def main():
    dom = load(DOM)
    new = [c28(dom), c29(dom), c30(dom)]
    path = os.path.join(PKG, "claims.json")
    data = load("claims.json")
    ids = {c["id"] for c in new}
    data["claims"] = [c for c in data["claims"] if c["id"] not in ids] + new
    with open(path, "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    md_path = os.path.join(PKG, "CLAIMS.md")
    md = open(md_path).read()
    md = re.sub(r"\n## C(28|29|30)\n.*?(?=\n## C\d|\Z)", "", md, flags=re.S).rstrip("\n") + "\n"
    md += "\n" + "\n".join(section(c) for c in new)
    with open(md_path, "w") as f:
        f.write(md)
    print("claims", ", ".join(f"{c['id']} {len(c['checks'])} checks" for c in new))


if __name__ == "__main__":
    main()
