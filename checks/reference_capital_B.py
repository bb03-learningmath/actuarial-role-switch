"""Reference calculations for capital track B (internal model and stress testing).
Used by the checker and the solution builder. (Reading this is equivalent to reading the solutions.)"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.stats import norm

from checks import reference_capital_A as RA

ROOT = RA.ROOT
DATA = RA.DATA
TRACK = ROOT / "capital" / "B_internal_model"
SEED = 2026
NSIMS = 10_000              # P1, P2 official runs
NSIMS_COPULA = 20_000       # P3 official run
RISKS = ["reserve", "premium", "cat"]
BASE_TAIL = RA.TAILS["Base"]
RETURN_PERIODS = [5, 10, 25, 50, 100, 200, 250]


# ------------------------------------------------------------------ data
@lru_cache(None)
def plan_table() -> pd.DataFrame:
    return pd.read_csv(DATA / "capital_business_plan_2026.csv")


@lru_cache(None)
def plan() -> dict:
    """{(item, line): value}"""
    df = plan_table()
    return {(i, ln): float(v) for i, ln, v in zip(df["item"], df["line"], df["value"])}


@lru_cache(None)
def events() -> pd.DataFrame:
    return pd.read_csv(DATA / "capital_cat_event_set.csv")


@lru_cache(None)
def corr_table() -> pd.DataFrame:
    return pd.read_csv(DATA / "capital_correlation_proposal.csv")


def corr_matrix(scale: float = 1.0) -> np.ndarray:
    m = np.eye(3)
    for a, b, r in corr_table()[["risk_1", "risk_2", "correlation"]].itertuples(index=False):
        i, j = RISKS.index(a), RISKS.index(b)
        m[i, j] = m[j, i] = r * scale
    return m


@lru_cache(None)
def appetite() -> pd.DataFrame:
    return pd.read_csv(DATA / "capital_risk_appetite.csv").set_index("metric")


def gwp() -> float:
    p = plan()
    return p[("gross_written_premium", "OD")] + p[("gross_written_premium", "TPBI")]


# ------------------------------------------------------------------ P1 premium risk
def lognormal_params(mean: float, cv: float) -> tuple[float, float]:
    s = float(np.sqrt(np.log(1 + cv * cv)))
    return float(np.log(mean) - s * s / 2), s


def capped_pareto_mean(xm: float, alpha: float, cap: float) -> float:
    return xm + xm / (alpha - 1) * (1 - (xm / cap) ** (alpha - 1))


def expected_losses() -> dict:
    p = plan()
    n = p[("policies", "ALL")]
    od = n * p[("claim_frequency", "OD")] * p[("mean_severity", "OD")]
    tp = n * p[("claim_frequency", "TPBI")] * p[("mean_severity", "TPBI")]
    lg = p[("large_frequency", "TPBI")] * capped_pareto_mean(p[("large_threshold", "TPBI")],
                                                            p[("large_pareto_alpha", "TPBI")], p[("large_cap", "TPBI")])
    return {"OD": od, "TPBI": tp, "large": lg, "total": od + tp + lg}


def simulate_premium(n_sims: int, seed: int, parameter_uncertainty: bool = True) -> pd.DataFrame:
    """Same draw order as the P1 model solution."""
    p = plan()
    rng = np.random.default_rng(seed)
    n_pol = p[("policies", "ALL")]
    if parameter_uncertainty:
        cv = p[("frequency_param_cv", "ALL")]
        g = rng.gamma(1 / cv ** 2, cv ** 2, n_sims)
        infl = rng.lognormal(*lognormal_params(1.0, p[("inflation_param_sd", "ALL")]), n_sims)
    else:
        g = np.ones(n_sims)
        infl = np.ones(n_sims)
    sim_id = np.arange(n_sims)
    out = {}
    for ln in ("OD", "TPBI"):
        counts = rng.poisson(n_pol * p[("claim_frequency", ln)] * g)
        mu, s = lognormal_params(p[("mean_severity", ln)], p[("severity_cv", ln)])
        sev = rng.lognormal(mu, s, counts.sum()) * np.repeat(infl, counts)
        out[ln] = np.bincount(np.repeat(sim_id, counts), weights=sev, minlength=n_sims)
    xm, a, cap = p[("large_threshold", "TPBI")], p[("large_pareto_alpha", "TPBI")], p[("large_cap", "TPBI")]
    nl = rng.poisson(p[("large_frequency", "TPBI")], n_sims)
    x = np.minimum(xm * (1 + rng.pareto(a, nl.sum())), cap)
    out["large"] = np.bincount(np.repeat(sim_id, nl), weights=x, minlength=n_sims)
    df = pd.DataFrame({"attritional_OD": out["OD"], "attritional_TPBI": out["TPBI"], "large": out["large"]})
    df["total"] = df.sum(axis=1)
    return df


def summarise(x) -> dict:
    x = np.asarray(x, dtype=float)
    return {"mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1)), "p75": float(np.percentile(x, 75)),
            "p90": float(np.percentile(x, 90)), "p95": float(np.percentile(x, 95)),
            "p995": float(np.percentile(x, 99.5))}


def premium_available() -> float:
    """Premium left for attritional + large claims after expenses and the cat load."""
    p = plan()
    return gwp() * (1 - p[("expense_ratio", "ALL")] - p[("cat_load", "ALL")])


@lru_cache(None)
def official_premium() -> pd.DataFrame:
    return simulate_premium(NSIMS, SEED)


@lru_cache(None)
def reference_premium(parameter_uncertainty: bool = True) -> dict:
    return summarise(simulate_premium(200_000, 1, parameter_uncertainty)["total"])


# ------------------------------------------------------------------ P2 cat
def beta_params(mean, sd, mx):
    m = np.asarray(mean) / np.asarray(mx)
    v = (np.asarray(sd) / np.asarray(mx)) ** 2
    c = m * (1 - m) / v - 1
    return m * c, (1 - m) * c


def aal() -> float:
    e = events()
    return float((e.annual_rate * e.mean_loss).sum())


def simulate_cat(n_sims: int, seed: int) -> pd.DataFrame:
    """Same draw order as the P2 model solution."""
    e = events()
    rng = np.random.default_rng(seed)
    lam = e.annual_rate.to_numpy()
    counts = rng.poisson(lam.sum(), n_sims)
    idx = rng.choice(len(e), size=counts.sum(), p=lam / lam.sum())
    a, b = beta_params(e.mean_loss.to_numpy(), e.sd_loss.to_numpy(), e.max_loss.to_numpy())
    loss = rng.beta(a[idx], b[idx]) * e.max_loss.to_numpy()[idx]
    year = np.repeat(np.arange(n_sims), counts)
    agg = np.bincount(year, weights=loss, minlength=n_sims)
    occ = np.zeros(n_sims)
    np.maximum.at(occ, year, loss)
    return pd.DataFrame({"aggregate": agg, "max_event": occ, "n_events": counts})


def ep_table(sims: pd.DataFrame) -> pd.DataFrame:
    rows = {rp: {"OEP": float(np.percentile(sims["max_event"], 100 * (1 - 1 / rp))),
                 "AEP": float(np.percentile(sims["aggregate"], 100 * (1 - 1 / rp)))} for rp in RETURN_PERIODS}
    return pd.DataFrame(rows).T


@lru_cache(None)
def official_cat() -> pd.DataFrame:
    return simulate_cat(NSIMS, SEED)


@lru_cache(None)
def reference_cat() -> dict:
    s = simulate_cat(400_000, 1)
    ep = ep_table(s)
    return {"mean": float(s["aggregate"].mean()), "sd_agg": float(s["aggregate"].std(ddof=1)),
            **{f"OEP_{rp}": ep.loc[rp, "OEP"] for rp in RETURN_PERIODS},
            **{f"AEP_{rp}": ep.loc[rp, "AEP"] for rp in RETURN_PERIODS}}


HIST_EVENTS = {"CAT2021-HAIL": None, "CAT2024-FLOOD": None}


@lru_cache(None)
def historical_cat_losses() -> dict:
    c = RA.claims()
    c = c[c.cat_event_id != ""]
    return {k: float(v) for k, v in c.groupby("cat_event_id").incurred.sum().items()}


def empirical_rp(x: np.ndarray, level: float) -> float:
    k = int((np.asarray(x) >= level).sum())
    return len(x) / k if k else float("inf")


# ------------------------------------------------------------------ P3 aggregation
def be_reserve(tail: float = BASE_TAIL) -> float:
    return RA.with_tail(RA.cl_reserve_notail(), tail)


@lru_cache(None)
def official_marginals() -> pd.DataFrame:
    """Loss in excess of the best estimate / expected, one column per risk, 10,000 rows each.
    Rows are NOT paired: each column is a separate stand-alone simulation."""
    res = RA.with_tail(RA.official_sims(), BASE_TAIL) - be_reserve()
    prem = official_premium()["total"].to_numpy() - expected_losses()["total"]
    cat = official_cat()["aggregate"].to_numpy() - aal()
    return pd.DataFrame({"reserve": res, "premium": prem, "cat": cat})


def standalone(marg: pd.DataFrame | None = None, q: float = 99.5) -> dict:
    marg = official_marginals() if marg is None else marg
    return {k: float(np.percentile(marg[k], q)) for k in RISKS}


def var_covar(caps, corr) -> float:
    c = np.asarray(caps, dtype=float)
    return float(np.sqrt(c @ corr @ c))


def gaussian_copula(marg: pd.DataFrame, corr: np.ndarray, n_sims: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    chol = np.linalg.cholesky(corr)
    z = rng.standard_normal((n_sims, len(RISKS))) @ chol.T
    u = norm.cdf(z)
    out = pd.DataFrame({k: np.quantile(marg[k].to_numpy(), u[:, i]) for i, k in enumerate(RISKS)})
    out["total"] = out[RISKS].sum(axis=1)
    return out


def copula_summary(joint: pd.DataFrame) -> dict:
    st = {k: float(np.percentile(joint[k], 99.5)) for k in RISKS}
    tot = sum(st.values())
    div = float(np.percentile(joint["total"], 99.5))
    return {"standalone": st, "sum_standalone": tot, "diversified": div, "benefit": tot - div,
            "benefit_pct": (tot - div) / tot, "p90_total": float(np.percentile(joint["total"], 90)),
            "pearson": joint[RISKS].corr().to_numpy()}


@lru_cache(None)
def official_joint(scale: float = 1.0) -> pd.DataFrame:
    return gaussian_copula(official_marginals(), corr_matrix(scale), NSIMS_COPULA, SEED)


@lru_cache(None)
def reference_joint(scale: float = 1.0) -> dict:
    return copula_summary(gaussian_copula(official_marginals(), corr_matrix(scale), 400_000, 1))


def other_risks() -> float:
    return plan()[("other_risks_capital", "ALL")]


def var_covar_results(scale: float = 1.0) -> dict:
    st = standalone()
    caps = [st[k] for k in RISKS]
    vc = var_covar(caps, corr_matrix(scale))
    return {"standalone": st, "sum_standalone": sum(caps), "diversified": vc, "benefit": sum(caps) - vc,
            "benefit_pct": (sum(caps) - vc) / sum(caps)}


@lru_cache(None)
def official_scr(scale: float = 1.0) -> dict:
    cs = copula_summary(official_joint(scale))
    return {"insurance": cs["diversified"], "other": other_risks(), "scr": cs["diversified"] + other_risks(),
            "p90_total": cs["p90_total"], **{f"sa_{k}": v for k, v in cs["standalone"].items()}}


# ------------------------------------------------------------------ P4 stress
def own_funds() -> float:
    return RA.balance_sheet()["own_funds"]


def plan_result() -> float:
    """Expected 2026 result on the model's own expectations (AAL, not the 3% cat load)."""
    p = plan()
    el = expected_losses()
    return gwp() * (1 - p[("expense_ratio", "ALL")]) - el["total"] - aal() + p[("investment_income", "ALL")]


