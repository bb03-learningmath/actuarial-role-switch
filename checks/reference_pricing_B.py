"""Reference calculations for pricing track B (GLM rating plan and rate change).
Used by the checker, the solution builder and the solution scripts.
(Reading this is equivalent to reading the solutions.)"""
from __future__ import annotations

import re
import warnings
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TRACK = ROOT / "pricing" / "B_glm_rating_plan"
OFFICIAL_CSV = TRACK / "official_relativities.csv"

TRAIN_FROM, TRAIN_TO = 2021, 2025
VALUATION = pd.Timestamp("2025-12-31")
HOLDOUT_YEAR = 2026
HOLDOUT_VALUATION = pd.Timestamp("2026-12-31")

FEATURES = ["ncd_years", "annual_mileage", "payment_frequency", "vehicle_age", "gender"]

# ------------------------------------------------------------------ official choices
OFFICIAL_CAP = 100_000.0
AGE_BANDS = ["17-24", "25-34", "35-49", "50-64", "65+"]
AGE_EDGES = [(17, 24), (25, 34), (35, 49), (50, 64), (65, 99)]
NCD_GROUPS = ["0", "1", "2-4", "5+"]
NCD_EDGES = [(0, 0), (1, 1), (2, 4), (5, 99)]
MILE_BANDS = ["0-5000", "5001-10000", "10001-15000", "15001+"]
MILE_EDGES = [(0, 5000), (5001, 10000), (10001, 15000), (15001, 999999)]
TERRS = ["T1", "T2", "T3", "T4", "T5"]
VGS = ["1", "2", "3", "4", "5"]
PAYS = ["Annual", "Monthly"]
BASES = {"age_band": "35-49", "territory": "T3", "ncd_group": "5+", "mileage_band": "5001-10000",
         "payment_frequency": "Annual", "vehicle_group": "3"}

OFFICIAL_FREQ_FORMULA = ('claim_count ~ C(age_band, Treatment("35-49")) + C(territory, Treatment("T3"))'
                         ' + C(ncd_group, Treatment("5+")) + C(mileage_band, Treatment("5001-10000"))'
                         ' + C(payment_frequency, Treatment("Annual")) + C(policy_year)')
OFFICIAL_SEV_FORMULA = 'capped_incurred ~ C(vehicle_group, Treatment("3")) + C(accident_year)'

# plan factor name -> (data column, levels, numeric edges or None)
PLAN_FACTORS = {
    "AGE_BAND": ("age_band", AGE_BANDS, AGE_EDGES),
    "TERRITORY": ("territory", TERRS, None),
    "VEHICLE_GROUP": ("vehicle_group", VGS, None),
    "NCD_GROUP": ("ncd_group", NCD_GROUPS, NCD_EDGES),
    "MILEAGE_BAND": ("mileage_band", MILE_BANDS, MILE_EDGES),
    "PAYMENT_FREQUENCY": ("payment_frequency", PAYS, None),
}

# rater (P3/P4)
TARGET_CHANGE = 0.06
TEST_POLICY = {"driver_age": 19, "territory": "T1", "vehicle_group": 4, "ncd_years": 0,
               "annual_mileage": 12000, "payment_frequency": "Monthly"}
DISL_EDGES = [-0.20, -0.10, 0.0, 0.10, 0.20, 0.30]      # 7 buckets: <-20%, [-20,-10), ..., >=+30%
CAP_SENS = [0.10, 0.15, 0.20, 0.25, 0.30]
OFFICIAL_CAP_UP, OFFICIAL_CAP_DOWN = 0.25, -0.15


# ------------------------------------------------------------------ banding (official)
def _band(x, edges, labels):
    x = pd.Series(x).astype(float)
    out = pd.Series(np.nan, index=x.index, dtype=object)
    for (lo, hi), lab in zip(edges, labels):
        out[(x >= lo) & (x <= hi)] = lab
    return out


