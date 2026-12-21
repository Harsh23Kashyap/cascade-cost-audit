import numpy as np

from abc_audit import accounting as A, analysis, upstream

MODELS = list(analysis.TIER1_FULL)


def records(answers_by_seed, evals=3):
    out = []
    for seed, per_example in answers_by_seed.items():
        for i, triple in enumerate(per_example):
            for m, a in zip(MODELS, triple):
                out.append({"model": analysis.TIER1_FULL[m], "base_seed": seed, "id": f"x{i}", "answer": a,
                            "eval_count": evals, "correct": a == "1", "seconds": 0.1})
    return out


def test_deferral_matrix_and_variance():
    recs = records({1: [("1", "1", "1"), ("1", "0", "1"), ("", "", "")], 2: [("1", "1", "1"), ("1", "1", "1"), ("", "", "")]})
    ans, _ = analysis.arrays(recs, [1, 2], ["x0", "x1", "x2"])
    D = analysis.deferral_matrix(ans, [1, 2], 3)
    assert D.tolist() == [[0, 1, 1], [0, 0, 1]]
    assert analysis.run_variance(D) == (2 * 0.25) / 9


def test_equal_completions_give_tau_one():
    rows = A.read_released(upstream.released_csv("overruling"))
    recs = records({1: [("1", "1", "1")] * 5, 2: [("1", "1", "1")] * 5})
    _, comp = analysis.arrays(recs, [1, 2], [f"x{i}" for i in range(5)])
    tau = analysis.tau_draw(comp, rows, [1, 2], np.arange(5), np.random.default_rng(0), 5)
    assert tau == 1.0


def test_intervals_fall_back_to_conservative_variance_below_floor():
    rows = A.read_released(upstream.released_csv("overruling"))
    recs = records({s: [("1", "1", "1")] * 30 for s in (1, 2, 3)})
    res = analysis.intervals(rows, recs, [1, 2, 3], [f"x{i}" for i in range(30)], draws=200)
    assert res["variance_rule"].startswith("conservative")
    lo, hi = res["complete_ratio_ci95"]["3"]
    assert lo < res["complete_ratio_point"]["3"] < hi


def test_agreement_accuracy_splits_unanimous_rows():
    recs = records({1: [("1", "1", "1"), ("1", "0", "0"), ("0", "0", "0")]})
    for r in recs:
        r["label"] = "1"
    res = analysis.agreement_accuracy(recs, [1], ["x0", "x1", "x2"], draws=50)
    assert res["unanimous"]["accuracy"] == 0.5 and res["unanimous"]["rows"] == 2
    assert res["not_unanimous_majority"]["accuracy"] == 0.0
