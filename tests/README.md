# tests

26 tests, no credentials and no network. `test_cost_path.py` is the 10-line demonstration that a zip passed to `_process_in_parallel` returns an empty cost list. `test_accounting.py` checks that tau = 1 and delta = 0 return the released point values. `test_a5_dominance.py` covers the AMENDMENT-5 dominance rule and thresholds. The rest cover the analysis, the runner guards and each amendment's server handling. Run with `env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python -m pytest -q tests`.
