"""Synthetic UK-style motor insurer: shared data generator for every role track.

Run from the repo root:
    python data/corvane/generate.py            # writes data/corvane/output/ (core + all track extras)

Everything is driven by one fixed seed, so every run gives identical files.
Core tables use the stream rng(SEED). Track extras (data/corvane/extras/*.py) each use
their own derived stream, so adding a track never changes the core data.
See data/README.md for the data dictionary.
"""
from __future__ import annotations

import argparse
import importlib
import pathlib
import sys

import numpy as np
import pandas as pd

SEED = 25
VALUATION_DATE = pd.Timestamp("2025-12-31")
FIRST_YEAR, LAST_YEAR = 2019, 2025
HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_OUT = HERE / "output"

# ---------------------------------------------------------------- economics
# Claims inflation, % per year (applies to all heads of damage; BI-heavy, so
# it runs above CPI in 2022-2024).
CLAIMS_INFLATION = {2015: 0.025, 2016: 0.030, 2017: 0.040, 2018: 0.040,
                    2019: 0.045, 2020: 0.035, 2021: 0.050, 2022: 0.095,
                    2023: 0.110, 2024: 0.075, 2025: 0.060}
# Internal only: severities are drawn in "2026Q3 money" assuming 6% in 2026.
_INTERNAL_2026_RATE = 0.06

# Average written rate change, effective 1 January of each year.
RATE_CHANGES = {2019: 0.00, 2020: -0.02, 2021: 0.01, 2022: 0.04,
                2023: 0.14, 2024: 0.09, 2025: 0.03, 2026: 0.05}

# ---------------------------------------------------------------- portfolio
POLICIES_2019 = 38_000
GROWTH = 0.05
TERRITORIES = ["T1", "T2", "T3", "T4", "T5", "T6"]
TERR_P = [0.15, 0.20, 0.20, 0.20, 0.15, 0.10]
TERR_REL = dict(zip(TERRITORIES, [1.45, 1.15, 1.00, 0.95, 0.85, 0.90]))
VG_P = np.array([14, 14, 13, 12, 11, 10, 9, 7, 6, 4], float)
VG_P /= VG_P.sum()
BASE_PREMIUM = 520.0
CANCEL_RATE = 0.07

# Frequencies per vehicle-year (before relativities)
FREQ_OD = 0.065          # own-damage only accidents
FREQ_TP = 0.011          # attritional third-party bodily injury accidents
FREQ_LARGE = 0.00060     # large TPBI accidents (>= 250k in 2026 money)
P_OD_WITH_TP = 0.55      # TPBI accident also produces an OD claim
P_OD_WITH_LARGE = 0.70
P_TWO_CLAIMANTS = 0.25   # large accident with two injured third parties
PARETO_ALPHA = 2.0
PARETO_XM = 250_000.0
LARGE_CAP = 12_000_000.0

CAT_EVENTS = [  # id, name, start, territory, n_claims
    ("CAT2019-01", "Summer flash flood", "2019-08-09", "T5", 260),
    ("CAT2020-01", "Storm Dennis flooding", "2020-02-15", "T6", 340),
    ("CAT2022-01", "Storm Eunice", "2022-02-18", "T2", 520),
    ("CAT2023-01", "Hailstorm", "2023-06-11", "T3", 410),
    ("CAT2024-01", "Storm Henk flooding", "2024-01-02", "T4", 380),
]


def age_rel(age: np.ndarray) -> np.ndarray:
    return np.select([age <= 20, age <= 24, age <= 29, age <= 59, age <= 69],
                     [2.6, 1.8, 1.3, 1.0, 0.95], 1.15)


def lockdown_factor(dates: pd.DatetimeIndex) -> np.ndarray:
    d = np.asarray(dates, dtype="datetime64[D]")
    f = np.ones(len(d))
    f[(d >= np.datetime64("2020-03-23")) & (d <= np.datetime64("2020-06-30"))] = 0.55
    f[(d >= np.datetime64("2020-07-01")) & (d <= np.datetime64("2020-12-31"))] = 0.85
    f[(d >= np.datetime64("2021-01-01")) & (d <= np.datetime64("2021-03-31"))] = 0.70
    return f


