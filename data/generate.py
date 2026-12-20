"""
Synthetic motor insurer: Larkspur Motor Insurance (fictional).

Run from the repo root:   python data/generate.py

Every table gets its OWN random stream, derived from the master SEED and the
table name.  This means a new table can be added later without changing a
single number in the existing ones.  RULE: never edit an existing section's
logic or stream name; only append new sections.

Outputs (all CSV, written next to this file):
  core      policies.csv, claims.csv, claim_payments.csv, claim_valuations.csv
  pricing   rate_changes.csv, pricing_expense_profit_assumptions.csv
  pricing B rating_plan.csv, policy_features.csv,
            holdout_policies_2026.csv, holdout_claims_2026.csv
  capital   capital_balance_sheet.csv, capital_requirement_definition.csv
  capital B capital_business_plan_2026.csv, capital_cat_event_set.csv,
            capital_correlation_proposal.csv, capital_risk_appetite.csv
"""
from __future__ import annotations

import zlib
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20190101
OUT = Path(__file__).resolve().parent
CUTOFF = date(2025, 12, 31)          # data extract date (inclusive)
YEARS = list(range(2019, 2026))


def rng_for(name: str) -> np.random.Generator:
    """Independent, reproducible random stream per table."""
    return np.random.default_rng([SEED, zlib.crc32(name.encode())])


# --------------------------------------------------------------------------
# Rate history (deterministic).  Used by the premium generator, and written
# out as the pricing track's rate_changes.csv.
# --------------------------------------------------------------------------
RATE_CHANGES = [
    # effective_date, pct_change, status, description
    (date(2019, 4, 1), 0.020, "implemented", "Annual base rate review"),
    (date(2020, 7, 1), -0.020, "implemented", "COVID lockdown frequency give-back"),
    (date(2021, 4, 1), 0.015, "implemented", "Annual base rate review"),
    (date(2022, 1, 1), 0.040, "implemented", "Claims inflation response"),
    (date(2022, 10, 1), 0.060, "implemented", "Claims inflation response (parts and labour)"),
    (date(2023, 7, 1), 0.080, "implemented", "Claims inflation response (BI and repair costs)"),
    (date(2024, 4, 1), 0.065, "implemented", "Annual base rate review"),
    (date(2025, 1, 1), 0.040, "implemented", "Annual base rate review"),
    (date(2025, 7, 1), 0.030, "implemented", "Mid-year adjustment"),
    (date(2026, 1, 1), 0.025, "approved_not_yet_effective", "Approved by board Nov-2025; live 1-Jan-2026"),
]


def rate_index(d: date) -> float:
    idx = 1.0
    for eff, pct, status, _ in RATE_CHANGES:
        if status == "implemented" and eff <= d:
            idx *= 1 + pct
    return idx


AGE_BANDS = ["17-24", "25-34", "35-49", "50-64", "65+"]
AGE_RANGES = [(17, 24), (25, 34), (35, 49), (50, 64), (65, 85)]
TERRS = ["T1", "T2", "T3", "T4", "T5"]
TERR_P = [0.18, 0.22, 0.25, 0.20, 0.15]
# young drivers concentrate in the urban territory (T1) -> age/territory correlation
AGE_P_BY_TERR = {
    "T1": [0.22, 0.28, 0.25, 0.15, 0.10],
    "T2": [0.14, 0.24, 0.30, 0.20, 0.12],
    "T3": [0.10, 0.20, 0.32, 0.24, 0.14],
    "T4": [0.07, 0.16, 0.32, 0.28, 0.17],
    "T5": [0.05, 0.13, 0.30, 0.30, 0.22],
}
VG_P = [0.15, 0.25, 0.30, 0.20, 0.10]
POLICIES_PER_YEAR = {2019: 4800, 2020: 4700, 2021: 4900, 2022: 5100, 2023: 5300, 2024: 5500, 2025: 5700}

# the insurer's own (imperfect) rating structure
PREM_BASE = 1315.0
PREM_AGE = dict(zip(AGE_BANDS, [1.80, 1.25, 1.00, 0.92, 1.05]))
PREM_TERR = dict(zip(TERRS, [1.25, 1.10, 1.00, 0.92, 0.85]))
PREM_VG = {1: 0.80, 2: 0.90, 3: 1.00, 4: 1.15, 5: 1.35}

# "true" risk
FREQ = {"OD": 0.075, "TPBI": 0.022}
FREQ_AGE = dict(zip(AGE_BANDS, [2.10, 1.35, 1.00, 0.88, 1.12]))
FREQ_TERR = dict(zip(TERRS, [1.40, 1.15, 1.00, 0.88, 0.78]))
SEV_MEAN = {"OD": 3200.0, "TPBI": 22000.0}
SEV_SIGMA = {"OD": 0.80, "TPBI": 0.95}
SEV_TREND = {"OD": 0.065, "TPBI": 0.070}
SEV_VG_OD = {1: 0.75, 2: 0.90, 3: 1.00, 4: 1.20, 5: 1.45}
FREQ_TREND = -0.01
REF_DATE = date(2019, 7, 1)
LARGE_THRESHOLD = 250_000.0

CAT_EVENTS = [
    # id, date, territories -> claim probability, OD severity mean
    ("CAT2021-HAIL", date(2021, 6, 19), {"T2": 0.030, "T3": 0.045}, 4500.0),
    ("CAT2024-FLOOD", date(2024, 10, 27), {"T4": 0.050, "T5": 0.050}, 9000.0),
]


def yrs(d: date, ref: date = REF_DATE) -> float:
    return (d - ref).days / 365.25


def time_mult(d: date) -> float:
    m = (1 + FREQ_TREND) ** yrs(d)
    if date(2020, 3, 15) <= d <= date(2020, 12, 31):
        m *= 0.72
    elif date(2021, 1, 1) <= d <= date(2021, 6, 30):
        m *= 0.88
    return m


def anniversary(d: date) -> date:
    try:
        return d.replace(year=d.year + 1)
    except ValueError:  # 29 Feb
        return date(d.year + 1, 3, 1)


