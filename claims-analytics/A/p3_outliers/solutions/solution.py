"""P3 - Outlier detection: REFERENCE SOLUTION.

Measures (both on a LOG scale, because claim costs and durations are right-skewed):
    log_incurred = ln(incurred), nil claims (incurred = 0) -> NaN (not tested)
    log_settle   = ln(1 + settle_days), open / unknown settlement -> NaN (not tested)
Rules (two-sided):
    IQR:     outside [Q1 - k*IQR, Q3 + k*IQR], k = 1.5
    z-score: |x - mean| / std > 3   (sample std, ddof=1 - the pandas default)
Thresholds are computed WITHIN each line (OD vs TPBI are different animals) when
by_line=True - the house view; by_line=False gives the global version.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = Path(__file__).resolve().parents[2] / "shared"
BAD_GARAGES = {"G014", "G027"}
FLAG_COLS = ["sev_iqr", "sev_z", "settle_iqr", "settle_z"]
JUDGEMENTS = ["Genuine concern", "Explained", "Data issue"]


def load():
    return pd.read_csv(SHARED / "claims_clean.csv",
                       parse_dates=["loss_date", "report_date", "settlement_date"])


def iqr_bounds(s, k=1.5):
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    return q1 - k * (q3 - q1), q3 + k * (q3 - q1)


def iqr_flags(s, k=1.5):
    lo, hi = iqr_bounds(s, k)
    return (s < lo) | (s > hi)          # NaN compares False -> not flagged


def zscore_flags(s, threshold=3.0):
    z = (s - s.mean()) / s.std()
    return z.abs() > threshold


def prepare(claims):
    df = claims.copy()
    df["log_incurred"] = np.log(df["incurred"].where(df["incurred"] > 0))
    df["log_settle"] = np.log1p(df["settle_days"])
    return df


def flag_outliers(claims, by_line=True):
    df = prepare(claims)
    rules = {
        "sev_iqr": ("log_incurred", iqr_flags),
        "sev_z": ("log_incurred", zscore_flags),
        "settle_iqr": ("log_settle", iqr_flags),
        "settle_z": ("log_settle", zscore_flags),
    }
    for col, (measure, fn) in rules.items():
        if by_line:
            df[col] = df.groupby("line")[measure].transform(fn).astype(bool)
        else:
            df[col] = fn(df[measure]).astype(bool)
    df["n_flags"] = df[FLAG_COLS].sum(axis=1)
    return df


def flagged_list(flagged):
    out = flagged[flagged["n_flags"] > 0].copy()
    return out.sort_values(["n_flags", "incurred"], ascending=[False, False])


def judge(row):
    """House judgement - a starting point a reviewer would then eyeball row by row."""
    high_sev = (row["sev_iqr"] or row["sev_z"]) and row["log_incurred"] > 0 and row["incurred"] > 1000
    slow = (row["settle_iqr"] or row["settle_z"]) and row["settle_days"] > 60
    if row["cat_event_id"]:
        return "Explained", "Cat-event claim: cost/timing driven by the event, reviewed in cat bordereau"
    if row["confirmed_fraud"] == 1:
        return "Genuine concern", "Confirmed fraud - check whether the outlier rule would have caught it earlier"
    if row["garage_id"] in BAD_GARAGES and high_sev:
        return "Genuine concern", f"Very high repair cost at {row['garage_id']}, a garage with elevated fraud/reopens"
    if row["handler_id"] == "H07" and slow:
        return "Genuine concern", "Slow settlement on H07's book - part of a handler-level pattern (see P4)"
    if row["line"] == "TPBI" and high_sev:
        return "Explained", "Serious injury claim - large TPBI is expected; confirm reserve adequacy with large-loss team"
    if row["large_loss_flag"] == 1:
        return "Explained", "Large loss already on large-loss watchlist"
    if not high_sev and (row["sev_iqr"] or row["sev_z"]):
        return "Explained", "Very small settlement (e.g. glass/excess-only) - low outlier, no cost concern"
    if (row["settle_iqr"] or row["settle_z"]) and row["settle_days"] <= 3:
        return "Explained", "Fast-track settlement within days - process working as designed"
    if (row["settle_iqr"] or row["settle_z"]) and row["settle_days"] > 60:
        return "Genuine concern", "Slow OD settlement with no obvious driver - ask handler for file notes"
    return "Genuine concern", "High OD cost with no obvious driver - desk review of repair estimate"


FLAGGED_COLS = ["claim_id", "line", "loss_date", "incurred", "settle_days", "handler_id",
                "garage_id", "cat_event_id", "large_loss_flag", "confirmed_fraud",
                "sev_iqr", "sev_z", "settle_iqr", "settle_z", "n_flags"]


def build_flagged_table(claims, by_line=True):
    fl = flagged_list(flag_outliers(claims, by_line=by_line))
    fl["cat_event_id"] = fl["cat_event_id"].fillna("")
    j = fl.apply(judge, axis=1, result_type="expand")
    out = fl[FLAGGED_COLS].copy()
    out["cat_event_id"] = out["cat_event_id"].fillna("")
    out["garage_id"] = out["garage_id"].fillna("")
    out["judgement"] = j[0]
    out["reason"] = j[1]
    return out


if __name__ == "__main__":
    claims = load()
    t = build_flagged_table(claims)
    print(t[FLAG_COLS].sum().to_dict(), "any:", len(t))
    print(t["judgement"].value_counts().to_string())
    print(t.head(15).to_string(index=False))
