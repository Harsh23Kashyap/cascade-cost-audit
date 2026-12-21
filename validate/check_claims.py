"""Re-read every checked display value in claims.json from its JSON pointer and compare the rounded value."""
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve(ref):
    path, _, pointer = ref.partition("#")
    with open(os.path.join(PKG, path)) as f:
        node = json.load(f)
    for part in [p for p in pointer.split("/") if p]:
        part = part.replace("~1", "/").replace("~0", "~")
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def intervals(tasks):
    for task in tasks.values():
        for name, entry in task.items():
            if isinstance(entry, dict) and "complete_ratio_ci95" in entry:
                yield from entry["complete_ratio_ci95"].values()


def value(spec):
    if isinstance(spec, str):
        return resolve(spec)
    op, *args = spec
    if op == "diff":
        return resolve(args[0]) - resolve(args[1])
    if op == "len":
        return len(resolve(args[0]))
    if op == "count_rejected":
        return sum(1 for t in resolve(args[0]) if t["rejected"])
    if op == "count_ci":
        cis = list(intervals(resolve(args[0])))
        return sum(1 for lo, hi in cis if (lo > 1 if args[1] == "above" else hi < 1))
    raise ValueError(op)


def main():
    with open(os.path.join(PKG, "claims.json")) as f:
        claims = json.load(f)["claims"]
    bad, n = [], 0
    for c in claims:
        for spec, decimals, shown in c.get("checks", []):
            n += 1
            got = f"{value(spec):.{decimals}f}"
            if got != shown:
                bad.append(f"{c['id']}: {spec} gives {got}, claim shows {shown}")
            if shown.replace(",", "") not in [d.replace(",", "") for d in c["display_values"]] and decimals:
                bad.append(f"{c['id']}: checked value {shown} missing from display_values")
    for line in bad:
        print("FAIL", line)
    print(f"{'PASS' if not bad else 'FAIL'} check_claims: {n - len(bad)} of {n} checked values match")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