def band_of(age: int) -> str:
    for b, (lo, hi) in zip(AGE_BANDS, AGE_RANGES):
        if lo <= age <= hi:
            return b
    return AGE_BANDS[-1]


# --------------------------------------------------------------------------
# CORE 1: policies
# --------------------------------------------------------------------------
def make_policies() -> pd.DataFrame:
    rng = rng_for("policies")
    rows = []
    pid = 0
    for yr in YEARS:
        n = POLICIES_PER_YEAR[yr]
        ndays = (date(yr + 1, 1, 1) - date(yr, 1, 1)).days
        offs = np.sort(rng.integers(0, ndays, n))
        terr = rng.choice(TERRS, size=n, p=TERR_P)
        vg = rng.choice([1, 2, 3, 4, 5], size=n, p=VG_P)
        cancel = rng.random(n) < 0.07
        cancel_day = rng.integers(15, 331, n)
        noise = rng.lognormal(0.0, 0.04, n)
        band_u = rng.random(n)
        age_u = rng.random(n)
        for i in range(n):
            pid += 1
            start = date(yr, 1, 1) + timedelta(days=int(offs[i]))
            anniv = anniversary(start)
            term_days = (anniv - start).days
            p = np.cumsum(AGE_P_BY_TERR[terr[i]])
            b = int(np.searchsorted(p, band_u[i]))
            lo, hi = AGE_RANGES[b]
            age = lo + int(age_u[i] * (hi - lo + 1))
            full = (PREM_BASE * PREM_AGE[AGE_BANDS[b]] * PREM_TERR[terr[i]] * PREM_VG[int(vg[i])]
                    * rate_index(start) * noise[i])
            if cancel[i]:
                end = start + timedelta(days=int(cancel_day[i]))
                expo = (end - start).days / term_days
            else:
                end, expo = anniv, 1.0
            rows.append((f"P{pid:06d}", start, end, round(expo, 6), age, terr[i], int(vg[i]),
                         round(full * expo, 2), "Y" if cancel[i] else "N"))
    return pd.DataFrame(rows, columns=["policy_id", "start_date", "end_date", "written_exposure",
                                       "driver_age", "territory", "vehicle_group",
                                       "written_premium", "cancelled"])


# --------------------------------------------------------------------------
# CORE 2: claims (+ payments, + year-end valuations)
# --------------------------------------------------------------------------
def make_claims(pol: pd.DataFrame):
    rng = rng_for("claims")
    raw = []  # (policy_id, line, loss_date, ultimate, cat_id)
    mmax = 1.02
    for r in pol.itertuples(index=False):
        days = (r.end_date - r.start_date).days
        band = band_of(r.driver_age)
        for line in ("OD", "TPBI"):
            lam = FREQ[line] * FREQ_AGE[band] * FREQ_TERR[r.territory] * (days / 365.0) * mmax
            for _ in range(rng.poisson(lam)):
                ld = r.start_date + timedelta(days=int(rng.integers(0, days)))
                if rng.random() > time_mult(ld) / mmax:
                    continue
                raw.append([r.policy_id, line, ld, r.vehicle_group, None])
    # catastrophe events
    for cat_id, cdate, probs, sev in CAT_EVENTS:
        inforce = pol[(pol.start_date <= cdate) & (pol.end_date > cdate) & pol.territory.isin(probs)]
        for r in inforce.itertuples(index=False):
            if rng.random() < probs[r.territory]:
                raw.append([r.policy_id, "OD", cdate, r.vehicle_group, cat_id])

    claims, pays, vals = [], [], []
    cid = 0
    for policy_id, line, ld, vg, cat_id in sorted(raw, key=lambda x: (x[2], x[0], x[1])):
        # ---- ultimate cost
        if cat_id:
            mean = [c for c in CAT_EVENTS if c[0] == cat_id][0][3] * SEV_VG_OD[vg]
            sig = 0.6
        else:
            mean = SEV_MEAN[line] * (1 + SEV_TREND[line]) ** yrs(ld)
            if line == "OD":
                mean *= SEV_VG_OD[vg]
            sig = SEV_SIGMA[line]
        ult = rng.lognormal(np.log(mean) - sig ** 2 / 2, sig)
        large_draw = line == "TPBI" and rng.random() < 0.004
        if large_draw:
            ult = min(LARGE_THRESHOLD * (1 - rng.random()) ** (-1 / 1.8), 900_000.0)
        ult = max(round(ult, 2), 150.0)
        # ---- reporting
        if line == "OD":
            delay = rng.exponential(12)
        else:
            delay = rng.exponential(90) + (rng.exponential(400) if rng.random() < 0.10 else 0)
        rd = ld + timedelta(days=int(delay))
        # ---- payment schedule
        if line == "OD":
            t1 = rd + timedelta(days=int(5 + rng.exponential(30)))
            if rng.random() < 0.7:
                sched = [(t1, ult)]
            else:
                t2 = t1 + timedelta(days=int(10 + rng.exponential(60)))
                sched = [(t1, round(ult * 0.7, 2)), (t2, round(ult - round(ult * 0.7, 2), 2))]
        else:
            mean_settle = 4.0 if ult > 100_000 else 1.8
            settle_yrs = min(rng.lognormal(np.log(mean_settle) - 0.25, 0.7), 9.0)
            settle = rd + timedelta(days=int(60 + settle_yrs * 365))
            k = int(rng.integers(1, 6))
            span = (settle - rd).days
            times = sorted(rd + timedelta(days=int(30 + span * u)) for u in rng.random(k - 1)) + [settle]
            w = rng.random(k)
            w[-1] += 1.0  # final settlement is the biggest
            amts = np.round(ult * w / w.sum(), 2)
            amts[-1] = round(ult - amts[:-1].sum(), 2)
            sched = list(zip(times, amts.tolist()))
        # case-reserve adequacy (per claim); TPBI under-reserved early, improves with age
        base_adeq = 0.95 if line == "OD" else 0.80
        sd0 = 0.30 if line == "TPBI" else 0.10
        adeq_noise = rng.lognormal(-(sd0 ** 2) / 2, sd0)   # fixed per claim, shrinks with age

        if ld > CUTOFF or rd > CUTOFF:
            continue  # not yet occurred / IBNR: not in the extract
        cid += 1
        claim_id = f"C{cid:06d}"
        final_date = sched[-1][0]

        def snapshot(v: date):
            paid = round(sum(a for t, a in sched if t <= v), 2)
            if final_date <= v:
                return paid, 0.0, "closed"
            age_y = max(v.year - rd.year, 0)
            adeq = min(base_adeq + 0.05 * age_y, 1.0) * adeq_noise ** (0.6 ** age_y)
            case = max(round(ult * adeq - paid, -1), 100.0)
            return paid, case, "open"

        for vy in range(rd.year, CUTOFF.year + 1):
            v = date(vy, 12, 31)
            paid, case, st = snapshot(v)
            vals.append((claim_id, v, paid, case, round(paid + case, 2), st))
        for t, a in sched:
            if t <= CUTOFF:
                pays.append((claim_id, t, a))
        paid, case, st = snapshot(CUTOFF)
        paid_dates = [t for t, _ in sched if t <= CUTOFF]
        claims.append((claim_id, policy_id, line, ld, rd,
                       min(paid_dates) if paid_dates else None, max(paid_dates) if paid_dates else None,
                       paid, case, round(paid + case, 2), st,
                       "Y" if paid + case >= LARGE_THRESHOLD else "N", cat_id or ""))

    claims = pd.DataFrame(claims, columns=[
        "claim_id", "policy_id", "line", "loss_date", "report_date", "first_payment_date",
        "last_payment_date", "paid_to_date", "case_reserve", "incurred", "status",
        "large_loss_flag", "cat_event_id"])
    pays = pd.DataFrame(pays, columns=["claim_id", "payment_date", "amount"])
    vals = pd.DataFrame(vals, columns=["claim_id", "valuation_date", "paid_to_date",
                                       "case_reserve", "incurred", "status"])
    return claims, pays, vals


