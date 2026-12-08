"""
P3 - Python twin of the Excel rater: the tie-out that proves the spreadsheet is right.

Run it:      python starter.py              (from this folder)
Check it:    python check.py pricing B 3    (from the repo root)

Fill in every TODO; keep the function names and arguments.
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[3] / "data"
TRACK = Path(__file__).resolve().parents[1]
TARGET_CHANGE = 0.06
BOOK_BASIS = "Exclude cancelled"     # TODO decide: "Exclude cancelled" or "All 2026-written". Must match Book_Basis.
TEST_POLICY = {"driver_age": 19, "territory": "T1", "vehicle_group": 4, "ncd_years": 0,
               "annual_mileage": 12000, "payment_frequency": "Monthly"}


# ---------------------------------------------------------------- given
def load_official() -> pd.DataFrame:
    """Columns factor, level, low, high, relativity (low/high filled for banded factors)."""
    return pd.read_csv(TRACK / "official_relativities.csv", dtype={"level": str})


def load_current_plan() -> pd.DataFrame:
    """Columns factor, level, low, high, value. The BASE row holds the current base rate."""
    return pd.read_csv(DATA / "rating_plan.csv", dtype={"level": str})


def load_book() -> pd.DataFrame:
    """Every policy written in 2026 (the same rows as the Book sheet)."""
    hp = pd.read_csv(DATA / "holdout_policies_2026.csv", parse_dates=["start_date", "end_date"])
    return hp[hp.start_date.dt.year == 2026].reset_index(drop=True)


# ---------------------------------------------------------------- the work
def lookup(table: pd.DataFrame, factor: str, value) -> float:
    """The relativity for one factor and one raw value, e.g. lookup(official, "AGE_BAND", 19) -> 1.778.
    Banded factors match low <= value <= high; the others match on level. Works for both tables
    (the official table calls the column 'relativity', rating_plan calls it 'value').
    Raise an error if nothing (or more than one row) matches: a silent 1.0 is how raters go wrong."""
    # TODO
    raise NotImplementedError


def rate_policy(policy: dict, base: float, official: pd.DataFrame) -> float:
    """New-plan premium = base x product of the six official relativities."""
    # TODO
    raise NotImplementedError


def current_premium(policy: dict, plan: pd.DataFrame) -> float:
    """Current-plan premium = current base x age x territory x vehicle-group relativities."""
    # TODO
    raise NotImplementedError


def rebalance_base(book: pd.DataFrame, official: pd.DataFrame, plan: pd.DataFrame, target_change: float) -> float:
    """Base rate such that sum of new premium over the book = (1 + target_change) x sum of current premium."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    off, plan, bk = load_official(), load_current_plan(), load_book()
    if BOOK_BASIS == "Exclude cancelled":
        bk = bk[bk.cancelled == "N"]
    base = rebalance_base(bk, off, plan, TARGET_CHANGE)
    print(f"book: {len(bk):,} policies ({BOOK_BASIS})")
    print(f"new base rate       {base:,.4f}")
    print(f"test policy new     {rate_policy(TEST_POLICY, base, off):,.4f}   <- paste into Python_Test_New")
    print(f"test policy current {current_premium(TEST_POLICY, plan):,.4f}")
