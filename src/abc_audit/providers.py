"""Service providers for the upstream cascade code that never reach a paid API.

Both clients expose the one method upstream ServiceProvider.call_api uses,
client.chat.completions.create(messages=..., model=..., n=..., max_tokens=..., temperature=...),
and price tokens with the upstream TogetherAIAPI.calculate_cost so costs are in the paper's units.
"""
import hashlib
import time
import types

import requests

OLLAMA_URL = "http://127.0.0.1:11434"

# Together model name used by the paper -> local Ollama tag (Q4_K_M GGUF).
LOCAL_TAGS = {
    "meta-llama/Meta-Llama-3-8B-Instruct-Lite": "llama3:8b-instruct-q4_K_M",
    "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo": "llama3.1:8b-instruct-q4_K_M",
    "google/gemma-2-9b-it": "gemma2:9b-instruct-q4_K_M",
}
TIER1 = list(LOCAL_TAGS)


def _response(content, total_tokens):
    msg = types.SimpleNamespace(content=content)
    return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)],
                                 usage=types.SimpleNamespace(total_tokens=total_tokens))


class MockClient:
    """Deterministic client: answer(model, user_text) gives the text, tokens[model] the usage count."""

    def __init__(self, answer, tokens):
        self.answer, self.tokens, self.calls = answer, tokens, []
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, messages, model, n=1, max_tokens=None, temperature=None):
        user = messages[-1]["content"]
        self.calls.append((model, user, temperature))
        return _response(self.answer(model, user), self.tokens[model])


def call_seed(base_seed, model, text):
    digest = hashlib.sha256(f"{base_seed}|{model}|{text}".encode()).digest()
    return int.from_bytes(digest[:4], "big") & 0x7FFFFFFF


class OllamaClient:
    """Forwards upstream calls to a local Ollama server with a per-call seed and keeps a record of each call."""

    def __init__(self, base_seed, num_predict=512, url=OLLAMA_URL, timeout=600):
        self.base_seed, self.num_predict, self.url, self.timeout = base_seed, num_predict, url, timeout
        self.records = []
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, messages, model, n=1, max_tokens=None, temperature=0.6):
        if n != 1:
            raise ValueError("only n=1 is used by the ensemble path")
        tag = LOCAL_TAGS[model]
        user = messages[-1]["content"]
        seed = call_seed(self.base_seed, model, user)
        body = {"model": tag, "messages": messages, "stream": False,
                "options": {"temperature": temperature, "seed": seed, "num_predict": self.num_predict}}
        started = time.time()
        r = requests.post(f"{self.url}/api/chat", json=body, timeout=self.timeout)
        r.raise_for_status()
        out = r.json()
        content = out["message"]["content"]
        rec = {"model": model, "tag": tag, "seed": seed, "prompt_sha256": hashlib.sha256(user.encode()).hexdigest(),
               "prompt_eval_count": out.get("prompt_eval_count"), "eval_count": out.get("eval_count"),
               "done_reason": out.get("done_reason"), "content": content, "seconds": round(time.time() - started, 3)}
        self.records.append(rec)
        return _response(content, (out.get("prompt_eval_count") or 0) + (out.get("eval_count") or 0))


def make_provider(up, client, template):
    """An upstream ServiceProvider subclass bound to `client`, priced with TogetherAIAPI.calculate_cost."""
    cls = type("NoNetworkProvider", (up.api_service.ServiceProvider,), {
        "Provider": staticmethod(lambda api_key=None: client),
        "API_KEY": "no-network",
        "calculate_cost": up.api_service.TogetherAIAPI.calculate_cost,
    })
    return cls(types.SimpleNamespace(base_prompt=template))
