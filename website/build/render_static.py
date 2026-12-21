"""Write the static figures and tables into index.html between <!-- name:start --> and <!-- name:end --> markers,
from public/data.json only (project_data.py writes it from validated results and claims.json). Static markup
keeps the evidence readable with scripts off and lets the claims scan read every table value."""
import html
import math
import os
import re

import json

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..")
RULES = ("released", "complete", "cheapest_complete")


def e(s):
    return html.escape(str(s), quote=True)


def nice_max(v):
    for m in (0.5, 0.6, 0.8, 1.0, 1.5, 2.0, 2.5, 3.0):
        if v * 1.08 <= m:
            return m
    return math.ceil(v)


def dominance_chart(dom, cols, uid):
    tasks = ["overruling", "headlines", "gsm8k", "coqa"]
    PW, PH, GX, GY = 220, 160, 300, 262
    W = 40 + cols * GX
    H = (len(tasks) // cols) * GY + 40
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="{uid}-t {uid}-d">',
           f'<title id="{uid}-t">Cost and accuracy of the 8 ABC configurations, as released and with every tier billed</title>']
    desc = []
    for i, task in enumerate(tasks):
        rows = [d for d in dom if d["task"] == task]
        x0, y0 = 64, 44
        out.append(f'<g id="dmp-{i}">')
        pts = [(d["cost_value"][r], d["accuracy_value"]) for d in rows for r in ("released", "complete")]
        pts += [(b["cost_value"], b["accuracy_value"]) for d in rows for b in d["dominated_by"]["complete"]]
        xmax = nice_max(max(p[0] for p in pts))
        lo, hi = min(p[1] for p in pts), max(p[1] for p in pts)
        pad = max(0.004, (hi - lo) * 0.18)
        ylo, yhi = lo - pad, hi + pad
        X = lambda c: x0 + c / xmax * PW
        Y = lambda a: y0 + PH - (a - ylo) / (yhi - ylo) * PH
        metric = rows[0]["metric"]
        out.append(f'<text x="{x0 - 56}" y="{y0 - 16}" class="dm-task">{e(rows[0]["task_label"])}, {e(metric)}</text>')
        out.append(f'<rect x="{x0}" y="{y0}" width="{PW}" height="{PH}" class="dm-plot"/>')
        seen = set()
        for d in rows:
            for b in d["dominated_by"]["complete"]:
                key = (b["cost"], b["accuracy"])
                if key in seen:
                    continue
                seen.add(key)
                out.append(f'<rect x="{X(b["cost_value"]):.1f}" y="{Y(b["accuracy_value"]):.1f}" width="{x0 + PW - X(b["cost_value"]):.1f}" '
                           f'height="{y0 + PH - Y(b["accuracy_value"]):.1f}" class="dm-zone"/>')
        for t in (0, xmax / 2, xmax):
            out.append(f'<text x="{X(t):.1f}" y="{y0 + PH + 18}" class="dm-tick">{t:g}</text>')
        step = 0.01 if yhi - ylo > 0.025 else 0.005
        a = math.ceil(ylo / step) * step
        while a <= yhi:
            out.append(f'<text x="{x0 - 6}" y="{Y(a) + 4:.1f}" class="dm-tick dm-tick--y">{a:.3f}</text>')
            out.append(f'<path d="M{x0} {Y(a):.1f} H{x0 + PW}" class="dm-grid"/>')
            a += step
        out.append(f'<text x="{x0 + PW / 2}" y="{y0 + PH + 36}" class="dm-axis">USD for the test set</text>')
        for b_name, b in {b["name"]: b for d in rows for b in d["dominated_by"]["complete"]}.items():
            bx, by = X(b["cost_value"]), Y(b["accuracy_value"])
            out.append(f'<rect x="{bx - 5:.1f}" y="{by - 5:.1f}" width="10" height="10" class="dm-beat"/>')
            anchor, dx = ("start", 9) if bx < x0 + 100 else ("end", -9)
            out.append(f'<text x="{bx + dx:.1f}" y="{by - 8:.1f}" class="dm-lab" text-anchor="{anchor}">{e(b_name.replace(" alone", ""))}</text>')
            desc.append(f'{b["name"]} {b["cost"]} USD at {b["accuracy"]}')
        for d in rows:
            xr, xc, y = X(d["cost_value"]["released"]), X(d["cost_value"]["complete"]), Y(d["accuracy_value"])
            out.append(f'<path d="M{xr:.1f} {y:.1f} H{xc - 7:.1f}" class="dm-move"/>')
            out.append(f'<circle cx="{xr:.1f}" cy="{y:.1f}" r="5" class="dm-released"/>')
            cls = "dm-billed dm-billed--beaten" if d["dominated"]["complete"] else "dm-billed"
            out.append(f'<circle cx="{xc:.1f}" cy="{y:.1f}" r="6" class="{cls}"/>')
            out.append(f'<text x="{xc:.1f}" y="{y + 21:.1f}" class="dm-lab" text-anchor="middle">{d["level"]} levels</text>')
            desc.append(f'{d["task_label"]} ABC {d["level"]} levels, {metric} {d["accuracy"]}: '
                        f'{d["cost"]["released"]} USD as released, {d["cost"]["complete"]} USD with every tier billed, '
                        + ("beaten" if d["dominated"]["complete"] else "not beaten"))
    ly = H - 8
    panels, out = out[2:], out[:2]
    joined = "\n".join(panels).replace('\n<g id="dmp-', '\n</g>\n<g id="dmp-') + "\n</g>"
    if joined.startswith("</g>"):
        joined = joined[5:]
    if cols == 4:
        dominance_chart.defs = joined
    for i in range(len(tasks)):
        out.append(f'<use href="#dmp-{i}" x="{(i % cols) * GX}" y="{(i // cols) * GY}"/>')
    out.append(f'<circle cx="14" cy="{ly - 4}" r="5" class="dm-released"/><text x="26" y="{ly}" class="dm-key">ABC as released</text>')
    out.append(f'<circle cx="150" cy="{ly - 4}" r="6" class="dm-billed"/><text x="162" y="{ly}" class="dm-key">every tier billed</text>')
    out.append(f'<rect x="290" y="{ly - 9}" width="10" height="10" class="dm-beat"/><text x="306" y="{ly}" class="dm-key">beats it</text>')
    out.append(f'<rect x="380" y="{ly - 11}" width="14" height="14" class="dm-zone"/><text x="400" y="{ly}" class="dm-key">costs no less, scores no higher</text>')
    out.insert(2, f'<desc id="{uid}-d">{e(". ".join(desc))}.</desc>')
    out.append("</svg>")
    return "\n".join(out)


