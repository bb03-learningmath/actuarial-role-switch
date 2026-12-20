"""P5 - Monthly claims MI pack: REFERENCE numbers (the workbook uses SUMIFS/COUNTIFS;
this module is what check.py compares your dashboard against).

month_basis:
    'reporting' - a claim belongs to the month it was REPORTED (operational view: workload
                  arriving this month; stable once the month closes) - house view for MI
    'accident'  - a claim belongs to the month of the LOSS (underwriting view; the latest
                  months are incomplete because of late reporting/IBNR)
Settlement KPIs always use the settlement month, whatever the basis.
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = Path(__file__).resolve().parents[2] / "shared"
BASIS_COL = {"reporting": "report_month", "accident": "accident_month"}


def load():
    claims = pd.read_csv(SHARED / "claims_clean.csv", keep_default_na=False,
                         na_values={"settle_days": [""], "prior_claims": [""]})
    expo = pd.read_csv(SHARED / "exposure_monthly.csv")
    return claims, expo


def months_back(month, n=12):
    end = pd.Period(month, freq="M")
    return [str(end - k) for k in range(n - 1, -1, -1)]


def kpis(claims, expo, month, basis="reporting"):
    col = BASIS_COL[basis]
    m = claims[claims[col] == month]
    s = claims[claims["settle_month"] == month]
    e = float(expo.loc[expo["month"] == month, "earned_exposure"].sum())
    prev = str(pd.Period(month, freq="M") - 12)
    n = len(m)
    return {
        "kpi_claims": n,
        "kpi_claims_prev_year": int((claims[col] == prev).sum()),
        "kpi_incurred": float(m["incurred"].sum()),
        "kpi_avg_cost": float(m["incurred"].sum() / n) if n else 0.0,
        "kpi_frequency": n / e if e else 0.0,
        "kpi_large": int(m["large_loss_flag"].sum()),
        "kpi_tpbi_share": float((m["line"] == "TPBI").mean()) if n else 0.0,
        "kpi_settled": len(s),
        "kpi_avg_settle_days": float(s["settle_days"].mean()) if len(s) else 0.0,
        "kpi_fraud": int(m["confirmed_fraud"].sum()),
    }


def trend(claims, month, basis="reporting", n=12):
    col = BASIS_COL[basis]
    months = months_back(month, n)
    counts = [int((claims[col] == mm).sum()) for mm in months]
    inc = [float(claims.loc[claims[col] == mm, "incurred"].sum()) for mm in months]
    avg = [i / c if c else 0.0 for i, c in zip(inc, counts)]
    return {"trend_months": months, "trend_claims": counts, "trend_avg_cost": avg}


if __name__ == "__main__":
    claims, expo = load()
    for b in ("reporting", "accident"):
        print(b, kpis(claims, expo, "2025-12", b))
        print(trend(claims, "2025-12", b)["trend_claims"])
