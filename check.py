"""Checker for every role track in this repo.

    python check.py reinsurance A 1              # check your work on problem 1
    python check.py reinsurance A 1 --solution   # check the model solution (sanity test)

Excel answers are read from SAVED values: save your workbook in Excel first.
"""
import argparse
import importlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("track", help="role track, e.g. reinsurance")
    ap.add_argument("variant", help="track variant letter, e.g. A")
    ap.add_argument("problem", type=int, help="problem number")
    ap.add_argument("--solution", action="store_true", help="check the model solution instead of your starter files")
    a = ap.parse_args()
    track_dir = ROOT / a.track.lower() / a.variant.upper()
    if not (track_dir / "_lib" / "checker.py").exists():
        sys.exit(f"No checker for track {a.track} {a.variant} (looked in {track_dir})")
    sys.path.insert(0, str(track_dir))
    checker = importlib.import_module("_lib.checker")
    if a.problem not in checker.CHECKS:
        sys.exit(f"Problem {a.problem} does not exist; choose from {sorted(checker.CHECKS)}")
    sys.exit(checker.run(a.problem, a.solution))


if __name__ == "__main__":
    main()
