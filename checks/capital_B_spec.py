"""Shared constants for capital track B (builder + checker)."""
from __future__ import annotations

from checks import reference_capital_B as R

FOLDERS = {
    1: "01_premium_risk",
    2: "02_cat_risk",
    3: "03_aggregation",
    4: "04_stress_tests",
    5: "05_orsa_dashboard",
}
TRACK = R.TRACK
OFFICIAL_PREMIUM = TRACK / "official_premium_sims.csv"
OFFICIAL_CAT = TRACK / "official_cat_sims.csv"
OFFICIAL_MARGINALS = TRACK / "official_marginals.csv"
OFFICIAL_JOINT = TRACK / "official_joint_sims.csv"

PREMIUM_BASES = ["Expected loss", "Premium net of expenses"]
CAT_BASES = ["AEP", "OEP"]
OTHER_TREATMENTS = ["Add on (no diversification)", "Aggregate with an assumed correlation"]
INFL_BASES = ["One-off 5% step", "5 points a year, compounding"]
ONE_IN_TEN_BASES = R.ONE_IN_TEN_BASES
SENS_ROWS = [("Proposed", 1.0), ("Half", 0.5), ("Independent", 0.0)]

# The checker re-runs the learner's functions with more simulations than the official run,
# then compares with a much larger reference. Relative tolerances (about 4 SD of seed noise).
CHECK_N = {"premium": 100_000, "cat": 100_000, "copula": 200_000}
TOL_PREM = {"mean": 0.003, "sd": 0.012, "p75": 0.004, "p90": 0.005, "p95": 0.006, "p995": 0.008}
TOL_CAT = {"mean": 0.012, "OEP_10": 0.025, "OEP_100": 0.03, "OEP_200": 0.02,
           "AEP_10": 0.02, "AEP_100": 0.025, "AEP_200": 0.03}
TOL_COP = {"diversified": 0.025, "p90_total": 0.015, "sum_standalone": 0.015}
TOL_RHO = 0.02
