"""P3 model solution (pandas)."""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[4] / "data"


def load_valuations(val_path=DATA / "claim_valuations.csv", claims_path=DATA / "claims.csv") -> pd.DataFrame:
    vals = pd.read_csv(val_path, parse_dates=["valuation_date"])
    claims = pd.read_csv(claims_path, parse_dates=["loss_date"])
    return vals.merge(claims[["claim_id", "loss_date", "line", "cat_event_id"]], on="claim_id", how="left")


def add_development_age(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["accident_year"] = df["loss_date"].dt.year
    df["dev_age"] = (df["valuation_date"].dt.year - df["accident_year"] + 1) * 12
    return df


def build_triangle(df: pd.DataFrame, value="incurred", exclude_cat=True) -> pd.DataFrame:
    column = {"incurred": "incurred", "paid": "paid_to_date"}[value]
    if exclude_cat:
        df = df[df["cat_event_id"].isna()]
    return df.pivot_table(index="accident_year", columns="dev_age", values=column, aggfunc="sum")


def latest_diagonal(tri: pd.DataFrame) -> pd.Series:
    return tri.apply(lambda row: row.dropna().iloc[-1], axis=1)


if __name__ == "__main__":
    v = add_development_age(load_valuations())
    tri = build_triangle(v)
    print(tri.round(0))
    print(latest_diagonal(tri).round(0))
