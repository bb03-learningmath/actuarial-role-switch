"""
Checker for every role track in this repo.

    python check.py claims A 3                 check YOUR work for claims-analytics/A problem 3
    python check.py claims A 3 --solutions     run the same checks against the model answer
    python check.py claims B 4                 check claims-analytics/B problem 4

Run from the repo root. Prints PASS/FAIL per check with a specific hint for each FAIL.
Exit code 0 = all passed.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRACKS = {
    "claims": "claims-analytics",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("track", help="track short name, e.g. claims")
    ap.add_argument("variant", help="track variant, e.g. A")
    ap.add_argument("problem", type=int, help="problem number, e.g. 1")
    ap.add_argument("--solutions", action="store_true", help="check the model solution instead of your work")
    a = ap.parse_args()

    if a.track not in TRACKS:
        sys.exit(f"Unknown track '{a.track}'. Known: {', '.join(TRACKS)}")
    variant_dir = ROOT / TRACKS[a.track] / a.variant.upper()
    if not variant_dir.is_dir():
        sys.exit(f"No variant folder {variant_dir.relative_to(ROOT)}")
    matches = sorted(variant_dir.glob(f"p{a.problem}_*"))
    if not matches:
        sys.exit(f"No problem {a.problem} in {variant_dir.relative_to(ROOT)}")
    pdir = matches[0]
    checks_py = pdir / "checks.py"

    sys.path.insert(0, str(variant_dir / "shared"))
    spec = importlib.util.spec_from_file_location(f"checks_{pdir.name}", checks_py)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ok = mod.run(pdir, solutions=a.solutions)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