def band_age(age):
    return _band(age, AGE_EDGES, AGE_BANDS)


def group_ncd(ncd):
    return _band(ncd, NCD_EDGES, NCD_GROUPS)


def band_mileage(miles):
    return _band(miles, MILE_EDGES, MILE_BANDS)


OFFICIAL_BANDERS = (band_age, group_ncd, band_mileage)


# ------------------------------------------------------------------ data
@lru_cache(None)
def policies() -> pd.DataFrame:
    p = pd.read_csv(DATA / "policies.csv", parse_dates=["start_date", "end_date"])
    return p.merge(pd.read_csv(DATA / "policy_features.csv"), on="policy_id")


@lru_cache(None)
def claims() -> pd.DataFrame:
    return pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"],
                       keep_default_na=False, na_values={"first_payment_date": [""]})


@lru_cache(None)
def holdout_policies() -> pd.DataFrame:
    return pd.read_csv(DATA / "holdout_policies_2026.csv", parse_dates=["start_date", "end_date"])


@lru_cache(None)
def holdout_claims() -> pd.DataFrame:
    return pd.read_csv(DATA / "holdout_claims_2026.csv", parse_dates=["loss_date", "report_date"])


@lru_cache(None)
def rating_plan() -> pd.DataFrame:
    return pd.read_csv(DATA / "rating_plan.csv", dtype={"level": str})


def current_base() -> float:
    rp = rating_plan()
    return float(rp.loc[rp.factor == "BASE", "value"].iloc[0])


def current_rels() -> dict:
    rp = rating_plan()
    out = {}
    for f in ("AGE_BAND", "TERRITORY", "VEHICLE_GROUP"):
        sub = rp[rp.factor == f]
        out[f] = dict(zip(sub.level.astype(str), sub.value.astype(float)))
    return out


def add_bands(df: pd.DataFrame, banders=OFFICIAL_BANDERS) -> pd.DataFrame:
    ba, gn, bm = banders
    df = df.copy()
    df["age_band"] = pd.Series(ba(df.driver_age.reset_index(drop=True))).astype(str).values
    df["ncd_group"] = pd.Series(gn(df.ncd_years.reset_index(drop=True))).astype(str).values
    df["mileage_band"] = pd.Series(bm(df.annual_mileage.reset_index(drop=True))).astype(str).values
    df["vehicle_group"] = df.vehicle_group.astype(int).astype(str)
    return df


FACTOR_COLS = ["driver_age", "age_band", "territory", "vehicle_group", "ncd_years", "ncd_group",
               "annual_mileage", "mileage_band", "payment_frequency", "vehicle_age", "gender"]


# ------------------------------------------------------------------ P1
def freq_data(banders=OFFICIAL_BANDERS) -> pd.DataFrame:
    p = policies()
    p = p[(p.start_date.dt.year >= TRAIN_FROM) & (p.start_date.dt.year <= TRAIN_TO)].copy()
    term = (p.end_date - p.start_date).dt.days
    elapsed = (np.minimum(p.end_date, VALUATION + pd.Timedelta(days=1)) - p.start_date).dt.days
    p["exposure"] = p.written_exposure * elapsed / term
    p["policy_year"] = p.start_date.dt.year
    c = claims()
    n = c[c.cat_event_id == ""].groupby("policy_id").size()
    p["claim_count"] = p.policy_id.map(n).fillna(0).astype(int)
    p = add_bands(p, banders)
    return p[["policy_id", "policy_year", "exposure", "claim_count"] + FACTOR_COLS].reset_index(drop=True)


def sev_data(cap: float | None, banders=OFFICIAL_BANDERS) -> pd.DataFrame:
    p = policies()
    p = p[(p.start_date.dt.year >= TRAIN_FROM) & (p.start_date.dt.year <= TRAIN_TO)]
    c = claims()
    c = c[(c.cat_event_id == "") & (c.incurred > 0)].merge(p, on="policy_id")
    c["accident_year"] = c.loss_date.dt.year
    c["capped_incurred"] = c.incurred if cap is None else np.minimum(c.incurred, cap)
    c = add_bands(c, banders)
    return c[["claim_id", "policy_id", "accident_year", "line", "incurred", "capped_incurred"]
             + FACTOR_COLS].reset_index(drop=True)


