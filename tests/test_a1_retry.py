import types

import requests

import a1_retry


class Resp:
    def __init__(self, code):
        self.status_code, self.ok = code, code < 400


def test_retry_resends_identical_body(tmp_path, monkeypatch):
    sent = []
    outcomes = [requests.ConnectionError("refused"), Resp(503), Resp(200)]

    def fake_post(url, json=None, timeout=None, **kw):
        sent.append(json)
        out = outcomes.pop(0)
        if isinstance(out, Exception):
            raise out
        return out

    fake = types.SimpleNamespace(requests=types.SimpleNamespace(post=fake_post), OLLAMA_URL="http://x")
    monkeypatch.setattr(a1_retry.requests, "get", lambda *a, **k: Resp(200))
    prog = tmp_path / "p.jsonl"
    post = a1_retry.install(fake, progress=str(prog), sleep=lambda s: None)
    body = {"model": "m", "options": {"seed": 7}}
    assert post("http://x/api/chat", json=body, timeout=1).status_code == 200
    assert sent == [body, body, body]
    assert len(prog.read_text().splitlines()) == 2


def test_gives_up_after_max_wait(monkeypatch):
    t = [0.0]

    def clock():
        t[0] += 1000
        return t[0]

    def down(*a, **k):
        raise requests.ConnectionError("refused")

    fake = types.SimpleNamespace(requests=types.SimpleNamespace(post=down), OLLAMA_URL="http://x")
    monkeypatch.setattr(a1_retry.requests, "get", down)
    post = a1_retry.install(fake, sleep=lambda s: None, clock=clock)
    try:
        post("http://x/api/chat", json={}, timeout=1)
    except RuntimeError as exc:
        assert "unavailable" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")
