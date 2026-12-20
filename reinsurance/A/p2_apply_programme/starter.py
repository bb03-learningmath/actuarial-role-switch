"""Problem 2 - apply the QS and per-risk XoL to EVERY claim.

Run:   python reinsurance/A/p2_apply_programme/starter.py
Check: python check.py reinsurance A 2
"""
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "corvane" / "output"

QS_SHARE = 0.20
LAYERS = {"l1_ceded": (1_000_000, 2_000_000),   # (retention, limit), both net of QS
          "l2_ceded": (3_000_000, 5_000_000)}

# TODO 0: your assumption - the SAME as Excel Inputs!B3: "CLAIM" or "OCCURRENCE"
BASIS = None


def load_claims() -> pd.DataFrame:
    return pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"])


def layer(x, retention, limit):
    """Amount of x falling in the layer `limit xs retention`. Works on a whole Series.

    TODO 1: Excel's MIN(limit, MAX(0, x - retention)) - in pandas: (x - retention).clip(lower=0, upper=limit)
    """
    raise NotImplementedError


def apply_programme(claims: pd.DataFrame, basis: str = "OCCURRENCE") -> pd.DataFrame:
    """One row per claim with columns:
    claim_id, gross, qs_ceded, net_of_qs, l1_ceded, l2_ceded, net_retained

    gross = incurred. The QS inures to the XoL, so layers apply to net_of_qs.
    basis="CLAIM": layer each claim's net_of_qs on its own.
    basis="OCCURRENCE": an occurrence = same policy_id and loss_date. Layer the occurrence's total
      net_of_qs, then give each claim a pro-rata share (claim net / occurrence net).
      Primer: df.groupby(["policy_id", "loss_date"])["net_of_qs"].transform("sum") returns the
      occurrence total on EVERY claim row (same length as df) - like a SUMIFS column in Excel.

    TODO 2
    """
    raise NotImplementedError


def tie_out(result: pd.DataFrame) -> float:
    """TODO 3: largest absolute value of gross - (qs_ceded + l1_ceded + l2_ceded + net_retained)."""
    raise NotImplementedError


if __name__ == "__main__":
    res = apply_programme(load_claims(), BASIS)
    print(res[["gross", "qs_ceded", "l1_ceded", "l2_ceded", "net_retained"]].sum().map("{:,.0f}".format))
    print("tie-out:", tie_out(res))