def fit_freq(df: pd.DataFrame, formula: str = OFFICIAL_FREQ_FORMULA):
    import statsmodels.api as sm
    import statsmodels.formula.api as smf
    return smf.glm(formula, data=df, family=sm.families.Poisson(), offset=np.log(df.exposure)).fit()


def fit_sev(df: pd.DataFrame, formula: str = OFFICIAL_SEV_FORMULA):
    import statsmodels.api as sm
    import statsmodels.formula.api as smf
    return smf.glm(formula, data=df, family=sm.families.Gamma(sm.families.links.Log())).fit()


_PNAME = re.compile(r'^(?:C\((?P<v1>\w+)(?:,.*)?\)|(?P<v2>\w+))\[T\.(?P<lv>[^\]]+)\]$')


def relativities(res) -> dict:
    """{column: {level: exp(coef)}} for categorical terms (base level absent = 1)."""
    out: dict = {}
    for name, coef in res.params.items():
        m = _PNAME.match(name)
        if m:
            var = m.group("v1") or m.group("v2")
            out.setdefault(var, {})[m.group("lv")] = float(np.exp(coef))
    return out


def formula_vars(formula: str) -> set:
    rhs = formula.split("~", 1)[1] if "~" in formula else formula
    return set(re.findall(r"[A-Za-z_]\w*", re.sub(r'Treatment\([^)]*\)|"[^"]*"|\'[^\']*\'', "", rhs))) - {"C", "np", "log", "Treatment"}


def od_share(sd: pd.DataFrame) -> float:
    """OD share of (capped) non-cat losses: the part of the cost that OD severity factors act on."""
    return float(sd.loc[sd.line == "OD", "capped_incurred"].sum() / sd.capped_incurred.sum())


def combine(sev_od_rel: float, share: float) -> float:
    """Pure-premium severity relativity when a factor moves OD severity only (TPBI flat)."""
    return share * sev_od_rel + (1 - share)


@lru_cache(None)
def official_fits():
    sd = sev_data(OFFICIAL_CAP)
    return fit_freq(freq_data()), fit_sev(sd[sd.line == "OD"].reset_index(drop=True)), od_share(sd)


@lru_cache(None)
def official_relativities_exact() -> dict:
    """{PLAN_FACTOR: {level: pure-premium relativity}} = frequency x combined severity, unrounded."""
    fr, sr, share = official_fits()
    rf, rs = relativities(fr), relativities(sr)
    out = {}
    for pf, (col, levels, _) in PLAN_FACTORS.items():
        out[pf] = {lv: rf.get(col, {}).get(lv, 1.0) * combine(rs.get(col, {}).get(lv, 1.0), share) for lv in levels}
    return out


def official_table() -> pd.DataFrame:
    rows = []
    for pf, (col, levels, edges) in PLAN_FACTORS.items():
        for i, lv in enumerate(levels):
            lo, hi = (edges[i] if edges else ("", ""))
            if pf == "VEHICLE_GROUP":
                lo = hi = int(lv)
            rows.append((pf, lv, lo, hi, round(official_relativities_exact()[pf][lv], 3)))
    return pd.DataFrame(rows, columns=["factor", "level", "low", "high", "relativity"])


@lru_cache(None)
def official_rels() -> dict:
    """The ROUNDED official relativities (from the shipped CSV if present)."""
    t = pd.read_csv(OFFICIAL_CSV, dtype={"level": str}) if OFFICIAL_CSV.exists() else official_table()
    out = {}
    for f, sub in t.groupby("factor"):
        out[f] = dict(zip(sub.level.astype(str), sub.relativity.astype(float)))
    return out


