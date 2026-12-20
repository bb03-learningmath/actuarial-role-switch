"""
P2 - Frequency and severity by segment (pandas side).

You build the same numbers twice: here in pandas, and in starter.xlsx with PivotTables
and SUMIFS/COUNTIFS. Then you tie the two out. check.py imports this file AND reads
your saved workbook.

    python starter.py                 (prints your tables)
    python check.py claims A 2        (from the repo root)

Data: claims-analytics/A/shared/claims_clean.csv (one row per claim, already cleaned)
      claims-analytics/A/shared/exposure_clean.csv (one row per policy, earned exposure)
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "shared"

SEGMENTS = {
    "age_band": ["17-24", "25-34", "35-49", "50-64", "65+"],
    "territory": ["T1", "T2", "T3", "T4", "T5", "T6"],
    "vehicle_group": ["VG1", "VG2", "VG3", "VG4", "VG5"],
    "notification_channel": ["Phone", "Web", "App", "Broker", "Email", "Unknown"],
}


def load():
    """Done for you."""
    claims = pd.read_csv(SHARED / "claims_clean.csv", parse_dates=["loss_date", "report_date"])
    exposure = pd.read_csv(SHARED / "exposure_clean.csv")
    return claims, exposure


def freq_sev_by(claims, exposure, by, basis="incurred"):
    """TODO: return a DataFrame indexed by the values of `by` (in SEGMENTS order), with columns
        claim_count, exposure, frequency, severity

    frequency = claim_count / earned exposure (policy-years)
    severity  = sum of `basis` ('incurred' or 'paid') / claim_count   (nil claims included)

    If `by` is NOT a column of `exposure` (think: notification_channel) there is nothing
    to divide by: set exposure and frequency to NaN rather than inventing a number.
    """
    raise NotImplementedError


def totals(claims, exposure, basis="incurred"):
    """TODO: return a dict with keys count, exposure, frequency, severity, amount (whole book)."""
    raise NotImplementedError


if __name__ == "__main__":
    claims, exposure = load()
    for by in SEGMENTS:
        print(f"\n{by}\n", freq_sev_by(claims, exposure, by).round(4).to_string())
    print("\nTotals:", totals(claims, exposure))