# --------------------------------------------------------------------------
# PRICING TRACK additions (deterministic)
# --------------------------------------------------------------------------
def make_rate_changes() -> pd.DataFrame:
    return pd.DataFrame(RATE_CHANGES, columns=["effective_date", "pct_change", "status", "description"])


def make_expense_profit() -> pd.DataFrame:
    rows = [
        ("commission", 0.125, "variable", "% of written premium"),
        ("premium_tax", 0.030, "variable", "% of written premium"),
        ("other_acquisition_variable", 0.020, "variable", "% of written premium (aggregator fees)"),
        ("general_expense_fixed", 0.075, "fixed", "% of current-level premium; treat as fixed per policy"),
        ("ulae_pct_of_loss", 0.060, "lae", "unallocated LAE as % of ultimate loss"),
        ("profit_and_contingencies", 0.050, "profit", "% of premium, target"),
        ("cat_load_pct_of_premium", 0.030, "cat", "long-run cat loss ratio from client's cat model"),
        ("rates_in_effect_months", 12, "term", "new rates expected to stay in force 12 months"),
        ("policy_term_months", 12, "term", "annual policies"),
    ]
    return pd.DataFrame(rows, columns=["item", "value", "type", "basis"])


# --------------------------------------------------------------------------
# PRICING TRACK B additions: current rating plan, extra rating features and a
# 2026 holdout year.  Added after track A; nothing above this line changed.
#
# How the extra features stay consistent with claims that already exist:
#   * The claims stream is re-run with a later cutoff (_replay_claims).  The
#     draws are identical to make_claims, so we know every policy's FULL-term
#     non-cat claim count, including claims after 31-Dec-2025.
#   * Each policy's features are drawn from their prior GIVEN that count
#     (rejection sampling on the Poisson likelihood).  The result is a joint
#     distribution in which the features genuinely predict frequency, with
#     multipliers FEAT_* normalised within each age band (so the marginal age
#     effect is unchanged).
#   * New 2026 business is simulated forward with the same multipliers.
# --------------------------------------------------------------------------
PLAN_EFFECTIVE = date(2026, 1, 1)
HOLDOUT_CUTOFF = date(2026, 12, 31)
HOLDOUT_NEW_POLICIES = 5900

NCD_LEVELS = list(range(10))  # 9 means 9 or more years
FEAT_NCD = [1.70, 1.48, 1.32, 1.20, 1.10, 1.03, 1.00, 0.99, 0.98, 0.97]
MILEAGE_MEDIAN, MILEAGE_SIGMA, MILEAGE_POWER = 7500.0, 0.45, 0.30
PAY_MONTHLY_P = dict(zip(AGE_BANDS, [0.60, 0.45, 0.35, 0.30, 0.25]))
FEAT_PAY_MONTHLY = 1.10
GENDER_M_P, FEAT_GENDER_M = 0.55, 1.15   # gender: in the data, NOT allowed in a UK rating plan


def plan_base_rate() -> float:
    return round(PREM_BASE * rate_index(date(2025, 12, 31)) * 1.025, 2)


def make_rating_plan() -> pd.DataFrame:
    rows = [("BASE", "ALL", "", "", plan_base_rate())]
    for b, (lo, hi) in zip(AGE_BANDS, AGE_RANGES):
        rows.append(("AGE_BAND", b, lo, hi if b != "65+" else 99, PREM_AGE[b]))
    rows += [("TERRITORY", t, "", "", PREM_TERR[t]) for t in TERRS]
    rows += [("VEHICLE_GROUP", str(v), v, v, PREM_VG[v]) for v in range(1, 6)]
    df = pd.DataFrame(rows, columns=["factor", "level", "low", "high", "value"])
    df["effective_date"] = PLAN_EFFECTIVE
    return df


