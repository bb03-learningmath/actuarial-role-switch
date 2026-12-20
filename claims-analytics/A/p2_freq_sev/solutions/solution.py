"""P2 - Frequency and severity by segment: REFERENCE SOLUTION (pandas side)."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = Path(__file__).resolve().parents[2] / "shared"

SEGMENTS = {
    "age_band": ["17-24", "25-34", "35-49", "50-64", "65+"],
    "territory": ["T1", "T2", "T3", "T4", "T5", "T6"],
    "vehicle_group": ["VG1", "VG2", "VG3", "VG4", "VG5"],
    "notification_channel": ["Phone", "Web", "App", "Broker", "Email", "Unknown"],
}


def load():
    claims = pd.read_csv(SHARED / "claims_clean.csv", parse_dates=["loss_date", "report_date"])
    exposure = pd.read_csv(SHARED / "exposure_clean.csv")
    return claims, exposure


def freq_sev_by(claims, exposure, by, basis="incurred"):
    """One row per segment value: claim_count, exposure, frequency, severity.

    frequency = claims / earned exposure (policy-years); severity = basis amount / claims.
    If `by` is not a policy attribute (e.g. notification_channel), there is no exposure
    to divide by, so exposure and frequency are NaN.
    """
    if basis not in ("incurred", "paid"):
        raise ValueError("basis must be 'incurred' or 'paid'")
    g = claims.groupby(by).agg(claim_count=("claim_id", "size"), amount=(basis, "sum"))
    if by in exposure.columns:
        g["exposure"] = exposure.groupby(by)["earned_exposure"].sum()
    else:
        g["exposure"] = np.nan
    g["frequency"] = g["claim_count"] / g["exposure"]
    g["severity"] = g["amount"] / g["claim_count"]
    order = SEGMENTS.get(by)
    if order:
        g = g.reindex([o for o in order if o in g.index])
    return g[["claim_count", "exposure", "frequency", "severity"]]


def totals(claims, exposure, basis="incurred"):
    n = len(claims)
    e = exposure["earned_exposure"].sum()
    amt = claims[basis].sum()
    return {"count": n, "exposure": e, "frequency": n / e, "severity": amt / n, "amount": amt}


if __name__ == "__main__":
    claims, exposure = load()
    for by in SEGMENTS:
        print(f"\n{by}\n", freq_sev_by(claims, exposure, by).round(4).to_string())
    print("\nTotals:", {k: round(v, 4) for k, v in totals(claims, exposure).items()})