# ---------------------------------------------------------------- helpers
def quarter_key(dates) -> pd.Series:
    d = pd.to_datetime(pd.Series(dates))
    return d.dt.year.astype(str) + "Q" + d.dt.quarter.astype(str)


def build_index(rng) -> pd.DataFrame:
    rows, level = [], 100.0
    for y in range(2015, LAST_YEAR + 1):
        for q in range(1, 5):
            if not (y == 2015 and q == 1):
                level *= (1 + CLAIMS_INFLATION[y]) ** 0.25 * (1 + rng.normal(0, 0.002))
            rows.append({"quarter": f"{y}Q{q}", "year": y, "q": q,
                         "index": round(level, 2)})
    return pd.DataFrame(rows)


def to_nominal_factor(index: pd.DataFrame, loss_dates) -> np.ndarray:
    """Factor converting 2026Q3 money to money of the loss quarter."""
    idx = dict(zip(index["quarter"], index["index"]))
    ref = idx[f"{LAST_YEAR}Q4"] * (1 + _INTERNAL_2026_RATE) ** 0.75
    return quarter_key(loss_dates).map(idx).to_numpy() / ref


def days(td) -> np.ndarray:
    return np.asarray(td, dtype="timedelta64[D]").astype(int)


# ---------------------------------------------------------------- policies
def build_policies(rng) -> pd.DataFrame:
    frames = []
    rate_level = 1.0
    for y in range(FIRST_YEAR, LAST_YEAR + 1):
        rate_level *= 1 + RATE_CHANGES[y]
        n = int(round(POLICIES_2019 * (1 + GROWTH) ** (y - FIRST_YEAR)))
        start = pd.Timestamp(f"{y}-01-01")
        n_days = 366 if y % 4 == 0 else 365
        inc = start + pd.to_timedelta(rng.integers(0, n_days, n), unit="D")
        age = np.clip(np.round(rng.normal(46, 15, n)), 17, 89).astype(int)
        young = rng.random(n) < 0.06
        age[young] = rng.integers(17, 25, young.sum())
        terr = rng.choice(TERRITORIES, n, p=TERR_P)
        vg = rng.choice(np.arange(1, 11), n, p=VG_P)
        rel = age_rel(age) * pd.Series(terr).map(TERR_REL).to_numpy() * (0.8 + 0.06 * (vg - 1))
        annual = BASE_PREMIUM * rel * rate_level * rng.lognormal(0, 0.08, n)
        expiry = inc + pd.Timedelta(days=365)
        cancelled = rng.random(n) < CANCEL_RATE
        canc = pd.Series(pd.NaT, index=range(n), dtype="datetime64[ns]")
        canc[cancelled] = inc[cancelled] + pd.to_timedelta(rng.integers(10, 365, cancelled.sum()), unit="D")
        frames.append(pd.DataFrame({"inception_date": inc, "expiry_date": expiry,
                                    "cancellation_date": canc.to_numpy(), "driver_age": age,
                                    "territory": terr, "vehicle_group": vg,
                                    "annual_premium": annual, "underwriting_year": y}))
    p = pd.concat(frames, ignore_index=True).sort_values("inception_date", kind="stable")
    p = p.reset_index(drop=True)
    p.insert(0, "policy_id", [f"P{i:07d}" for i in range(1, len(p) + 1)])
    end = p["cancellation_date"].fillna(p["expiry_date"])
    p["exposure"] = (days(end - p["inception_date"]) / 365).round(4)
    p["written_premium"] = (p["annual_premium"] * p["exposure"]).round(2)
    earned_end = end.clip(upper=VALUATION_DATE + pd.Timedelta(days=1))
    p["earned_exposure"] = (np.clip(days(earned_end - p["inception_date"]), 0, None) / 365).round(4)
    p["_end"] = end
    p["_rel_freq"] = (age_rel(p["driver_age"].to_numpy())
                      * p["territory"].map({"T1": 1.30, "T2": 1.10, "T3": 1.00, "T4": 0.95,
                                            "T5": 0.85, "T6": 0.90}).to_numpy())
    return p


