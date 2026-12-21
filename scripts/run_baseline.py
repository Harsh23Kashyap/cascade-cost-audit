"""Baseline: released-output replay (B1), upstream EnsembleCascade on a no-network mock (B2),
and local tier-1 calls on the development slice (B3). Writes under results/baseline/ and never overwrites."""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))

from abc_audit import accounting as A, providers, tier1, upstream  # noqa: E402
from abc_audit.tier1 import integrity  # noqa: E402

OUT = os.path.join(PKG, "results", "baseline")


def b1_replay():
    rel = {t: A.read_released(upstream.released_csv(t)) for t in A.TASKS}
    table = A.replay_table(rel)
    head = rel["overruling"]
    return {"headline_ratio": A.released_ratio(head, "FrugalGPT", 3),
            "headline_costs": {"FrugalGPT 3-level": head["FrugalGPT 3-level"]["cost"], "CoE 3-level": head["CoE 3-level"]["cost"]},
            "released_ratio_range": [min(r["released_ratio"] for r in table), max(r["released_ratio"] for r in table)],
            "complete_ratio_range": [min(r["complete_ratio"] for r in table), max(r["complete_ratio"] for r in table)],
            "table": table,
            "csv_sha256": {t: integrity.sha256_file(upstream.released_csv(t)) for t in A.TASKS}}


def mock_run(patched):
    """Two tiers: the tier-1 trio, then Llama 3.1 70B. Tier 1 agrees on 6 of 10 prompts."""
    up = upstream.load()
    trio = providers.TIER1
    top = "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo"
    tokens = {trio[0]: 100, trio[1]: 200, trio[2]: 300, top: 1000}
    prompts = [f"case {i} {'agree' if i < 6 else 'split'}" for i in range(10)]

    def answer(model, user):
        if "agree" in user or model == top:
            return "Answer: 1"
        return "Answer: 1" if model == trio[0] else "Answer: 0"

    client = providers.MockClient(answer, tokens)
    provider = providers.make_provider(up, client, "")
    cls = up.coe.EnsembleCascade
    if patched:
        class Patched(cls):
            def _process_in_parallel(self, items, func):
                return super()._process_in_parallel(list(items), func)
        cls = Patched
    import datasets

    class Task:
        query_column, label_column = "q", "y"
        label_regex = r"Answer:\s*(\b[01]\b)"
        groundtruth_need_regex = False
        val_data = datasets.Dataset.from_dict({"q": prompts, "y": ["1"] * 10})
    cascade = cls(provider, Task(), [trio, top])
    acc, _, cost = cascade.inference_cascade(len_data=10)
    tier1_cost = sum(provider.calculate_cost(m, tokens[m]) for m in trio) * 10
    tier2_cost = provider.calculate_cost(top, tokens[top]) * 4
    return {"patched": patched, "reported_cost": cost, "accuracy": acc,
            "complete_cost": tier1_cost + tier2_cost, "tier1_cost": tier1_cost, "tier2_cost": tier2_cost,
            "calls": len(client.calls), "total_tokens": cascade.total_tokens}


def b2_mock():
    up = upstream.load()
    client = providers.MockClient(lambda m, u: "Answer: 1", {providers.TIER1[0]: 100})
    provider = providers.make_provider(up, client, "")
    base = up.base_cascade.CascadeMethod(provider, None, [providers.TIER1], 0.6)
    names, values = ["a", "b", "c"], [1, 2, 3]
    return {"upstream": mock_run(False), "patched": mock_run(True),
            "zip_vs_list": {"zip": base._process_in_parallel(zip(names, values), lambda x: x[1]),
                            "list": base._process_in_parallel(list(zip(names, values)), lambda x: x[1])}}


def b3_dev(model, tag, seeds, dev_n):
    blocks = []
    for task in ("overruling", "headlines"):
        for seed in seeds:
            name = tier1.output_name(task, model, seed).replace(".jsonl", f"__dev{dev_n}.jsonl")
            if tag:
                name = f"{tag.replace(':', '_')}__{name}"
            out = os.path.join(OUT, "dev", name)
            cmd = [sys.executable, os.path.join(HERE, "tier1_block.py"), "--task", task, "--model", model,
                   "--seed", str(seed), "--rows", "dev", "--dev-n", str(dev_n), "--out", out]
            if tag:
                cmd += ["--tag", tag]
            rec = integrity.run_with_receipt(cmd, os.path.join(OUT, "receipts", name + ".receipt.json.gz"),
                                             cwd=PKG, timeout=3600)
            blocks.append({"task": task, "seed": seed, "out": os.path.relpath(out, PKG),
                           "returncode": rec["returncode"], "seconds": rec["seconds"]})
    return {"model": model, "local_tag": tag or providers.LOCAL_TAGS[model], "dev_n": dev_n,
            "seeds": seeds, "ollama_digests": tier1.ollama_digests(), "blocks": blocks}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--part", choices=["b1b2", "b3"], required=True)
    p.add_argument("--dev-model", default="meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo")
    p.add_argument("--dev-tag")
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
    p.add_argument("--dev-n", type=int, default=40)
    a = p.parse_args(argv)
    if a.part == "b1b2":
        result = {"b1": b1_replay(), "b2": b2_mock()}
        path = os.path.join(OUT, "b1b2.json")
    else:
        result = b3_dev(a.dev_model, a.dev_tag, a.seeds, a.dev_n)
        path = os.path.join(OUT, f"b3-{(a.dev_tag or a.dev_model).split('/')[-1].replace(':', '_')}.json")
    with integrity.open_new(path) as f:
        json.dump(result, f, indent=1)
    print(json.dumps({k: v for k, v in result.items() if k != "b1"} if a.part == "b1b2" else result, indent=1)[:4000])


if __name__ == "__main__":
    main()
