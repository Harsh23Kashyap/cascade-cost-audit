"""AMENDMENT-2: point the sealed client at a private Ollama server for this study (127.0.0.1:11435).

The server is started by the stage driver with the shared server's settings (same binary, same model store,
OLLAMA_NUM_PARALLEL=2, OLLAMA_KEEP_ALIVE=30m) and OLLAMA_MAX_LOADED_MODELS=1, so no other study's model
can evict this study's model between calls. It listens on loopback only.
"""
import requests

PRIVATE_URL = "http://127.0.0.1:11435"
# context_length the shared server reported in /api/ps on 9 Dec; tags not listed were never loaded there
SHARED_CONTEXT_LENGTH = {"llama3.1:8b-instruct-q4_K_M": 32768}


def install(providers):
    providers.OLLAMA_URL = PRIVATE_URL
    return PRIVATE_URL


def load_and_describe(tag, url=PRIVATE_URL):
    """Load `tag` without generating (empty prompt) and return its /api/ps entry and the server version."""
    requests.post(f"{url}/api/generate", json={"model": tag, "prompt": "", "stream": False}, timeout=900).raise_for_status()
    running = requests.get(f"{url}/api/ps", timeout=30).json().get("models", [])
    entry = next((m for m in running if m.get("name") == tag), None)
    version = requests.get(f"{url}/api/version", timeout=30).json().get("version")
    return entry, version
