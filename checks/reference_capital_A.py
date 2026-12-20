"""Reference calculations for capital track A (reserve risk). Used by the
checker and the solution builder. (Reading this is equivalent to reading the solutions.)"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
YEARS = list(range(2019, 2026))
AGES = [12, 24, 36, 48, 60, 72, 84]
N = len(YEARS)

BOOKED_TAIL = 1.030
TAILS = {"Low": 1.000, "Base": 1.030, "High": 1.060}
OFFICIAL_SEED = 2026
OFFICIAL_NSIMS = 10_000


# ------------------------------------------------------------------ data
@lru_cache(None)
def claims() -> pd.DataFrame:
    return pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date"], keep_default_na=False,
                       na_values={"first_payment_date": [""]})


@lru_cache(None)
def valuations() -> pd.DataFrame:
    return pd.read_csv(DATA / "claim_valuations.csv", parse_dates=["valuation_date"])


@lru_cache(None)
def balance_sheet() -> dict:
    df = pd.read_csv(DATA / "capital_balance_sheet.csv")
    return dict(zip(df["item"], df["amount"].astype(float)))


@lru_cache(None)
def requirement() -> dict:
    df = pd.read_csv(DATA / "capital_requirement_definition.csv", dtype=str)
    return dict(zip(df["parameter"], df["value"]))


# ------------------------------------------------------------------ P1
def triangle(value: str = "paid", exclude_cat: bool = True) -> pd.DataFrame:
    v = valuations().merge(claims()[["claim_id", "loss_date", "cat_event_id"]], on="claim_id")
    if exclude_cat:
        v = v[v.cat_event_id == ""]
    v = v.assign(ay=v.loss_date.dt.year, age=(v.valuation_date.dt.year - v.loss_date.dt.year + 1) * 12)
    col = {"incurred": "incurred", "paid": "paid_to_date"}[value]
    tri = v.pivot_table(index="ay", columns="age", values=col, aggfunc="sum")
    tri = tri.reindex(index=YEARS, columns=AGES)
    tri.index.name, tri.columns.name = "accident_year", "dev_age"
    return tri


@lru_cache(None)
def paid_tri() -> pd.DataFrame:
    return triangle("paid")


def ata_factors(tri: pd.DataFrame) -> list[float]:
    out = []
    for j in range(tri.shape[1] - 1):
        m = tri.iloc[:, j + 1].notna()
        out.append(float(tri.iloc[:, j + 1][m].sum() / tri.iloc[:, j][m].sum()))
    return out


def latest_diagonal(tri: pd.DataFrame) -> pd.Series:
    return tri.apply(lambda r: r.dropna().iloc[-1], axis=1)


def chain_ladder(tri: pd.DataFrame, ldfs: list[float], tail: float = 1.0) -> pd.DataFrame:
    lat = latest_diagonal(tri)
    rows = {}
    for i, ay in enumerate(tri.index):
        k = tri.shape[1] - 1 - i
        cdf = float(np.prod(ldfs[k:])) * tail
        rows[ay] = {"latest": lat[ay], "cdf": cdf, "ultimate": lat[ay] * cdf}
    df = pd.DataFrame(rows).T
    df["reserve"] = df.ultimate - df.latest
    df.index.name = "accident_year"
    return df


def incurred_latest() -> pd.Series:
    return latest_diagonal(triangle("incurred"))


@lru_cache(None)
def reference_p1(tail: float = BOOKED_TAIL) -> dict:
    tri = paid_tri()
    ldfs = ata_factors(tri)
    cl = chain_ladder(tri, ldfs, tail)
    inc = incurred_latest()
    return {"tri": tri, "ldfs": ldfs, "cl": cl, "incurred": inc,
            "reserve_total": float(cl.reserve.sum()),
            "ibnr_total": float((cl.ultimate - inc).sum())}


# ------------------------------------------------------------------ P2 Mack
def mack_sigma2(tri: pd.DataFrame, ldfs: list[float]) -> np.ndarray:
    C = tri.values.astype(float)
    n = C.shape[1]
    s2 = np.full(n - 1, np.nan)
    for j in range(n - 1):
        m = ~np.isnan(C[:, j + 1])
        k = m.sum()
        if k > 1:
            F = C[m, j + 1] / C[m, j]
            s2[j] = np.sum(C[m, j] * (F - ldfs[j]) ** 2) / (k - 1)
    s2[n - 2] = min(s2[n - 3] ** 2 / s2[n - 4], s2[n - 4], s2[n - 3])
    return s2


def _projected(tri: pd.DataFrame, ldfs) -> np.ndarray:
    C = tri.values.astype(float).copy()
    n = C.shape[1]
    for i in range(C.shape[0]):
        for j in range(n - 1):
            if np.isnan(C[i, j + 1]):
                C[i, j + 1] = C[i, j] * ldfs[j]
    return C


def mack(tri: pd.DataFrame, ldfs=None, s2=None) -> dict:
    ldfs = ata_factors(tri) if ldfs is None else ldfs
    s2 = mack_sigma2(tri, ldfs) if s2 is None else s2
    full = _projected(tri, ldfs)
    n = full.shape[1]
    raw = tri.values
    colsum = [np.nansum(raw[: n - 1 - j, j]) for j in range(n - 1)]
    U = full[:, -1]
    mse = np.zeros(n)
    for i in range(n):
        for j in range(n - 1 - i, n - 1):
            mse[i] += s2[j] / ldfs[j] ** 2 * (1 / full[i, j] + 1 / colsum[j])
        mse[i] *= U[i] ** 2
    tot = mse.sum()
    for i in range(n):
        for k in range(i + 1, n):
            tot += 2 * U[i] * U[k] * sum(s2[j] / ldfs[j] ** 2 / colsum[j] for j in range(n - 1 - i, n - 1))
    se = pd.Series(np.sqrt(mse), index=tri.index)
    cl = chain_ladder(tri, ldfs, 1.0)
    return {"sigma2": s2, "se": se, "se_total": float(np.sqrt(tot)),
            "se_total_indep": float(np.sqrt(mse.sum())), "cl": cl}


# ------------------------------------------------------------------ P3 ODP bootstrap
def fitted_cumulative(tri: pd.DataFrame, ldfs) -> pd.DataFrame:
    C = tri.values.astype(float)
    n = C.shape[1]
    M = np.full_like(C, np.nan)
    for i in range(C.shape[0]):
        k = n - 1 - i
        M[i, k] = C[i, k]
        for j in range(k - 1, -1, -1):
            M[i, j] = M[i, j + 1] / ldfs[j]
    return pd.DataFrame(M, index=tri.index, columns=tri.columns)


def to_incremental(cum: pd.DataFrame) -> pd.DataFrame:
    inc = cum.diff(axis=1)
    inc.iloc[:, 0] = cum.iloc[:, 0]
    return inc


def fitted_incrementals(tri: pd.DataFrame, ldfs) -> pd.DataFrame:
    return to_incremental(fitted_cumulative(tri, ldfs))


def pearson_residuals(tri: pd.DataFrame, fitted_inc: pd.DataFrame) -> pd.DataFrame:
    act = to_incremental(tri)
    return (act - fitted_inc) / np.sqrt(fitted_inc)


def scale_parameter(resid: pd.DataFrame) -> float:
    n_obs = int(resid.notna().values.sum())
    p = 2 * resid.shape[0] - 1
    return float(np.nansum(resid.values ** 2) / (n_obs - p))


def residual_pool(resid: pd.DataFrame, adjust: bool = True, drop_zeros: bool = True) -> np.ndarray:
    r = resid.values[resid.notna().values]
    n_obs, p = len(r), 2 * resid.shape[0] - 1
    if adjust:
        r = r * np.sqrt(n_obs / (n_obs - p))
    if drop_zeros:
        r = r[np.abs(r) > 1e-8]
    return r


def bootstrap(tri: pd.DataFrame, n_sims: int, seed: int, adjust=True, drop_zeros=True,
              process=True) -> np.ndarray:
    """Vectorised England-Verrall ODP bootstrap. Returns simulated total reserves."""
    ldfs = ata_factors(tri)
    m_inc = fitted_incrementals(tri, ldfs)
    resid = pearson_residuals(tri, m_inc)
    phi = scale_parameter(resid)
    pool = residual_pool(resid, adjust, drop_zeros)
    mask = tri.notna().values
    n = tri.shape[1]
    m = np.nan_to_num(m_inc.values)
    rng = np.random.default_rng(seed)
    r = rng.choice(pool, size=(n_sims, n, n))
    q = np.where(mask, m + r * np.sqrt(m), 0.0)
    cum = np.cumsum(q, axis=2)
    f = np.empty((n_sims, n - 1))
    for j in range(n - 1):
        rows = n - 1 - j
        f[:, j] = cum[:, :rows, j + 1].sum(axis=1) / cum[:, :rows, j].sum(axis=1)
    total = np.zeros(n_sims)
    for i in range(1, n):
        c = cum[:, i, n - 1 - i].copy()
        for j in range(n - 1 - i, n - 1):
            mu = c * (f[:, j] - 1)
            c = c + mu
            if process:
                pos = mu > 0
                g = rng.gamma(np.where(pos, mu / phi, 1.0), phi)
                total += np.where(pos, g, mu)
            else:
                total += mu
    return total


def summarise(sims: np.ndarray) -> dict:
    return {"mean": float(np.mean(sims)), "sd": float(np.std(sims, ddof=1)),
            "p75": float(np.percentile(sims, 75)), "p95": float(np.percentile(sims, 95)),
            "p995": float(np.percentile(sims, 99.5)), "max": float(np.max(sims))}


def bootstrap_loop(tri: pd.DataFrame, n_sims: int, seed: int) -> np.ndarray:
    """Same algorithm as bootstrap(), written one simulation at a time in the order the
    P3 model solution draws its random numbers, so the official numbers match it exactly."""
    rng = np.random.default_rng(seed)
    f = ata_factors(tri)
    m_inc = fitted_incrementals(tri, f)
    resid = pearson_residuals(tri, m_inc)
    phi = scale_parameter(resid)
    pool = residual_pool(resid)
    observed = tri.notna().to_numpy()
    m = m_inc.to_numpy()[observed]
    n = tri.shape[1]
    out = np.empty(n_sims)
    for s in range(n_sims):
        q = np.zeros((n, n))
        q[observed] = m + rng.choice(pool, size=m.size) * np.sqrt(m)
        C = np.cumsum(q, axis=1)
        f_star = [C[: n - 1 - j, j + 1].sum() / C[: n - 1 - j, j].sum() for j in range(n - 1)]
        total = 0.0
        for i in range(1, n):
            c = C[i, n - 1 - i]
            for j in range(n - 1 - i, n - 1):
                mu = c * (f_star[j] - 1)
                c += mu
                total += rng.gamma(mu / phi, phi) if mu > 0 else mu
        out[s] = total
    return out


@lru_cache(None)
def official_sims() -> np.ndarray:
    """The P3 model solution's output at the official seed: pre-filled into P4."""
    return bootstrap_loop(paid_tri(), OFFICIAL_NSIMS, OFFICIAL_SEED)


