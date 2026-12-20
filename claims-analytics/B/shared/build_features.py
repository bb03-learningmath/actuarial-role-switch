"""
Reference feature table for claims-analytics/B.  (SPOILER for problem 1 - finish P1 first.)

Builds shared/features.csv so everyone starts P2-P5 from the same numbers, whatever
you decided in P1. It runs the P1 model answer (solutions/solution.py) with the
house population basis: closed, non-cat claims.

    python claims-analytics/B/shared/build_features.py
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("p1_solution", HERE.parent / "p1_features" / "solutions" / "solution.py")
p1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p1)

if __name__ == "__main__":
    f = p1.build(include_cat=False)
    f.to_csv(HERE / "features.csv", index=False, date_format="%Y-%m-%d")
    print(f"features.csv: {len(f):,} claims, {int(f['confirmed_fraud'].sum())} confirmed frauds")
