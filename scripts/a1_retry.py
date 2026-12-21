"""AMENDMENT-1: re-send an Ollama request unchanged when the shared server is restarting.

The sealed OllamaClient posts once; a refused connection or a 5xx from a server restart ends the block.
This wrapper waits for /api/version to answer and re-sends the identical body (same model, messages,
seed, temperature, num_predict). A request that failed returned no text, so nothing is replaced.
Each retry is appended to the progress JSONL.
"""
import json
import time

import requests

MAX_WAIT_S = 1800
POLL_S = 15


def install(providers, progress=None, sleep=time.sleep, clock=time.time):
    original = providers.requests.post

    def server_up():
        try:
            return requests.get(f"{providers.OLLAMA_URL}/api/version", timeout=5).ok
        except requests.RequestException:
            return False

    def post(url, json=None, timeout=None, **kw):
        started, tries = clock(), 0
        while True:
            try:
                r = original(url, json=json, timeout=timeout, **kw)
                if r.status_code < 500:
                    return r
                err = f"HTTP {r.status_code}"
            except (requests.ConnectionError, requests.Timeout) as exc:
                err = type(exc).__name__
            tries += 1
            if clock() - started > MAX_WAIT_S:
                raise RuntimeError(f"Ollama unavailable for {MAX_WAIT_S} s after {tries} tries: {err}")
            if progress:
                with open(progress, "a") as f:
                    f.write(_line({"event": "retry", "model": (json or {}).get("model"), "error": err, "try": tries,
                                   "seed": ((json or {}).get("options") or {}).get("seed")}))
            sleep(POLL_S)
            while not server_up() and clock() - started <= MAX_WAIT_S:
                sleep(POLL_S)

    providers.requests.post = post
    return post


def _line(rec):
    return json.dumps(rec) + "\n"
