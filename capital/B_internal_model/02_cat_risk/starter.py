"""
Capital B / P2: catastrophe risk from the client's event set.

Run it:      python starter.py                 (from this folder; a second or two)
Check it:    python check.py capital B 2       (from the repo root)

Reads data/capital_cat_event_set.csv: one row per modelled event with its
annual rate, mean loss, standard deviation of loss and maximum loss (the
exposure it can reach). Fill in every TODO and keep the function names and
arguments.

The model in one paragraph. Each event happens a Poisson number of times a
year at its own rate. Taken together, the events form one Poisson process
with rate = the sum of the rates, and each occurrence is event k with
probability rate_k / total rate. When an event happens, its loss is uncertain
("secondary uncertainty"): we use a beta distribution scaled to [0, max_loss]
with the event's mean and SD. The year's AGGREGATE loss adds up every event;
its OCCURRENCE loss is the largest single event.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "data" / "generate.py").exists())
EVENTS = ROOT / "data" / "capital_cat_event_set.csv"
SEED = 2026
N_SIMS = 10_000
RETURN_PERIODS = [5, 10, 25, 50, 100, 200, 250]


# ---------------------------------------------------------------- given
def load_events(path=EVENTS) -> pd.DataFrame:
    return pd.read_csv(path)


# ---------------------------------------------------------------- TODO
def beta_params(mean, sd, max_loss):
    """(a, b) of a beta distribution for the damage ratio loss / max_loss, by method of
    moments, so that max_loss x Beta(a, b) has the given mean and SD. Must work on arrays."""
    # TODO
    raise NotImplementedError


def aal(events: pd.DataFrame) -> float:
    """Average annual loss implied by the event set (no simulation)."""
    # TODO
    raise NotImplementedError


def simulate_cat(events: pd.DataFrame, n_sims: int = N_SIMS, seed: int = SEED) -> pd.DataFrame:
    """One row per simulated year: columns aggregate, max_event, n_events.

    rng = np.random.default_rng(seed), created HERE, once. Then:
      1. number of events in each year ~ Poisson(sum of annual_rate)
      2. which event each occurrence is: rng.choice with p = annual_rate / sum(annual_rate)
      3. loss of each occurrence = max_loss x Beta(a, b) of that event
      4. aggregate = sum of the year's losses; max_event = the largest (0 if no events)
    No Python loop over years: see Hint 2.
    """
    # TODO
    raise NotImplementedError


def ep_table(sims: pd.DataFrame, return_periods=RETURN_PERIODS) -> pd.DataFrame:
    """Index return_period; columns OEP (from max_event) and AEP (from aggregate).
    A 1-in-RP loss is the (1 - 1/RP) percentile of the annual distribution."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    ev = load_events()
    print(f"AAL (event set) {aal(ev):,.0f}")
    sims = simulate_cat(ev)
    print(f"AAL (simulated) {sims['aggregate'].mean():,.0f}")
    print(ep_table(sims).round(0))
    sims[["aggregate", "max_event"]].to_csv(HERE / "cat_sims.csv", index=False)
    print("wrote cat_sims.csv: paste both columns into starter.xlsx, sheet Sims, cell A2")
