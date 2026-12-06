"""
P5 - Poisson frequency GLM vs one-way relativities.

Run it:      python starter.py              (from this folder)
Check it:    python check.py pricing A 5    (from the repo root)

Fill in every TODO; keep the function names and arguments.
Relativity dictionaries use keys like "AGE:17-24", "AGE:65+", "TERR:T1".
"""
from pathlib import Path

import numpy as np  # noqa: F401  (you'll need np.log and np.exp)
import pandas as pd

DATA = Path(__file__).resolve().parents[3] / "data"
AGE_BANDS = ["17-24", "25-34", "35-49", "50-64", "65+"]
TERRITORIES = ["T1", "T2", "T3", "T4", "T5"]
BASE_AGE, BASE_TERR = "35-49", "T3"
VALUATION = pd.Timestamp("2025-12-31")
YEAR_FROM, YEAR_TO = 2021, 2025   # <- make these match Inputs in starter.xlsx


def load_data():
    """Given: returns (policies, claims) with dates parsed."""
    pol = pd.read_csv(DATA / "policies.csv", parse_dates=["start_date", "end_date"])
    clm = pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"])
    return pol, clm


def build_model_data(policies, claims, year_from, year_to) -> pd.DataFrame:
    """One row per policy that STARTED in year_from..year_to, with columns:
      age_band     '17-24','25-34','35-49','50-64','65+'  (pd.cut on driver_age)
      territory
      exposure     earned car-years up to 31-Dec-2025 = written_exposure x days in force to date / term days
                   (a policy written in Nov-2025 has only ~2 months of exposure so far)
      claim_count  number of NON-cat claims on the policy (0 if none)
    """
    # TODO
    raise NotImplementedError


def one_way_relativities(df) -> dict:
    """Frequency (claims / exposure) of each level divided by the base level's frequency,
    for age_band (base 35-49) and territory (base T3). Return {"AGE:17-24": ..., "TERR:T1": ..., ...}."""
    # TODO: groupby + sum, then divide
    raise NotImplementedError


def fit_poisson_glm(df):
    """Fit claim_count ~ age_band + territory, Poisson, log link, offset = log(exposure).
    Use Treatment("35-49") / Treatment("T3") so the base levels match Excel. Return the fitted results."""
    # TODO: import statsmodels.api as sm; import statsmodels.formula.api as smf
    raise NotImplementedError


def glm_relativities(results) -> dict:
    """exp(coefficient) for every non-base level, 1.0 for the base levels. Same keys as one_way_relativities."""
    # TODO: results.params is a Series; print it to see the parameter names
    raise NotImplementedError


if __name__ == "__main__":
    pol, clm = load_data()
    md = build_model_data(pol, clm, YEAR_FROM, YEAR_TO)
    print(md.head())
    ow = one_way_relativities(md)
    res = fit_poisson_glm(md)
    print(res.summary())
    gl = glm_relativities(res)
    print(f"{'level':<12}{'one-way':>10}{'GLM':>10}")
    for k in ow:
        print(f"{k:<12}{ow[k]:>10.4f}{gl[k]:>10.4f}")
