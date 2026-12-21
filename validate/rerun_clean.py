"""Clean rerun of the analysis and controls (AMENDMENT-4): a copy of the sealed inputs in a new directory,
a fresh venv built from environment/uv.lock with the uv cache off, the producer scripts run unchanged as
subprocesses (never imported), then outputs compared to the first run by the protocol's rules.
Writes results/rerun.json and refuses to overwrite it or the rerun directory."""
import glob
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RUN = os.path.join(PKG, "results", "rerun-1")
WS = os.path.join(RUN, "workspace")
TOL = 1e-9
EXCLUDED = {"seconds", "finished", "started", "sealed_at", "command", "launches", "receipts"}
COPY_TREES = ["src", "scripts", "tests", "environment", "validate"]
COPY_FILES = ["PROTOCOL.md", "AMENDMENT-1.md", "AMENDMENT-2.md", "AMENDMENT-3.md", "AMENDMENT-4.md"]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def env(extra=None):
    e = {"HOME": os.environ.get("HOME", "/tmp"), "PATH": "/usr/bin:/bin:/opt/homebrew/bin:" + os.path.expanduser("~/.local/bin"),
         "HF_HUB_OFFLINE": "1", "HF_DATASETS_OFFLINE": "1", "TOGETHER_NO_BANNER": "1",
         "HF_HOME": os.path.join(RUN, "hf-home"), "PYTHONDONTWRITEBYTECODE": "1", "UV_NO_CACHE": "1"}
    e.update(extra or {})
    return e


def run(cmd, cwd, log, extra=None):
    t = time.time()
    with open(os.path.join(RUN, "logs", log), "x") as f:
        p = subprocess.run(cmd, cwd=cwd, env=env(extra), stdout=f, stderr=subprocess.STDOUT)
    return {"cmd": " ".join(cmd), "cwd": os.path.relpath(cwd, PKG), "exit_code": p.returncode,
            "seconds": round(time.time() - t, 1), "log": f"results/rerun-1/logs/{log}"}


def copy_inputs():
    for d in COPY_TREES:
        shutil.copytree(os.path.join(PKG, d), os.path.join(WS, d), ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for f in COPY_FILES:
        shutil.copy2(os.path.join(PKG, f), os.path.join(WS, f))
    os.makedirs(os.path.join(WS, "private"))
    shutil.copy2(os.path.join(PKG, "private", "run_chain_5.sh"), os.path.join(WS, "private", "run_chain_5.sh"))
    res = os.path.join(WS, "results")
    os.makedirs(os.path.join(res, "logs"))
    for f in glob.glob(os.path.join(PKG, "results", "freeze*.json")):
        shutil.copy2(f, res)
    for f in glob.glob(os.path.join(PKG, "results", "logs", "extension-*.started")):
        shutil.copy2(f, os.path.join(res, "logs"))
    for d in ("extension-a1", "extension-a2", "extension-a3"):
        for sub in ("raw", "receipts"):
            src = os.path.join(PKG, "results", d, sub)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(res, d, sub))
        shutil.copy2(os.path.join(PKG, "results", d, "progress.jsonl"), os.path.join(res, d, "progress.jsonl"))


def flatten(x, prefix=""):
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            if k in EXCLUDED:
                continue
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
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
            if abs(x - y) > tol:
                out.append({"field": k, "first": x, "rerun": y, "abs_diff": abs(x - y)})
        elif x != y:
            out.append({"field": k, "first": x, "rerun": y})
    return out, len(a)


