"""Capital A / P1 model solution: paid triangle and chain ladder in pandas."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[4] / "data"
AGES = [12, 24, 36, 48, 60, 72, 84]
YEARS = list(range(2019, 2026))


def load_paid_valuations(val_path=DATA / "claim_valuations.csv", claims_path=DATA / "claims.csv") -> pd.DataFrame:
    vals = pd.read_csv(val_path, parse_dates=["valuation_date"])
    clm = pd.read_csv(claims_path, parse_dates=["loss_date"])
    out = vals.merge(clm[["claim_id", "loss_date", "cat_event_id"]], on="claim_id", how="left",
                     validate="many_to_one")
    assert len(out) == len(vals)
    return out


def build_paid_triangle(df: pd.DataFrame, exclude_cat: bool = True) -> pd.DataFrame:
    if exclude_cat:
        df = df[df["cat_event_id"].isna()]
    df = df.assign(accident_year=df["loss_date"].dt.year)
    df = df.assign(dev_age=(df["valuation_date"].dt.year - df["accident_year"] + 1) * 12)
    tri = df.pivot_table(index="accident_year", columns="dev_age", values="paid_to_date", aggfunc="sum")
    return tri.reindex(index=YEARS, columns=AGES)


def ata_factors(tri: pd.DataFrame) -> list:
    out = []
    for j in range(len(AGES) - 1):
        both = tri.iloc[:, j + 1].notna()
        out.append(tri.iloc[:, j + 1][both].sum() / tri.iloc[:, j][both].sum())
    return out


def chain_ladder(tri: pd.DataFrame, ldfs: list, tail: float = 1.0) -> pd.DataFrame:
    latest = tri.apply(lambda row: row.dropna().iloc[-1], axis=1)
    n_obs = tri.notna().sum(axis=1)                # 7 for AY2019 ... 1 for AY2025
    cdf = n_obs.map(lambda k: float(np.prod(ldfs[k - 1:])) * tail)
    out = pd.DataFrame({"latest": latest, "cdf": cdf})
    out["ultimate"] = out["latest"] * out["cdf"]
    out["reserve"] = out["ultimate"] - out["latest"]
    return out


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
