import json
import os

import pytest

import run_extension as R


def test_refuses_without_seal(tmp_path):
    assert R.check_seal(str(tmp_path)) == ["no seal: results/freeze.json is missing"]


def test_refuses_changed_seal(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("a")
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"PROTOCOL.md": "0" * 64}}))
    assert R.check_seal(str(tmp_path)) == ["changed: PROTOCOL.md"]


def test_block_writer_refuses_to_overwrite(tmp_path):
    from abc_audit.tier1 import integrity
    path = tmp_path / "block.jsonl"
    path.write_text("{}\n")
    with pytest.raises(FileExistsError):
        integrity.open_new(str(path))


def test_planned_outputs_cover_tasks_and_seeds():
    outs = R.planned_outputs("google/gemma-2-9b-it")
    assert len(outs) == len(R.TASKS) * len(R.SEEDS) == 6
    assert all(os.path.basename(o).startswith(("overruling__", "headlines__")) for o in outs)


def test_complete_block_takes_highest_complete_attempt(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "RAW", str(tmp_path))
    m = "google/gemma-2-9b-it"
    for attempt, lines in ((1, 3), (2, 2), (3, 3)):
        path = R.block_path("overruling", m, 11, attempt)
        os.makedirs(os.path.dirname(path))
        open(path, "w").write("{}\n" * lines)
    assert R.complete_block("overruling", m, 11, 3).endswith(os.path.join("attempt-3", "overruling__gemma-2-9b-it__seed11.jsonl"))
    os.remove(R.block_path("overruling", m, 11, 3))
    assert "attempt-1" in R.complete_block("overruling", m, 11, 3)
    assert R.complete_block("overruling", m, 12, 3) is None