def own_funds_projected() -> float:
    return own_funds() + plan_result()


def reserve_by_ay(tail: float = BASE_TAIL) -> pd.Series:
    cl = RA.chain_ladder(RA.paid_tri(), RA.ata_factors(RA.paid_tri()), tail)
    return cl.reserve


def payout_pattern() -> pd.Series:
    """Expected future payments by calendar year (2026...), no tail; the tail's extra
    reserve is put in the last year. Sums to the Base best estimate."""
    tri = RA.paid_tri()
    f = RA.ata_factors(tri)
    full = RA._projected(tri, f)
    n = full.shape[1]
    pay = {}
    for i in range(n):
        for j in range(n - i, n):
            cy = 2025 + (j - (n - 1 - i))
            pay[cy] = pay.get(cy, 0.0) + full[i, j] - full[i, j - 1]
    s = pd.Series(pay).sort_index()
    last = s.index.max() + 1
    s.loc[last] = be_reserve() - RA.cl_reserve_notail()
    s.index.name = "calendar_year"
    return s


INFL_SHOCK = 0.05
RES_STRENGTHEN = 0.10           # on AY2024-2025 reserves
STRESS_TAIL = RA.TAILS["High"]


def cat_scenario_event() -> pd.Series:
    e = events()
    fl = e[e.peril == "flood"]
    return fl.loc[fl.max_loss.idxmax()]


