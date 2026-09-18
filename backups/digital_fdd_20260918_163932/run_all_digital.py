"""Entrada digital: executa o fluxo AIR LTE de run_all_TDD.py."""
from pathlib import Path
import os
import runpy
import sys


def main():
    base = Path(__file__).resolve().parent
    os.chdir(base)
    os.environ["PYTHONIOENCODING"] = "utf-8"
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    runpy.run_path(str(base / "run_all_TDD.py"), run_name="__main__")


if __name__ == "__main__":
    main()
