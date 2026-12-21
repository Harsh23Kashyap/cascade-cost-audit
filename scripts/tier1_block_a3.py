"""AMENDMENT-3 block: the sealed tier1_block.py on the shared server at num_ctx 8192, with the AMENDMENT-1 retry."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, HERE)

from abc_audit import providers  # noqa: E402
import a1_retry  # noqa: E402
import a3_shared  # noqa: E402
import tier1_block  # noqa: E402


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    progress = argv[argv.index("--progress") + 1] if "--progress" in argv else None
    a3_shared.install(providers)
    a1_retry.install(providers, progress=progress)
    tier1_block.main(argv)


if __name__ == "__main__":
    main()
