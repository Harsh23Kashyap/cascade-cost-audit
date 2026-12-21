import pytest

from abc_audit import accounting as A, upstream


@pytest.fixture(scope="module")
def rel():
    return {t: A.read_released(upstream.released_csv(t)) for t in A.TASKS}


def test_headline_replay(rel):
    assert round(A.released_ratio(rel["overruling"], "FrugalGPT", 3), 2) == 25.86


def test_complete_accounting_points(rel):
    assert A.complete_cost(rel["gsm8k"], 2) == pytest.approx(0.0742228 + 0.14566392 + 0.2563707 + 0.3129808, rel=1e-9)
    assert A.complete_ratio(rel["overruling"], "FrugalGPT", 3) == pytest.approx(2.762, abs=1e-3)
    table = A.replay_table(rel)
    assert len(table) == 32
    assert min(r["complete_ratio"] for r in table) == pytest.approx(0.299, abs=1e-3)
    assert max(r["complete_ratio"] for r in table) == pytest.approx(6.324, abs=1e-3)


def test_neutral_parameters_and_monotonicity(rel):
    r = rel["headlines"]
    assert A.complete_cost(r, 3, tau1=1, tau2=1, delta=0) == A.complete_cost(r, 3)
    assert A.complete_cost(r, 3, delta=0.05) > A.complete_cost(r, 3)
    assert A.complete_cost(r, 2, tau1=0.7) < A.complete_cost(r, 2) < A.complete_cost(r, 2, tau1=1.3)
