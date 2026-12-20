"""
P3 - Outlier detection on severity and settlement time.

Workflow
  1. Fill the TODO functions. check.py imports this file and tests them.
  2. `python starter.py` writes your flagged-claims table into starter.xlsx (sheet 'Flagged').
  3. In Excel: add a judgement + reason for every flagged claim, fill the Answers sheet
     (COUNTIF on the Flagged sheet is fine), save, close.
  4. From the repo root: python check.py claims A 3

Definitions the checker uses (read the brief and hints for why):
  * log_incurred = ln(incurred); nil claims (incurred = 0) -> NaN, not tested
  * log_settle   = ln(1 + settle_days); open / unknown settlement -> NaN, not tested
  * IQR rule:   flag if outside [Q1 - k*IQR, Q3 + k*IQR], k = 1.5 (both tails)
  * z rule:     flag if |x - mean| / std > 3   (pandas .std(), i.e. sample std)
  * NaN is never flagged.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "shared"
FLAG_COLS = ["sev_iqr", "sev_z", "settle_iqr", "settle_z"]
JUDGEMENTS = ["Genuine concern", "Explained", "Data issue"]
FLAGGED_COLS = ["claim_id", "line", "loss_date", "incurred", "settle_days", "handler_id",
                "garage_id", "cat_event_id", "large_loss_flag", "confirmed_fraud",
                "sev_iqr", "sev_z", "settle_iqr", "settle_z", "n_flags"]

# Your choice for the brief's ambiguity: True = thresholds computed within each line
# (OD and TPBI separately), False = one threshold across all claims. Must match the
# 'threshold_basis' cell you fill in on the Answers sheet.
BY_LINE = True


def load():
    """Done for you."""
    return pd.read_csv(SHARED / "claims_clean.csv",
                       parse_dates=["loss_date", "report_date", "settlement_date"])


def iqr_bounds(s, k=1.5):
    """TODO: return (lower, upper) = (Q1 - k*IQR, Q3 + k*IQR) for Series s (ignore NaN)."""
    raise NotImplementedError


def iqr_flags(s, k=1.5):
    """TODO: boolean Series, True where s is outside iqr_bounds(s, k). NaN -> False."""
    raise NotImplementedError


def zscore_flags(s, threshold=3.0):
    """TODO: boolean Series, True where |(s - mean) / std| > threshold. NaN -> False."""
    raise NotImplementedError


def prepare(claims):
    """TODO: return a COPY of claims with two new columns: log_incurred, log_settle (see top)."""
    raise NotImplementedError


def flag_outliers(claims, by_line=True):
    """TODO: return prepare(claims) plus boolean columns
        sev_iqr, sev_z      (rules applied to log_incurred)
        settle_iqr, settle_z (rules applied to log_settle)
    and n_flags = how many of the four are True.
    If by_line, compute each rule separately within each `line` (groupby + transform)."""
    raise NotImplementedError


def flagged_list(flagged):
    """TODO: rows with n_flags > 0, sorted by n_flags then incurred (both descending)."""
    raise NotImplementedError


def write_flagged_sheet(table, xlsx_path):
    """Done for you: (re)writes sheet 'Flagged' in starter.xlsx, keeping the other sheets.
    Warning: re-running this overwrites judgements you typed in Excel - copy them out first."""
    with pd.ExcelWriter(xlsx_path, engine="openpyxl", mode="a", if_sheet_exists="replace") as xw:
        table.to_excel(xw, sheet_name="Flagged", index=False)


if __name__ == "__main__":
    claims = load()
    table = flagged_list(flag_outliers(claims, by_line=BY_LINE))
    table = table[FLAGGED_COLS].copy()
    table["cat_event_id"] = table["cat_event_id"].fillna("")
    table["garage_id"] = table["garage_id"].fillna("")
    table["judgement"] = ""      # fill in Excel: one of JUDGEMENTS
    table["reason"] = ""         # fill in Excel: one short sentence
    print(table[FLAG_COLS].sum().to_dict(), "flagged claims:", len(table))
    write_flagged_sheet(table, HERE / "starter.xlsx")
    print("Wrote sheet 'Flagged' in starter.xlsx")
