"""Reference calculations for track reinsurance/B (simulation pricing and programme design).

Used by check.py and tools/build_reinsurance_B.py. Spoiler warning: these are the answers.

Simulation conventions used everywhere in this track
----------------------------------------------------
* One generator per run: rng = np.random.default_rng(seed). The checker never needs
  your draws to match ours: simulated statistics pass if they are within about four
  standard errors of a high-precision reference.
* Pareto above a threshold u (single-parameter / "European" Pareto):
      P(X > x) = (u / x) ** alpha  for x >= u.
  Draw with  X = u * U ** (-1 / alpha)  (U uniform on (0, 1]),
  or  u * (1 + rng.pareto(alpha))  (numpy's pareto is the Lomax: it is shifted by 1).
"""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "corvane" / "output"
RI = DATA / "reinsurance"

QS = 0.20
TARGET_QUARTER = "2026Q3"
YEARS = list(range(2019, 2026))
LISTING_THRESHOLD = 250_000
RETURN_PERIODS = [2, 5, 10, 20, 50, 100, 200, 250]

# Layer 1 of the 2026 programme (track A)
L1_RET, L1_LIM, L1_REINST, L1_DEPOSIT = 1_000_000, 2_000_000, (1.00, 0.50), 1_350_000
L1_AAL = L1_LIM * (1 + len(L1_REINST))
L2_RET, L2_LIM, L2_REINST, L2_DEPOSIT = 3_000_000, 5_000_000, (0.00,), 450_000
BURNING_COST_A = 1_016_000          # reinsurance/A P4: expected loss, Base, 2020 in (rounded)
TECH_PREMIUM_A = 1_440_000

# Manager's basis handed to later problems ("your manager's version")
U_MGR = 450_000
ALPHA_MGR = 2.22                     # Pareto fit at 450k (problem 1), rounded
LAMBDA_MGR = 8.66                    # losses > 450k a year in 2026, 2025 excluded (problem 2), rounded
CAT_BASIS_MGR = "NET"                # the wording confirms: QS inures to the cat XoL too (problem 4)

N_CHECK = 100_000                    # simulated years the starters use
SEED = 2026


# ------------------------------------------------------------------ data
def ensure_data():
    if not (RI / "cat_event_set.csv").exists():
        import subprocess
        import sys
        print("data/corvane/output missing or out of date: running data/corvane/generate.py ...")
        subprocess.run([sys.executable, str(ROOT / "data" / "corvane" / "generate.py")], check=True)


def load_listing() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(RI / "large_loss_listing.csv", parse_dates=["loss_date", "report_date"])


def load_index() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(RI / "claims_inflation_index.csv")


def load_gnpi() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(RI / "gnpi_by_year.csv")


def load_events() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(RI / "cat_event_set.csv")


def load_plan() -> dict:
    ensure_data()
    d = pd.read_csv(RI / "plan_2026_assumptions.csv")
    return dict(zip(d["item"], d["value"].astype(float)))


def load_quote() -> dict:
    ensure_data()
    return json.loads((RI / "reinsurer_quote_2027.json").read_text())


def as_if_listing() -> pd.DataFrame:
    """The listing at 2026Q3 cost levels (Base 6% for 2026), as in reinsurance/A problem 1."""
    lst, idx = load_listing(), load_index()
    m = dict(zip(idx["quarter"], idx["index"]))
    d = lst["loss_date"]
    q = d.dt.year.astype(str) + "Q" + d.dt.quarter.astype(str)
    out = lst[["loss_ref", "loss_date", "accident_year", "status", "incurred"]].copy()
    out["trend_factor"] = m[TARGET_QUARTER] / q.map(m)
    out["as_if"] = out["incurred"] * out["trend_factor"]
    return out


def complete_above() -> float:
    """Smallest as-if amount above which the listing is complete for every accident year."""
    idx = load_index()
    m = dict(zip(idx["quarter"], idx["index"]))
    return LISTING_THRESHOLD * m[TARGET_QUARTER] / m["2019Q1"]


def vehicle_years() -> dict:
    g = load_gnpi()
    return dict(zip(g["year"], g["earned_vehicle_years"]))


# ------------------------------------------------------------------ layer helpers
def layer(x, retention, limit):
    return np.minimum(limit, np.maximum(0.0, np.asarray(x, float) - retention))


def pareto_stop_loss(d, u, alpha):
    """E[(X - d)+] for a Pareto(u, alpha) with alpha > 1."""
    d = np.asarray(d, float)
    mean = u * alpha / (alpha - 1)
    return np.where(d <= u, mean - d, u / (alpha - 1) * (u / np.maximum(d, u)) ** (alpha - 1))


