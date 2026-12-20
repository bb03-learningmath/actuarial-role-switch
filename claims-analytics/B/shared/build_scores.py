"""
Reference test-period scores for claims-analytics/B problem 4.  (SPOILER for P2-P3.)

Fits the P2 logistic and P3 gradient-boosting model answers on the training years
and scores the 2024-25 test claims, keeping the columns the manual rules need.

    python claims-analytics/B/shared/build_scores.py      (after build_features.py)
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("p3_solution", HERE.parent / "p3_boosting" / "solutions" / "solution.py")
p3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p3)

COLS = ["claim_id", "report_date", "line", "prior_claims", "days_since_inception", "report_delay_days",
        "fnol_estimate", "confirmed_fraud"]

if __name__ == "__main__":
    _, test, _, _, p_lr, p_gb = p3.run_models()
    out = test[COLS].copy()
    out["lr_score"] = p_lr.round(6)
    out["gbm_score"] = p_gb.round(6)
    out.to_csv(HERE / "test_scores.csv", index=False, date_format="%Y-%m-%d")
    print(f"test_scores.csv: {len(out):,} test claims, {int(out['confirmed_fraud'].sum())} frauds")
