"""Clean rerun of the AMENDMENT-6 comparison: a copy of the first-run and regenerated blocks in
results/rerun-a6/workspace, a fresh venv built from environment/uv.lock with the uv cache off, the test suite,
scripts/compare_a6.py run unchanged as a subprocess (never imported), then the second implementation
validate/validate_a6.py, and the outputs compared with the package's.
Tolerance (PROTOCOL.md: an analysis rerun from the same blocks gives identical output): 1e-9.
No model call is repeated here; the 18 regenerated blocks are themselves the clean rerun of the generation step.
Writes results/rerun-a6.json; results/rerun.json is the first rerun record and is not touched."""
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RUN = os.path.join(PKG, "results", "rerun-a6")
WS = os.path.join(RUN, "workspace")
OUT = os.path.join(PKG, "results", "rerun-a6.json")
TOL = 1e-9
EXCLUDED = {"seconds", "finished", "started", "command", "commands"}
COPY_TREES = ["src", "scripts", "tests", "environment", "validate"]
COPY_FILES = ["PROTOCOL.md"] + [f"AMENDMENT-{i}.md" for i in range(1, 7)]
OUTPUTS = ["results/regen-a6/analysis.json", "results/regen-a6/compare.json",
           "results/regen-a6/rerun-generation.json", "results/regen-a6/run-record.json"]
VREL = "results/regen-a6-validation.json"


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def env(extra=None):
    e = {"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin:/opt/homebrew/bin",
         "HF_HUB_OFFLINE": "1", "HF_DATASETS_OFFLINE": "1", "HF_HOME": os.path.join(RUN, "hf-home"),
         "PYTHONDONTWRITEBYTECODE": "1", "UV_NO_CACHE": "1"}
    e.update(extra or {})
    return e


def run(cmd, cwd, log, extra=None):
    t = time.time()
    with open(os.path.join(RUN, "logs", log), "x") as f:
        p = subprocess.run(cmd, cwd=cwd, env=env(extra), stdout=f, stderr=subprocess.STDOUT)
    return {"cmd": " ".join(cmd), "cwd": os.path.relpath(cwd, PKG), "exit_code": p.returncode,
            "seconds": round(time.time() - t, 1), "log": os.path.relpath(os.path.join(RUN, "logs", log), PKG)}


def copy_inputs():
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for d in COPY_TREES:
        shutil.copytree(os.path.join(PKG, d), os.path.join(WS, d), ignore=ignore)
    for f in COPY_FILES:
        shutil.copy2(os.path.join(PKG, f), os.path.join(WS, f))
    os.makedirs(os.path.join(WS, "private"))
    for f in ("run_chain_5.sh", "run_chain_6.sh"):
        shutil.copy2(os.path.join(PKG, "private", f), os.path.join(WS, "private", f))
    res = os.path.join(WS, "results")
    os.makedirs(os.path.join(res, "logs"))
    for f in glob.glob(os.path.join(PKG, "results", "freeze*.json")):
        shutil.copy2(f, res)
    for f in glob.glob(os.path.join(PKG, "results", "logs", "extension-*.started")) + [os.path.join(PKG, "results", "logs", "chain-6.log")]:
        shutil.copy2(f, os.path.join(res, "logs"))
    for d in ("extension-a1", "extension-a2", "extension-a3", "regen-a6"):
        for sub in ("raw", "receipts"):
            src = os.path.join(PKG, "results", d, sub)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(res, d, sub))  # copy2 keeps file times, which the validator checks
        shutil.copy2(os.path.join(PKG, "results", d, "progress.jsonl"), os.path.join(res, d, "progress.jsonl"))
    # the sealed first-run analysis the comparison reads; copied, not recomputed
    shutil.copy2(os.path.join(PKG, "results", "extension-a3", "analysis.json"), os.path.join(res, "extension-a3", "analysis.json"))


def flatten(x, prefix=""):
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            if k not in EXCLUDED:
                out.update(flatten(v, f"{prefix}/{k}"))
        return out
    if isinstance(x, list):
        out = {}
        for i, v in enumerate(x):
            out.update(flatten(v, f"{prefix}/{i}"))
        return out
    return {prefix: x}


def diff(first, second, tol):
    a, b = flatten(first), flatten(second)
    out = []
    for k in sorted(set(a) | set(b)):
        x, y = a.get(k, "<missing>"), b.get(k, "<missing>")
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)  # noqa: E731
        if num(x) and num(y):
            if abs(x - y) > tol:
                out.append({"field": k, "first": x, "rerun": y, "abs_diff": abs(x - y)})
        elif x != y:
            out.append({"field": k, "first": x, "rerun": y})
    return out, len(a)


