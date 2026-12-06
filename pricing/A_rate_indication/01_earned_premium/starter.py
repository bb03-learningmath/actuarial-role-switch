"""
P1 - Earned exposure and earned premium in pandas (cross-check for your Excel).

Run it:      python starter.py              (from this folder)
Check it:    python check.py pricing A 1    (from the repo root)

Fill in every TODO. Don't rename the functions or change their arguments:
the checker imports this file and calls them.
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[3] / "data" / "policies.csv"
YEARS = list(range(2019, 2026))


def load_policies(path=DATA) -> pd.DataFrame:
    """Read policies.csv with start_date and end_date as real dates (datetime64)."""
    # TODO: pd.read_csv(..., parse_dates=[...])
    raise NotImplementedError


def earned_by_year(policies: pd.DataFrame, years=YEARS) -> pd.DataFrame:
    """Calendar-year earned exposure and earned premium.

    Return a DataFrame indexed by year with columns
    'earned_exposure' and 'earned_premium'.

    Remember: end_date is EXCLUSIVE (see data/README.md), and premium/exposure
    earn evenly per day over [start_date, end_date).
    """
    # TODO: for each year y:
    #   overlap days = (min(end, 1 Jan y+1) - max(start, 1 Jan y)) in days, floored at 0
    #   earned = written amount x overlap days / term days
    raise NotImplementedError


def written_by_year(policies: pd.DataFrame, years=YEARS) -> pd.Series:
    """Written premium by year of start_date. Return a Series indexed by year."""
    # TODO
    raise NotImplementedError


def unearned_premium(policies: pd.DataFrame, as_at="2025-12-31") -> float:
    """Premium for cover AFTER the as_at date (i.e. on/after the next day)."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    pol = load_policies()
    eb = earned_by_year(pol)
    print(eb.round(2))
    print(f"Total earned premium 2019-2025: {eb['earned_premium'].sum():,.2f}  <- paste into Checks!C8")
    wp = written_by_year(pol)
    upr = unearned_premium(pol)
    print(f"Written {wp.sum():,.2f} = earned {eb['earned_premium'].sum():,.2f} + UPR {upr:,.2f} ?")
