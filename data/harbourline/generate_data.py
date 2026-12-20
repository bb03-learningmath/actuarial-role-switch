"""
Shared synthetic motor insurer: "Harbourline Motor".

Generates the CORE tables used by every role track:
    data/harbourline/policies.csv   one row per policy term (2019-2025 inceptions)
    data/harbourline/claims.csv     one row per claim, linked to policies.csv by policy_id

Run from the repo root:   python data/harbourline/generate_data.py
Fixed seed: same output every run (for a given numpy version).
The CSVs are committed, so you normally do NOT need to re-run this.

Core tables are deliberately CLEAN. Track-specific messy extracts are produced
by separate add-on scripts (e.g. generate_claims_ops.py) that only ADD files.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20260101
VALUATION_DATE = pd.Timestamp("2025-12-31")
DATA_DIR = Path(__file__).resolve().parent

YEARS = range(2019, 2026)
BASE_POLICIES = 7600
GROWTH = 1.06

TERRITORIES = ["T1", "T2", "T3", "T4", "T5", "T6"]
TERR_P = [0.24, 0.20, 0.18, 0.15, 0.13, 0.10]
TERR_FREQ = {"T1": 1.25, "T2": 1.12, "T3": 1.00, "T4": 0.85, "T5": 0.92, "T6": 0.80}
TERR_SEV = {"T1": 1.15, "T2": 1.05, "T3": 1.00, "T4": 0.92, "T5": 0.95, "T6": 0.90}

VGROUPS = ["VG1", "VG2", "VG3", "VG4", "VG5"]
VG_P = [0.20, 0.30, 0.25, 0.15, 0.10]
VG_FREQ = {"VG1": 0.95, "VG2": 1.00, "VG3": 1.00, "VG4": 1.06, "VG5": 1.12}
VG_SEV = {"VG1": 0.80, "VG2": 0.90, "VG3": 1.00, "VG4": 1.22, "VG5": 1.55}

# Cat events: (id, date, territories, claim probability per in-force policy)
CAT_EVENTS = [
    ("CAT01", "2020-07-14", ["T3"], 0.050),         # hailstorm
    ("CAT02", "2022-02-27", ["T5"], 0.045),         # coastal flood
    ("CAT03", "2023-11-05", ["T1"], 0.035),         # hailstorm
    ("CAT04", "2025-03-19", ["T2", "T3"], 0.030),   # windstorm
]

OD_FREQ = 0.072
TPBI_FREQ = 0.011
SEV_TREND = 0.045  # per year from 2019
LARGE_LOSS_THRESHOLD = 100_000


def age_freq_rel(age):
    return np.select(
        [age <= 24, age <= 34, age <= 49, age <= 64],
        [2.05, 1.30, 1.00, 0.86],
        default=1.02,
    )


def make_policies(rng):
    frames = []
    for y in YEARS:
        n = int(round(BASE_POLICIES * GROWTH ** (y - 2019)))
        start = pd.Timestamp(f"{y}-01-01")
        days_in_year = 366 if y % 4 == 0 else 365
        inception = start + pd.to_timedelta(rng.integers(0, days_in_year, n), unit="D")
        young = rng.random(n) < 0.09
        age = np.where(
            young,
            rng.integers(17, 25, n),
            np.clip(np.round(rng.normal(46, 14, n)), 21, 88),
        ).astype(int)
        terr = rng.choice(TERRITORIES, n, p=TERR_P)
        vg = rng.choice(VGROUPS, n, p=VG_P)
        frames.append(pd.DataFrame({
            "inception_date": inception, "driver_age": age,
            "territory": terr, "vehicle_group": vg, "uw_year": y,
        }))
    pol = pd.concat(frames, ignore_index=True)
    pol = pol.sort_values("inception_date", kind="stable").reset_index(drop=True)
    n = len(pol)
    pol.insert(0, "policy_id", [f"P{i:06d}" for i in range(1, n + 1)])
    pol["expiry_date"] = pol["inception_date"] + pd.Timedelta(days=364)
    cancelled = rng.random(n) < 0.06
    cancel_days = rng.integers(20, 330, n)
    pol["cancellation_date"] = pd.NaT
    pol.loc[cancelled, "cancellation_date"] = (
        pol.loc[cancelled, "inception_date"] + pd.to_timedelta(cancel_days[cancelled], unit="D")
    )
    end = pol["expiry_date"].where(pol["cancellation_date"].isna(), pol["cancellation_date"])
    end = end.clip(upper=VALUATION_DATE)
    days = (end - pol["inception_date"]).dt.days + 1
    pol["earned_exposure"] = (days.clip(lower=0) / 365.0).round(4)

    rel = (
        age_freq_rel(pol["driver_age"].to_numpy())
        * pol["territory"].map(TERR_FREQ).to_numpy()
        * pol["vehicle_group"].map(VG_FREQ).to_numpy()
        * (0.6 + 0.4 * pol["vehicle_group"].map(VG_SEV).to_numpy())
    )
    rate = 610 * rel * (1.035 ** (pol["uw_year"] - 2019)) * rng.lognormal(0, 0.08, n)
    pol["written_premium"] = rate.round(2)
    # Cancelled policies: written premium is pro-rated (simple short-rate ignored)
    term_frac = ((pol["cancellation_date"] - pol["inception_date"]).dt.days + 1) / 365.0
    pol.loc[cancelled, "written_premium"] = (
        pol.loc[cancelled, "written_premium"] * term_frac[cancelled]
    ).round(2)
    pol = pol[[
        "policy_id", "inception_date", "expiry_date", "cancellation_date",
        "earned_exposure", "driver_age", "territory", "vehicle_group", "written_premium",
    ]]
    return pol


def _claims_for_line(rng, pol, line):
    base = OD_FREQ if line == "OD" else TPBI_FREQ
    lam = (
        base
        * age_freq_rel(pol["driver_age"].to_numpy())
        * pol["territory"].map(TERR_FREQ).to_numpy()
        * pol["vehicle_group"].map(VG_FREQ).to_numpy()
        * pol["earned_exposure"].to_numpy()
    )
    counts = rng.poisson(lam)
    idx = np.repeat(np.arange(len(pol)), counts)
    c = pol.iloc[idx][["policy_id", "inception_date", "earned_exposure",
                       "territory", "vehicle_group"]].reset_index(drop=True)
    exposed_days = np.maximum((c["earned_exposure"] * 365).round().astype(int).to_numpy(), 1)
    c["loss_date"] = c["inception_date"] + pd.to_timedelta(
        (rng.random(len(c)) * exposed_days).astype(int), unit="D")
    c["line"] = line
    c["cat_event_id"] = ""
    return c


def _cat_claims(rng, pol):
    out = []
    end = pol["expiry_date"].where(pol["cancellation_date"].isna(), pol["cancellation_date"])
    for cat_id, d, terrs, p in CAT_EVENTS:
        d = pd.Timestamp(d)
        inforce = (pol["inception_date"] <= d) & (end >= d) & pol["territory"].isin(terrs)
        cand = pol[inforce]
        hit = cand[rng.random(len(cand)) < p]
        c = hit[["policy_id", "inception_date", "earned_exposure",
                 "territory", "vehicle_group"]].reset_index(drop=True)
        c["loss_date"] = d + pd.to_timedelta(rng.choice([0, 0, 0, 1, 2], len(c)), unit="D")
        c["line"] = "OD"
        c["cat_event_id"] = cat_id
        out.append(c)
    return pd.concat(out, ignore_index=True)


def make_claims(rng, pol):
    c = pd.concat([
        _claims_for_line(rng, pol, "OD"),
        _claims_for_line(rng, pol, "TPBI"),
        _cat_claims(rng, pol),
    ], ignore_index=True)
    n = len(c)
    od = (c["line"] == "OD").to_numpy()
    cat = (c["cat_event_id"] != "").to_numpy()

    # Reporting delay
    delay = np.where(
        od,
        np.floor(rng.exponential(5.5, n)),
        np.floor(rng.lognormal(np.log(18), 1.1, n)),
    )
    delay = np.where(cat, np.floor(rng.exponential(9, n)), delay)
    c["report_date"] = c["loss_date"] + pd.to_timedelta(delay.astype(int), unit="D")
    c = c[c["report_date"] <= VALUATION_DATE].reset_index(drop=True)  # IBNR excluded
    n = len(c)
    od = (c["line"] == "OD").to_numpy()
    cat = (c["cat_event_id"] != "").to_numpy()

    # Ultimate severity
    yrs = (c["loss_date"].dt.year - 2019).to_numpy() + c["loss_date"].dt.dayofyear.to_numpy() / 365
    trend = (1 + SEV_TREND) ** yrs
    vg_sev = c["vehicle_group"].map(VG_SEV).to_numpy()
    terr_sev = c["territory"].map(TERR_SEV).to_numpy()
    sev = np.where(
        od,
        rng.lognormal(np.log(2600), 0.78, n) * vg_sev * terr_sev,
        rng.lognormal(np.log(13500), 1.10, n) * (0.85 + 0.15 * vg_sev) * terr_sev,
    )
    sev = np.where(cat, rng.lognormal(np.log(4200), 0.45, n) * vg_sev, sev)
    sev = sev * trend
    nil = rng.random(n) < np.where(od, 0.035, 0.05)
    sev = np.where(nil, 0.0, sev)

    # Time to close from report (days)
    settle = np.where(
        od,
        rng.lognormal(np.log(28), 0.75, n),
        rng.lognormal(np.log(210), 0.85, n),
    )
    settle = np.where(nil, rng.lognormal(np.log(20), 0.6, n), settle)
    settle = np.ceil(settle * np.where(sev > 50_000, 1.8, 1.0)).astype(int)
    close = c["report_date"] + pd.to_timedelta(settle, unit="D")
    closed = (close <= VALUATION_DATE).to_numpy()
    c["status"] = np.where(closed, "Closed", "Open")

    # Paid / reserve at valuation
    age_frac = np.clip(
        ((VALUATION_DATE - c["report_date"]).dt.days.to_numpy() + 1) / np.maximum(settle, 1), 0, 1)
    paid_frac_open = np.clip(age_frac * rng.beta(2, 2.5, n), 0, 0.95)
    paid = np.where(closed, sev, sev * paid_frac_open)
    paid = np.where(od & ~closed & (rng.random(n) < 0.35), 0.0, paid)
    reserve_need = np.where(closed, 0.0, sev - paid)
    reserve = reserve_need * rng.lognormal(0.03, 0.25, n)
    # Open nil-to-be claims still carry an initial estimate
    reserve = np.where(~closed & nil, np.where(od, 1500.0, 8000.0) * rng.lognormal(0, 0.3, n), reserve)
    c["paid"] = np.round(paid, 2)
    c["case_reserve"] = np.round(np.where(closed, 0.0, reserve), 2)
    c["incurred"] = (c["paid"] + c["case_reserve"]).round(2)

    # Last payment date
    lp_closed = close - pd.to_timedelta(rng.integers(0, 6, n), unit="D")
    lp_closed = lp_closed.where(lp_closed >= c["report_date"], c["report_date"])
    span = np.maximum((VALUATION_DATE - c["report_date"]).dt.days.to_numpy(), 0)
    lp_open = c["report_date"] + pd.to_timedelta((rng.random(n) * span).astype(int), unit="D")
    lp = pd.Series(np.where(closed, lp_closed, lp_open), index=c.index)
    lp = pd.to_datetime(lp).where(c["paid"] > 0)
    c["last_payment_date"] = lp

    c["large_loss_flag"] = (c[["incurred"]].max(axis=1) > LARGE_LOSS_THRESHOLD).astype(int)
    c = c.sort_values(["report_date", "policy_id", "line"], kind="stable").reset_index(drop=True)
    c.insert(0, "claim_id", [f"C{i:07d}" for i in range(1, len(c) + 1)])
    return c[[
        "claim_id", "policy_id", "line", "loss_date", "report_date", "last_payment_date",
        "status", "paid", "case_reserve", "incurred", "large_loss_flag", "cat_event_id",
    ]]


def main():
    rng = np.random.default_rng(SEED)
    pol = make_policies(rng)
    claims = make_claims(rng, pol)
    date_fmt = "%Y-%m-%d"
    pol.to_csv(DATA_DIR / "policies.csv", index=False, date_format=date_fmt)
    claims.to_csv(DATA_DIR / "claims.csv", index=False, date_format=date_fmt)
    print(f"policies.csv: {len(pol):,} rows, earned exposure {pol['earned_exposure'].sum():,.0f}")
    print(f"claims.csv:   {len(claims):,} rows, incurred {claims['incurred'].sum():,.0f}")


if __name__ == "__main__":
    main()