def _ncd_prior(age: int) -> np.ndarray:
    cap = min(9, max(age - 17, 0))
    w = np.zeros(10)
    w[: cap + 1] = np.exp(0.6 * np.arange(cap + 1))
    w /= w.sum()
    u = np.zeros(10)
    u[: cap + 1] = 1.0 / (cap + 1)
    return 0.75 * w + 0.25 * u            # 25%: recent claim / lapsed / new to insurance


def _mileage_from_z(z):
    m = np.exp(np.log(MILEAGE_MEDIAN) + MILEAGE_SIGMA * np.asarray(z))
    return np.clip(np.round(m / 500.0) * 500.0, 1000.0, 30000.0)


def _feature_norm() -> dict:
    """E[multiplier | age band] under the prior, so FEAT_* don't move the age effect."""
    z = np.linspace(-8, 8, 40001)
    wz = np.exp(-z ** 2 / 2)
    wz /= wz.sum()
    e_mile = float(((_mileage_from_z(z) / MILEAGE_MEDIAN) ** MILEAGE_POWER * wz).sum())
    e_gen = 1 + (FEAT_GENDER_M - 1) * GENDER_M_P
    out = {}
    for b, (lo, hi) in zip(AGE_BANDS, AGE_RANGES):
        e_ncd = np.mean([_ncd_prior(a) @ np.array(FEAT_NCD) for a in range(lo, hi + 1)])
        e_pay = 1 + (FEAT_PAY_MONTHLY - 1) * PAY_MONTHLY_P[b]
        out[b] = e_ncd * e_mile * e_pay * e_gen
    return out


def _feature_mult(ncd, miles, monthly, male, band, norm):
    return (np.array(FEAT_NCD)[ncd] * (miles / MILEAGE_MEDIAN) ** MILEAGE_POWER
            * np.where(monthly, FEAT_PAY_MONTHLY, 1.0) * np.where(male, FEAT_GENDER_M, 1.0)
            / np.array([norm[b] for b in band]))


def _draw_features_prior(rng, ages):
    n = len(ages)
    bands = [band_of(int(a)) for a in ages]
    u = rng.random(n)
    ncd = np.array([int(np.searchsorted(np.cumsum(_ncd_prior(int(a))), x)) for a, x in zip(ages, u)])
    ncd = np.minimum(ncd, 9)
    miles = _mileage_from_z(rng.standard_normal(n))
    monthly = rng.random(n) < np.array([PAY_MONTHLY_P[b] for b in bands])
    male = rng.random(n) < GENDER_M_P
    vage = np.minimum(rng.poisson(6.0, n), 15)
    return bands, ncd, miles, monthly, male, vage


def _settlement(rng, line, ld, vg, cat_id):
    """Exactly the per-claim draws of make_claims, in the same order."""
    if cat_id:
        mean = [c for c in CAT_EVENTS if c[0] == cat_id][0][3] * SEV_VG_OD[vg]
        sig = 0.6
    else:
        mean = SEV_MEAN[line] * (1 + SEV_TREND[line]) ** yrs(ld)
        if line == "OD":
            mean *= SEV_VG_OD[vg]
        sig = SEV_SIGMA[line]
    ult = rng.lognormal(np.log(mean) - sig ** 2 / 2, sig)
    if line == "TPBI" and rng.random() < 0.004:
        ult = min(LARGE_THRESHOLD * (1 - rng.random()) ** (-1 / 1.8), 900_000.0)
    ult = max(round(ult, 2), 150.0)
    if line == "OD":
        delay = rng.exponential(12)
    else:
        delay = rng.exponential(90) + (rng.exponential(400) if rng.random() < 0.10 else 0)
    rd = ld + timedelta(days=int(delay))
    if line == "OD":
        t1 = rd + timedelta(days=int(5 + rng.exponential(30)))
        if rng.random() < 0.7:
            sched = [(t1, ult)]
        else:
            t2 = t1 + timedelta(days=int(10 + rng.exponential(60)))
            sched = [(t1, round(ult * 0.7, 2)), (t2, round(ult - round(ult * 0.7, 2), 2))]
    else:
        mean_settle = 4.0 if ult > 100_000 else 1.8
        settle_yrs = min(rng.lognormal(np.log(mean_settle) - 0.25, 0.7), 9.0)
        settle = rd + timedelta(days=int(60 + settle_yrs * 365))
        k = int(rng.integers(1, 6))
        span = (settle - rd).days
        times = sorted(rd + timedelta(days=int(30 + span * u)) for u in rng.random(k - 1)) + [settle]
        w = rng.random(k)
        w[-1] += 1.0
        amts = np.round(ult * w / w.sum(), 2)
        amts[-1] = round(ult - amts[:-1].sum(), 2)
        sched = list(zip(times, amts.tolist()))
    base_adeq = 0.95 if line == "OD" else 0.80
    sd0 = 0.30 if line == "TPBI" else 0.10
    adeq_noise = rng.lognormal(-(sd0 ** 2) / 2, sd0)
    return dict(line=line, loss_date=ld, report_date=rd, ult=ult, sched=sched,
                base_adeq=base_adeq, adeq_noise=adeq_noise, cat_id=cat_id or "")


def _snapshot(c: dict, v: date):
    """Same valuation rule as make_claims."""
    sched, rd = c["sched"], c["report_date"]
    paid = round(sum(a for t, a in sched if t <= v), 2)
    if sched[-1][0] <= v:
        return paid, 0.0, "closed"
    age_y = max(v.year - rd.year, 0)
    adeq = min(c["base_adeq"] + 0.05 * age_y, 1.0) * c["adeq_noise"] ** (0.6 ** age_y)
    return paid, max(round(c["ult"] * adeq - paid, -1), 100.0), "open"


