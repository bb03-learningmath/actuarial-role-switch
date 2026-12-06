"""Problem 3 - reinstatements and the annual aggregate limit, in pandas.

Run:   python reinsurance/A/p3_reinstatements/starter.py
Check: python check.py reinsurance A 3
"""
import pathlib

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent

# TODO 0: your assumption - the SAME as Excel Layer!B14. False = AMOUNT, True = AMOUNT_TIME
TIME_BASIS = None


def load_losses() -> pd.DataFrame:
    """Given: the Losses sheet inputs (period, loss_ref, loss_date, as_if_gross), sorted by period then date."""
    return pd.read_excel(HERE / "starter.xlsx", sheet_name="Losses", usecols="A:D")


def aggregate_layer(losses: pd.DataFrame, retention: float, limit: float, reinstatement_rates: list,
                    deposit: float, time_basis: bool, qs: float = 0.20) -> pd.DataFrame:
    """Return a DataFrame indexed by period with columns layer_loss, recovered, unrecovered, rip.

    Steps (one column per step, like your Excel):
      1. net_of_qs, layer_loss  (MIN/MAX layer -> .clip)
      2. cum_after  = running total of layer_loss WITHIN each period
           Primer: losses.groupby("period")["layer_loss"].cumsum()  restarts at each new period
         cum_before = cum_after - layer_loss
      3. recovered = min(cum_after, AAL) - min(cum_before, AAL),  AAL = limit * (1 + n reinstatements)
           np.minimum(series, number) works element by element
      4. for reinstatement j (1, 2, ...): band_j = clip(min(cum_after, j*limit) - max(cum_before, (j-1)*limit), lower=0)
         rip += rate_j * deposit * band_j / limit * time_factor
         time_factor = (1 Jan of next year - loss_date).days / 365 if time_basis else 1
      5. groupby("period").sum() the per-loss columns; unrecovered = layer_loss - recovered

    TODO
    """
    raise NotImplementedError


if __name__ == "__main__":
    out = aggregate_layer(load_losses(), 1_000_000, 2_000_000, [1.0, 0.5], 1_350_000, TIME_BASIS)
    print(out.round(0))