def pareto_layer_mean(u, alpha, retention, limit, qs=QS):
    """Expected loss to `limit xs retention` per Pareto loss, the layer applying to (1 - qs) * X."""
    s = 1 - qs
    return s * (pareto_stop_loss(retention / s, u, alpha) - pareto_stop_loss((retention + limit) / s, u, alpha))


# ------------------------------------------------------------------ P1 severity fit
def fit_pareto(x, u) -> float:
    y = np.asarray(x, float)
    y = y[y > u]
    return len(y) / np.log(y / u).sum()


def fit_lognormal(x, u) -> tuple[float, float]:
    """Lognormal fitted (MLE) to the excess over u: returns (mu, sigma) of log(X - u)."""
    y = np.asarray(x, float)
    ly = np.log(y[y > u] - u)
    return float(ly.mean()), float(ly.std(ddof=0))


def mean_excess(x, thresholds) -> np.ndarray:
    x = np.asarray(x, float)
    return np.array([(x[x > d] - d).mean() if (x > d).any() else np.nan for d in thresholds])


def loglik(x, u, alpha, mu, sigma) -> tuple[float, float]:
    from scipy import stats
    y = np.asarray(x, float)
    y = y[y > u]
    lp = stats.pareto.logpdf(y, alpha, scale=u).sum()
    ll = stats.lognorm.logpdf(y - u, sigma, scale=np.exp(mu)).sum()
    return float(lp), float(ll)


def tail_counts(x, u, alpha, mu, sigma, level=2_000_000) -> dict:
    """Observed vs fitted number of losses above `level`, given the n losses above u."""
    from scipy import stats
    y = np.asarray(x, float)
    y = y[y > u]
    n = len(y)
    return {"observed": int((y > level).sum()),
            "pareto": n * (u / level) ** alpha,
            "lognormal": n * stats.lognorm.sf(level - u, sigma, scale=np.exp(mu))}


def p1_answers(u: float) -> dict:
    x = as_if_listing()["as_if"].to_numpy()
    a = fit_pareto(x, u)
    mu, s = fit_lognormal(x, u)
    lp, ll = loglik(x, u, a, mu, s)
    return {"n_above": int((x > u).sum()), "alpha": a, "mu": mu, "sigma": s, "loglik_pareto": lp,
            "loglik_lognormal": ll, "tail": tail_counts(x, u, a, mu, s),
            "mean_excess_grid": [500_000, 1_000_000, 1_500_000],
            "mean_excess": mean_excess(x, [500_000, 1_000_000, 1_500_000]).tolist()}


# ------------------------------------------------------------------ P2 frequency-severity
def frequency(u=U_MGR, exclude_2025=True) -> float:
    a = as_if_listing()
    vy = vehicle_years()
    yrs = [y for y in YEARS if not (exclude_2025 and y == 2025)]
    n = int(((a["as_if"] > u) & a["accident_year"].isin(yrs)).sum())
    return n / sum(vy[y] for y in yrs) * vy[2026]


def draw_pareto(rng, n, u, alpha):
    return u * (1.0 - rng.random(n)) ** (-1.0 / alpha)


def simulate_layer_annual(lam, alpha, u, retention, limit, aal, n_years, rng, qs=QS) -> np.ndarray:
    counts = rng.poisson(lam, n_years)
    x = draw_pareto(rng, counts.sum(), u, alpha)
    year = np.repeat(np.arange(n_years), counts)
    per_loss = layer((1 - qs) * x, retention, limit)
    annual = np.bincount(year, weights=per_loss, minlength=n_years)
    return np.minimum(annual, aal)


def summarise(annual) -> dict:
    a = np.asarray(annual, float)
    return {"mean": a.mean(), "std": a.std(ddof=1), "p_attach": (a > 0).mean(), "q99": np.quantile(a, 0.99)}


def p2_analytic(lam, alpha, u, retention=L1_RET, limit=L1_LIM) -> dict:
    """No-AAL closed forms (the AAL is checked by simulation)."""
    s = 1 - QS
    p = (u / max(retention / s, u)) ** alpha
    e1 = pareto_layer_mean(u, alpha, retention, limit)
    return {"mean_no_aal": lam * e1, "p_attach": 1 - np.exp(-lam * p)}


def p2_answers(exclude_2025: bool, n=1_000_000, seed=1) -> dict:
    lam = frequency(U_MGR, exclude_2025)
    rng = np.random.default_rng(seed)
    s = summarise(simulate_layer_annual(lam, ALPHA_MGR, U_MGR, L1_RET, L1_LIM, L1_AAL, n, rng))
    return {"lambda": lam, **s, **{k + "_analytic": v for k, v in p2_analytic(lam, ALPHA_MGR, U_MGR).items()}}


