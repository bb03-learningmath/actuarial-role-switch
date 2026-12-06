"""
P3 - Build the loss development triangle in pandas.

Run it:      python starter.py              (from this folder; writes triangle_incurred.xlsx)
Check it:    python check.py pricing A 3    (from the repo root)

Fill in every TODO; keep the function names and arguments.
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[3] / "data"


def load_valuations(val_path=DATA / "claim_valuations.csv", claims_path=DATA / "claims.csv") -> pd.DataFrame:
    """Year-end claim valuations with each claim's loss_date and cat_event_id attached.

    One row per (claim, valuation date), the same number of rows as claim_valuations.csv.
    """
    # TODO: read both files (parse the date columns), then merge the claim columns you need on claim_id
    raise NotImplementedError


def add_development_age(df: pd.DataFrame) -> pd.DataFrame:
    """Add 'accident_year' (year of loss_date) and 'dev_age' in months:
    (valuation year - accident year + 1) * 12, so 31-Dec of the accident year = 12."""
    # TODO
    raise NotImplementedError


def build_triangle(df: pd.DataFrame, value="incurred", exclude_cat=True) -> pd.DataFrame:
    """Cumulative triangle: rows = accident year, columns = dev_age (12..84).

    value: 'incurred' (paid + case) or 'paid' (paid_to_date).
    exclude_cat: drop claims that have a cat_event_id.
    Future cells (not yet observed) must be NaN, not 0.
    """
    # TODO: filter, then pivot_table(index=..., columns=..., values=..., aggfunc="sum")
    raise NotImplementedError


def latest_diagonal(tri: pd.DataFrame) -> pd.Series:
    """For each accident year, the most recent (right-most non-NaN) value."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    v = add_development_age(load_valuations())
    tri = build_triangle(v)
    pd.set_option("display.width", 160)
    print(tri.round(0))
    print(latest_diagonal(tri).round(0))
    out = Path(__file__).with_name("triangle_incurred.xlsx")
    tri.to_excel(out)
    print(f"Wrote {out.name}: copy the numbers into starter.xlsx > Triangle!B5:H11 (Paste Special > Values).")
