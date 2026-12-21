"""AMENDMENT-3: send the sealed client's requests to the shared Ollama server with num_ctx 8192.

The private server of AMENDMENT-2 may not be started again. 8192 is the context_length the private
server reported for gemma2:9b-instruct-q4_K_M, so the Gemma blocks keep the same context window.
"""
import requests

SHARED_URL = "http://127.0.0.1:11434"
NUM_CTX = 8192


def add_num_ctx(body):
    """Copy of an /api/chat or /api/generate body with options.num_ctx set unless it is already there."""
    if not isinstance(body, dict):
        return body
    out = dict(body)
    opts = dict(out.get("options") or {})
    opts.setdefault("num_ctx", NUM_CTX)
    out["options"] = opts
    return out


def install(providers):
    providers.OLLAMA_URL = SHARED_URL
    original = providers.requests.post

    def post(url, json=None, **kw):
        if url.endswith("/api/chat") or url.endswith("/api/generate"):
            json = add_num_ctx(json)
        return original(url, json=json, **kw)

    providers.requests.post = post
    return SHARED_URL


def load_and_describe(tag, url=SHARED_URL):
    """Load `tag` at num_ctx 8192 without generating (empty prompt); return its /api/ps entry and the server version."""
    body = add_num_ctx({"model": tag, "prompt": "", "stream": False})
    requests.post(f"{url}/api/generate", json=body, timeout=1800).raise_for_status()
    running = requests.get(f"{url}/api/ps", timeout=30).json().get("models", [])
    entry = next((m for m in running if m.get("name") == tag), None)
    version = requests.get(f"{url}/api/version", timeout=30).json().get("version")
    return entry, version
