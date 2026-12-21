import os
import types

import a2_private
import analyze_extension_a2 as AA2
import run_extension as R
import run_extension_a1 as R1
import run_extension_a2 as R2


def test_install_points_client_at_private_server():
    fake = types.SimpleNamespace(OLLAMA_URL="http://127.0.0.1:11434")
    assert a2_private.install(fake) == "http://127.0.0.1:11435"
    assert fake.OLLAMA_URL == "http://127.0.0.1:11435"


def test_complete_block_prefers_earlier_run_directories(tmp_path, monkeypatch):
    for mod, sub in ((R, "sealed"), (R1, "a1"), (R2, "a2")):
        monkeypatch.setattr(mod, "RAW", str(tmp_path / sub))
    m = "google/gemma-2-9b-it"

    def write(mod, attempt, lines):
        path = mod.block_path("headlines", m, 11, attempt)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write("{}\n" * lines)
        return path

    write(R, 1, 2)
    write(R1, 1, 1)
    a2 = write(R2, 1, 3)
    assert AA2.complete_block("headlines", m, 11, 3) == a2
    a1 = write(R1, 2, 3)
    assert AA2.complete_block("headlines", m, 11, 3) == a1
    sealed = write(R, 2, 3)
    assert AA2.complete_block("headlines", m, 11, 3) == sealed