def main():
    if os.path.exists(os.path.join(PKG, "results", "rerun.json")) or os.path.exists(RUN):
        sys.exit("refusing to overwrite results/rerun.json or results/rerun-1/")
    os.makedirs(os.path.join(RUN, "logs"))
    copy_inputs()
    py = os.path.join(WS, ".venv", "bin", "python")
    steps = []
    steps.append(run(["uv", "sync", "--frozen", "--python", "3.12", "--no-cache"], os.path.join(WS, "environment"),
                     "uv-sync.log", {"UV_PROJECT_ENVIRONMENT": os.path.join(WS, ".venv")}))
    steps.append(run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], WS, "pytest.log"))
    steps.append(run([py, "scripts/run_baseline.py", "--part", "b1b2"], WS, "b1b2.log"))
    steps.append(run([py, "scripts/analyze_extension_a3.py", "--command", "clean rerun (AMENDMENT-4)"], WS, "analysis.log"))
    steps.append(run([py, "validate/validate_abc.py", "--out", "results/rerun-validation.json"], WS, "validator.log"))

    comparisons, differences, compared = [], [], []
    pairs = [("results/extension-a3/analysis.json", TOL), ("results/baseline/b1b2.json", TOL),
             ("results/extension-a3/server_check.json", 0.0)]
    for rel, tol in pairs:
        f, s = os.path.join(PKG, rel), os.path.join(WS, rel)
        if not os.path.exists(s):
            differences.append({"file": rel, "problem": "rerun output missing"})
            continue
        d, n = diff(json.load(open(f)), json.load(open(s)), tol)
        comparisons.append({"file": rel, "fields_compared": n, "tolerance": tol, "differences": len(d)})
        compared.append(rel)
        differences += [{"file": rel, **x} for x in d]
    vr = os.path.join(WS, "results", "rerun-validation.json")
    if os.path.exists(vr):
        v = json.load(open(vr))
        first_v = json.load(open(os.path.join(PKG, "results", "extension-validation.json")))
        same_rec = v["recomputed"]["primary_ci95"] == first_v["recomputed"]["primary_ci95"]
        comparisons.append({"file": "results/extension-validation.json (validator rerun)", "passed": v["passed"],
                            "primary_ci95_identical": same_rec})
        compared.append("results/extension-validation.json#/recomputed/primary_ci95")
        if not (v["passed"] and same_rec):
            differences.append({"file": "validator rerun", "passed": v["passed"], "primary_ci95_identical": same_rec})
    failed = [s for s in steps if s["exit_code"] != 0]
    differences += [{"step": s["cmd"], "exit_code": s["exit_code"]} for s in failed]
    receipts = {}
    for p in sorted(glob.glob(os.path.join(PKG, "results", "extension-a*", "receipts", "*.gz"))):
        receipts[os.path.relpath(p, PKG)] = json.loads(gzip.open(p).read()).get("returncode")
    record = {
        "label": "clean rerun",
        "scope": "analysis and controls; the 18 generation blocks were not regenerated (see not_rerun)",
        "environment": "fresh venv from environment/uv.lock (uv sync --frozen --no-cache, Python 3.12) in results/rerun-1/workspace; "
                       "HF offline, fresh HF_HOME, no bytecode, pytest cache off; inputs copied, producer scripts run unchanged as subprocesses",
        "commands": steps,
        "compared": compared,
        "comparisons": comparisons,
        "excluded_fields": sorted(EXCLUDED),
        "tolerances": {"results/extension-a3/analysis.json": TOL, "results/baseline/b1b2.json": TOL,
                       "results/extension-a3/server_check.json": 0.0,
                       "protocol": "analysis rerun from the same blocks: identical output, compared to 1e-9"},
        "matched": not differences,
        "differences": differences,
        "input_sha256": {os.path.relpath(p, PKG): sha256(p) for p in sorted(glob.glob(os.path.join(PKG, "results", "extension-a*", "raw", "attempt-*", "*.jsonl")))},
        "first_run_receipt_returncodes": receipts,
        "not_rerun": {
            "what": "clean rerun of all 18 tier-1 generation blocks (protocol tolerance: per-block answer agreement at least 0.98, primary interval endpoints within 0.05)",
            "why": "about 7 to 9 hours of shared-server time at the measured 1.4 to 6.4 s per call, and Llama 3 8B and Llama 3.1 8B must be pulled again (about 4.9 GB each) with 12 GiB free, under the 12 GB disk floor",
            "prior_descriptive_evidence": "results/extension-a3/server_check.json: two separate Gemma 2 9B processes gave identical text on 795 of 795 OVERRULING seed 12 rows",
        },
    }
    with open(os.path.join(PKG, "results", "rerun.json"), "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": record["matched"], "differences": len(differences), "steps": [s["exit_code"] for s in steps]}))


if __name__ == "__main__":
    main()
