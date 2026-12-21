import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import dominance_a5 as D  # noqa: E402


def test_gsm8k_two_level_is_dominated_by_its_own_tier2_model():
    rel = D.released()
    table, _ = D.dominance(rel)
    e = next(x for x in table if x["task"] == "gsm8k" and x["level"] == 2)
    assert abs(e["abc_cost"]["complete"] - 0.7893) < 1e-3
    names = [d["config"] for d in e["dominated_by"]["complete"]]
    assert "Meta-Llama-3.1-70B-Instruct-Turbo" in names
    assert not e["dominated"]["released"]


def test_threshold_gives_parity():
    rel = D.released()
    rows = rel["overruling"]
    for level in (2, 3):
        w = D.threshold(rows, "FrugalGPT", level)
        share_cost = (sum(rows[m]["cost"] for m in D.A.TIER1) + w * rows[D.A.TIER2_SINGLE]["cost"] if level == 2
                      else D.abc_cost(rows, 3, share=w))
        assert abs(share_cost - rows[f"FrugalGPT {level}-level"]["cost"]) < 1e-12


def test_bracket_matches_point_formula():
    rows = D.released()["overruling"]
    assert abs(D.abc_cost(rows, 3) - D.A.complete_cost(rows, 3)) < 1e-12
    assert abs(rows["FrugalGPT 3-level"]["cost"] / D.abc_cost(rows, 3, share=0.0) - 5.09) < 0.01
    assert abs(rows["FrugalGPT 3-level"]["cost"] / D.abc_cost(rows, 3, share=1.0) - 1.107) < 0.01


def test_tie_rule_is_order_based_and_skips_empty():
    assert D.vote(["a", "b", "a"], "order") == "a"
    assert D.vote(["a", "b", "c"], "order") == "a"
    assert D.vote(["", "b", "c"], "order") == "b"
    assert D.vote(["c", "b", "a"], "lexicographic") == "a"
    assert D.vote(["", "", "b"], "order") == ""
    assert D.vote([None, "", "x"], "order") == "x"
