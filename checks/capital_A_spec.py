"""Shared constants for capital track A (builder + checker)."""
from __future__ import annotations

from checks import reference_capital_A as R

FOLDERS = {
    1: "01_paid_chain_ladder",
    2: "02_mack",
    3: "03_bootstrap",
    4: "04_capital_exhibit",
    5: "05_board_note",
}
TRACK = R.ROOT / "capital" / "A_reserve_risk"
OFFICIAL_TRIANGLE = TRACK / "paid_triangle_excat.csv"
TAIL_SCENARIOS = ["Low", "Base", "High", "Custom"]
RESERVE_BASES = ["Total outstanding", "IBNR only"]
CV_BASES = ["Reserve", "Ultimate"]
GOAL_SEEK_TARGET = 0.5

# bootstrap tolerances (relative), learner 10k sims vs 100k reference
TOL = {"mean": 0.015, "sd": 0.04, "p75": 0.015, "p95": 0.02, "p995": 0.025}
