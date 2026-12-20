"""Problem 1 - as-if large-loss listing: pandas cross-check of your Excel.

Run:   python reinsurance/A/p1_as_if_listing/starter.py
Check: python check.py reinsurance A 1
"""
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
RI = ROOT / "data" / "corvane" / "output" / "reinsurance"

# TODO 0: your assumption - the SAME quarter you put in Excel (Inputs!B3), e.g. "2026Q1"
TARGET_QUARTER = None


def load():
    """Given: the listing and the index (with 2026 projected quarters)."""
    listing = pd.read_csv(RI / "large_loss_listing.csv", parse_dates=["loss_date", "report_date"])
    index = pd.read_csv(RI / "claims_inflation_index.csv")
    return listing, index


def quarter_key(dates: pd.Series) -> pd.Series:
    """Turn a Series of dates into keys like '2019Q3' (same format as index['quarter']).

    TODO 1: use the .dt accessor (.dt.year, .dt.quarter) and .astype(str).
    """
    raise NotImplementedError


def as_if_listing(listing: pd.DataFrame, index: pd.DataFrame, target_quarter: str) -> pd.DataFrame:
    """Return a copy of the listing (same rows, same order) with five new columns:
    loss_quarter, index_at_loss, index_at_target, trend_factor, as_if_incurred.

    TODO 2:
      - loss_quarter from loss_date with quarter_key
      - index_at_loss: merge the index on the quarter (how="left" keeps every loss)
      - index_at_target: the single index value for target_quarter
      - trend_factor = index_at_target / index_at_loss
      - as_if_incurred = incurred * trend_factor
    """
    raise NotImplementedError


def summary(asif: pd.DataFrame) -> dict:
    """TODO 3: return {"total_historical": ..., "total_as_if": ..., "count_over_1m_as_if": ...}"""
    raise NotImplementedError


if __name__ == "__main__":
    listing, index = load()
    out = as_if_listing(listing, index, TARGET_QUARTER)
    print(out[["loss_ref", "loss_date", "incurred", "trend_factor", "as_if_incurred"]].head(10))
    print(summary(out))