def _replay_claims(pol: pd.DataFrame) -> list[dict]:
    """Re-run the 'claims' stream with NO cutoff: every simulated claim, same draws as make_claims."""
    rng = rng_for("claims")
    raw = []
    mmax = 1.02
    for r in pol.itertuples(index=False):
        days = (r.end_date - r.start_date).days
        band = band_of(r.driver_age)
        for line in ("OD", "TPBI"):
            lam = FREQ[line] * FREQ_AGE[band] * FREQ_TERR[r.territory] * (days / 365.0) * mmax
            for _ in range(rng.poisson(lam)):
                ld = r.start_date + timedelta(days=int(rng.integers(0, days)))
                if rng.random() > time_mult(ld) / mmax:
                    continue
                raw.append([r.policy_id, line, ld, r.vehicle_group, None])
    for cat_id, cdate, probs, sev in CAT_EVENTS:
        inforce = pol[(pol.start_date <= cdate) & (pol.end_date > cdate) & pol.territory.isin(probs)]
        for r in inforce.itertuples(index=False):
            if rng.random() < probs[r.territory]:
                raw.append([r.policy_id, "OD", cdate, r.vehicle_group, cat_id])
    out = []
    for policy_id, line, ld, vg, cat_id in sorted(raw, key=lambda x: (x[2], x[0], x[1])):
        c = _settlement(rng, line, ld, vg, cat_id)
        c["policy_id"] = policy_id
        out.append(c)
    return out


def _expected_noncat(pol: pd.DataFrame) -> np.ndarray:
    """Full-term expected non-cat claim count per policy (both lines) under the original model."""
    d0 = date(2019, 1, 1)
    ndays = (date(2028, 1, 1) - d0).days
    tm = np.array([time_mult(d0 + timedelta(days=i)) for i in range(ndays)])
    cum = np.concatenate([[0.0], np.cumsum(tm)])
    s = np.array([(d - d0).days for d in pol.start_date])
    e = np.array([(d - d0).days for d in pol.end_date])
    integral = cum[e] - cum[s]
    fa = np.array([FREQ_AGE[band_of(a)] for a in pol.driver_age])
    ft = np.array([FREQ_TERR[t] for t in pol.territory])
    return (FREQ["OD"] + FREQ["TPBI"]) * fa * ft * integral / 365.0


def make_policy_features(pol: pd.DataFrame, replay: list[dict]):
    rng = rng_for("policy_features")
    norm = _feature_norm()
    n_claims = pd.Series([c["policy_id"] for c in replay if not c["cat_id"]]).value_counts()
    n = pol.policy_id.map(n_claims).fillna(0).astype(int).to_numpy()
    lam = _expected_noncat(pol)
    mmax = max(FEAT_NCD) * (30000 / MILEAGE_MEDIAN) ** MILEAGE_POWER * FEAT_PAY_MONTHLY * FEAT_GENDER_M / min(norm.values())
    peak = np.where(n / lam >= mmax, mmax, n / lam)
    log_bound = n * np.log(np.maximum(peak, 1e-300)) - lam * peak
    ages = pol.driver_age.to_numpy()
    k = len(pol)
    res = {f: np.zeros(k, dtype=float) for f in ("ncd", "miles", "monthly", "male", "vage")}
    todo = np.arange(k)
    while len(todo):
        bands, ncd, miles, monthly, male, vage = _draw_features_prior(rng, ages[todo])
        m = _feature_mult(ncd, miles, monthly, male, bands, norm)
        logl = n[todo] * np.log(m) - lam[todo] * m
        acc = np.log(rng.random(len(todo))) < logl - log_bound[todo]
        idx = todo[acc]
        for f, v in (("ncd", ncd), ("miles", miles), ("monthly", monthly), ("male", male), ("vage", vage)):
            res[f][idx] = v[acc]
        todo = todo[~acc]
    return pd.DataFrame({
        "policy_id": pol.policy_id,
        "ncd_years": res["ncd"].astype(int),
        "annual_mileage": res["miles"].astype(int),
        "payment_frequency": np.where(res["monthly"] > 0, "Monthly", "Annual"),
        "vehicle_age": res["vage"].astype(int),
        "gender": np.where(res["male"] > 0, "M", "F"),
    })


def _plan_premium(age, terr, vg) -> float:
    return plan_base_rate() * PREM_AGE[band_of(age)] * PREM_TERR[terr] * PREM_VG[vg]


