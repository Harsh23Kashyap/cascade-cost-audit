"""AMENDMENT-2 analysis: the sealed analyze_extension.py, reading each block from the first run directory
where it is complete, in the order results/extension, results/extension-a1, results/extension-a2
(highest complete attempt inside each). Output: results/extension-a2/analysis.json and results/extension-run.json."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import analyze_extension as AE  # noqa: E402
import analyze_extension_a1 as AA1  # noqa: E402
import run_extension as R  # noqa: E402
import run_extension_a2 as R2  # noqa: E402

_earlier = AA1.complete_block


def complete_block(task, model, seed, n_rows):
    path = _earlier(task, model, seed, n_rows)
    if path or not os.path.isdir(R2.RAW):
        return path
    attempts = sorted((int(d.split("-")[1]) for d in os.listdir(R2.RAW) if d.startswith("attempt-")), reverse=True)
    for a in attempts:
        p = R2.block_path(task, model, seed, a)
        if os.path.exists(p) and sum(1 for line in open(p) if line.strip()) == n_rows:
            return p
    return None


def main():
    problems = R2.check_seals()
    if problems:
        sys.exit("seal check failed: " + "; ".join(problems))
    R.complete_block = complete_block
    AE.OUT = os.path.join(R2.RUN_DIR, "analysis.json")
    AE.main()


if __name__ == "__main__":
    main()