@lru_cache(None)
def reference_dist(variant: str = "standard") -> dict:
    """Large-sample reference summary (used for tolerance checks)."""
    kw = {"standard": {}, "no_adjust": {"adjust": False}, "no_process": {"process": False},
          "with_zeros": {"drop_zeros": False}}[variant]
    return summarise(bootstrap(paid_tri(), 100_000, 1, **kw))


# ------------------------------------------------------------------ P4 capital
def paid_total() -> float:
    return float(latest_diagonal(paid_tri()).sum())


def cl_reserve_notail() -> float:
    return float(chain_ladder(paid_tri(), ata_factors(paid_tri()), 1.0).reserve.sum())


def with_tail(reserve: float, tail: float) -> float:
    """Apply a tail factor to ultimates: (paid + reserve) * tail - paid."""
    p = paid_total()
    return (p + reserve) * tail - p


def capital(tail: float, be_basis: str = "Chain ladder", sims: np.ndarray | None = None) -> dict:
    sims = official_sims() if sims is None else sims
    bs = balance_sheet()
    s = summarise(sims)
    be_cl = with_tail(cl_reserve_notail(), tail)
    be_mean = with_tail(s["mean"], tail)
    be = be_cl if be_basis == "Chain ladder" else be_mean
    p995 = with_tail(s["p995"], tail)
    cap = p995 - be
    of = bs["own_funds"] - (be_cl - bs["claims_provision"])
    return {"tail": tail, "be_cl": be_cl, "be_mean": be_mean, "be": be, "p995": p995, "capital": cap,
            "own_funds": of, "pct_of": cap / of, "of_after": of - cap}


def goal_seek_tail(target_pct: float = 0.5, be_basis: str = "Chain ladder") -> float:
    """Tail at which reserve risk capital = target_pct x adjusted own funds (closed form)."""
    s = summarise(official_sims())
    bs = balance_sheet()
    p = paid_total()
    x = s["p995"] - (cl_reserve_notail() if be_basis == "Chain ladder" else s["mean"])
    u = p + cl_reserve_notail()
    return target_pct * (bs["own_funds"] + p + bs["claims_provision"]) / (x + target_pct * u)