def make_holdout_2026(pol: pd.DataFrame, feats: pd.DataFrame, replay: list[dict]):
    """AY2026 holdout extract as at 31-Dec-2026: every policy in force during 2026
    (2025-written renewals' remaining cover + new 2026 business) and its 2026 claims."""
    norm = _feature_norm()
    # ---- new 2026 business (current plan premium, +/- underwriting noise)
    rng = rng_for("holdout_policies_2026")
    n = HOLDOUT_NEW_POLICIES
    offs = np.sort(rng.integers(0, 365, n))
    terr = rng.choice(TERRS, size=n, p=TERR_P)
    vg = rng.choice([1, 2, 3, 4, 5], size=n, p=VG_P)
    cancel = rng.random(n) < 0.07
    cancel_day = rng.integers(15, 331, n)
    noise = rng.lognormal(0.0, 0.04, n)
    band_u, age_u = rng.random(n), rng.random(n)
    ages = []
    for i in range(n):
        b = int(np.searchsorted(np.cumsum(AGE_P_BY_TERR[terr[i]]), band_u[i]))
        lo, hi = AGE_RANGES[b]
        ages.append(lo + int(age_u[i] * (hi - lo + 1)))
    bands, ncd, miles, monthly, male, vage = _draw_features_prior(rng, np.array(ages))
    rows = []
    first_id = int(pol.policy_id.str[1:].astype(int).max()) + 1
    for i in range(n):
        start = date(2026, 1, 1) + timedelta(days=int(offs[i]))
        anniv = anniversary(start)
        if cancel[i]:
            end = start + timedelta(days=int(cancel_day[i]))
            expo = (end - start).days / (anniv - start).days
        else:
            end, expo = anniv, 1.0
        prem = _plan_premium(ages[i], terr[i], int(vg[i])) * noise[i] * expo
        rows.append((f"P{first_id + i:06d}", start, end, round(expo, 6), ages[i], terr[i], int(vg[i]),
                     round(prem, 2), "Y" if cancel[i] else "N",
                     int(ncd[i]), int(miles[i]), "Monthly" if monthly[i] else "Annual", int(vage[i]),
                     "M" if male[i] else "F"))
    cols = list(pol.columns) + ["ncd_years", "annual_mileage", "payment_frequency", "vehicle_age", "gender"]
    new = pd.DataFrame(rows, columns=cols)
    old = pol[(pol.end_date > date(2026, 1, 1))].merge(feats, on="policy_id")
    hp = pd.concat([old[cols], new], ignore_index=True)

    # ---- claims: renewals' 2026 claims from the replayed stream, new business simulated forward
    rng = rng_for("holdout_claims_2026")
    recs = [c for c in replay if not c["cat_id"] and date(2026, 1, 1) <= c["loss_date"] <= HOLDOUT_CUTOFF]
    mm = _feature_mult(new.ncd_years.to_numpy(), new.annual_mileage.to_numpy().astype(float),
                       (new.payment_frequency == "Monthly").to_numpy(), (new.gender == "M").to_numpy(),
                       [band_of(a) for a in new.driver_age], norm)
    raw = []
    mmax = 1.02
    for r, m in zip(new.itertuples(index=False), mm):
        days = (r.end_date - r.start_date).days
        band = band_of(r.driver_age)
        for line in ("OD", "TPBI"):
            lam = FREQ[line] * FREQ_AGE[band] * FREQ_TERR[r.territory] * m * (days / 365.0) * mmax
            for _ in range(rng.poisson(lam)):
                ld = r.start_date + timedelta(days=int(rng.integers(0, days)))
                if rng.random() > time_mult(ld) / mmax:
                    continue
                raw.append([r.policy_id, line, ld, r.vehicle_group])
    for policy_id, line, ld, v in sorted(raw, key=lambda x: (x[2], x[0], x[1])):
        c = _settlement(rng, line, ld, v, None)
        c["policy_id"] = policy_id
        recs.append(c)
    out = []
    for c in sorted(recs, key=lambda c: (c["loss_date"], c["policy_id"], c["line"])):
        if c["loss_date"] > HOLDOUT_CUTOFF or c["report_date"] > HOLDOUT_CUTOFF:
            continue
        paid, case, st = _snapshot(c, HOLDOUT_CUTOFF)
        inc = round(paid + case, 2)
        out.append((c["policy_id"], c["line"], c["loss_date"], c["report_date"], paid, case, inc, st,
                    "Y" if inc >= LARGE_THRESHOLD else "N"))
    hc = pd.DataFrame(out, columns=["policy_id", "line", "loss_date", "report_date", "paid_to_date",
                                    "case_reserve", "incurred", "status", "large_loss_flag"])
    hc.insert(0, "claim_id", [f"H{i + 1:06d}" for i in range(len(hc))])
    return hp, hc


def main_pricing_b(pol: pd.DataFrame):
    replay = _replay_claims(pol)
    feats = make_policy_features(pol, replay)
    hp, hc = make_holdout_2026(pol, feats, replay)
    make_rating_plan().to_csv(OUT / "rating_plan.csv", index=False)
    feats.to_csv(OUT / "policy_features.csv", index=False)
    hp.to_csv(OUT / "holdout_policies_2026.csv", index=False)
    hc.to_csv(OUT / "holdout_claims_2026.csv", index=False)
    print(f"pricing B: features {len(feats):,}  holdout policies {len(hp):,}  holdout claims {len(hc):,}")


# --------------------------------------------------------------------------
# CAPITAL TRACK additions (deterministic: no random stream used)
# --------------------------------------------------------------------------
BOOKED_PAID_TAIL = 1.030   # reserving team's provisional paid tail beyond 84 months


def booked_claims_provision(claims: pd.DataFrame, vals: pd.DataFrame) -> float:
    """Best-estimate claims provision as booked: paid chain ladder, ex-cat,
    volume-weighted all-year LDFs, x BOOKED_PAID_TAIL. Cat claims are fully paid."""
    v = vals.merge(claims[["claim_id", "loss_date", "cat_event_id"]], on="claim_id")
    v = v[v.cat_event_id == ""]
    ay = pd.to_datetime(v.loss_date).dt.year
    age = (pd.to_datetime(v.valuation_date).dt.year - ay + 1) * 12
    tri = v.assign(ay=ay, age=age).pivot_table(index="ay", columns="age", values="paid_to_date", aggfunc="sum")
    tri = tri.reindex(index=YEARS, columns=[12 * k for k in range(1, len(YEARS) + 1)])
    ldfs = []
    for j in range(tri.shape[1] - 1):
        m = tri.iloc[:, j + 1].notna()
        ldfs.append(tri.iloc[:, j + 1][m].sum() / tri.iloc[:, j][m].sum())
    paid = ult = 0.0
    for i, y in enumerate(YEARS):
        k = len(YEARS) - 1 - i                      # column of the latest diagonal
        c = tri.loc[y].iloc[k]
        paid += c
        ult += c * float(np.prod(ldfs[k:])) * BOOKED_PAID_TAIL
    return ult - paid


