"""Check a recount exported from the site: provenance, claim ids, every value against the site's data, and the ratio
recomputed from the exported costs. Usage: python3 website/tools/check_export.py <export.json> [data.json]"""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = {"id": "id", "task": "task_label", "baseline": "baseline", "levels": "level",
          "abc_released_cost_usd": "abc_released_cost", "abc_complete_cost_usd": "abc_complete_cost",
          "baseline_cost_usd": "baseline_cost", "released_ratio": "released_ratio", "complete_ratio": "complete_ratio",
          "ci95": "ci95", "band30": "band30", "label": "label"}
# thresholds and abc_configuration are checked separately against the site's data


def find_data(arg):
    if arg:
        return arg
    for rel in ("../dist/data.json", "../public/data.json"):
        path = os.path.join(HERE, rel)
        if os.path.exists(path):
            return path
    raise SystemExit("FAIL no data.json found next to the site")


def check_case(case, rows, dominance, problems, which):
    src = rows.get(case.get("id"))
    if src is None:
        problems.append(f"{which}: unknown comparison id {case.get('id')!r}")
        return
    for out_key, data_key in FIELDS.items():
        if case.get(out_key) != src[data_key]:
            problems.append(f"{which}: {out_key} is {case.get(out_key)!r}, the site's data has {src[data_key]!r}")
    th = src["thresholds"]
    want_th = {"w": th["w"], "w_star": th["w_star"], "bracket": th.get("bracket"), "at_local_rate": th.get("at_local_rate")}
    if case.get("thresholds") != want_th:
        problems.append(f"{which}: thresholds differ from the site's data")
    conf = next((d for d in dominance if d["task"] == src["task"] and d["level"] == src["level"]), None)
    got = case.get("abc_configuration")
    if not isinstance(got, dict):
        problems.append(f"{which}: ABC configuration must be an object")
        return
    if conf is None or any(got.get(k) != conf[k] for k in ("id", "accuracy", "metric", "cost", "dominated")):
        problems.append(f"{which}: ABC configuration differs from the site's data")
    elif got.get("dominated_by") != {r: [{k: b[k] for k in ("name", "cost", "accuracy")} for b in v] for r, v in conf["dominated_by"].items()}:
        problems.append(f"{which}: dominators differ from the site's data")
    elif any(bool(got["dominated_by"][r]) != got["dominated"][r] for r in got["dominated"]):
        problems.append(f"{which}: a dominated flag disagrees with its dominator list")
    try:
        recomputed = float(case["baseline_cost_usd"]) / float(case["abc_complete_cost_usd"])
        shown = float(case["complete_ratio"])
        if not math.isfinite(recomputed) or not math.isfinite(shown):
            raise ValueError("non-finite cost ratio")
        if abs(recomputed - shown) > 0.01 * shown + 0.005:
            problems.append(f"{which}: baseline cost over ABC cost is {recomputed:.4f}, the export shows {shown}")
    except (KeyError, ValueError, TypeError, OverflowError, ZeroDivisionError) as err:
        problems.append(f"{which}: cannot recompute the ratio ({err})")


def reject_constant(value):
    raise ValueError(f"non-finite JSON number: {value}")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    try:
        with open(sys.argv[1]) as f:
            export = json.load(f, parse_constant=reject_constant)
        with open(find_data(sys.argv[2] if len(sys.argv) > 2 else None)) as f:
            data = json.load(f, parse_constant=reject_constant)
    except (OSError, ValueError) as exc:
        print(f"FAIL cannot read recount or data: {exc}")
        return 1
    if not isinstance(export, dict):
        print("FAIL recount must be a JSON object")
        return 1
    if not isinstance(data, dict):
        print("FAIL site data must be a JSON object")
        return 1
    ids = export.get("claim_ids")
    if not isinstance(ids, list) or any(not isinstance(cid, str) for cid in ids):
        print("FAIL claim_ids must be a list of strings")
        return 1
    for key in ("selected", "pinned"):
        case = export.get(key)
        if key == "pinned" and case is None:
            continue
        if not isinstance(case, dict) or not isinstance(case.get("id"), str):
            print(f"FAIL {key} must be an object with a string comparison id")
            return 1
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("the site's data.json does not match its own data_sha256")
    if type(export.get("schema")) is not int or export.get("schema") != 1 or export.get("kind") != "abc-cost-recount":
        problems.append("not an ABC cost recount export (schema or kind)")
    if export.get("package_version") != data["package_version"]:
        problems.append("package_version differs from the site's data")
    if export.get("data_sha256") != data["data_sha256"]:
        problems.append("data_sha256 differs from the site's data")
    claim_ids = {c["id"] for c in data["claims"]}
    rows = {r["id"]: r for r in data["comparisons"]}
    required = set()
    for key in ("selected", "pinned"):
        case = export.get(key)
        if case and case["id"] in rows:
            required.update(rows[case["id"]]["claim_ids"])
    if not ids or set(ids) != required or len(ids) != len(set(ids)) or not set(ids) <= claim_ids:
        problems.append("claim_ids must contain the evidence for selected and pinned cases exactly once")
    if export.get("ratio_definition") != "baseline cost over ABC cost; above 1 means ABC is cheaper":
        problems.append("ratio_definition differs from the site's export definition")
    if export.get("source") != data["source"]:
        problems.append("source block differs from the site's data")
    rows = {r["id"]: r for r in data["comparisons"]}
    if not isinstance(export.get("selected"), dict):
        problems.append("no selected comparison")
    else:
        check_case(export["selected"], rows, data["dominance"], problems, "selected")
    if export.get("pinned") is not None:
        check_case(export["pinned"], rows, data["dominance"], problems, "pinned")
    for line in problems:
        print("FAIL", line)
    print("export check", "FAIL" if problems else "PASS", f"({export.get('selected', {}).get('id', '?')}, claims {', '.join(ids)})")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
