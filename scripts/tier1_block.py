"""One block of local tier-1 calls: one task, one model, one seed, over the dev slice or the cohort."""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from abc_audit import data, providers, tier1  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--task", required=True, choices=["overruling", "headlines"])
    p.add_argument("--model", required=True, help="Together model name used by the paper")
    p.add_argument("--seed", required=True, type=int)
    p.add_argument("--rows", required=True, choices=["dev", "cohort"])
    p.add_argument("--dev-n", type=int, default=40)
    p.add_argument("--tag", help="override the local Ollama tag (development timing only)")
    p.add_argument("--out", required=True)
    p.add_argument("--progress")
    a = p.parse_args(argv)
    if data.verify_files():
        sys.exit(f"dataset sha256 mismatch: {data.verify_files()}")
    if a.tag:
        providers.LOCAL_TAGS[a.model] = a.tag
    rows = data.dev_slice(a.task, a.dev_n) if a.rows == "dev" else data.cohort(a.task)
    secs = tier1.run_rows(a.task, a.model, a.seed, rows, a.out, progress=a.progress)
    print(f"{a.task} {a.model} seed {a.seed}: {len(rows)} rows in {secs:.1f} s")


if __name__ == "__main__":
    main()
