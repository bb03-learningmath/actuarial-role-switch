"""Reference calculations for pricing track A. Used by the checker and the
solution builder. (Reading this is equivalent to reading the solutions.)"""
from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
YEARS = list(range(2019, 2026))
CUTOFF = pd.Timestamp("2025-12-31")
AGES = [12, 24, 36, 48, 60, 72, 84]
AGE_BANDS = ["17-24", "25-34", "35-49", "50-64", "65+"]
TERRS = ["T1", "T2", "T3", "T4", "T5"]
BASE_AGE, BASE_TERR = "35-49", "T3"


# ------------------------------------------------------------------ data
@lru_cache(None)
def policies() -> pd.DataFrame:
    return pd.read_csv(DATA / "policies.csv", parse_dates=["start_date", "end_date"])


@lru_cache(None)
def claims() -> pd.DataFrame:
    return pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"],
                       keep_default_na=False, na_values={"first_payment_date": [""]})


@lru_cache(None)
def valuations() -> pd.DataFrame:
    return pd.read_csv(DATA / "claim_valuations.csv", parse_dates=["valuation_date"])


@lru_cache(None)
def rate_changes() -> pd.DataFrame:
    return pd.read_csv(DATA / "rate_changes.csv", parse_dates=["effective_date"])


@lru_cache(None)
def assumptions() -> dict:
    df = pd.read_csv(DATA / "pricing_expense_profit_assumptions.csv")
    return dict(zip(df["item"], df["value"].astype(float)))


# ------------------------------------------------------------------ P1
def earned_by_year(pol: pd.DataFrame | None = None, years=YEARS) -> pd.DataFrame:
    pol = policies() if pol is None else pol
    term = (pol.end_date - pol.start_date).dt.days
    out = {}
    for y in years:
        a, b = pd.Timestamp(y, 1, 1), pd.Timestamp(y + 1, 1, 1)
        days = (np.minimum(pol.end_date, b) - np.maximum(pol.start_date, a)).dt.days.clip(lower=0)
        frac = days / term
        out[y] = {"earned_exposure": (pol.written_exposure * frac).sum(),
                  "earned_premium": (pol.written_premium * frac).sum()}
    return pd.DataFrame(out).T


def written_by_year(years=YEARS) -> pd.Series:
    pol = policies()
    return pol.groupby(pol.start_date.dt.year).written_premium.sum().reindex(years)


def unearned_premium(as_at="2025-12-31") -> float:
    pol = policies()
    nxt = pd.Timestamp(as_at) + pd.Timedelta(days=1)
    term = (pol.end_date - pol.start_date).dt.days
    rem = (pol.end_date - np.maximum(pol.start_date, nxt)).dt.days.clip(lower=0)
    return float((pol.written_premium * rem / term).sum())


# ------------------------------------------------------------------ P2
def _area_after(x: float) -> float:
    """Share of a calendar year's earned exposure coming from annual policies
    written at/after time x (years, measured from 1 Jan of that CY)."""
    if x <= -1:
        return 1.0
    if x <= 0:
        return 1 - (x + 1) ** 2 / 2
    if x < 1:
        return (1 - x) ** 2 / 2
    return 0.0


def on_level(include_approved: bool, years=YEARS) -> pd.DataFrame:
    rc = rate_changes()
    if not include_approved:
        rc = rc[rc.status == "implemented"]
    rc = rc.sort_values("effective_date")
    eff = [(d.year + (d.month - 1) / 12 + (d.day - 1) / 365) for d in rc.effective_date]
    idx = list(np.cumprod(1 + rc["pct_change"].values))
    levels = [1.0] + idx                      # level before first change, then after each
    current = levels[-1]
    rows = {}
    for y in years:
        cuts = [_area_after(e - y) for e in eff]
        bounds = [1.0] + cuts + [0.0]
        avg = sum((bounds[k] - bounds[k + 1]) * levels[k] for k in range(len(levels)))
        rows[y] = {"avg_index": avg, "olf": current / avg}
    df = pd.DataFrame(rows).T
    df["current_index"] = current
    return df


# ------------------------------------------------------------------ P3
def triangle(value: str = "incurred", exclude_cat: bool = True) -> pd.DataFrame:
    v = valuations().merge(claims()[["claim_id", "loss_date", "cat_event_id"]], on="claim_id")
    if exclude_cat:
        v = v[v.cat_event_id == ""]
    v = v.assign(ay=v.loss_date.dt.year, age=(v.valuation_date.dt.year - v.loss_date.dt.year + 1) * 12)
    col = {"incurred": "incurred", "paid": "paid_to_date"}[value]
    tri = v.pivot_table(index="ay", columns="age", values=col, aggfunc="sum")
    return tri.reindex(index=YEARS, columns=AGES)


def ata_volume_weighted(tri: pd.DataFrame) -> list[float]:
    out = []
    for j in range(len(AGES) - 1):
        a, b = tri.iloc[:, j], tri.iloc[:, j + 1]
        m = b.notna()
        out.append(b[m].sum() / a[m].sum())
    return out


def ata_individual(tri: pd.DataFrame) -> list[list[float]]:
    res = []
    for j in range(len(AGES) - 1):
        a, b = tri.iloc[:, j], tri.iloc[:, j + 1]
        m = b.notna()
        res.append(list((b[m] / a[m]).values))
    return res