def main():
    if os.path.exists(OUT) or os.path.exists(RUN):
        sys.exit("refusing to overwrite results/rerun-a6.json or results/rerun-a6/")
    os.makedirs(os.path.join(RUN, "logs"))
    copy_inputs()
    py = os.path.join(WS, ".venv", "bin", "python")
    steps = [run(["uv", "sync", "--frozen", "--python", "3.12", "--no-cache"], os.path.join(WS, "environment"),
                 "uv-sync.log", {"UV_PROJECT_ENVIRONMENT": os.path.join(WS, ".venv")})]
    steps.append(run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], WS, "pytest.log"))
    steps.append(run([py, "scripts/compare_a6.py", "--command", "clean rerun (AMENDMENT-6 comparison)"], WS, "compare.log"))
    steps.append(run([py, "validate/validate_a6.py", "--out", VREL], WS, "validator.log"))

    comparisons, differences, compared = [], [], []
    for rel in OUTPUTS:
        f, s = os.path.join(PKG, rel), os.path.join(WS, rel)
        if os.path.exists(s):
            d, n = diff(json.load(open(f)), json.load(open(s)), TOL)
            comparisons.append({"file": rel, "fields_compared": n, "tolerance": TOL, "differences": len(d)})
            compared.append(rel)
            differences += [{"file": rel, **x} for x in d]
        else:
            differences.append({"file": rel, "problem": "rerun output missing"})
    vs = os.path.join(WS, VREL)
    if os.path.exists(vs):
        first_v, v = json.load(open(os.path.join(PKG, VREL))), json.load(open(vs))
        d, n = diff(first_v["recomputed"], v["recomputed"], TOL)
        same_checks = [(i["name"], i["ok"]) for i in first_v["checks"]] == [(i["name"], i["ok"]) for i in v["checks"]]
        same_corr = [(t["name"], t["rejected"]) for t in first_v["corruption_tests"]] == [(t["name"], t["rejected"]) for t in v["corruption_tests"]]
        comparisons.append({"file": f"{VREL} (second implementation rerun)", "passed": v["passed"], "recomputed_fields": n,
                            "recomputed_differences": len(d), "checks_identical": same_checks, "corruption_results_identical": same_corr})
        compared.append(f"{VREL}#/recomputed")
        differences += [{"file": VREL, **x} for x in d]
        if not (v["passed"] and same_checks and same_corr):
            differences.append({"file": VREL, "passed": v["passed"], "checks_identical": same_checks,
                                "corruption_results_identical": same_corr})
    else:
        differences.append({"file": VREL, "problem": "rerun output missing"})
    differences += [{"step": st["cmd"], "exit_code": st["exit_code"]} for st in steps if st["exit_code"] != 0]
    venv = os.path.join(WS, ".venv")
    venv_mb = None
    if os.path.isdir(venv):
        venv_mb = round(sum(os.path.getsize(os.path.join(dp, x)) for dp, _, fs in os.walk(venv) for x in fs
                            if not os.path.islink(os.path.join(dp, x))) / 2 ** 20)
        shutil.rmtree(venv)
    record = {
        "label": "clean rerun",
        "scope": "AMENDMENT-6 comparison (per-block agreement, the sealed analysis on the regenerated blocks, the tolerance verdict) "
                 "and its second implementation; the model calls are not repeated, the 18 regenerated blocks are the generation rerun",
        "environment": "fresh venv from environment/uv.lock (uv sync --frozen --no-cache, Python 3.12) in results/rerun-a6/workspace; "
                       "HF offline, fresh HF_HOME, no bytecode, pytest cache off; inputs copied, producer run unchanged as a subprocess",
        "commands": steps,
        "compared": compared,
        "comparisons": comparisons,
        "excluded_fields": sorted(EXCLUDED),
        "tolerances": {**{rel: TOL for rel in OUTPUTS}, f"{VREL}#/recomputed": TOL,
                       "rule": "PROTOCOL.md Rerun tolerance: an analysis rerun from the same blocks gives identical output, compared to 1e-9"},
        "matched": not differences,
        "differences": differences,
        "input_sha256": {os.path.relpath(p, PKG): sha256(p) for p in
                         sorted(glob.glob(os.path.join(PKG, "results", "regen-a6", "raw", "attempt-*", "*.jsonl")))},
        "venv_deleted_after_run_mb": venv_mb,
        "first_rerun_record": "results/rerun.json (analysis and controls, AMENDMENT-4; unchanged)",
    }
    with open(OUT, "x") as fh:
        json.dump(record, fh, indent=1)
        fh.write("\n")
    print(json.dumps({"matched": record["matched"], "differences": len(differences), "steps": [st["exit_code"] for st in steps]}))


if __name__ == "__main__":
    main()
