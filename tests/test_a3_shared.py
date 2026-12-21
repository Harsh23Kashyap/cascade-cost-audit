import json
import os
import types

import a3_shared
import analyze_extension_a3 as AA3
import run_extension as R
import run_extension_a1 as R1
import run_extension_a2 as R2
import run_extension_a3 as R3


def test_num_ctx_added_and_explicit_value_kept():
    body = {"model": "m", "options": {"temperature": 0.6, "seed": 7, "num_predict": 512}}
    out = a3_shared.add_num_ctx(body)
    assert out["options"] == {"temperature": 0.6, "seed": 7, "num_predict": 512, "num_ctx": 8192}
    assert "num_ctx" not in body["options"]
    assert a3_shared.add_num_ctx({"options": {"num_ctx": 4096}})["options"]["num_ctx"] == 4096


def test_install_uses_shared_server_and_wraps_chat_only():
    sent = []
    fake_requests = types.SimpleNamespace(post=lambda url, json=None, **kw: sent.append((url, json)))
    fake = types.SimpleNamespace(OLLAMA_URL="http://127.0.0.1:11435", requests=fake_requests)
    assert a3_shared.install(fake) == "http://127.0.0.1:11434"
    assert fake.OLLAMA_URL == "http://127.0.0.1:11434"
    fake.requests.post("http://127.0.0.1:11434/api/chat", json={"model": "m", "options": {"seed": 1}})
    fake.requests.post("http://127.0.0.1:11434/api/tags", json=None)
    assert sent[0][1]["options"] == {"seed": 1, "num_ctx": 8192}
    assert sent[1][1] is None


def test_complete_block_order_covers_four_directories(tmp_path, monkeypatch):
    for mod, sub in ((R, "sealed"), (R1, "a1"), (R2, "a2"), (R3, "a3")):
        monkeypatch.setattr(mod, "RAW", str(tmp_path / sub))
    m = "google/gemma-2-9b-it"

    def write(mod, attempt, lines):
        path = mod.block_path("overruling", m, 12, attempt)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write("{}\n" * lines)
        return path

    write(R2, 1, 2)
    assert AA3.complete_block("overruling", m, 12, 3) is None
    a3 = write(R3, 1, 3)
    assert AA3.complete_block("overruling", m, 12, 3) == a3
    a2 = write(R2, 2, 3)
    assert AA3.complete_block("overruling", m, 12, 3) == a2


def test_server_check_counts_only_shared_rows(tmp_path):
    first, second = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    rows_a = [{"id": 1, "answer": "x", "content": "c1", "eval_count": 3}, {"id": 2, "answer": "y", "content": "c2", "eval_count": 4}]
    rows_b = [{"id": 1, "answer": "x", "content": "c1", "eval_count": 3}, {"id": 2, "answer": "z", "content": "c9", "eval_count": 4},
              {"id": 3, "answer": "x", "content": "c3", "eval_count": 1}]
    first.write_text("".join(json.dumps(r) + "\n" for r in rows_a))
    second.write_text("".join(json.dumps(r) + "\n" for r in rows_b))
    out = AA3.server_check(str(first), str(second))
    assert (out["rows_compared"], out["answer_agree"], out["content_identical"], out["eval_count_equal"]) == (2, 1, 1, 2)
    assert out["answer_agree_share"] == 0.5
