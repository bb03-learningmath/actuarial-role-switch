"""Problem 3 - model solution."""
import pathlib

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent

# Slip silent on time; per-risk motor reinstatements are normally pro rata as to amount only.
TIME_BASIS = False


def load_losses():
    return pd.read_excel(HERE.parent / "starter.xlsx", sheet_name="Losses", usecols="A:D")


def aggregate_layer(losses, retention, limit, reinstatement_rates, deposit, time_basis, qs=0.20):
    df = losses.copy()
    df["loss_date"] = pd.to_datetime(df["loss_date"])
    aal = limit * (1 + len(reinstatement_rates))
    df["net_of_qs"] = df["as_if_gross"] * (1 - qs)
    df["layer_loss"] = (df["net_of_qs"] - retention).clip(lower=0, upper=limit)
    df["cum_after"] = df.groupby("period")["layer_loss"].cumsum()
    df["cum_before"] = df["cum_after"] - df["layer_loss"]
    df["recovered"] = np.minimum(df["cum_after"], aal) - np.minimum(df["cum_before"], aal)
    if time_basis:
        year_end = pd.to_datetime((df["loss_date"].dt.year + 1).astype(str) + "-01-01")
        tf = (year_end - df["loss_date"]).dt.days / 365
    else:
        tf = 1.0
    df["rip"] = 0.0
    for j, rate in enumerate(reinstatement_rates, start=1):
        band = (np.minimum(df["cum_after"], j * limit) - np.maximum(df["cum_before"], (j - 1) * limit)).clip(lower=0)
        df["rip"] += rate * deposit * band / limit * tf
    out = df.groupby("period", sort=False)[["layer_loss", "recovered", "rip"]].sum()
    out["unrecovered"] = out["layer_loss"] - out["recovered"]
    return out


if __name__ == "__main__":
    print(aggregate_layer(load_losses(), 1_000_000, 2_000_000, [1.0, 0.5], 1_350_000, TIME_BASIS).round(0))