def scenarios() -> dict:
    el = expected_losses()
    be = be_reserve()
    pp = payout_pattern()
    t = np.arange(1, len(pp) + 1)
    attr = el["OD"] + el["TPBI"]
    infl_level = INFL_SHOCK * (be + attr)
    infl_persist = float((pp.to_numpy() * ((1 + INFL_SHOCK) ** t - 1)).sum()) + INFL_SHOCK * attr
    r = reserve_by_ay()
    res = (RA.paid_total() + RA.cl_reserve_notail()) * (STRESS_TAIL - BASE_TAIL) + RES_STRENGTHEN * (r[2024] + r[2025])
    cat = float(cat_scenario_event().max_loss)
    return {"inflation_level": infl_level, "inflation_persistent": infl_persist, "cat": cat, "reserve": res}


def sr_after(loss: float, scale: float = 1.0) -> float:
    return (own_funds_projected() - loss) / official_scr(scale)["scr"]


def rag(value: float, metric: str) -> str:
    a = appetite().loc[metric]
    lim, trg = float(a["limit"]), float(a["early_warning_trigger"])
    if a["direction"] == "min":
        return "Red" if value < lim else ("Amber" if value < trg else "Green")
    return "Red" if value > lim else ("Amber" if value > trg else "Green")


def reverse_stress(scale: float = 1.0) -> dict:
    scr = official_scr(scale)["scr"]
    loss = own_funds_projected() - appetite().loc["solvency_ratio_after_1in10", "limit"] * scr
    tot = official_joint(scale)["total"].to_numpy()
    return {"loss": loss, "rp": empirical_rp(tot, loss), "reserve_pct": loss / be_reserve()}


