"""The upstream ensemble branch prices an exhausted zip: _process_in_parallel(zip(...)) returns []."""
from abc_audit import providers, upstream


def test_zip_is_consumed_before_map():
    up = upstream.load()
    client = providers.MockClient(lambda m, u: "Answer: 1", {})
    base = up.base_cascade.CascadeMethod(providers.make_provider(up, client, ""), None, [providers.TIER1], 0.6)
    pairs = zip(["a", "b", "c"], [1, 2, 3])
    assert base._process_in_parallel(pairs, lambda x: x[1]) == []
    assert base._process_in_parallel(list(zip(["a", "b", "c"], [1, 2, 3])), lambda x: x[1]) == [1, 2, 3]


def test_upstream_files_match_the_audited_commit():
    assert upstream.verify() == []
    text = open(upstream.os.path.join(upstream.root(), "src", "methods", "base_cascade.py")).read()
    assert "max_workers=len(list(items))" in text and "zip(models, tokens_list)" in text
