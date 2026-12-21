"""Import the upstream ABC modules from the cached clone without executing src/methods/__init__.py.

That __init__ imports FrugalGPT, which pulls in torch and transformers. The cost path under study lives in
base_cascade.py and coe.py, which need only numpy, scikit-learn, nltk and datasets.
"""
import hashlib
import importlib.util
import os
import sys
import types

UPSTREAM_COMMIT = "4c44c6110a92aef067df0006253b7ae20dea3ae4"
UPSTREAM_URL = "https://github.com/stevenkolawole/Agreement-Based-Cascading"
DEFAULT_ROOT = "../../cache/src/stevenkolawole__Agreement-Based-Cascading"
PKG = "abc_upstream"

_MODULES = [
    ("dataloaders", "src/dataloaders.py"),
    ("methods.utils", "src/methods/utils.py"),
    ("methods.base_cascade", "src/methods/base_cascade.py"),
    ("methods.coe", "src/methods/coe.py"),
    ("api_service", "src/api_service.py"),
]

UPSTREAM_SHA256 = {
    "src/dataloaders.py": "4221ad54a5d5e16e95d9e2b66f32978861703c4466c3ddbb1ed22e40c1d27f28",
    "src/methods/utils.py": "ad8f73ad29effc08ce5b2fbe4aa46f5496499d47e6cd8db815e0991d1e028888",
    "src/methods/base_cascade.py": "d535dabf48f801a5e94c004d7d0a542367477b001c743b4eb60da557c10275e4",
    "src/methods/coe.py": "6c236aee5602dc08a6113058d088df4c4eb607c13fe3f6b835a3aa2e16cfa5b0",
    "src/api_service.py": "dd2d801514c78de82219e712d23a992f23175569303aa8cc8ec3137826047f0d",
    "src/prompt_templates/overruling.txt": "e98830332bf270d24f43aaa9592a5a2435915ba531701218994a28b224ccab72",
    "src/prompt_templates/headlines.txt": "9f24cb171eb880f4c8f9da3f16d46d5442b7737039f31736c02a40a263285bc0",
    "results/single_models_gsm8k.csv": "2fd4e67624b379f11106c2d9ebb9185af705eedf5096a778a1b580a8760e816d",
    "results/single_models_coqa.csv": "adc0f58e9de4af75f3f01fcfcf3ae894555f402147d6a2041017895b65eaa0c2",
    "results/single_models_headlines.csv": "90b4aaa7e21107c53d5e961cdc9e2ec560050b0ee4a5ab750792b8e14d36863e",
    "results/single_models_overruling.csv": "7a29f59e250245b7aa94d22a633fcef610f244062768fae6590eb715718f661c",
}


def verify():
    """Upstream files whose sha256 differs from the audited commit's."""
    bad = []
    for rel, digest in UPSTREAM_SHA256.items():
        with open(os.path.join(root(), rel), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != digest:
                bad.append(rel)
    return bad


def root():
    return os.environ.get("ABC_UPSTREAM_ROOT", DEFAULT_ROOT)


def load():
    """Return a namespace with the upstream modules, loading them once."""
    if f"{PKG}.methods.coe" not in sys.modules:
        bad = verify()
        if bad:
            raise RuntimeError(f"upstream files differ from commit {UPSTREAM_COMMIT}: {bad}")
        base = root()
        top = types.ModuleType(PKG)
        top.__path__ = [os.path.join(base, "src")]
        sys.modules[PKG] = top
        methods = types.ModuleType(f"{PKG}.methods")
        methods.__path__ = [os.path.join(base, "src", "methods")]
        sys.modules[f"{PKG}.methods"] = methods
        for name, rel in _MODULES:
            full = f"{PKG}.{name}"
            spec = importlib.util.spec_from_file_location(full, os.path.join(base, rel))
            mod = importlib.util.module_from_spec(spec)
            sys.modules[full] = mod
            spec.loader.exec_module(mod)
    return types.SimpleNamespace(
        dataloaders=sys.modules[f"{PKG}.dataloaders"],
        utils=sys.modules[f"{PKG}.methods.utils"],
        base_cascade=sys.modules[f"{PKG}.methods.base_cascade"],
        coe=sys.modules[f"{PKG}.methods.coe"],
        api_service=sys.modules[f"{PKG}.api_service"],
    )


def prompt_template(task):
    with open(os.path.join(root(), "src", "prompt_templates", f"{task}.txt")) as f:
        return f.read()


def released_csv(task):
    return os.path.join(root(), "results", f"single_models_{task}.csv")