# ------------------------------------------------------------------ P3 cat
CAT_OCC = {"retention": 3_000_000, "limit": 8_000_000, "reinstatements": (1.00,)}
CAT_AGG = {"retention": 6_000_000, "limit": 10_000_000}


def cat_shares(basis: str) -> tuple[float, float]:
    """(share of the event loss the cover applies to, Corvane's share of each recovery)."""
    if basis == "NET":        # QS inures: the cover protects Corvane's 80%; Corvane keeps all recoveries
        return 1 - QS, 1.0
    if basis == "GROSS":      # cover on 100% (common account): recoveries shared with the QS reinsurer
        return 1.0, 1 - QS
    raise ValueError("basis must be 'NET' or 'GROSS'")


def simulate_cat_events(events: pd.DataFrame, n_years, rng) -> tuple[np.ndarray, np.ndarray]:
    """Returns (year index, gross event loss) for every simulated event occurrence."""
    rate = events["annual_rate"].to_numpy(float)
    total = rate.sum()
    counts = rng.poisson(total, n_years)
    pick = rng.choice(len(rate), size=counts.sum(), p=rate / total)
    return np.repeat(np.arange(n_years), counts), events["event_loss"].to_numpy(float)[pick]


def cat_annual(year, gross, n_years, basis: str) -> pd.DataFrame:
    cover_share, rec_share = cat_shares(basis)
    covered = cover_share * gross
    occ_layer = layer(covered, CAT_OCC["retention"], CAT_OCC["limit"])
    aal = CAT_OCC["limit"] * (1 + len(CAT_OCC["reinstatements"]))
    df = pd.DataFrame({
        "gross_agg": np.bincount(year, gross, n_years),
        "gross_max": _annual_max(year, gross, n_years),
        "occ_rec": np.minimum(np.bincount(year, occ_layer, n_years), aal) * rec_share,
    })
    df["agg_rec"] = layer(np.bincount(year, covered, n_years), CAT_AGG["retention"], CAT_AGG["limit"]) * rec_share
    df["net_before"] = (1 - QS) * df["gross_agg"]
    df["net_occ"] = df["net_before"] - df["occ_rec"]
    df["net_agg"] = df["net_before"] - df["agg_rec"]
    return df


def _annual_max(year, x, n_years):
    out = np.zeros(n_years)
    np.maximum.at(out, year, x)
    return out


def rp_table(annual: pd.DataFrame, rps=RETURN_PERIODS) -> pd.DataFrame:
    rows = []
    for t in rps:
        p = 1 - 1 / t
        rows.append({"return_period": t, "gross_oep": np.quantile(annual["gross_max"], p),
                     "gross_aep": np.quantile(annual["gross_agg"], p),
                     "net_aep_no_cover": np.quantile(annual["net_before"], p),
                     "net_aep_occ": np.quantile(annual["net_occ"], p),
                     "net_aep_agg": np.quantile(annual["net_agg"], p)})
    return pd.DataFrame(rows)


def analytic_oep(events: pd.DataFrame, rps=RETURN_PERIODS) -> dict:
    """OEP loss at each return period from the event set: the largest event loss whose
    exceedance probability 1 - exp(-cumulative rate) is at least 1/T."""
    s = events.sort_values("event_loss", ascending=False, kind="stable")
    ep = 1 - np.exp(-s["annual_rate"].cumsum().to_numpy())
    loss = s["event_loss"].to_numpy()
    return {t: float(loss[np.argmax(ep >= 1 / t)]) for t in rps}


def p3_answers(basis: str, n=1_000_000, seed=1) -> dict:
    ev = load_events()
    cover_share, rec_share = cat_shares(basis)
    rate, loss = ev["annual_rate"].to_numpy(float), ev["event_loss"].to_numpy(float)
    el_occ_analytic = float((rate * layer(cover_share * loss, CAT_OCC["retention"], CAT_OCC["limit"])).sum()) * rec_share
    rng = np.random.default_rng(seed)
    yr, g = simulate_cat_events(ev, n, rng)
    ann = cat_annual(yr, g, n, basis)
    return {"total_rate": float(rate.sum()), "expected_event_loss": float((rate * loss).sum()),
            "el_occ_analytic": el_occ_analytic, "el_occ_sim": ann["occ_rec"].mean(),
            "el_agg_sim": ann["agg_rec"].mean(), "p_attach_occ": (ann["occ_rec"] > 0).mean(),
            "p_attach_agg": (ann["agg_rec"] > 0).mean(), "analytic_oep": analytic_oep(ev),
            "rp": rp_table(ann), "annual": ann}


