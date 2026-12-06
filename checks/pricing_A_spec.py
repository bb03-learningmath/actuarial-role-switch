"""Shared constants for pricing track A (builder + checker)."""
from __future__ import annotations

from datetime import date
from functools import lru_cache

from checks import reference_pricing_A as R

FOLDERS = {
    1: "01_earned_premium",
    2: "02_on_level",
    3: "03_ultimate_losses",
    4: "04_rate_indication",
    5: "05_glm_frequency",
}

# "Official" selections used to pre-fill later problems' inputs
OFFICIAL_INCLUDE_APPROVED = True
OFFICIAL_TREND = 0.055
OFFICIAL_EFF_DATE = date(2026, 4, 1)
TREND_LOW = 0.035
TREND_HIGH = 0.08


def ldf_names():
    a = R.AGES
    return [f"LDF_{a[j]}_{a[j + 1]}" for j in range(len(a) - 1)]


def cdf_names():
    return [f"CDF_{a}" for a in R.AGES]


def age_tag(band: str) -> str:
    return "AGE_" + band.replace("-", "_").replace("+", "P")


def terr_tag(t: str) -> str:
    return "TERR_" + t


@lru_cache(None)
def official_inputs() -> dict:
    ep = R.earned_by_year().earned_premium
    olf = R.on_level(OFFICIAL_INCLUDE_APPROVED).olf
    p3 = R.reference_p3()
    return {
        "olep": {y: float(ep[y] * olf[y]) for y in R.YEARS},
        "ult": {y: float(p3["cl"].ultimate[y]) for y in R.YEARS},
    }