def latest_diagonal(tri: pd.DataFrame) -> pd.Series:
    return tri.apply(lambda r: r.dropna().iloc[-1], axis=1)


def chain_ladder(tri: pd.DataFrame, ldfs: list[float], tail: float) -> pd.DataFrame:
    cdf_by_age = {}
    c = tail
    for j in range(len(AGES) - 1, -1, -1):
        cdf_by_age[AGES[j]] = c
        if j > 0:
            c *= ldfs[j - 1]
    lat = latest_diagonal(tri)
    ages = {ay: 12 * (2025 - ay + 1) for ay in YEARS}
    cdf = pd.Series({ay: cdf_by_age[ages[ay]] for ay in YEARS})
    return pd.DataFrame({"latest": lat, "cdf": cdf, "ultimate": lat * cdf})


def fit_trend(values: pd.Series) -> float:
    """Exponential fit: exp(slope of ln(value) on year) - 1."""
    x = np.array(values.index, dtype=float)
    y = np.log(values.values.astype(float))
    return float(np.exp(np.polyfit(x, y, 1)[0]) - 1)


REF_TAIL = 1.02


def reference_p3() -> dict:
    tri = triangle()
    ldfs = ata_volume_weighted(tri)
    cl = chain_ladder(tri, ldfs, REF_TAIL)
    ee = earned_by_year()["earned_exposure"]
    pp = cl["ultimate"] / ee
    return {"tri": tri, "ldfs": ldfs, "cl": cl, "pp": pp,
            "trend_all": fit_trend(pp), "trend_5": fit_trend(pp.loc[2021:2025])}


# ------------------------------------------------------------------ P4
def trend_periods(eff_date, rates_in_effect_months=12, term_months=12, ays=range(2021, 2026)) -> dict:
    eff = pd.Timestamp(eff_date)
    e = eff.year + (eff.dayofyear - 1) / 365.25
    future = e + (rates_in_effect_months + term_months) / 24  # average accident date
    return {ay: future - (ay + 0.5) for ay in ays}


def indication(olep: dict, ult: dict, trend: float, eff_date, a: dict | None = None) -> dict:
    a = assumptions() if a is None else a
    tp = trend_periods(eff_date, a.get("rates_in_effect_months", 12), a.get("policy_term_months", 12))
    ays = sorted(tp)
    trended = sum(ult[y] * (1 + trend) ** tp[y] for y in ays) * (1 + a["ulae_pct_of_loss"])
    lr = trended / sum(olep[y] for y in ays) + a["cat_load_pct_of_premium"]
    v = a["commission"] + a["premium_tax"] + a["other_acquisition_variable"]
    f = a["general_expense_fixed"]
    q = a["profit_and_contingencies"]
    return {"trend_periods": tp, "proj_lr": lr, "V": v, "F": f, "Q": q,
            "permissible": 1 - v - q, "ind_change": (lr + f) / (1 - v - q) - 1}


# ------------------------------------------------------------------ P5
def model_data(year_from: int, year_to: int) -> pd.DataFrame:
    pol = policies()
    pol = pol[(pol.start_date.dt.year >= year_from) & (pol.start_date.dt.year <= year_to)].copy()
    term = (pol.end_date - pol.start_date).dt.days
    elapsed = (np.minimum(pol.end_date, CUTOFF + pd.Timedelta(days=1)) - pol.start_date).dt.days
    pol["exposure"] = pol.written_exposure * elapsed / term
    bins = [0, 24, 34, 49, 64, 200]
    pol["age_band"] = pd.cut(pol.driver_age, bins=bins, labels=AGE_BANDS).astype(str)
    c = claims()
    c = c[c.cat_event_id == ""]
    n = c.groupby("policy_id").size()
    pol["claim_count"] = pol.policy_id.map(n).fillna(0).astype(int)
    return pol[["policy_id", "age_band", "territory", "exposure", "claim_count"]].reset_index(drop=True)


def one_way(df: pd.DataFrame) -> dict:
    out = {}
    for col, base, levels, tag in (("age_band", BASE_AGE, AGE_BANDS, "AGE"), ("territory", BASE_TERR, TERRS, "TERR")):
        g = df.groupby(col)[["claim_count", "exposure"]].sum()
        f = g.claim_count / g.exposure
        for lv in levels:
            out[f"{tag}:{lv}"] = float(f[lv] / f[base])
    return out


def glm(df: pd.DataFrame) -> dict:
    import statsmodels.api as sm
    import statsmodels.formula.api as smf
    res = smf.glm(f'claim_count ~ C(age_band, Treatment("{BASE_AGE}")) + C(territory, Treatment("{BASE_TERR}"))',
                  data=df, family=sm.families.Poisson(), offset=np.log(df.exposure)).fit()
    out = {}
    for lv in AGE_BANDS:
        out[f"AGE:{lv}"] = 1.0 if lv == BASE_AGE else float(np.exp(res.params[f'C(age_band, Treatment("{BASE_AGE}"))[T.{lv}]']))
    for lv in TERRS:
        out[f"TERR:{lv}"] = 1.0 if lv == BASE_TERR else float(np.exp(res.params[f'C(territory, Treatment("{BASE_TERR}"))[T.{lv}]']))
    return out