GRID_CAT = [0, 500_000, 1_000_000, 1_500_000, 2_000_000, 2_500_000]
GRID_RES = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25]


def grid() -> np.ndarray:
    scr = official_scr()["scr"]
    return np.array([[(own_funds_projected() - c - p * be_reserve()) / scr for p in GRID_RES] for c in GRID_CAT])


# ------------------------------------------------------------------ P5 dashboard
ONE_IN_TEN_BASES = ["Combined 1-in-10 (all risks)", "Sum of stand-alone 1-in-10s", "Cat 1-in-10 event only"]


def one_in_ten_losses() -> dict:
    m = official_marginals()
    return {ONE_IN_TEN_BASES[0]: official_scr()["p90_total"],
            ONE_IN_TEN_BASES[1]: float(sum(np.percentile(m[k], 90) for k in RISKS)),
            ONE_IN_TEN_BASES[2]: float(np.percentile(official_cat()["max_event"], 90))}


def dashboard(scale: float = 1.0, basis: str = ONE_IN_TEN_BASES[0]) -> dict:
    s = official_scr(scale)
    l10 = s["p90_total"] if basis == ONE_IN_TEN_BASES[0] else one_in_ten_losses()[basis]
    sr = own_funds() / s["scr"]
    sr10 = (own_funds_projected() - l10) / s["scr"]
    cat_pct = standalone()["cat"] / own_funds()
    return {"own_funds": own_funds(), "own_funds_proj": own_funds_projected(), "scr": s["scr"], "sr": sr,
            "loss_1in10": l10, "sr_1in10": sr10, "cat_pct": cat_pct,
            "rag_sr": rag(sr, "solvency_ratio_current"), "rag_1in10": rag(sr10, "solvency_ratio_after_1in10"),
            "rag_cat": rag(cat_pct, "cat_1in200_pct_own_funds")}
