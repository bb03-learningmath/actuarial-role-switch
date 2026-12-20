"""MODEL SOLUTION. Problem 3 - catastrophe XoL: occurrence vs aggregate cover, simulated from an event set.

Run:   python reinsurance/B/p3_cat_xol/starter.py      (writes sim_results.csv for your Excel RP sheet)
Check: python check.py reinsurance B 3

The event set has one row per possible catastrophe: its annual rate (expected occurrences a year) and its
loss to Corvane's whole motor portfolio (gross, 100%, before the QS, 2026 money).
"""
import pathlib

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "check.py").exists())
RI = ROOT / "data" / "corvane" / "output" / "reinsurance"

# TODO 0: your assumption - the SAME as Excel Inputs!B3.
#   "NET":   the QS inures to the cat cover. Retention and limit apply to Corvane's 80% share of the event;
#            Corvane keeps all the recoveries.
#   "GROSS": retention and limit apply to 100% of the event loss (common account). Recoveries are shared
#            80/20 with the QS reinsurer.
BASIS = "NET"   # consistent with the per-risk XoL; Corvane pays all the premium, so it keeps all recoveries

QS = 0.20
OCC = {"retention": 3_000_000, "limit": 8_000_000, "reinstatements": 1}     # each and every event, AAL 16m
AGG = {"retention": 6_000_000, "limit": 10_000_000}                         # on the year's total of events
RETURN_PERIODS = [2, 5, 10, 20, 50, 100, 200, 250]
N_YEARS = 100_000
SEED = 2026


def load_events() -> pd.DataFrame:
    """Given: event_id, peril, territory, annual_rate, event_loss (sorted largest loss first)."""
    return pd.read_csv(RI / "cat_event_set.csv")


def simulate_cat_events(events: pd.DataFrame, n_years: int, rng) -> tuple:
    """Simulate n_years of catastrophes. Return (year, gross): two numpy arrays with one entry per
    simulated event occurrence: the year it falls in (0 .. n_years-1) and its gross loss.

    Each event occurs as a Poisson process at its own annual rate. Equivalent and faster:
      1. the number of events in a year ~ Poisson(total rate)
      2. each occurrence is event i with probability rate_i / total rate   (rng.choice(n, size=..., p=...))
    """
    rate = events["annual_rate"].to_numpy(float)
    total = rate.sum()
    counts = rng.poisson(total, n_years)
    pick = rng.choice(len(rate), size=counts.sum(), p=rate / total)
    return np.repeat(np.arange(n_years), counts), events["event_loss"].to_numpy(float)[pick]


def annual_cat(year, gross, n_years: int, basis: str) -> pd.DataFrame:
    """One row per simulated year (index 0 .. n_years-1) with these columns, all in GBP:
        gross_agg   total gross cat loss in the year (100%)
        gross_max   largest single gross event loss in the year (0 if no event): this gives the OEP
        occ_rec     Corvane's recovery from the OCCURRENCE cover: the layer on each event, summed over the year,
                    capped at the AAL (limit x (1 + reinstatements)), then x Corvane's share of recoveries
        agg_rec     Corvane's recovery from the AGGREGATE cover: the layer on the year's TOTAL covered loss,
                    x Corvane's share of recoveries
        net_before  Corvane's cat loss after the QS, before any cat cover: 80% x gross_agg
        net_occ     net_before - occ_rec
        net_agg     net_before - agg_rec
    "Covered loss" is 80% x gross if basis == "NET", 100% x gross if "GROSS". Corvane's share of recoveries
    is 100% if "NET", 80% if "GROSS".
    Hints: np.bincount(year, weights=..., minlength=n_years) sums by year; np.maximum.at(out, year, gross)
    takes the maximum by year.
    """
    cover_share, rec_share = (1 - QS, 1.0) if basis == "NET" else (1.0, 1 - QS)
    covered = cover_share * gross
    occ_layer = np.minimum(OCC["limit"], np.maximum(0.0, covered - OCC["retention"]))
    aal = OCC["limit"] * (1 + OCC["reinstatements"])
    gross_max = np.zeros(n_years)
    np.maximum.at(gross_max, year, gross)
    covered_year = np.bincount(year, weights=covered, minlength=n_years)
    df = pd.DataFrame({
        "gross_agg": np.bincount(year, weights=gross, minlength=n_years),
        "gross_max": gross_max,
        "occ_rec": np.minimum(np.bincount(year, weights=occ_layer, minlength=n_years), aal) * rec_share,
        "agg_rec": np.minimum(AGG["limit"], np.maximum(0.0, covered_year - AGG["retention"])) * rec_share,
    })
    df["net_before"] = (1 - QS) * df["gross_agg"]
    df["net_occ"] = df["net_before"] - df["occ_rec"]
    df["net_agg"] = df["net_before"] - df["agg_rec"]
    return df


def rp_table(annual: pd.DataFrame, rps=RETURN_PERIODS) -> pd.DataFrame:
    """Return-period table. One row per return period T; columns
        return_period, gross_oep, gross_aep, net_aep_no_cover, net_aep_occ, net_aep_agg
    where each value is the (1 - 1/T) quantile (np.quantile) of gross_max, gross_agg, net_before, net_occ, net_agg.
    """
    cols = {"gross_oep": "gross_max", "gross_aep": "gross_agg", "net_aep_no_cover": "net_before",
            "net_aep_occ": "net_occ", "net_aep_agg": "net_agg"}
    rows = []
    for t in rps:
        row = {"return_period": t}
        for out, src in cols.items():
            row[out] = np.quantile(annual[src], 1 - 1 / t)
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ev = load_events()
    rng = np.random.default_rng(SEED)
    yr, g = simulate_cat_events(ev, N_YEARS, rng)
    ann = annual_cat(yr, g, N_YEARS, BASIS)
    rp = rp_table(ann)
    pd.set_option("display.float_format", lambda v: f"{v:,.0f}")
    print(f"basis {BASIS}: {len(g):,} events in {N_YEARS:,} years")
    print(rp.to_string(index=False))
    summary = pd.DataFrame({"item": ["EL_Occ_Sim", "EL_Agg_Sim", "PAttach_Occ", "PAttach_Agg"],
                            "value": [ann["occ_rec"].mean(), ann["agg_rec"].mean(),
                                      (ann["occ_rec"] > 0).mean(), (ann["agg_rec"] > 0).mean()]})
    print(summary.to_string(index=False, float_format=lambda v: f"{v:,.4f}"))
    rp.to_csv(HERE / "sim_rp_table.csv", index=False)
    summary.to_csv(HERE / "sim_summary.csv", index=False)
    print("written sim_rp_table.csv and sim_summary.csv: paste the values into Excel (RP and Summary sheets)")