def make_capital_balance_sheet(pol: pd.DataFrame, claims: pd.DataFrame, vals: pd.DataFrame) -> pd.DataFrame:
    nxt = CUTOFF + timedelta(days=1)
    upr = sum(r.written_premium * max((r.end_date - max(r.start_date, nxt)).days, 0) / (r.end_date - r.start_date).days
              for r in pol.itertuples(index=False))
    assets = [
        ("cash", 1_850_000.0, "Cash and deposits"),
        ("government_bonds", 11_200_000.0, "UK gilts, market value"),
        ("corporate_bonds", 7_400_000.0, "Investment-grade corporate bonds, market value"),
        ("premium_receivables", 2_600_000.0, "Premiums due from policyholders and brokers"),
        ("other_assets", 700_000.0, "Fixtures, prepayments, other"),
    ]
    liabs = [
        ("claims_provision", round(booked_claims_provision(claims, vals), 2),
         f"Best estimate of outstanding claims (paid chain ladder ex-cat, tail {BOOKED_PAID_TAIL:.3f}); undiscounted"),
        ("premium_provision", round(0.78 * upr, 2), "Best estimate of claims+expenses on unexpired cover (78% of UPR)"),
        ("risk_margin", 550_000.0, "Regulatory risk margin, per client"),
        ("other_liabilities", 1_150_000.0, "Creditors, tax, accruals"),
    ]
    rows = [(k, "asset", v, n) for k, v, n in assets]
    ta = round(sum(v for _, v, _ in assets), 2)
    rows.append(("total_assets", "total", ta, "Sum of assets"))
    rows += [(k, "liability", v, n) for k, v, n in liabs]
    tl = round(sum(v for _, v, _ in liabs), 2)
    rows.append(("total_liabilities", "total", tl, "Sum of liabilities"))
    rows.append(("own_funds", "own_funds", round(ta - tl, 2), "Total assets - total liabilities"))
    return pd.DataFrame(rows, columns=["item", "category", "amount", "note"])


def make_capital_requirement_definition() -> pd.DataFrame:
    rows = [
        ("risk_measure", "VaR", "Value at Risk"),
        ("confidence_level", "0.995", "99.5%, i.e. a 1-in-200 year event"),
        ("time_horizon_years", "1", "One-year horizon"),
        ("definition", "Capital requirement = the amount of own funds needed so that the probability of own funds "
         "falling below zero over the next 12 months is no more than 0.5%",
         "Regulator-style (Solvency II-like), simplified"),
        ("reserve_risk_simplified", "99.5th percentile of the reserve distribution minus the best estimate",
         "Stand-alone reserve risk capital; no diversification with other risks"),
        ("scr_excl_reserve_risk", "4200000", "Client's last return: premium, cat, market, counterparty and "
         "operational risk after diversification, excluding reserve risk (context only)"),
    ]
    return pd.DataFrame(rows, columns=["parameter", "value", "note"])


# --------------------------------------------------------------------------
# CAPITAL TRACK B additions: internal model inputs.
# Plan, correlations and appetite are deterministic; the cat event set uses
# its own stream "cat_event_set". Nothing above this line is touched.
# --------------------------------------------------------------------------
PLAN_RATE_CHANGE = 0.025          # approved, live 1-Jan-2026 (see RATE_CHANGES)
PLAN_VOLUME_GROWTH = 0.04
PLAN_LINE_SHARE = {"OD": 0.45, "TPBI": 0.55}
PLAN_FREQ = {"OD": 0.090, "TPBI": 0.022}           # attritional claims per policy-year
PLAN_SEV = {"OD": 5_200.0, "TPBI": 38_000.0}       # attritional mean severity, 2026 money
PLAN_SEV_CV = {"OD": 0.9, "TPBI": 0.7}
PLAN_INVEST_ASSETS = ("cash", "government_bonds", "corporate_bonds")
CAT_AAL_TARGET = 394_000.0


def make_business_plan(pol: pd.DataFrame, bs: pd.DataFrame) -> pd.DataFrame:
    wp25 = float(pol.loc[pd.to_datetime(pol.start_date).dt.year == 2025, "written_premium"].sum())
    n25 = POLICIES_PER_YEAR[2025]
    policies = round(n25 * (1 + PLAN_VOLUME_GROWTH))
    gwp = wp25 * (1 + PLAN_RATE_CHANGE) * (1 + PLAN_VOLUME_GROWTH)
    amt = dict(zip(bs["item"], bs["amount"]))
    invest = sum(amt[k] for k in PLAN_INVEST_ASSETS)
    rows = [
        ("policies", "ALL", policies, "plan", "Annual policies written in 2026 (2025 count + 4% growth)"),
    ]
    for ln in ("OD", "TPBI"):
        g = round(gwp * PLAN_LINE_SHARE[ln], 2)
        lr = policies * PLAN_FREQ[ln] * PLAN_SEV[ln] / g
        rows += [("gross_written_premium", ln, g, "plan", "2026 written premium (2025 + approved 2.5% rate + growth)"),
                 ("expected_attritional_loss_ratio", ln, round(lr, 6), "plan",
                  "Attritional claims / GWP; equals policies x frequency x mean severity / GWP")]
    rows += [
        ("expected_large_loss_ratio", "TPBI", None, "plan", "filled below: large_frequency x capped Pareto mean / GWP"),
        ("expense_ratio", "ALL", 0.28, "plan", "Commission, tax, acquisition, general expenses and ULAE, % of GWP"),
        ("cat_load", "ALL", 0.03, "plan", "Catastrophe allowance in the premium, % of GWP (pricing assumption)"),
        ("investment_return", "ALL", 0.02, "plan", "Expected return on cash and bonds, 2026"),
        ("investment_income", "ALL", round(0.02 * invest, 2), "plan", "investment_return x (cash + government + corporate bonds)"),
        ("claim_frequency", "OD", PLAN_FREQ["OD"], "model", "Attritional claims per policy-year"),
        ("claim_frequency", "TPBI", PLAN_FREQ["TPBI"], "model", "Attritional claims per policy-year"),
        ("mean_severity", "OD", PLAN_SEV["OD"], "model", "Attritional mean claim cost, 2026 money"),
        ("mean_severity", "TPBI", PLAN_SEV["TPBI"], "model", "Attritional mean claim cost, 2026 money"),
        ("severity_cv", "OD", PLAN_SEV_CV["OD"], "model", "Lognormal severity, coefficient of variation"),
        ("severity_cv", "TPBI", PLAN_SEV_CV["TPBI"], "model", "Lognormal severity, coefficient of variation"),
        ("frequency_param_cv", "ALL", 0.04, "model", "Parameter uncertainty: frequency multiplier ~ Gamma(mean 1, this CV), one draw per year, both lines"),
        ("inflation_param_sd", "ALL", 0.03, "model", "Parameter uncertainty: severity multiplier ~ Lognormal(mean 1, this SD), one draw per year, both lines"),
        ("large_threshold", "TPBI", 250_000.0, "model", "Large-loss threshold (as in claims.csv)"),
        ("large_frequency", "TPBI", 0.35, "model", "Large claims per year ~ Poisson(this)"),
        ("large_pareto_alpha", "TPBI", 2.2, "model", "Large severity ~ Pareto(threshold, alpha), single-parameter"),
        ("large_cap", "TPBI", 1_250_000.0, "model", "Per-claim cap applied to modelled large losses (largest credible claim for this book)"),
        ("other_risks_capital", "ALL", 400_000.0, "model", "Market, counterparty and operational risk capital (standard-formula estimate), not modelled internally"),
    ]
    df = pd.DataFrame(rows, columns=["item", "line", "value", "type", "note"])
    p = dict(zip(df["item"] + "|" + df["line"], df["value"]))
    xm, a, c = p["large_threshold|TPBI"], p["large_pareto_alpha|TPBI"], p["large_cap|TPBI"]
    sev = xm + xm / (a - 1) * (1 - (xm / c) ** (a - 1))
    df.loc[df.item == "expected_large_loss_ratio", "value"] = round(
        p["large_frequency|TPBI"] * sev / p["gross_written_premium|TPBI"], 6)
    return df


