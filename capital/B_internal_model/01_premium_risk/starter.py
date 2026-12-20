"""
Capital B / P1: premium risk for the 2026 plan year (frequency-severity).

Run it:      python starter.py                 (from this folder; a few seconds)
Check it:    python check.py capital B 1       (from the repo root)

Reads data/capital_business_plan_2026.csv. Fill in every TODO and keep the
function names and arguments, because the checker imports them.

The model in one paragraph. Each simulated year is one possible 2026.
First draw the KIND of year: a frequency multiplier (busy or quiet roads)
and a severity multiplier (claims inflation higher or lower than planned),
shared by both lines. Then, for each line, draw how many attritional claims
there are and what each one costs, and add them up. Separately draw how
many large TPBI claims there are and what each costs. Total = attritional
OD + attritional TPBI + large.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "data" / "generate.py").exists())
PLAN = ROOT / "data" / "capital_business_plan_2026.csv"
SEED = 2026
N_SIMS = 10_000


# ---------------------------------------------------------------- given
def load_plan(path=PLAN) -> dict:
    """{(item, line): value}, e.g. plan[("claim_frequency", "OD")] -> 0.09"""
    df = pd.read_csv(path)
    return {(i, ln): float(v) for i, ln, v in zip(df["item"], df["line"], df["value"])}


# ---------------------------------------------------------------- TODO: deterministic part
def lognormal_params(mean: float, cv: float) -> tuple:
    """(mu, sigma) of the underlying normal, so that a lognormal has this mean and CV.
    rng.lognormal(mu, sigma) takes these, NOT the mean and SD of the claim cost."""
    # TODO
    raise NotImplementedError


def capped_pareto_mean(xm: float, alpha: float, cap: float) -> float:
    """E[min(X, cap)] for a single-parameter Pareto X with P(X > x) = (xm / x)^alpha, x >= xm."""
    # TODO
    raise NotImplementedError


def expected_losses(plan: dict) -> dict:
    """{'OD', 'TPBI', 'large', 'total'}: expected 2026 claims cost.
    Attritional = policies x frequency x mean severity. Large = large_frequency x capped Pareto mean."""
    # TODO
    raise NotImplementedError


# ---------------------------------------------------------------- TODO: simulation
def simulate_premium_losses(plan: dict, n_sims: int = N_SIMS, seed: int = SEED,
                            parameter_uncertainty: bool = True) -> pd.DataFrame:
    """One row per simulated year; columns attritional_OD, attritional_TPBI, large, total.

    rng = np.random.default_rng(seed), created HERE, once. Then:
      1. if parameter_uncertainty: one frequency multiplier per year ~ Gamma(mean 1, CV frequency_param_cv)
         and one severity multiplier per year ~ Lognormal(mean 1, SD inflation_param_sd).
         Otherwise both multipliers are 1.
      2. for each line: count ~ Poisson(policies x frequency x freq multiplier);
         each claim ~ Lognormal(mean_severity, severity_cv) x that year's severity multiplier;
         sum the claims of each year (no Python loop over 10,000 years: see Hint 2).
      3. large: count ~ Poisson(large_frequency); each claim ~ Pareto(large_threshold, large_pareto_alpha),
         capped at large_cap; sum per year.
    With parameter_uncertainty=False you get pure process risk: compare the two CVs.
    """
    # TODO
    raise NotImplementedError


def summarise(x) -> dict:
    """{'mean', 'sd', 'p75', 'p90', 'p95', 'p995'} of a 1-D array. sd with ddof=1;
    np.percentile default method (= Excel PERCENTILE.INC)."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    plan = load_plan()
    e = expected_losses(plan)
    print("expected:", {k: round(v) for k, v in e.items()})
    sims = simulate_premium_losses(plan)
    s = summarise(sims["total"])
    for k, v in s.items():
        print(f"{k:>5}: {v:,.0f}")
    s0 = summarise(simulate_premium_losses(plan, parameter_uncertainty=False)["total"])
    print(f"SD without parameter uncertainty: {s0['sd']:,.0f}")
    sims.to_csv(HERE / "premium_sims.csv", index=False)
    print("wrote premium_sims.csv")