# ------------------------------------------------------------------ P4 programmes
def structures(quote: dict | None = None) -> dict:
    """The four structures compared in problem 4 (QS 20% in all of them)."""
    q = quote or load_quote()
    def pr(d):
        return [(x["retention"], x["limit"], tuple(x["reinstatements"]), x["deposit_premium"]) for x in d]
    X, Y, C = q["programmes"]["X"], q["programmes"]["Y"], q["current_for_reference"]
    return {
        "QS only": {"per_risk": [], "cat": None},
        "Current": {"per_risk": pr(C["per_risk"]), "cat": None},
        "X": {"per_risk": pr(X["per_risk"]), "cat": ("occurrence", X["cat"]["retention"], X["cat"]["limit"],
                                                      tuple(X["cat"]["reinstatements"]), X["cat"]["deposit_premium"])},
        "Y": {"per_risk": pr(Y["per_risk"]), "cat": ("aggregate", Y["cat"]["retention"], Y["cat"]["limit"],
                                                      tuple(Y["cat"]["reinstatements"]), Y["cat"]["deposit_premium"])},
    }


def xol_cover(year, losses, n_years, retention, limit, reinstatements, deposit):
    """Per-loss (or per-event) XoL with an AAL of limit x (1 + n) and reinstatement premium
    pro rata to amount. `losses` are already on the covered basis. Returns (recoveries, rip) by year."""
    annual = np.bincount(year, layer(losses, retention, limit), n_years)
    k = len(reinstatements)
    rec = np.minimum(annual, limit * (1 + k))
    rip = np.zeros(n_years)
    for j, rate in enumerate(reinstatements, start=1):
        band = np.clip(np.minimum(annual, j * limit) - (j - 1) * limit, 0, limit)
        rip += rate * deposit * band / limit
    return rec, rip


def simulate_portfolio(n_years, rng, lam=LAMBDA_MGR, alpha=ALPHA_MGR, u=U_MGR, events=None) -> dict:
    """Common random numbers: one set of simulated years used for every structure."""
    events = load_events() if events is None else events
    counts = rng.poisson(lam, n_years)
    large = draw_pareto(rng, counts.sum(), u, alpha)
    large_year = np.repeat(np.arange(n_years), counts)
    cat_year, cat = simulate_cat_events(events, n_years, rng)
    return {"n": n_years, "large_year": large_year, "large": large, "cat_year": cat_year, "cat": cat}


def net_results(sim: dict, structure: dict, plan: dict | None = None) -> pd.DataFrame:
    plan = plan or load_plan()
    n = sim["n"]
    gep, qs = plan["gross_earned_premium"], plan["qs_cession"]
    fixed = (gep * (1 - qs) + gep * qs * plan["qs_ceding_commission"] - gep * plan["expense_ratio"]
             - gep * plan["attritional_loss_ratio"] * (1 - qs))
    large_net = (1 - qs) * sim["large"]
    cat_net = (1 - qs) * sim["cat"]
    retained = np.bincount(sim["large_year"], large_net, n) + np.bincount(sim["cat_year"], cat_net, n)
    rec, prem = np.zeros(n), np.zeros(n)
    for ret, lim, reinst, dep in structure["per_risk"]:
        r, rip = xol_cover(sim["large_year"], large_net, n, ret, lim, reinst, dep)
        rec += r
        prem += dep + rip
    if structure["cat"] is not None:
        kind, ret, lim, reinst, dep = structure["cat"]
        if kind == "occurrence":
            r, rip = xol_cover(sim["cat_year"], cat_net, n, ret, lim, reinst, dep)
        else:
            r, rip = layer(np.bincount(sim["cat_year"], cat_net, n), ret, lim), np.zeros(n)
        rec += r
        prem += dep + rip
    return pd.DataFrame({"recoveries": rec, "ri_premium": prem, "net_result": fixed - retained + rec - prem})


def metrics(df: pd.DataFrame) -> dict:
    nr = df["net_result"]
    mean = nr.mean()
    return {"expected_net_result": mean, "std": nr.std(ddof=1),
            "shortfall_200": mean - np.quantile(nr, 0.005),
            "result_1in200": np.quantile(nr, 0.005),
            "p_loss": (nr < 0).mean(),
            "ceded_margin": (df["ri_premium"] - df["recoveries"]).mean(),
            "expected_recoveries": df["recoveries"].mean(),
            "expected_ri_premium": df["ri_premium"].mean()}


def p4_answers(n=1_000_000, seed=1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    sim = simulate_portfolio(n, rng)
    plan = load_plan()
    rows = {name: metrics(net_results(sim, s, plan)) for name, s in structures().items()}
    return pd.DataFrame(rows).T
