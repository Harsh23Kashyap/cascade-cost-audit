"""Second implementation of the AMENDMENT-6 comparison (results/regen-a6/compare.json).

Reads the 18 first-run blocks, the 18 regenerated blocks, their receipts and progress events, the released
CSVs, PROTOCOL.md "Rerun tolerance" and the first-run analysis. Imports nothing from src/ or scripts/; readers
and the complete-accounting recomputation come from validate/validate_abc.py, the tie rules from
validate/validate_a5.py. Recomputes per-block agreement, the regenerated analysis, every endpoint difference
and the tolerance verdict, checks that the regenerated blocks are new generations (per-row timings, receipts,
model digests, file times), then plants corruptions and requires each to be rejected."""
import argparse
import copy
import datetime
import gzip
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate_abc as V  # noqa: E402  (earlier second implementation, not producer code)
import validate_a5 as V5  # noqa: E402

PKG = V.PKG
REGEN = "results/regen-a6"
FIRST_ANALYSIS = "results/extension-a3/analysis.json"
FIRST_PROGRESS = ["results/extension-a1/progress.jsonl", "results/extension-a2/progress.jsonl", "results/extension-a3/progress.jsonl"]
CHAIN_LOG = "results/logs/chain-6.log"
SEALS = ["results/freeze.json"] + [f"results/freeze-amendment-{i}.json" for i in range(1, 7)]
FULL = {"Meta-Llama-3-8B-Instruct-Lite": "meta-llama/Meta-Llama-3-8B-Instruct-Lite",
        "Meta-Llama-3.1-8B-Instruct-Turbo": "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
        "gemma-2-9b-it": "google/gemma-2-9b-it"}
NUM_CTX = 8192
SERVER = "http://127.0.0.1:11434"
EXACT = 1e-12
MIN_TIMING_CHANGED = 0.9  # share of rows whose wall time differs from the first run's


def protocol_tolerances():
    """The two numbers in PROTOCOL.md 'Rerun tolerance', read as text."""
    text = open(os.path.join(PKG, "PROTOCOL.md")).read()
    sec = text.split("## Rerun tolerance", 1)[1].split("\n## ", 1)[0]
    line = next(x for x in sec.splitlines() if "18 blocks" in x)
    agree = float(re.search(r"at least (0\.\d+) per block", line).group(1))
    endpoint = float(re.search(r"endpoints within (0\.\d+)", line).group(1))
    return {"answer_agree_min_per_block": agree, "primary_endpoint_abs": endpoint}


def find_regen(task, model, seed, n):
    """Highest attempt under results/regen-a6/raw holding one line per cohort row."""
    raw = os.path.join(PKG, REGEN, "raw")
    for a in sorted((x for x in os.listdir(raw) if x.startswith("attempt-")), key=lambda x: -int(x.split("-")[1])):
        p = os.path.join(raw, a, V.block_name(task, model, seed))
        if os.path.exists(p) and sum(1 for line in open(p) if line.strip()) == n:
            return os.path.relpath(p, PKG)
    return None


def read_jsonl(rel):
    return [json.loads(line) for line in open(os.path.join(PKG, rel)) if line.strip()]