# ---------------------------------------------------------------- claims
def draw_accidents(rng, pol: pd.DataFrame, freq: float, use_rel=True) -> pd.DataFrame:
    end = pol["_end"].clip(upper=VALUATION_DATE + pd.Timedelta(days=1))
    span = np.clip(days(end - pol["inception_date"]), 0, None)
    lam = freq * span / 365 * (pol["_rel_freq"].to_numpy() if use_rel else 1.0)
    k = rng.poisson(lam)
    ix = np.repeat(np.arange(len(pol)), k)
    off = np.floor(rng.random(len(ix)) * span[ix]).astype(int)
    dates = pol["inception_date"].to_numpy()[ix] + off.astype("timedelta64[D]")
    keep = rng.random(len(ix)) < lockdown_factor(dates)
    return pd.DataFrame({"pol_ix": ix[keep], "loss_date": pd.to_datetime(dates[keep])})


def build_claims(rng, pol: pd.DataFrame, index: pd.DataFrame):
    occ_parts = []
    # attritional OD-only
    a = draw_accidents(rng, pol, FREQ_OD)
    a["kind"] = "OD"
    occ_parts.append(a)
    b = draw_accidents(rng, pol, FREQ_TP)
    b["kind"] = "TP"
    occ_parts.append(b)
    c = draw_accidents(rng, pol, FREQ_LARGE, use_rel=False)
    c["kind"] = "LARGE"
    occ_parts.append(c)
    # catastrophe events: OD claims on policies in force in the territory
    cats = []
    for cid, _name, start, terr, n in CAT_EVENTS:
        d0 = pd.Timestamp(start)
        live = np.flatnonzero((pol["territory"].to_numpy() == terr)
                              & (pol["inception_date"].to_numpy() <= d0)
                              & (pol["_end"].to_numpy() > d0))
        chosen = rng.choice(live, n, replace=False)
        cats.append(pd.DataFrame({"pol_ix": chosen,
                                  "loss_date": d0 + pd.to_timedelta(rng.integers(0, 3, n), unit="D"),
                                  "kind": "CAT", "cat_event_id": cid}))
    occ_parts.extend(cats)
    occ = pd.concat(occ_parts, ignore_index=True)
    # one accident per policy per day (so policy_id + loss_date identifies an occurrence)
    occ = occ.sort_values(["pol_ix", "loss_date", "kind"]).drop_duplicates(["pol_ix", "loss_date"])
    occ = occ.sample(frac=1, random_state=rng.integers(1 << 31)).reset_index(drop=True)
    occ["occ_id"] = np.arange(len(occ))
    n = len(occ)
    vg = pol["vehicle_group"].to_numpy()[occ["pol_ix"]]
    nominal = to_nominal_factor(index, occ["loss_date"])

    # report delay is per occurrence (all heads reported together, roughly)
    delay_mean = occ["kind"].map({"OD": 12, "CAT": 20, "TP": 75, "LARGE": 150}).to_numpy()
    occ["report_date"] = occ["loss_date"] + pd.to_timedelta(np.round(rng.exponential(delay_mean)), unit="D")

    rows = []
    # OD heads
    has_od = (occ["kind"].isin(["OD", "CAT"]).to_numpy()
              | ((occ["kind"] == "TP").to_numpy() & (rng.random(n) < P_OD_WITH_TP))
              | ((occ["kind"] == "LARGE").to_numpy() & (rng.random(n) < P_OD_WITH_LARGE)))
    med = 2600 * (0.75 + 0.08 * (vg - 1))
    med = np.where(occ["kind"] == "CAT", 3800, med)
    sig = np.where(occ["kind"] == "CAT", 0.6, 0.85)
    od_real = np.minimum(rng.lognormal(np.log(med), sig), 80_000)
    od_real = np.where(occ["kind"] == "LARGE", np.minimum(od_real * 3, 80_000), od_real)
    od = occ.loc[has_od, ["occ_id", "pol_ix", "loss_date", "report_date", "kind"]].copy()
    od["line"] = "OD"
    od["ultimate"] = (od_real * nominal)[has_od]
    od["cat_event_id"] = occ.loc[has_od, "cat_event_id"] if "cat_event_id" in occ else None
    rows.append(od)
    # attritional TPBI
    tp = occ.loc[occ["kind"] == "TP", ["occ_id", "pol_ix", "loss_date", "report_date", "kind"]].copy()
    tp["line"] = "TPBI"
    tp["ultimate"] = np.minimum(rng.lognormal(np.log(8000), 1.05, len(tp)), 180_000) * nominal[tp.index]
    rows.append(tp)
    # large TPBI (possibly two claimants)
    lg = occ.loc[occ["kind"] == "LARGE", ["occ_id", "pol_ix", "loss_date", "report_date", "kind"]].copy()
    sev = np.minimum(PARETO_XM * rng.random(len(lg)) ** (-1 / PARETO_ALPHA), LARGE_CAP) * nominal[lg.index]
    two = rng.random(len(lg)) < P_TWO_CLAIMANTS
    share = np.where(two, rng.uniform(0.35, 0.8, len(lg)), 1.0)
    l1 = lg.copy()
    l1["line"], l1["ultimate"] = "TPBI", sev * share
    l2 = lg[two].copy()
    l2["line"], l2["ultimate"] = "TPBI", (sev * (1 - share))[two]
    l2["report_date"] = l2["report_date"] + pd.to_timedelta(rng.integers(0, 120, two.sum()), unit="D")
    rows += [l1, l2]

    cl = pd.concat(rows, ignore_index=True)
    cl = cl[cl["report_date"] <= VALUATION_DATE].reset_index(drop=True)
    m = len(cl)
    is_large = (cl["kind"] == "LARGE").to_numpy() & (cl["line"] == "TPBI").to_numpy()
    is_tp = (cl["line"] == "TPBI").to_numpy() & ~is_large
    # nil claims
    nil = (~is_large) & (rng.random(m) < 0.05)
    cl.loc[nil, "ultimate"] = 0.0
    cl["ultimate"] = cl["ultimate"].round(0)
    # settlement
    settle_lag = np.where(is_large, 500 + rng.exponential(900, m),
                          np.where(is_tp, 120 + rng.exponential(400, m), 20 + rng.exponential(60, m)))
    cl["settlement_date"] = cl["report_date"] + pd.to_timedelta(np.round(settle_lag), unit="D")
    # payments
    n_pay = np.where(is_large, rng.integers(3, 7, m), np.where(is_tp, rng.integers(1, 4, m), 1))
    n_pay = np.where(cl["ultimate"].to_numpy() == 0, 0, n_pay)
    pay_rows = []
    rep = cl["report_date"].to_numpy()
    set_ = cl["settlement_date"].to_numpy()
    ult = cl["ultimate"].to_numpy()
    for i in np.flatnonzero(n_pay):
        k = n_pay[i]
        span = max(int((set_[i] - rep[i]) / np.timedelta64(1, "D")) - 14, 1)
        offs = np.sort(rng.integers(14, 14 + span, k - 1)) if k > 1 else np.array([], int)
        dts = np.concatenate([rep[i] + offs.astype("timedelta64[D]"), [set_[i]]])
        w = rng.dirichlet(np.ones(k) * 2)
        amts = np.round(ult[i] * w, 2)
        amts[-1] = round(ult[i] - amts[:-1].sum(), 2)
        for d, a_ in zip(dts, amts):
            pay_rows.append((i, d, a_))
    pay = pd.DataFrame(pay_rows, columns=["row", "payment_date", "amount"])
    pay["payment_date"] = pd.to_datetime(pay["payment_date"])
    pay = pay[pay["payment_date"] <= VALUATION_DATE]
    paid = pay.groupby("row")["amount"].sum().reindex(range(m), fill_value=0.0).to_numpy()
    open_ = cl["settlement_date"].to_numpy() > np.datetime64(VALUATION_DATE)
    adequacy = np.where(is_large, rng.lognormal(np.log(0.85), 0.25, m),
                        np.where(is_tp, rng.lognormal(-0.04, 0.3, m), rng.normal(1.0, 0.1, m)))
    reserve = np.where(open_, np.maximum(ult * adequacy - paid, 0.02 * ult), 0.0)
    cl["paid_to_date"] = paid.round(2)
    cl["case_reserve"] = np.round(reserve, -1)
    cl["incurred"] = (cl["paid_to_date"] + cl["case_reserve"]).round(2)
    cl["status"] = np.where(open_, "Open", "Closed")
    cl.loc[open_, "settlement_date"] = pd.NaT
    first = pay.groupby("row")["payment_date"].min()
    last = pay.groupby("row")["payment_date"].max()
    cl["first_payment_date"] = first.reindex(range(m)).to_numpy()
    cl["last_payment_date"] = last.reindex(range(m)).to_numpy()
    cl["policy_id"] = pol["policy_id"].to_numpy()[cl["pol_ix"]]
    cl["large_loss_flag"] = (cl["incurred"] >= 250_000).astype(int)
    cl = cl.sort_values(["report_date", "loss_date", "occ_id", "line"]).reset_index()
    cl["claim_id"] = [f"C{i:07d}" for i in range(1, len(cl) + 1)]
    pay = pay.merge(cl[["index", "claim_id"]], left_on="row", right_on="index")
    pay = pay.sort_values(["payment_date", "claim_id"])[["claim_id", "payment_date", "amount"]]
    pay.insert(0, "payment_id", [f"PM{i:08d}" for i in range(1, len(pay) + 1)])
    return cl, pay


