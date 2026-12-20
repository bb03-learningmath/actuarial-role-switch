"""Problem 1 - model solution (pandas)."""
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[4]
RI = ROOT / "data" / "corvane" / "output" / "reinsurance"

# Treaty is losses-occurring for calendar 2026; the average loss date is ~1 July 2026.
TARGET_QUARTER = "2026Q3"


def load():
    listing = pd.read_csv(RI / "large_loss_listing.csv", parse_dates=["loss_date", "report_date"])
    index = pd.read_csv(RI / "claims_inflation_index.csv")
    return listing, index


def quarter_key(dates: pd.Series) -> pd.Series:
    d = pd.to_datetime(pd.Series(dates))
    return d.dt.year.astype(str) + "Q" + d.dt.quarter.astype(str)


def as_if_listing(listing, index, target_quarter):
    out = listing.copy()
    out["loss_quarter"] = quarter_key(out["loss_date"]).to_numpy()
    lookup = index[["quarter", "index"]].rename(columns={"quarter": "loss_quarter", "index": "index_at_loss"})
    out = out.merge(lookup, on="loss_quarter", how="left")      # left merge keeps row order
    assert out["index_at_loss"].notna().all(), "some loss quarters not found in the index"
    out["index_at_target"] = index.set_index("quarter").loc[target_quarter, "index"]
    out["trend_factor"] = out["index_at_target"] / out["index_at_loss"]
    out["as_if_incurred"] = out["incurred"] * out["trend_factor"]
    return out


def summary(asif):
    return {"total_historical": asif["incurred"].sum(),
            "total_as_if": asif["as_if_incurred"].sum(),
            "count_over_1m_as_if": int((asif["as_if_incurred"] > 1_000_000).sum())}


if __name__ == "__main__":
    listing, index = load()
    out = as_if_listing(listing, index, TARGET_QUARTER)
    print(out[["loss_ref", "loss_date", "incurred", "trend_factor", "as_if_incurred"]].head(10))
    print(summary(out))