# ------------------------------------------------------------------ P2: holdout
SCOPES = ["All AY2026", "2026-written only"]


def holdout_data(scope: str = SCOPES[0], cap: float = OFFICIAL_CAP) -> pd.DataFrame:
    hp = holdout_policies().copy()
    if scope == SCOPES[1]:
        hp = hp[hp.start_date.dt.year == HOLDOUT_YEAR].copy()
    term = (hp.end_date - hp.start_date).dt.days
    a, b = pd.Timestamp(HOLDOUT_YEAR, 1, 1), pd.Timestamp(HOLDOUT_YEAR + 1, 1, 1)
    days = (np.minimum(hp.end_date, b) - np.maximum(hp.start_date, a)).dt.days.clip(lower=0)
    hp["exposure"] = hp.written_exposure * days / term
    hc = holdout_claims()
    hc = hc.assign(capped=np.minimum(hc.incurred, cap))
    hp["claim_count"] = hp.policy_id.map(hc.groupby("policy_id").size()).fillna(0).astype(int)
    hp["capped_loss"] = hp.policy_id.map(hc.groupby("policy_id").capped.sum()).fillna(0.0)
    hp = add_bands(hp)
    hp = hp[hp.exposure > 0].reset_index(drop=True)
    hp["pred_new"] = new_relativity(hp)
    hp["pred_current"] = current_relativity(hp)
    return hp


def new_relativity(df: pd.DataFrame, rels: dict | None = None) -> pd.Series:
    rels = rels or official_rels()
    out = pd.Series(1.0, index=df.index)
    for pf, (col, _, _) in PLAN_FACTORS.items():
        out *= df[col].astype(str).map(rels[pf]).astype(float)
    return out


def current_relativity(df: pd.DataFrame) -> pd.Series:
    cr = current_rels()
    return (df.age_band.map(cr["AGE_BAND"]) * df.territory.map(cr["TERRITORY"])
            * df.vehicle_group.astype(str).map(cr["VEHICLE_GROUP"])).astype(float)


def bucket_table(df: pd.DataFrame, sort_by: pd.Series, value_cols: list[str], n: int = 5,
                 exposure_col: str = "exposure") -> pd.DataFrame:
    """Sort by sort_by (ties by policy_id), equal-exposure buckets 1..n
    (bucket = ceil(n * cumulative exposure / total exposure)). For each value column:
    (sum value / sum exposure in bucket) / (sum value / sum exposure overall)."""
    d = df.assign(_k=np.asarray(sort_by, dtype=float)).sort_values(["_k", "policy_id"], kind="mergesort")
    cum = d[exposure_col].cumsum() / d[exposure_col].sum()
    d["bucket"] = np.clip(np.ceil(cum * n - 1e-12), 1, n).astype(int)
    g = d.groupby("bucket")
    out = pd.DataFrame({"exposure": g[exposure_col].sum()})
    for c in value_cols:
        overall = d[c].sum() / d[exposure_col].sum()
        out[c] = (g[c].sum() / g[exposure_col].sum()) / overall
    return out


def holdout_frame(scope=SCOPES[0]) -> pd.DataFrame:
    """Holdout with expected losses: pred_new_loss / pred_current_loss scaled so each sums to actual."""
    h = holdout_data(scope)
    tot = h.capped_loss.sum()
    for c in ("pred_new", "pred_current"):
        e = h.exposure * h[c]
        h[c + "_loss"] = e * tot / e.sum()
    return h


def lift(scope=SCOPES[0]) -> pd.DataFrame:
    h = holdout_frame(scope)
    return bucket_table(h, h.pred_new, ["capped_loss", "pred_new_loss"])


def double_lift(scope=SCOPES[0]) -> pd.DataFrame:
    h = holdout_frame(scope)
    return bucket_table(h, h.pred_new / h.pred_current, ["capped_loss", "pred_new_loss", "pred_current_loss"])