CAT_PERILS = [
    # code, peril, events, territories, base rate, base mean loss
    ("FL", "flood", 14, "T4;T5", 0.020, 140_000.0),
    ("HL", "hail", 12, "T2;T3", 0.035, 70_000.0),
    ("WS", "windstorm", 14, "T1;T2;T3;T4;T5", 0.030, 60_000.0),
    ("FZ", "freeze", 8, "T3;T4;T5", 0.030, 35_000.0),
]


def make_cat_event_set() -> pd.DataFrame:
    rng = rng_for("cat_event_set")
    rows = []
    for code, peril, k, terr, rate0, m0 in CAT_PERILS:
        u = rng.random(k)
        mean = m0 * (1 - u) ** (-1 / 1.9)
        rate = rate0 * rng.lognormal(0.0, 0.5, k) * (m0 / mean) ** 0.9
        cv = rng.uniform(0.5, 0.9, k)
        mx = rng.uniform(2.0, 3.5, k)
        for i in range(k):
            rows.append([f"{code}{i + 1:02d}", peril, terr, rate[i], mean[i], cv[i], mx[i]])
    df = pd.DataFrame(rows, columns=["event_id", "peril", "territories", "annual_rate", "mean_loss", "cv", "mxf"])
    df["annual_rate"] *= CAT_AAL_TARGET / float((df.annual_rate * df.mean_loss).sum())
    df["mean_loss"] = df.mean_loss.round(-2)
    df["sd_loss"] = (df.mean_loss * df.cv).round(-2)
    df["max_loss"] = (df.mean_loss * df.mxf).round(-3)
    df["annual_rate"] = df.annual_rate.round(6)
    return df[["event_id", "peril", "territories", "annual_rate", "mean_loss", "sd_loss", "max_loss"]]


def make_correlation_proposal() -> pd.DataFrame:
    src = "Consultant proposal Feb-2026: expert judgement, benchmarked to standard-formula non-life correlations"
    rows = [
        ("reserve", "premium", 0.50, "Same claims environment: inflation, court awards and claims handling hit old and new claims together", src),
        ("reserve", "cat", 0.25, "Severe-weather years strain claims handling and can coincide with reserve strengthening", src),
        ("premium", "cat", 0.25, "Bad weather raises attritional frequency (icy roads, poor visibility) as well as causing cat events", src),
    ]
    return pd.DataFrame(rows, columns=["risk_1", "risk_2", "correlation", "rationale", "source"])


def make_risk_appetite() -> pd.DataFrame:
    rows = [
        ("solvency_ratio_after_1in10", "The solvency ratio should remain above 150% after a 1-in-10 year event over the plan year.",
         1.50, 1.70, "min", "Board-approved Nov-2025"),
        ("solvency_ratio_current", "Solvency ratio (own funds / SCR) at the valuation date.",
         1.30, 1.50, "min", "Board-approved Nov-2025"),
        ("cat_1in200_pct_own_funds", "1-in-200 annual catastrophe loss in excess of the expected annual cat loss, as % of own funds.",
         0.15, 0.12, "max", "Board-approved Nov-2025"),
    ]
    df = pd.DataFrame(rows, columns=["metric", "statement", "limit", "early_warning_trigger", "direction", "status"])
    df["rag_rule"] = ("Green: on the safe side of the trigger. Amber: between trigger and limit. "
                      "Red: limit breached (board notification).")
    return df


def main():
    pol = make_policies()
    claims, pays, vals = make_claims(pol)
    pol.to_csv(OUT / "policies.csv", index=False)
    claims.to_csv(OUT / "claims.csv", index=False)
    pays.to_csv(OUT / "claim_payments.csv", index=False)
    vals.to_csv(OUT / "claim_valuations.csv", index=False)
    make_rate_changes().to_csv(OUT / "rate_changes.csv", index=False)
    make_expense_profit().to_csv(OUT / "pricing_expense_profit_assumptions.csv", index=False)
    make_capital_balance_sheet(pol, claims, vals).to_csv(OUT / "capital_balance_sheet.csv", index=False)
    make_capital_requirement_definition().to_csv(OUT / "capital_requirement_definition.csv", index=False)
    bs = make_capital_balance_sheet(pol, claims, vals)
    make_business_plan(pol, bs).to_csv(OUT / "capital_business_plan_2026.csv", index=False)
    make_cat_event_set().to_csv(OUT / "capital_cat_event_set.csv", index=False)
    make_correlation_proposal().to_csv(OUT / "capital_correlation_proposal.csv", index=False)
    make_risk_appetite().to_csv(OUT / "capital_risk_appetite.csv", index=False)
    print(f"policies {len(pol):,}  claims {len(claims):,}  payments {len(pays):,}  valuations {len(vals):,}")
    main_pricing_b(pol)


if __name__ == "__main__":
    main()