def earned_by_year(pol: pd.DataFrame) -> pd.DataFrame:
    out = []
    start = pol["inception_date"]
    end = pol["_end"]
    total = np.maximum(days(end - start), 1)
    for y in range(FIRST_YEAR, LAST_YEAR + 1):
        y0 = pd.Timestamp(f"{y}-01-01")
        y1 = pd.Timestamp(f"{y + 1}-01-01")
        ov = np.clip(days(end.clip(upper=y1) - start.clip(lower=y0)), 0, None)
        out.append({"year": y,
                    "gross_written_premium": pol.loc[pol["underwriting_year"] == y, "written_premium"].sum(),
                    "gross_earned_premium": (pol["written_premium"].to_numpy() * ov / total).sum(),
                    "earned_vehicle_years": ov.sum() / 365})
    return pd.DataFrame(out).round(2)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    index = build_index(rng)
    pol = build_policies(rng)
    claims, payments = build_claims(rng, pol, index)

    pol_out = pol[["policy_id", "inception_date", "expiry_date", "cancellation_date", "exposure",
                   "earned_exposure", "driver_age", "territory", "vehicle_group", "written_premium"]]
    claim_cols = ["claim_id", "policy_id", "line", "loss_date", "report_date", "first_payment_date",
                  "last_payment_date", "settlement_date", "status", "paid_to_date", "case_reserve",
                  "incurred", "large_loss_flag", "cat_event_id"]
    date_fmt = "%Y-%m-%d"
    pol_out.to_csv(out / "policies.csv", index=False, date_format=date_fmt)
    claims[claim_cols].to_csv(out / "claims.csv", index=False, date_format=date_fmt)
    payments.to_csv(out / "claim_payments.csv", index=False, date_format=date_fmt)
    index.to_csv(out / "claims_inflation_index.csv", index=False)
    pd.DataFrame([{"effective_date": f"{y}-01-01", "rate_change": r} for y, r in RATE_CHANGES.items()]
                 ).to_csv(out / "rate_changes.csv", index=False)
    pd.DataFrame(CAT_EVENTS, columns=["cat_event_id", "name", "start_date", "territory", "approx_claims"]
                 ).drop(columns="approx_claims").to_csv(out / "cat_events.csv", index=False)
    earned_by_year(pol).to_csv(out / "premium_by_year.csv", index=False)

    ctx = {"seed": SEED, "out": out, "valuation_date": VALUATION_DATE, "policies": pol_out,
           "claims": claims, "occ_internal": claims[["claim_id", "occ_id"]], "index": index,
           "premium_by_year": earned_by_year(pol), "rate_changes": RATE_CHANGES}
    sys.path.insert(0, str(HERE))
    for mod_path in sorted((HERE / "extras").glob("*.py")):
        if mod_path.name.startswith("_"):
            continue
        mod = importlib.import_module(f"extras.{mod_path.stem}")
        mod.build(ctx)

    print(f"policies {len(pol_out):,}  claims {len(claims):,}  payments {len(payments):,}  -> {out}")


if __name__ == "__main__":
    main()
