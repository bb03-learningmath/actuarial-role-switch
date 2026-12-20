"""
Capital A / P1: paid triangle and chain ladder in pandas.

Run it:      python starter.py                 (from this folder)
Check it:    python check.py capital A 1       (from the repo root)

Fill in every TODO and keep the function names and arguments: the checker
imports this file and calls them.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[3] / "data"
AGES = [12, 24, 36, 48, 60, 72, 84]
YEARS = list(range(2019, 2026))


def load_paid_valuations(val_path=DATA / "claim_valuations.csv", claims_path=DATA / "claims.csv") -> pd.DataFrame:
    """claim_valuations.csv with each claim's loss_date and cat_event_id attached.

    Same number of rows as claim_valuations.csv (one per claim per year-end).
    """
    # TODO: read both CSVs (parse the date columns) and merge on claim_id
    raise NotImplementedError


def build_paid_triangle(df: pd.DataFrame, exclude_cat: bool = True) -> pd.DataFrame:
    """Cumulative PAID triangle.

    Rows: accident year 2019..2025 (index). Columns: development age in months
    12, 24, ..., 84, where age = (valuation year - accident year + 1) * 12.
    exclude_cat: drop claims that belong to a catastrophe event.
    Unobserved (future) cells must be NaN, not 0.
    """
    # TODO
    raise NotImplementedError


def ata_factors(tri: pd.DataFrame) -> list:
    """Six volume-weighted all-year age-to-age factors (12-24, ..., 72-84).

    Factor j = sum of column j+1 / sum of column j, over the accident years
    that have BOTH ages.
    """
    # TODO
    raise NotImplementedError


def chain_ladder(tri: pd.DataFrame, ldfs: list, tail: float = 1.0) -> pd.DataFrame:
    """Chain-ladder projection.

    Returns a DataFrame indexed by accident year with columns
      latest    paid to date (the AY's latest diagonal value)
      cdf       cumulative factor from the AY's current age to ultimate, INCLUDING the tail
      ultimate  latest * cdf
      reserve   ultimate - latest
    """
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    pd.set_option("display.width", 160)
    pd.set_option("display.float_format", "{:,.2f}".format)
    tri = build_paid_triangle(load_paid_valuations())
    print(tri)
    ldfs = ata_factors(tri)
    print("LDFs:", [round(f, 6) for f in ldfs])
    cl = chain_ladder(tri, ldfs, tail=1.030)
    print(cl)
    print(f"Total reserve: {cl['reserve'].sum():,.2f}")
    # When it works, see hints.md (Hint 1) for getting these numbers into Excel:
    #   tri.to_clipboard(excel=True, index=False, header=False)   then click Recon!B5 in Excel and Ctrl+V
