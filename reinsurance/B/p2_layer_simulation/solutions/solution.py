"""MODEL SOLUTION. Problem 2 - frequency-severity Monte Carlo for Layer 1 (2m xs 1m, QS inures, AAL 6m).

Run:   python reinsurance/B/p2_layer_simulation/starter.py
Check: python check.py reinsurance B 2

Your manager's version of problem 1 is fixed below (Pareto above 450k, alpha 2.22), so a slip in
problem 1 does not carry forward. Amounts are gross, 2026Q3 money, unless a name says net.
"""
import pathlib

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "check.py").exists())
RI = ROOT / "data" / "corvane" / "output" / "reinsurance"

# Assumption: leave AY2025 out of the frequency. Large BI claims report late, so 2025 is not complete yet.
EXCLUDE_2025 = True

# Manager's basis from problem 1
U = 450_000
ALPHA = 2.22
# Layer 1 of the 2026 programme (reinsurance/A)
QS = 0.20
RETENTION, LIMIT = 1_000_000, 2_000_000
AAL = 6_000_000                     # limit x (1 + 2 reinstatements)
BURNING_COST_A = 1_016_000          # reinsurance/A problem 4: expected loss (Base, 2020 in)
# Simulation settings: keep these, the checker uses the same
N_YEARS = 100_000
SEED = 2026


def load_as_if() -> pd.DataFrame:
    """Given: the as-if listing (2026Q3 money) with accident_year and as_if columns."""
    lst = pd.read_csv(RI / "large_loss_listing.csv", parse_dates=["loss_date"])
    idx = pd.read_csv(RI / "claims_inflation_index.csv")
    m = dict(zip(idx["quarter"], idx["index"]))
    q = lst["loss_date"].dt.year.astype(str) + "Q" + lst["loss_date"].dt.quarter.astype(str)
    out = lst[["loss_ref", "accident_year", "status", "incurred"]].copy()
    out["as_if"] = out["incurred"] * m["2026Q3"] / q.map(m)
    return out


def load_vehicle_years() -> dict:
    """Given: {year: earned vehicle-years}, 2019-2025 actual, 2026 plan."""
    g = pd.read_csv(RI / "gnpi_by_year.csv")
    return dict(zip(g["year"], g["earned_vehicle_years"]))


def frequency(as_if: pd.DataFrame, vehicle_years: dict, u: float, exclude_2025: bool) -> float:
    """Expected number of losses above u in 2026 (Poisson mean lambda).

    Exposure-weighted: (number of as-if losses > u in the years used) / (vehicle-years in those years)
    x 2026 plan vehicle-years. Years used: 2019-2025, or 2019-2024 if exclude_2025.
    """
    years = [y for y in range(2019, 2026) if not (exclude_2025 and y == 2025)]
    n = ((as_if["as_if"] > u) & as_if["accident_year"].isin(years)).sum()
    return n / sum(vehicle_years[y] for y in years) * vehicle_years[2026]


def simulate_layer_annual(lam, alpha, u, retention, limit, aal, n_years, rng, qs=QS) -> np.ndarray:
    """Simulate n_years of Layer 1 and return a numpy array of annual recoveries (length n_years).

    For each simulated year:
      1. number of large losses ~ Poisson(lam)            rng.poisson(lam, n_years)
      2. each loss X ~ Pareto above u:  X = u * U**(-1/alpha), U ~ uniform(0, 1]
                                        (careful: rng.pareto(alpha) is the LOMAX, i.e. X/u - 1)
      3. the layer applies to the cedant's net-of-QS share: min(limit, max(0, (1 - qs) * X - retention))
      4. add the layer losses up by year, then cap each year at the AAL
    Do it without a Python loop over years: draw ALL the losses at once, label each with its year
    (np.repeat(np.arange(n_years), counts)), then np.bincount(year, weights=..., minlength=n_years).
    Use only the rng you are given (no np.random.seed, no new default_rng inside).
    """
    counts = rng.poisson(lam, n_years)
    x = u * (1.0 - rng.random(counts.sum())) ** (-1.0 / alpha)     # 1 - U is in (0, 1]: no division by zero
    year = np.repeat(np.arange(n_years), counts)
    per_loss = np.minimum(limit, np.maximum(0.0, (1 - qs) * x - retention))
    annual = np.bincount(year, weights=per_loss, minlength=n_years)
    return np.minimum(annual, aal)


def summarise(annual) -> dict:
    """Return {"mean": ..., "std": ..., "p_attach": ..., "q99": ...}:
    the mean and standard deviation (ddof=1) of the annual recoveries, the probability that the
    layer pays anything in a year, and the 99th percentile (1-in-100 year).
    """
    a = np.asarray(annual, float)
    return {"mean": a.mean(), "std": a.std(ddof=1), "p_attach": (a > 0).mean(), "q99": np.quantile(a, 0.99)}


if __name__ == "__main__":
    lam = frequency(load_as_if(), load_vehicle_years(), U, EXCLUDE_2025)
    rng = np.random.default_rng(SEED)
    annual = simulate_layer_annual(lam, ALPHA, U, RETENTION, LIMIT, AAL, N_YEARS, rng)
    s = summarise(annual)
    se = s["std"] / np.sqrt(N_YEARS)
    print(f"lambda (losses > {U:,.0f} a year in 2026): {lam:.3f}")
    print(f"expected annual Layer 1 loss: {s['mean']:,.0f}  (simulation standard error {se:,.0f})")
    print(f"standard deviation: {s['std']:,.0f}   CoV {s['std'] / s['mean']:.2f}")
    print(f"P(layer attaches in a year): {s['p_attach']:.1%}   1-in-100 year: {s['q99']:,.0f}")
    print(f"burning cost (reinsurance/A): {BURNING_COST_A:,.0f}   simulation / burning cost: {s['mean'] / BURNING_COST_A:.2f}")
