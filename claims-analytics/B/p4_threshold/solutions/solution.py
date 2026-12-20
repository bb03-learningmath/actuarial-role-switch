"""
P4 model answer: the referral-threshold calculator, in Python (SPOILER).

The Excel calculator (solutions/threshold_solution.xlsx) does the same sums with
COUNTIFS; the checker uses this file to recompute whatever inputs you choose.

    python claims-analytics/B/p4_threshold/solutions/solution.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
B = HERE.parents[1]
DATA = B.parents[1] / "data" / "harbourline"
YEARS_IN_TEST = 2            # claims reported 2024-01-01 to 2025-12-31
SWEEP_THRESHOLDS = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50]

# The model answer's choices
MODEL_CHOICE = "GBM"
THRESHOLD = 0.08
INCLUDE_DELAY_COST = "Yes"


def load_scores():
    return pd.read_csv(B / "shared" / "test_scores.csv")


def load_assumptions():
    a = pd.read_csv(DATA / "fraud_referral_assumptions.csv")
    return dict(zip(a["item"], a["value"].astype(float)))


def load_rules():
    return pd.read_csv(DATA / "manual_referral_rules.csv")


def manual_flag(scores, rules=None):
    """1 if ANY of the client's rules R1-R4 fires."""
    r = (rules if rules is not None else load_rules()).set_index("rule_id")
    t = {k: float(r.loc[k, "threshold"]) for k in ("R1", "R2", "R3", "R4")}
    s = scores
    fire = ((s["prior_claims"] >= t["R1"]) | (s["days_since_inception"] <= t["R2"])
            | (s["report_delay_days"] > t["R3"]) | ((s["line"] == "OD") & (s["fnol_estimate"] > t["R4"])))
    return fire.astype(int)


def economics(referred, fraud, a, include_delay):
    """Totals over the test period for a 0/1 referral vector."""
    referred = np.asarray(referred).astype(bool)
    fraud = np.asarray(fraud).astype(bool)
    n_ref = int(referred.sum())
    n_fraud_ref = int((referred & fraud).sum())
    caught = n_fraud_ref * a["investigation_success_rate"]
    cost = n_ref * a["investigation_cost_per_referral"]
    savings = caught * a["avg_saving_per_confirmed_fraud"]
    honest = n_ref - n_fraud_ref
    delay = honest * a["honest_delay_cost_per_referral"] if include_delay == "Yes" else 0.0
    return {
        "referrals": n_ref, "frauds_referred": n_fraud_ref, "fraud_caught": caught,
        "hit_rate": n_fraud_ref / n_ref if n_ref else 0.0,
        "invest_cost": cost, "savings": savings, "honest_referred": honest, "delay_cost": delay,
        "net_savings": savings - cost - delay, "referrals_per_year": n_ref / YEARS_IN_TEST,
        "net_savings_per_year": (savings - cost - delay) / YEARS_IN_TEST,
    }


def score_col(model_choice):
    return {"GBM": "gbm_score", "LR": "lr_score"}[model_choice]


def model_economics(scores, a, model_choice, threshold, include_delay):
    ref = scores[score_col(model_choice)] >= threshold
    return economics(ref, scores["confirmed_fraud"], a, include_delay)


def manual_economics(scores, a, include_delay):
    return economics(manual_flag(scores), scores["confirmed_fraud"], a, include_delay)


def breakeven_hit_rate(a, include_delay):
    gain = a["avg_saving_per_confirmed_fraud"] * a["investigation_success_rate"]
    c, d = a["investigation_cost_per_referral"], (a["honest_delay_cost_per_referral"] if include_delay == "Yes" else 0.0)
    return (c + d) / (gain + d)


def sweep(scores, a, model_choice, include_delay, thresholds=SWEEP_THRESHOLDS):
    rows = []
    for t in thresholds:
        e = model_economics(scores, a, model_choice, t, include_delay)
        rows.append({"threshold": t, "referrals": e["referrals"], "frauds_referred": e["frauds_referred"],
                     "net_savings": e["net_savings"]})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    s, a = load_scores(), load_assumptions()
    for inc in ("Yes", "No"):
        print(f"\ninclude_delay_cost = {inc}; breakeven hit rate {breakeven_hit_rate(a, inc):.2%}")
        print("manual:", {k: round(v, 3) for k, v in manual_economics(s, a, inc).items()})
        for m in ("GBM", "LR"):
            print(m)
            print(sweep(s, a, m, inc).round(0).to_string(index=False))
    print("\nmodel answer:", {k: round(v, 3) for k, v in
                              model_economics(s, a, MODEL_CHOICE, THRESHOLD, INCLUDE_DELAY_COST).items()})