def ae_by(scope, col: str) -> dict:
    h = holdout_frame(scope)
    g = h.groupby(col)[["capped_loss", "pred_new_loss"]].sum()
    return (g.capped_loss / g.pred_new_loss).to_dict()


# ------------------------------------------------------------------ P3: rater
BOOK_BASES = ["Exclude cancelled", "All 2026-written"]
OFFICIAL_BOOK_BASIS = BOOK_BASES[0]


def book_all() -> pd.DataFrame:
    """Every policy written in 2026 (the Book sheet), in file order."""
    hp = holdout_policies()
    return hp[hp.start_date.dt.year == HOLDOUT_YEAR].reset_index(drop=True)


@lru_cache(None)
def book(basis: str = OFFICIAL_BOOK_BASIS) -> pd.DataFrame:
    """Rebalancing / dislocation book: 2026-written policies re-rated as full annual policies
    at renewal (no ageing); 'Exclude cancelled' drops policies that won't renew."""
    b = book_all().copy()
    if basis == BOOK_BASES[0]:
        b = b[b.cancelled == "N"]
    b = add_bands(b).reset_index(drop=True)
    b["current_premium"] = current_base() * current_relativity(b)
    b["new_relativity"] = new_relativity(b)
    return b


def target_premium(basis: str = OFFICIAL_BOOK_BASIS) -> float:
    return float(book(basis).current_premium.sum() * (1 + TARGET_CHANGE))


def rebalanced_base(basis: str = OFFICIAL_BOOK_BASIS) -> float:
    return target_premium(basis) / float(book(basis).new_relativity.sum())


def rate_one(pol: dict, base: float | None = None, rels: dict | None = None) -> float:
    df = add_bands(pd.DataFrame([pol]))
    return float((base if base is not None else rebalanced_base()) * new_relativity(df, rels).iloc[0])


def rate_one_current(pol: dict) -> float:
    df = add_bands(pd.DataFrame([pol]))
    return float(current_base() * current_relativity(df).iloc[0])


# ------------------------------------------------------------------ P4: dislocation
def new_premium(base: float | None = None) -> pd.Series:
    return (base if base is not None else rebalanced_base()) * book().new_relativity


def change(base: float | None = None) -> pd.Series:
    return new_premium(base) / book().current_premium - 1


def bucket_counts(ch: pd.Series) -> list[int]:
    e = DISL_EDGES
    out = [int((ch < e[0]).sum())]
    for lo, hi in zip(e[:-1], e[1:]):
        out.append(int(((ch >= lo) & (ch < hi)).sum()))
    out.append(int((ch >= e[-1]).sum()))
    return out


def capped(new: pd.Series, cur: pd.Series, up: float, down: float) -> pd.Series:
    return np.minimum(np.maximum(new, cur * (1 + down)), cur * (1 + up))


def capped_total(base: float, up: float, down: float) -> float:
    b = book()
    return float(capped(base * b.new_relativity, b.current_premium, up, down).sum())


def solve_capped_base(up: float, down: float, target: float | None = None) -> float:
    target = target_premium() if target is None else target
    lo, hi = rebalanced_base() * 0.5, rebalanced_base() * 2.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if capped_total(mid, up, down) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cap_cost(up: float, down: float = -1.0, base: float | None = None) -> float:
    """Premium given up by capping, as a share of target premium (no re-rebalancing)."""
    base = rebalanced_base() if base is None else base
    b = book()
    new = base * b.new_relativity
    return float((new.sum() - capped(new, b.current_premium, up, down).sum()) / target_premium())


def by_age(base: float | None = None) -> pd.DataFrame:
    b = book().assign(new=new_premium(base), ch=change(base))
    g = b.groupby("age_band")
    return pd.DataFrame({"avg_change": g.new.sum() / g.current_premium.sum() - 1,
                         "pct_over_20": g.ch.apply(lambda s: (s > 0.20).mean()),
                         "policies": g.size()}).reindex(AGE_BANDS)
