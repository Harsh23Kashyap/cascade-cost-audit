# src/abc_audit

The analysis library. `accounting.py` prices a cascade with every tier counted, `analysis.py` draws the Monte Carlo interval, `data.py` loads the two pinned datasets (sha256 checked), `tier1.py` and `providers.py` call a local Ollama server, and `upstream.py` imports the upstream ABC modules from a pinned clone without running their package init. Sealed in results/freeze.json; do not edit without a new amendment.
