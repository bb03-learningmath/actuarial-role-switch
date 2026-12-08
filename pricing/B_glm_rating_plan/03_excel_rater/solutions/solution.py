"""
P3 model solution: Python twin of the Excel rater (rebalanced base rate + test policy).

Run it:      python solution.py                         (from this folder)
Check it:    python check.py pricing B 3 --solution     (from the repo root)
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[4] / "data"
TRACK = Path(__file__).resolve().parents[2]
TARGET_CHANGE = 0.06
BOOK_BASIS = "Exclude cancelled"     # or "All 2026-written": must match Book_Basis in the workbook
TEST_POLICY = {"driver_age": 19, "territory": "T1", "vehicle_group": 4, "ncd_years": 0,
               "annual_mileage": 12000, "payment_frequency": "Monthly"}


# ---------------------------------------------------------------- given
def load_official() -> pd.DataFrame:
    return pd.read_csv(TRACK / "official_relativities.csv", dtype={"level": str})


def load_current_plan() -> pd.DataFrame:
    return pd.read_csv(DATA / "rating_plan.csv", dtype={"level": str})


def load_book() -> pd.DataFrame:
    hp = pd.read_csv(DATA / "holdout_policies_2026.csv", parse_dates=["start_date", "end_date"])
    return hp[hp.start_date.dt.year == 2026].reset_index(drop=True)


# ---------------------------------------------------------------- the work
def lookup(table: pd.DataFrame, factor: str, value):
    """Relativity for one factor. Banded factors (low/high filled) match on low <= value <= high."""
    t = table[table.factor == factor]
    if t["low"].notna().all() and factor not in ("TERRITORY", "PAYMENT_FREQUENCY"):
        row = t[(t["low"].astype(float) <= float(value)) & (float(value) <= t["high"].astype(float))]
    else:
        row = t[t.level == str(value)]
    if len(row) != 1:
        raise ValueError(f"{factor}={value!r} matched {len(row)} rows")
    col = "relativity" if "relativity" in t else "value"
    return float(row[col].iloc[0])


def rate_policy(policy: dict, base: float, official: pd.DataFrame) -> float:
    rel = 1.0
    for factor, field in (("AGE_BAND", "driver_age"), ("TERRITORY", "territory"), ("VEHICLE_GROUP", "vehicle_group"),
                          ("NCD_GROUP", "ncd_years"), ("MILEAGE_BAND", "annual_mileage"),
                          ("PAYMENT_FREQUENCY", "payment_frequency")):
        rel *= lookup(official, factor, policy[field])
    return base * rel


def current_premium(policy: dict, plan: pd.DataFrame) -> float:
    base = float(plan.loc[plan.factor == "BASE", "value"].iloc[0])
    return (base * lookup(plan, "AGE_BAND", policy["driver_age"]) * lookup(plan, "TERRITORY", policy["territory"])
            * lookup(plan, "VEHICLE_GROUP", policy["vehicle_group"]))


def rebalance_base(book: pd.DataFrame, official: pd.DataFrame, plan: pd.DataFrame, target_change: float) -> float:
    """Base rate so that sum(new premium) = (1 + target_change) x sum(current-plan premium) over the book."""
    recs = book.to_dict("records")
    cur = sum(current_premium(p, plan) for p in recs)
    rel = sum(rate_policy(p, 1.0, official) for p in recs)
    return cur * (1 + target_change) / rel


if __name__ == "__main__":
    off, plan, bk = load_official(), load_current_plan(), load_book()
    if BOOK_BASIS == "Exclude cancelled":
        bk = bk[bk.cancelled == "N"]
    base = rebalance_base(bk, off, plan, TARGET_CHANGE)
    print(f"book: {len(bk):,} policies ({BOOK_BASIS})")
    print(f"new base rate      {base:,.4f}")
    print(f"test policy new    {rate_policy(TEST_POLICY, base, off):,.4f}   <- paste into Python_Test_New")
    print(f"test policy current {current_premium(TEST_POLICY, plan):,.4f}")
