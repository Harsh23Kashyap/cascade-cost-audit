"""AMENDMENT-1 analysis: the sealed analyze_extension.py, reading each block from the sealed run directory
when it is complete there and otherwise from the amendment run directory (highest complete attempt).
Output goes to results/extension-a1/analysis.json; the run record to results/extension-run.json."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import analyze_extension as AE  # noqa: E402
import run_extension as R  # noqa: E402
import run_extension_a1 as R1  # noqa: E402

_sealed_complete = R.complete_block


def complete_block(task, model, seed, n_rows):
    path = _sealed_complete(task, model, seed, n_rows)
    if path:
        return path
    if not os.path.isdir(R1.RAW):
        return None
    attempts = sorted((int(d.split("-")[1]) for d in os.listdir(R1.RAW) if d.startswith("attempt-")), reverse=True)
    for a in attempts:
        p = R1.block_path(task, model, seed, a)
        if os.path.exists(p) and sum(1 for line in open(p) if line.strip()) == n_rows:
            return p
    return None


def main():
    problems = R1.check_seals()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    R.complete_block = complete_block
    AE.OUT = os.path.join(R1.RUN_DIR, "analysis.json")
    AE.main()


if __name__ == "__main__":
    main()
