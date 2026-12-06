"""P1 model solution (pandas)."""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[4] / "data" / "policies.csv"
YEARS = list(range(2019, 2026))


def load_policies(path=DATA) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["start_date", "end_date"])


def earned_by_year(policies: pd.DataFrame, years=YEARS) -> pd.DataFrame:
    term_days = (policies["end_date"] - policies["start_date"]).dt.days
    rows = {}
    for y in years:
        year_start = pd.Timestamp(y, 1, 1)
        next_year = pd.Timestamp(y + 1, 1, 1)
        # element-wise min/max of two date columns: .clip() with a scalar bound
        overlap_end = policies["end_date"].clip(upper=next_year)
        overlap_start = policies["start_date"].clip(lower=year_start)
        days = (overlap_end - overlap_start).dt.days.clip(lower=0)
        share = days / term_days
        rows[y] = {
            "earned_exposure": (policies["written_exposure"] * share).sum(),
            "earned_premium": (policies["written_premium"] * share).sum(),
        }
    return pd.DataFrame(rows).T


def written_by_year(policies: pd.DataFrame, years=YEARS) -> pd.Series:
    by_year = policies.groupby(policies["start_date"].dt.year)["written_premium"].sum()
    return by_year.reindex(years)


def unearned_premium(policies: pd.DataFrame, as_at="2025-12-31") -> float:
    next_day = pd.Timestamp(as_at) + pd.Timedelta(days=1)
    term_days = (policies["end_date"] - policies["start_date"]).dt.days
    remaining = (policies["end_date"] - policies["start_date"].clip(lower=next_day)).dt.days.clip(lower=0)
    return float((policies["written_premium"] * remaining / term_days).sum())


if __name__ == "__main__":
    pol = load_policies()
    eb = earned_by_year(pol)
    print(eb.round(2))
    print(f"Total earned premium 2019-2025: {eb['earned_premium'].sum():,.2f}")
    wp = written_by_year(pol)
    upr = unearned_premium(pol)
    print(f"Written {wp.sum():,.2f} = earned {eb['earned_premium'].sum():,.2f} + UPR {upr:,.2f}")
