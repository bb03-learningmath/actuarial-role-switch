"""Problem 2 - model solution."""
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[4]
DATA = ROOT / "data" / "corvane" / "output"

QS_SHARE = 0.20
LAYERS = {"l1_ceded": (1_000_000, 2_000_000), "l2_ceded": (3_000_000, 5_000_000)}

# Per-risk XoL responds to each and every Loss; the broker's listing is already per occurrence.
BASIS = "OCCURRENCE"


def load_claims():
    return pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"])


def layer(x, retention, limit):
    return (pd.Series(x, dtype=float) - retention).clip(lower=0, upper=limit)


def apply_programme(claims, basis="OCCURRENCE"):
    df = pd.DataFrame({"claim_id": claims["claim_id"], "gross": claims["incurred"].astype(float)})
    df["qs_ceded"] = df["gross"] * QS_SHARE
    df["net_of_qs"] = df["gross"] - df["qs_ceded"]
    if basis == "OCCURRENCE":
        occ_net = df["net_of_qs"].groupby([claims["policy_id"], claims["loss_date"]]).transform("sum")
        share = np.where(occ_net > 0, df["net_of_qs"] / occ_net.where(occ_net > 0, 1), 0.0)
        base = occ_net
    elif basis == "CLAIM":
        share, base = 1.0, df["net_of_qs"]
    else:
        raise ValueError("basis must be CLAIM or OCCURRENCE")
    for col, (ret, lim) in LAYERS.items():
        df[col] = layer(base, ret, lim).to_numpy() * share
    df["net_retained"] = df["net_of_qs"] - df["l1_ceded"] - df["l2_ceded"]
    return df


def tie_out(result):
    diff = result["gross"] - (result["qs_ceded"] + result["l1_ceded"] + result["l2_ceded"] + result["net_retained"])
    return float(diff.abs().max())


if __name__ == "__main__":
    res = apply_programme(load_claims(), BASIS)
    print(res[["gross", "qs_ceded", "l1_ceded", "l2_ceded", "net_retained"]].sum().map("{:,.0f}".format))
    print("tie-out:", tie_out(res))
