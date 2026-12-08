"""
P1 - Frequency (Poisson) and OD severity (Gamma) GLMs for Larkspur's new rating plan.

Run it:      python starter.py              (from this folder)
Check it:    python check.py pricing B 1    (from the repo root)

Fill in every TODO; keep the function names, arguments and output column names.
The checker refits YOUR formulas on data built with YOUR banding functions, so any
sensible choice can pass; the decisions themselves are what Priya will review.
"""
from pathlib import Path

import numpy as np  # noqa: F401
import pandas as pd
import statsmodels.api as sm  # noqa: F401
import statsmodels.formula.api as smf  # noqa: F401

DATA = Path(__file__).resolve().parents[3] / "data"
TRAIN_FROM, TRAIN_TO = 2021, 2025           # policy years in the signed-off modelling extract
VALUATION = pd.Timestamp("2025-12-31")      # exposure and claims are as at this date

# ---- your decisions (keep these names) -------------------------------------
LARGE_CAP = None        # TODO: cap per claim in GBP (e.g. 100_000), or None for no cap. Must match LargeCap in starter.xlsx.

# statsmodels formulas. Columns available: see FACTOR_COLS, plus policy_year (frequency) / accident_year (severity).
# Use C(col, Treatment("level")) to choose base levels. Never use gender (see the brief).
FREQ_FORMULA = "claim_count ~ 1"            # TODO
SEV_FORMULA = "capped_incurred ~ 1"         # TODO (fitted on OD claims only)

FACTOR_COLS = ["driver_age", "age_band", "territory", "vehicle_group", "ncd_years", "ncd_group",
               "annual_mileage", "mileage_band", "payment_frequency", "vehicle_age", "gender"]


def load_data():
    """Given: (policies with the rating features merged on, claims)."""
    pol = pd.read_csv(DATA / "policies.csv", parse_dates=["start_date", "end_date"])
    pol = pol.merge(pd.read_csv(DATA / "policy_features.csv"), on="policy_id")
    clm = pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"])
    return pol, clm


# ---- banding: return a Series of STRING labels, same index as the input ------
def band_age(age: pd.Series) -> pd.Series:
    """Your driver-age bands (ages run 17-85). Every age must land in exactly one band."""
    # TODO
    raise NotImplementedError


def group_ncd(ncd: pd.Series) -> pd.Series:
    """Your no-claims-discount groups (ncd_years is 0-9, where 9 means 9 or more)."""
    # TODO
    raise NotImplementedError


def band_mileage(miles: pd.Series) -> pd.Series:
    """Your annual-mileage bands (1,000-30,000 miles)."""
    # TODO
    raise NotImplementedError


# ---- model data ------------------------------------------------------------
def build_frequency_data(policies, claims) -> pd.DataFrame:
    """One row per policy STARTED in TRAIN_FROM..TRAIN_TO with columns
      policy_id, policy_year, exposure, claim_count, and every column in FACTOR_COLS
    - exposure: car-years earned up to and including 31-Dec-2025 (as in pricing A P5)
    - claim_count: NON-cat claims on the policy (0 if none)
    - age_band / ncd_group / mileage_band: from your functions above
    - vehicle_group: as a STRING ("1".."5") so it is treated as categorical
    """
    # TODO
    raise NotImplementedError


def build_severity_data(policies, claims, cap) -> pd.DataFrame:
    """One row per NON-cat claim on those same policies, with columns
      claim_id, policy_id, accident_year, line, incurred, capped_incurred, and every column in FACTOR_COLS
    - capped_incurred = min(incurred, cap)  (just incurred if cap is None)
    """
    # TODO
    raise NotImplementedError


# ---- models ----------------------------------------------------------------
def fit_frequency(df):
    """Poisson GLM, log link, offset = log(exposure), formula FREQ_FORMULA. Return the fitted results."""
    # TODO
    raise NotImplementedError


def fit_od_severity(sev):
    """Gamma GLM with a LOG link, fitted to the OD rows of sev, formula SEV_FORMULA. Return the fitted results."""
    # TODO (primer in hints.md: the Gamma family's default link is NOT log)
    raise NotImplementedError


def od_share(sev) -> float:
    """OD capped incurred / total capped incurred (all non-cat lines)."""
    # TODO
    raise NotImplementedError


def relativities(res) -> dict:
    """Given: {column: {level: exp(coef)}} from a fitted formula GLM (base levels are absent = 1)."""
    out = {}
    for name, coef in res.params.items():
        if "[T." not in name:
            continue
        var = name.split("[T.")[0]
        if var.startswith("C("):
            var = var[2:].split(",")[0].rstrip(")")
        out.setdefault(var, {})[name.split("[T.")[1].rstrip("]")] = float(np.exp(coef))
    return out


def plan_relativities(freq_res, sev_res, share) -> dict:
    """Pure-premium relativity for every rating factor in either model, EXCLUDING the year controls:
         frequency relativity x (share x OD-severity relativity + (1 - share))
    (a factor that is only in one model has relativity 1 in the other). Same shape as relativities()."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    pol, clm = load_data()
    fd = build_frequency_data(pol, clm)
    sd = build_severity_data(pol, clm, LARGE_CAP)
    print(f"frequency rows {len(fd):,}  exposure {fd.exposure.sum():,.2f}  claims {fd.claim_count.sum():,}")
    print(f"severity: {len(sd):,} claims, {(sd.line == 'OD').sum():,} OD, OD share {od_share(sd):.4f}")
    fr = fit_frequency(fd)
    print(fr.summary())
    sr = fit_od_severity(sd)
    print(sr.summary())
    for col, d in sorted(plan_relativities(fr, sr, od_share(sd)).items()):
        print(f"  {col:<18}", {k: round(v, 3) for k, v in sorted(d.items())})