def chain_window():
    stamps = re.findall(r"^(\S+) ", open(os.path.join(PKG, CHAIN_LOG)).read(), re.M)
    t = [datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z").timestamp() for s in stamps]
    return min(t), max(t)


def load_state():
    cohort_rows, n_all = V.cohort()
    keys = [(t, m, s) for t in V.TASKS for m in V.TIER1 for s in V.SEEDS]
    first_paths = {k: V.find_block(k[0], k[1], k[2], V.TASKS[k[0]]) for k in keys}
    regen_paths = {k: find_regen(k[0], k[1], k[2], V.TASKS[k[0]]) for k in keys}
    first = {t: {(m, s): read_jsonl(first_paths[(t, m, s)]) for m in V.TIER1 for s in V.SEEDS} for t in V.TASKS}
    regen = {t: {(m, s): read_jsonl(regen_paths[(t, m, s)]) if regen_paths[(t, m, s)] else [] for m in V.TIER1 for s in V.SEEDS}
             for t in V.TASKS}
    receipts = {}
    for k, p in regen_paths.items():
        if p:
            name = f"{p.split('/')[-2]}__{os.path.basename(p)}.receipt.json.gz"
            path = os.path.join(PKG, REGEN, "receipts", name)
            receipts[k] = json.load(gzip.open(path)) if os.path.exists(path) else None
    first_digests = {}
    for rel in FIRST_PROGRESS:
        for e in read_jsonl(rel):
            if e.get("event") == "start":
                first_digests.setdefault(e["tag"], set()).add(e["digest"])
    mtimes = {k: os.path.getmtime(os.path.join(PKG, p)) for k, p in regen_paths.items() if p}
    return {
        "cohort": cohort_rows, "n_all": n_all, "keys": keys, "first_paths": first_paths, "regen_paths": regen_paths,
        "first": first, "regen": regen, "receipts": receipts, "first_digests": first_digests, "mtimes": mtimes,
        "progress": read_jsonl(f"{REGEN}/progress.jsonl"),
        "compare": json.load(open(os.path.join(PKG, REGEN, "compare.json"))),
        "analysis": json.load(open(os.path.join(PKG, REGEN, "analysis.json"))),
        "rerun_generation": json.load(open(os.path.join(PKG, REGEN, "rerun-generation.json"))),
        "run_record": json.load(open(os.path.join(PKG, REGEN, "run-record.json"))),
        "first_analysis": json.load(open(os.path.join(PKG, FIRST_ANALYSIS))),
        "released": {t: V.released(t) for t in V.TASKS},
        "protocol": protocol_tolerances(),
        "window": chain_window(),
    }


def agreement(a_rows, b_rows):
    a = {r["id"]: r for r in a_rows}
    b = {r["id"]: r for r in b_rows}
    ids = [i for i in a if i in b]
    n = max(len(ids), 1)
    share = lambda f: sum(a[i].get(f) == b[i].get(f) for i in ids) / n  # noqa: E731
    strip = lambda r: {k: v for k, v in r.items() if k != "seconds"}  # noqa: E731
    return {"rows": len(ids), "rows_first": len(a), "rows_regenerated": len(b),
            "answer_agree": share("answer"), "content_identical": share("content"),
            "eval_count_equal": share("eval_count"), "correct_agree": share("correct"),
            "prompt_sha256_equal": share("prompt_sha256"), "call_seed_equal": share("seed"),
            "rows_equal_except_seconds": sum(strip(a[i]) == strip(b[i]) for i in ids),
            "rows_timing_changed": sum(a[i].get("seconds") != b[i].get("seconds") for i in ids)}


def block_section(ch, st):
    cmp_blocks = {}
    for b in st["compare"]["blocks"]:
        short = b["model"].split("/")[-1]
        cmp_blocks[(b["task"], short, b["seed"])] = b
    ch.add("compare.json lists 18 blocks, one per task, model and seed", len(st["compare"]["blocks"]) == 18 and len(cmp_blocks) == 18,
           len(st["compare"]["blocks"]))
    per_block = {}
    for k in st["keys"]:
        t, m, s = k
        tag = f"{t} {m} seed {s}"
        rp, fp = st["regen_paths"][k], st["first_paths"][k]
        rep = cmp_blocks.get(k, {})
        ch.add(f"{tag}: regenerated block found under {REGEN}", rp is not None and rp.startswith(REGEN + "/raw/"), rp)
        ch.add(f"{tag}: compare.json regenerated path", rep.get("regenerated") == rp, f"found {rp} reported {rep.get('regenerated')}")
        ch.add(f"{tag}: compare.json first-run path (AMENDMENT-3 lookup)", rep.get("first") == fp, f"found {fp} reported {rep.get('first')}")
        ch.add(f"{tag}: first and regenerated are different files", fp != rp, "")
        got = agreement(st["first"][t][(m, s)], st["regen"][t][(m, s)])
        per_block[tag] = got
        for f in ("rows", "rows_first", "rows_regenerated"):
            ch.add(f"{tag}: {f}", rep.get(f) == got[f], f"recomputed {got[f]} reported {rep.get(f)}")
        for f in ("answer_agree", "content_identical", "eval_count_equal", "correct_agree"):
            ch.close(f"{tag}: {f}", got[f], rep.get(f), EXACT)
        ch.add(f"{tag}: same prompt sha256 per row as the first run", got["prompt_sha256_equal"] == 1.0, got["prompt_sha256_equal"])
        ch.add(f"{tag}: same per-call seed per row as the first run", got["call_seed_equal"] == 1.0, got["call_seed_equal"])
        # new generation, not a copy: wall time per row, the receipt and the file time
        n = max(got["rows"], 1)
        ch.add(f"{tag}: per-row wall time differs from the first run on at least {MIN_TIMING_CHANGED:.0%} of rows",
               got["rows_timing_changed"] / n >= MIN_TIMING_CHANGED, f"{got['rows_timing_changed']} of {got['rows']}")
        rc = st["receipts"].get(k)
        rows = st["regen"][t][(m, s)]
        ok_rc = rc is not None and rc.get("returncode") == 0 and not rc.get("timed_out")
        ch.add(f"{tag}: receipt exists, exit 0, not timed out", ok_rc, "" if rc else "no receipt")
        if rc:
            cmd = rc.get("cmd", [])
            arg = lambda name: cmd[cmd.index(name) + 1] if name in cmd and cmd.index(name) + 1 < len(cmd) else None  # noqa: E731
            ch.add(f"{tag}: receipt command names this task, model, seed and output",
                   arg("--task") == t and arg("--model") == FULL[m] and arg("--seed") == str(s)
                   and (arg("--out") or "").endswith(rp or "\0") and os.path.basename(cmd[1] if len(cmd) > 1 else "") == "tier1_block_a3.py",
                   " ".join(str(x) for x in cmd[1:12]))
            ssum = sum(r["seconds"] for r in rows)
            mt = re.search(r"(\d+) rows in ([\d.]+) s", rc.get("stdout", ""))
            ch.add(f"{tag}: receipt stdout row count and seconds match the block",
                   bool(mt) and int(mt.group(1)) == len(rows) and abs(float(mt.group(2)) - ssum) <= 1.0,
                   f"stdout {mt.groups() if mt else None} rows {len(rows)} sum {ssum:.1f}")
            ch.add(f"{tag}: summed row seconds between 0.9 and 1.0 of the receipt's wall time",
                   0.9 * rc["seconds"] <= ssum <= rc["seconds"], f"{ssum:.1f} of {rc['seconds']:.1f}")
            ev = [e for e in st["progress"] if e.get("event") == "block" and e.get("task") == t and e.get("model") == FULL[m]
                  and e.get("seed") == s and e.get("returncode") == 0]
            ch.add(f"{tag}: progress block event with exit 0 and the receipt's seconds",
                   any(abs(e["seconds"] - rc["seconds"]) < 1e-6 for e in ev), len(ev))
        lo, hi = st["window"]
        mt_ = st["mtimes"].get(k)
        ch.add(f"{tag}: file written inside the chain-6 window", mt_ is not None and lo <= mt_ <= hi + 60, mt_)
        tags = {r.get("tag") for r in rows}
        starts = [e for e in st["progress"] if e.get("event") == "start" and e.get("model") == FULL[m]]
        ch.add(f"{tag}: rows carry one model tag, the one its start event loaded",
               len(tags) == 1 and bool(starts) and all(e["tag"] in tags for e in starts), sorted(map(str, tags)))
    return per_block


def model_section(ch, st):
    for m in V.TIER1:
        starts = [e for e in st["progress"] if e.get("event") == "start" and e.get("model") == FULL[m] and e.get("blocks_to_run")]
        ch.add(f"{m}: a start event that ran blocks", bool(starts), len(starts))
        for e in starts:
            want = st["first_digests"].get(e["tag"], set())
            ch.add(f"{m} attempt {e['attempt']}: digest equals the first run's (read from first-run progress)",
                   len(want) == 1 and e["digest"] in want, f"{e['digest'][:12]} vs {sorted(x[:12] for x in want)}")
            ch.add(f"{m} attempt {e['attempt']}: context_length and num_ctx {NUM_CTX}",
                   e.get("context_length") == NUM_CTX and e.get("num_ctx") == NUM_CTX, f"{e.get('context_length')} {e.get('num_ctx')}")
            ch.add(f"{m} attempt {e['attempt']}: shared server and the fresh venv",
                   e.get("server") == SERVER and str(e.get("python", "")).endswith(".venv-regen/bin/python"), f"{e.get('server')} {e.get('python')}")


def analysis_section(ch, st, rec, rec_first):
    rep, first = st["analysis"], st["first_analysis"]
    for task in V.TASKS:
        r, a, f0 = rec[task], rep["tasks"][task], rec_first[task]
        for key, sm in r["single_models"].items():
            got = a["single_models"].get(key, {})
            for f in ("n", "correct", "empty", "truncated", "eval_tokens"):
                ch.add(f"regenerated {task} {key}: {f}", got.get(f) == sm[f], f"recomputed {sm[f]} reported {got.get(f)}")
        fr = a["FrugalGPT"]
        ch.add(f"regenerated {task}: discordant rows", fr["discordant_examples"] == r["discordant_examples"],
               f"recomputed {r['discordant_examples']} reported {fr['discordant_examples']}")
        for j, s in enumerate(V.SEEDS):
            ch.close(f"regenerated {task}: deferral rate seed {s}", r["local_deferral_rate_by_seed"][j], fr["local_deferral_rate_by_seed"][j], EXACT)
            ch.close(f"compare.json {task}: regenerated deferral rate seed {s}", r["local_deferral_rate_by_seed"][j],
                     st["compare"]["deferral_rate_by_seed"][task]["regenerated"][j], EXACT)
            ch.close(f"compare.json {task}: first deferral rate seed {s}", f0["local_deferral_rate_by_seed"][j],
                     st["compare"]["deferral_rate_by_seed"][task]["first"][j], EXACT)
        ch.close(f"regenerated {task}: released deferral share w", r["released_deferral_share"], fr["released_deferral_share"], EXACT)
        for bl in V.BASELINES:
            c, g = r["comparisons"][bl], a[bl]
            for lvl in ("2", "3"):
                ch.close(f"regenerated {task} {bl} {lvl}-level: released ratio", c["released_ratio"][lvl], g["released_ratio"][lvl], 1e-9)
                ch.close(f"regenerated {task} {bl} {lvl}-level: complete point", c["complete_ratio_point"][lvl], g["complete_ratio_point"][lvl], 1e-9)
                for e in range(2):
                    ch.close(f"regenerated {task} {bl} {lvl}-level: token band end {e}", c["token_band_30pct"][lvl][e], g["token_band_30pct"][lvl][e], 1e-9)
                lo, hi = g["complete_ratio_ci95"][lvl]
                tol = V.interval_tol(lo, hi, g["complete_ratio_point"][lvl])
                for e in range(2):
                    ch.close(f"regenerated {task} {bl} {lvl}-level: 95% interval end {e} (separate Monte Carlo)",
                             c["complete_ratio_ci95"][lvl][e], g["complete_ratio_ci95"][lvl][e], tol)
                    ch.close(f"second implementation {task} {bl} {lvl}-level: interval end {e} same on first and regenerated blocks",
                             c["complete_ratio_ci95"][lvl][e], f0["comparisons"][bl]["complete_ratio_ci95"][lvl][e], 0.05)
        ag = a["agreement_accuracy"]
        for f in ("calls", "rows"):
            ch.add(f"regenerated {task}: unanimous {f}", ag["unanimous"][f] == r["unanimous"][f], f"{r['unanimous'][f]} vs {ag['unanimous'][f]}")
            ch.add(f"regenerated {task}: not unanimous {f}", ag["not_unanimous_majority"][f] == r["not_unanimous"][f],
                   f"{r['not_unanimous'][f]} vs {ag['not_unanimous_majority'][f]}")
        ch.close(f"regenerated {task}: unanimous accuracy", r["unanimous"]["accuracy"], ag["unanimous"]["accuracy"], EXACT)
        nu = ag["not_unanimous_majority"]["accuracy"]
        ch.add(f"regenerated {task}: not unanimous majority accuracy within tie-break bounds",
               r["not_unanimous"]["accuracy_low"] - EXACT <= nu <= r["not_unanimous"]["accuracy_high"] + EXACT,
               f"bounds [{r['not_unanimous']['accuracy_low']}, {r['not_unanimous']['accuracy_high']}] reported {nu}")
    ch.add("analysis.json lists the regenerated blocks the validator found",
           rep.get("blocks") == [st["regen_paths"][k] for k in st["keys"]], "")
    pr = rep["primary"]
    ch.close("regenerated primary point equals the sealed first-run point", pr["point"], first["primary"]["point"], 1e-9)
    ch.close("regenerated primary point, second implementation", rec["overruling"]["comparisons"]["FrugalGPT"]["complete_ratio_point"]["3"], pr["point"], 1e-9)


def endpoint_section(ch, st, rec, rec_first):
    cmp_, rep, first, tol = st["compare"], st["analysis"], st["first_analysis"], st["protocol"]
    ch.add("compare.json tolerances equal PROTOCOL.md 'Rerun tolerance'", cmp_["tolerances"] == tol, f"{cmp_['tolerances']} vs {tol}")
    ch.add("compare.json primary_first equals the first-run analysis interval", cmp_["primary_first"] == first["primary"]["ci95"], "")
    ch.add("compare.json primary_regenerated equals the regenerated analysis interval", cmp_["primary_regenerated"] == rep["primary"]["ci95"], "")
    diff = [abs(a - b) for a, b in zip(cmp_["primary_regenerated"], cmp_["primary_first"])]
    for e in range(2):
        ch.close(f"primary abs difference end {e}", diff[e], cmp_["primary_abs_diff"][e], EXACT)
    seen = set()
    for d in cmp_["all_endpoint_diffs"]:
        t, b, lvl = d["task"], d["baseline"], d["level"]
        seen.add((t, b, lvl))
        ch.add(f"endpoint {t} {b} {lvl}: first equals first-run analysis", d["first"] == first["tasks"][t][b]["complete_ratio_ci95"][lvl], "")
        ch.add(f"endpoint {t} {b} {lvl}: regenerated equals regenerated analysis", d["regenerated"] == rep["tasks"][t][b]["complete_ratio_ci95"][lvl], "")
        for e in range(2):
            ch.close(f"endpoint {t} {b} {lvl}: abs difference end {e}", abs(d["regenerated"][e] - d["first"][e]), d["abs_diff"][e], EXACT)
    ch.add("all 16 comparisons have endpoint differences", seen == {(t, b, l) for t in V.TASKS for b in V.BASELINES for l in ("2", "3")}, len(seen))
    # verdict recomputed from the recomputed agreement and the reported intervals, and separately from the second implementation
    agree = [b["answer_agree"] for b in st["_per_block"].values()]
    agree_ok = all(x >= tol["answer_agree_min_per_block"] for x in agree)
    endpoint_ok = max(diff) <= tol["primary_endpoint_abs"]
    mine = rec["overruling"]["comparisons"]["FrugalGPT"]["complete_ratio_ci95"]["3"]
    mine0 = rec_first["overruling"]["comparisons"]["FrugalGPT"]["complete_ratio_ci95"]["3"]
    own_ok = max(abs(a - b) for a, b in zip(mine, mine0)) <= tol["primary_endpoint_abs"]
    ch.add("answer_agreement_ok recomputed", cmp_["answer_agreement_ok"] is agree_ok, f"min agreement {min(agree)}")
    ch.add("primary_endpoint_ok recomputed", cmp_["primary_endpoint_ok"] is endpoint_ok, f"max diff {max(diff)}")
    ch.add("matched recomputed", cmp_["matched"] is (agree_ok and endpoint_ok), "")
    ch.add("second implementation primary endpoints move by at most the tolerance", own_ok, f"{mine} vs {mine0}")
    rg = st["rerun_generation"]
    ch.add("rerun-generation.json matched and differences agree with compare.json",
           rg["matched"] is cmp_["matched"] and (rg["differences"] == []) is cmp_["matched"] and rg["tolerances"] == tol, "")
    rr = st["run_record"]
    ch.add("run-record.json: exit 0, 18 receipts, every regenerated block listed",
           rr["exit_code"] == 0 and rr["receipts"] == 18 and all(st["regen_paths"][k] in rr["outputs"] for k in st["keys"]), "")
    return {"answer_agree_min": min(agree), "primary_abs_diff": diff, "matched": agree_ok and endpoint_ok,
            "second_implementation_primary_regenerated": mine, "second_implementation_primary_first": mine0}


def run_all(st, pre, cache):
    ch = V.Checks()
    for name, ok, detail in pre:
        ch.add(name, ok, detail)
    V.block_checks(ch, st["regen"], st["cohort"], [st["regen_paths"][k] for k in st["keys"]])
    st["_per_block"] = block_section(ch, st)
    model_section(ch, st)
    verdict = None
    try:
        key = id(st["regen"])
        if key not in cache:
            cache[key] = V.analyse(st["regen"], st["released"], st["cohort"], V.STREAM)
        rec = cache[key]
        analysis_section(ch, st, rec, cache["first"])
        verdict = endpoint_section(ch, st, rec, cache["first"])
        ties = V5.tie_counts(st["regen"], st["cohort"], rules=("order", "lexicographic"))
        ch.add("deterministic tie rule on regenerated blocks: HEADLINES 295, OVERRULING 262 (AMENDMENT-5 values)",
               ties["headlines"]["order"] == 295 and ties["overruling"]["order"] == 262, ties)
    except Exception as exc:  # a corruption that breaks recomputation is a rejection
        ch.add("recomputation ran", False, repr(exc))
        rec = None
    return ch, rec, verdict


def corruptions(st):
    g = ("gemma-2-9b-it", 13)
    l3 = ("Meta-Llama-3-8B-Instruct-Lite", 12)
    out = []

    def mod(fn):
        s = dict(st)
        for k in ("regen", "compare", "analysis", "progress", "receipts", "run_record", "regen_paths", "mtimes"):
            s[k] = copy.deepcopy(st[k])
        fn(s)
        return s

    def keep_blocks(fn):
        """Corrupt a report only; the regenerated blocks object stays the same so the cached recomputation is reused."""
        s = mod(fn)
        s["regen"] = st["regen"]
        return s

    def swap(s):
        rows = s["regen"]["overruling"][g]
        rows[10], rows[11] = rows[11], rows[10]
    out.append(("reorder: swap two rows in one regenerated block", mod(swap)))

    def swap_paths(s):
        b = s["compare"]["blocks"]
        b[0]["regenerated"], b[1]["regenerated"] = b[1]["regenerated"], b[0]["regenerated"]
    out.append(("reorder: swap the regenerated paths of two blocks in compare.json", keep_blocks(swap_paths)))

    def tokens(s):
        s["regen"]["headlines"][l3][7]["eval_count"] += 3
    out.append(("score change: add 3 completion tokens to one regenerated row", mod(tokens)))

    def answer(s):
        r = s["regen"]["overruling"][("Meta-Llama-3.1-8B-Instruct-Turbo", 11)][30]
        new = "0" if r["answer"] == "1" else "1"
        r["content"], r["answer"] = f"Answer: {new}", new
        r["correct"] = V.same(new, r["label"])
    out.append(("score change: one regenerated answer changed consistently with its content and correct flag", mod(answer)))

    def prim(s):
        s["compare"]["primary_regenerated"][0] += 0.01
    out.append(("score change: compare.json regenerated primary lower end +0.01", keep_blocks(prim)))

    def agree_rep(s):
        s["compare"]["blocks"][5]["answer_agree"] = 0.97
    out.append(("score change: compare.json answer agreement of one block set to 0.97", keep_blocks(agree_rep)))

    def point(s):
        s["analysis"]["tasks"]["headlines"]["AutoMix_P"]["complete_ratio_point"]["2"] *= 1.001
    out.append(("score change: regenerated analysis complete point x 1.001", keep_blocks(point)))

    def member(s):
        s["regen"]["overruling"][("gemma-2-9b-it", 11)][0]["id"] = "ovr-test-999999"
    out.append(("membership change: replace one cohort id in a regenerated block", mod(member)))

    def drop(s):
        del s["regen"]["headlines"][("gemma-2-9b-it", 11)][-1]
    out.append(("membership change: drop the last row of one regenerated block", mod(drop)))

    def copied(s):
        k = ("headlines", "Meta-Llama-3.1-8B-Instruct-Turbo", 13)
        s["regen"]["headlines"][k[1:]] = copy.deepcopy(st["first"]["headlines"][k[1:]])
    out.append(("membership change: a first-run block copied in place of its regenerated block", mod(copied)))

    def record(s):
        s["run_record"]["outputs"] = s["run_record"]["outputs"][:-1]
    out.append(("membership change: run-record.json drops one regenerated block", keep_blocks(record)))

    def label(s):
        r = s["regen"]["overruling"][g][20]
        r["label"] = "0" if r["label"] == "1" else "1"
        r["correct"] = r["answer"] != "" and V.same(r["answer"], r["label"])
    out.append(("label flip: flip one regenerated label and its correct flag consistently", mod(label)))

    def matched(s):
        s["compare"]["answer_agreement_ok"] = False
        s["compare"]["matched"] = False
    out.append(("label flip: compare.json agreement and matched flags set to false", keep_blocks(matched)))

    def digest(s):
        e = next(x for x in s["progress"] if x.get("event") == "start" and x.get("blocks_to_run"))
        e["digest"] = "0" * 64
    out.append(("label flip: model digest in a start event changed", keep_blocks(digest)))

    def tol(s):
        s["compare"]["tolerances"]["answer_agree_min_per_block"] = 0.9
    out.append(("label flip: compare.json agreement tolerance loosened to 0.9", keep_blocks(tol)))

    def seedswap(s):
        s["regen"]["headlines"][("gemma-2-9b-it", 13)] = copy.deepcopy(s["regen"]["headlines"][("gemma-2-9b-it", 12)])
    out.append(("seed swap: seed 12 block under the seed 13 name", mod(seedswap)))

    def receipt(s):
        s["receipts"][("overruling", "gemma-2-9b-it", 12)]["returncode"] = 1
    out.append(("receipt: one block receipt exit code set to 1", keep_blocks(receipt)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/regen-a6-validation.json")
    a = ap.parse_args(argv)
    out_path = os.path.join(PKG, a.out)
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {a.out}")
    sys.path.insert(0, os.path.join(V.ROOT, "toolkit"))
    from prt import integrity

    st = load_state()
    pre = []
    for s in SEALS:
        bad = integrity.check_seal(PKG, s)
        pre.append((f"seal intact {s}", not bad, bad[:3]))
    pins = V.pinned_hashes("src/abc_audit/upstream.py", [f"results/single_models_{t}.csv" for t in V.TASKS])
    for n, d in pins.items():
        got = V.sha256(os.path.join(V.UPSTREAM, n))
        pre.append((f"released csv sha256 {n}", got == d, got[:16]))
    pins = V.pinned_hashes("src/abc_audit/data.py", ["overruling.csv", "headlines-test.parquet"])
    for n, d in pins.items():
        got = V.sha256(os.path.join(V.DATA, n))
        pre.append((f"dataset sha256 {n}", got == d, got[:16]))
    pre.append(("OVERRULING source rows 2,400 and test split 960", st["n_all"] == 2400 and len(st["cohort"]["overruling"]) == 960, st["n_all"]))
    pre.append(("PROTOCOL.md tolerances read as 0.98 and 0.05", st["protocol"] == {"answer_agree_min_per_block": 0.98, "primary_endpoint_abs": 0.05},
                st["protocol"]))
    # the first-run blocks pass the same block checks (they are the reference)
    ref = V.Checks()
    V.block_checks(ref, st["first"], st["cohort"], [st["first_paths"][k] for k in st["keys"]])
    pre.append(("first-run blocks pass the block checks", ref.passed, [i["name"] for i in ref.items if not i["ok"]][:3]))

    cache = {"first": V.analyse(st["first"], st["released"], st["cohort"], V.STREAM)}
    ch, rec, verdict = run_all(st, pre, cache)
    per_block = st["_per_block"]
    tests = []
    for name, s in corruptions(st):
        cch, _, _ = run_all(s, pre, cache)
        failed = [i["name"] for i in cch.items if not i["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    inputs = {}
    for k in st["keys"]:
        for p in (st["first_paths"][k], st["regen_paths"][k]):
            inputs[p] = V.sha256(os.path.join(PKG, p))
    for p in (f"{REGEN}/compare.json", f"{REGEN}/analysis.json", f"{REGEN}/rerun-generation.json", f"{REGEN}/run-record.json",
              f"{REGEN}/progress.jsonl", FIRST_ANALYSIS, "PROTOCOL.md", CHAIN_LOG):
        inputs[p] = V.sha256(os.path.join(PKG, p))
    totals = {f: sum(b[f] for b in per_block.values()) for f in ("rows", "rows_equal_except_seconds", "rows_timing_changed")}
    totals["answer_equal"] = sum(round(b["answer_agree"] * b["rows"]) for b in per_block.values())
    totals["content_equal"] = sum(round(b["content_identical"] * b["rows"]) for b in per_block.values())
    record = {
        "validator": "validate/validate_a6.py",
        "label": "second implementation of the AMENDMENT-6 comparison",
        "amendment": "AMENDMENT-6.md",
        "inputs": inputs,
        "passed": ch.passed and all(t["rejected"] for t in tests),
        "n_checks": len(ch.items), "n_checks_ok": sum(i["ok"] for i in ch.items),
        "checks": ch.items,
        "corruption_tests": tests,
        "recomputed": {
            "tolerances_from_protocol": st["protocol"],
            "per_block": per_block,
            "totals": totals,
            "verdict": verdict,
            "deferral_rate_by_seed": {t: rec[t]["local_deferral_rate_by_seed"] for t in V.TASKS} if rec else None,
            "primary_point": rec["overruling"]["comparisons"]["FrugalGPT"]["complete_ratio_point"]["3"] if rec else None,
            "resampling_stream": V.STREAM, "draws": V.DRAWS,
        },
    }
    with integrity.open_new(out_path) as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": record["passed"], "checks": f"{record['n_checks_ok']}/{record['n_checks']}",
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)}/{len(tests)}", "totals": totals,
                      "verdict": verdict}))


if __name__ == "__main__":
    main()