def beaten(d, rule):
    by = d["dominated_by"][rule]
    if not by:
        return f'{d["cost"][rule]} <span class="muted">not beaten</span>'
    names = "; ".join(f'{b["name"]}, {b["cost"]} at {b["accuracy"]}' for b in by)
    return f'<strong>{d["cost"][rule]}</strong> <span class="tb-by">beaten by {e(names)}</span>'


def dominance_table(dom):
    head = ("Configuration", "Accuracy", "As released, USD", "Every tier billed, USD", "Cheapest allowed, USD")
    out = ['<table class="dtable">', "<caption class=\"sr-only\">The 8 ABC configurations under three price rules</caption>",
           "<thead><tr>" + "".join(f'<th scope="col">{h}</th>' for h in head) + "</tr></thead><tbody>"]
    for d in dom:
        acc = d["accuracy"] + (" <span class=\"muted\">macro F1</span>" if d["metric"] != "accuracy" else "")
        out.append(f'<tr><th scope="row">{e(d["task_label"])}, {d["level"]} levels</th><td data-label="{head[1]}">{acc}</td>'
                   + "".join(f'<td data-label="{h}">{beaten(d, r)}</td>' for h, r in zip(head[2:], RULES)) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


def diagnostics_table(diag):
    groups = {}
    for d in diag:
        groups.setdefault((d["task_label"], d["model"]), []).append(d)
    head = ("Block", "Rows", "Accuracy, seeds 11, 12, 13", "Empty answers", "Truncated", "Mean completion tokens")
    out = ['<table class="dtable dtable--diag">', '<caption class="sr-only">Per-model and per-seed diagnostics of the 18 local tier-1 blocks</caption>',
           "<thead><tr>" + "".join(f'<th scope="col">{h}</th>' for h in head) + "</tr></thead><tbody>"]
    for (task, model), ds in groups.items():
        j = lambda k: ", ".join(x[k] for x in ds)
        cells = (ds[0]["rows"], j("accuracy"), j("empty_rate"), j("truncation_rate"), j("tokens"))
        out.append(f'<tr><th scope="row">{e(task)}, {e(model)}</th>' + "".join(f'<td data-label="{h}">{c}</td>' for h, c in zip(head[1:], cells)) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


def strip(data):
    p = data["primary"]
    c = next(r for r in data["comparisons"] if r["id"] == "overruling-frugalgpt-3")
    th = c["thresholds"]
    X = lambda v: 130 + 90 * math.log2(float(v))
    lo, hi = th["bracket"]
    out = ['<svg viewBox="0 0 600 324" role="img" aria-labelledby="strip-t strip-d">',
           '<title id="strip-t">The OVERRULING 3-level ratio on a log axis</title>',
           f'<desc id="strip-d">Released ratio {p["released"]}. Reconstruction with every tier billed {p["point"]}, conditional interval '
           f'{p["ci95"][0]} to {p["ci95"][1]}, tokens moved 30% either way {c["band30"][0]} to {c["band30"][1]}. Tier-2 share from 0 to 1: '
           f'{lo} to {hi}. At the local row deferral rate: {th["at_local_rate"]}. The parity line sits at 1.</desc>',
           '<rect x="130" y="24" width="450" height="220" class="s-cheap"/>',
           '<text x="572" y="44" class="s-zone" text-anchor="end">ABC cheaper</text>',
           '<path d="M130 24 V244" class="s-parity"/>', '<path d="M40 244 H580" class="s-axis"/>',
           '<g class="s-ticks"><path d="M40 244 v6 M130 244 v6 M220 244 v6 M310 244 v6 M400 244 v6 M490 244 v6 M580 244 v6"/>'
           '<text x="40" y="270">0.5</text><text x="130" y="270">1</text><text x="220" y="270">2</text><text x="310" y="270">4</text>'
           '<text x="400" y="270">8</text><text x="490" y="270">16</text><text x="580" y="270">32</text></g>',
           '<text x="310" y="294" class="s-lab" text-anchor="middle">Baseline cost over ABC cost (log scale; above 1, ABC is cheaper)</text>',
           '<text x="142" y="56" class="s-row">Released</text>',
           f'<circle cx="{X(p["released"]):.1f}" cy="76" r="8" class="s-released"/>',
           f'<text x="{X(p["released"]) - 16:.1f}" y="81" class="s-val" text-anchor="end">{p["released"]}</text>',
           '<text x="142" y="112" class="s-row">Every tier billed, reconstructed</text>',
           f'<rect x="{X(c["band30"][0]):.1f}" y="124" width="{X(c["band30"][1]) - X(c["band30"][0]):.1f}" height="16" rx="4" class="s-band"/>',
           f'<path d="M{X(p["ci95"][0]):.1f} 132 H{X(p["ci95"][1]):.1f}" class="s-ci"/>',
           f'<circle cx="{X(p["point"]):.1f}" cy="132" r="7" class="s-point"/>',
           f'<text x="{X(c["band30"][1]) + 12:.1f}" y="137" class="s-val">{p["point"]}</text>',
           '<text x="142" y="168" class="s-row">Tier-2 share from 0 to 1</text>',
           f'<path d="M{X(lo):.1f} 186 H{X(hi):.1f}" class="s-ci s-ci--pre"/>',
           f'<path d="M{X(lo):.1f} 178 v16 M{X(hi):.1f} 178 v16" class="s-ci s-ci--pre"/>',
           f'<text x="{X(hi) + 12:.1f}" y="191" class="s-val">{lo} to {hi}</text>',
           '<text x="142" y="218" class="s-row">At the local row rate</text>',
           f'<circle cx="{X(th["at_local_rate"]):.1f}" cy="232" r="6" class="s-local"/>',
           f'<text x="{X(th["at_local_rate"]) + 12:.1f}" y="237" class="s-val">{th["at_local_rate"]}</text>',
           '<text x="40" y="318" class="s-key">Dark bar: conditional interval. Band: token counts 30% either way. Bracket: share 0 to 1.</text>',
           "</svg>"]
    return "\n".join(out)


def deferral(data):
    d = data["deferral"]["overruling"]
    X = lambda v: 200 + float(v) * 800
    out = ['<svg viewBox="0 0 600 150" role="img" aria-labelledby="defer-t defer-d">',
           '<title id="defer-t">OVERRULING: the cost-weighted share and the local row deferral rate</title>',
           f'<desc id="defer-d">Cost-weighted share w implied by the released costs {d["released"]}. Local tier-1 row deferral rate, one bar per seed: {", ".join(d["local_by_seed"])}.</desc>',
           '<text x="40" y="18" class="s-row">OVERRULING rows past tier 1</text>',
           '<text x="40" y="48" class="s-key">Share w, released</text>',
           f'<rect x="200" y="36" width="{X(d["released"]) - 200:.1f}" height="16" rx="4" class="b-bar b-bar--ochre"/>',
           f'<text x="{X(d["released"]) + 9:.1f}" y="49" class="s-val">{d["released"]}</text>',
           '<text x="40" y="88" class="s-key">Row rate, 3 seeds</text>']
    for i, v in enumerate(d["local_by_seed"]):
        out.append(f'<rect x="200" y="{68 + 14 * i}" width="{X(v) - 200:.1f}" height="10" rx="3" class="b-bar"/>')
    hi = max(d["local_by_seed"], key=float)
    out += [f'<text x="{X(hi) + 9:.1f}" y="92" class="s-val">{min(d["local_by_seed"], key=float)} to {hi}</text>',
            '<path d="M200 116 H520" class="s-axis"/>',
            '<g class="s-ticks"><text x="200" y="136">0</text><text x="360" y="136">0.2</text><text x="520" y="136">0.4</text></g>',
            "</svg>"]
    return "\n".join(out)


def inject(page, name, body):
    pat = re.compile(rf"(<!-- {name}:start -->).*?(<!-- {name}:end -->)", re.S)
    assert pat.search(page), f"marker {name} missing"
    return pat.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(2), page)


def main():
    with open(os.path.join(SITE, "public", "data.json")) as f:
        data = json.load(f)
    path = os.path.join(SITE, "index.html")
    page = open(path).read()
    page = inject(page, "dominance-chart", dominance_chart(data["dominance"], 4, "dom-wide"))
    page = inject(page, "dominance-defs", '<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false"><defs>\n'
                  + dominance_chart.defs + "\n</defs></svg>")
    page = inject(page, "dominance-chart-2", dominance_chart(data["dominance"], 2, "dom-two"))
    page = inject(page, "dominance-table", dominance_table(data["dominance"]))
    page = inject(page, "diagnostics-table", diagnostics_table(data["diagnostics"]))
    page = inject(page, "strip", strip(data))
    page = inject(page, "deferral", deferral(data))
    with open(path, "w") as f:
        f.write(page)
    print("rendered dominance chart and table, diagnostics table, strip")


if __name__ == "__main__":
    main()
