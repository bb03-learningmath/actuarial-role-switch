"""
Checker entry point.

    python check.py pricing A 1                 # checks your starter.xlsx / starter.py in that problem folder
    python check.py pricing A 1 --solution      # checks the model solution (should be all PASS)
    python check.py pricing A 1 --xlsx path/to/other.xlsx --py path/to/other.py
    python check.py reinsurance A 1             # reinsurance tracks use their own checker in reinsurance/<A|B>/_lib
    python check.py capital A 3                 # same, capital track
"""
import argparse
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

TRACKS = {("pricing", "A"): "checks.pricing_A", ("pricing", "B"): "checks.pricing_B", ("capital", "A"): "checks.capital_A"}


def main() -> int:
    ap = argparse.ArgumentParser(description="Check a problem in the actuarial-role-switch tracks.")
    ap.add_argument("track", help="e.g. pricing")
    ap.add_argument("letter", help="e.g. A")
    ap.add_argument("n", type=int, help="problem number")
    ap.add_argument("--solution", action="store_true", help="check the model solution instead of your work")
    ap.add_argument("--xlsx", help="path to a workbook to check instead of starter.xlsx")
    ap.add_argument("--py", help="path to a .py file to check instead of starter.py")
    a = ap.parse_args()
    key = (a.track.lower(), a.letter.upper())
    lib = ROOT / key[0] / key[1] / "_lib" / "checker.py"
    if key not in TRACKS and lib.exists():  # tracks with their own checker package (reinsurance)
        sys.path.insert(0, str(lib.parents[1]))
        checker = importlib.import_module("_lib.checker")
        if a.n not in checker.CHECKS:
            print(f"No problem {a.n} in {a.track} {a.letter}; choose from {sorted(checker.CHECKS)}.")
            return 2
        return checker.run(a.n, a.solution)
    if key not in TRACKS:
        print(f"Unknown track {a.track} {a.letter}. Available: {', '.join(' '.join(k) for k in TRACKS)}")
        return 2
    mod = importlib.import_module(TRACKS[key])
    try:
        return mod.run(a.n, solution=a.solution, xlsx=a.xlsx, py=a.py)
    except KeyError:
        print(f"No problem {a.n} in {a.track} {a.letter}.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
