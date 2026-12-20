"""MODEL SOLUTION. Problem 1 - fit a large-loss severity distribution above a threshold.

Run:   python reinsurance/B/p1_severity_fit/starter.py
Check: python check.py reinsurance B 1

Everything is in 2026Q3 money (the as-if listing from reinsurance/A problem 1, Base inflation).
Amounts are GROSS (100%, before the quota share): the QS is applied later, in the simulation.
"""
import json
import pathlib

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy import stats  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "check.py").exists())
RI = ROOT / "data" / "corvane" / "output" / "reinsurance"

# TODO 0: your assumptions (see brief.md)
THRESHOLD = 450_000     # complete above 405,851 (250k nominal at 2019Q1 indexed to 2026Q3), plus a buffer
CHOSEN_MODEL = "PARETO"


def load_as_if() -> pd.DataFrame:
    """Given: the large-loss listing at 2026Q3 cost levels (your manager's version of A problem 1).
    Columns: loss_ref, loss_date, accident_year, status, incurred, trend_factor, as_if."""
    lst = pd.read_csv(RI / "large_loss_listing.csv", parse_dates=["loss_date"])
    idx = pd.read_csv(RI / "claims_inflation_index.csv")
    m = dict(zip(idx["quarter"], idx["index"]))
    q = lst["loss_date"].dt.year.astype(str) + "Q" + lst["loss_date"].dt.quarter.astype(str)
    out = lst[["loss_ref", "loss_date", "accident_year", "status", "incurred"]].copy()
    out["trend_factor"] = m["2026Q3"] / q.map(m)
    out["as_if"] = out["incurred"] * out["trend_factor"]
    return out


def fit_pareto(x, u) -> float:
    """Maximum-likelihood Pareto shape alpha for the losses STRICTLY above u, with P(X > x) = (u/x)^alpha.

    scipy: stats.pareto.fit(data, floc=0, fscale=u) returns (alpha, loc, scale).
    Fix loc and scale; if you let scipy choose them it fits a different (3-parameter) model.
    Cross-check: the MLE has a closed form, alpha = n / sum(log(x / u)).
    """
    y = np.asarray(x, float)
    y = y[y > u]
    alpha, _, _ = stats.pareto.fit(y, floc=0, fscale=u)
    return float(alpha)


def fit_lognormal(x, u) -> tuple:
    """Lognormal fitted to the EXCESS over the threshold, Y = X - u, for losses strictly above u.
    Return (mu, sigma), the mean and standard deviation of log(Y).

    scipy: s, loc, scale = stats.lognorm.fit(y, floc=0)   ->   sigma = s, mu = log(scale)
    """
    y = np.asarray(x, float)
    y = y[y > u] - u
    s, _, scale = stats.lognorm.fit(y, floc=0)
    return float(np.log(scale)), float(s)


def mean_excess(x, thresholds) -> np.ndarray:
    """Empirical mean excess e(d) = average of (x - d) over the losses with x > d, for each d.
    Return a numpy array the same length as thresholds (np.nan where no loss exceeds d).
    """
    x = np.asarray(x, float)
    return np.array([(x[x > d] - d).mean() if (x > d).any() else np.nan for d in thresholds])


def compare(x, u, alpha, mu, sigma, level=2_000_000) -> dict:
    """Goodness-of-fit numbers for the losses above u. Return a dict with keys:
        n                 number of losses above u
        loglik_pareto     sum of stats.pareto.logpdf(x, alpha, scale=u)
        loglik_lognormal  sum of stats.lognorm.logpdf(x - u, sigma, scale=exp(mu))
        aic_pareto        2 * 1 - 2 * loglik_pareto        (1 fitted parameter)
        aic_lognormal     2 * 2 - 2 * loglik_lognormal     (2 fitted parameters)
        observed_above    number of losses above `level`
        pareto_above      n * P(X > level) under the Pareto
        lognormal_above   n * P(X > level) under the lognormal  (stats.lognorm.sf(level - u, ...))
    """
    y = np.asarray(x, float)
    y = y[y > u]
    n = len(y)
    lp = stats.pareto.logpdf(y, alpha, scale=u).sum()
    ll = stats.lognorm.logpdf(y - u, sigma, scale=np.exp(mu)).sum()
    return {"n": n, "loglik_pareto": lp, "loglik_lognormal": ll,
            "aic_pareto": 2 * 1 - 2 * lp, "aic_lognormal": 2 * 2 - 2 * ll,
            "observed_above": int((y > level).sum()),
            "pareto_above": n * (u / level) ** alpha,
            "lognormal_above": n * stats.lognorm.sf(level - u, sigma, scale=np.exp(mu))}


def make_plots(x, u, alpha, mu, sigma, outdir) -> list:
    """Save three PNG charts in outdir and return their paths:
        qq_pareto.png     sorted losses above u vs Pareto quantiles, log-log axes, with a y = x line
        qq_lognormal.png  sorted losses above u vs lognormal quantiles (u + lognormal quantile), log-log
        mean_excess.png   mean excess e(d) against d, for d from u up to about the 5th largest loss
    Plotting positions for the i-th smallest of n losses: p_i = (i - 0.5) / n.
    See the plotting primer in hints.md.
    """
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    y = np.sort(np.asarray(x, float)[np.asarray(x, float) > u])
    n = len(y)
    p = (np.arange(1, n + 1) - 0.5) / n
    theo = {"pareto": u * (1 - p) ** (-1 / alpha),
            "lognormal": u + stats.lognorm.ppf(p, sigma, scale=np.exp(mu))}
    paths = []
    for name, q in theo.items():
        fig, ax = plt.subplots(figsize=(5, 5))
        ax.scatter(q, y, s=14)
        lo, hi = min(q.min(), y.min()), max(q.max(), y.max())
        ax.plot([lo, hi], [lo, hi], color="grey", lw=1)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel(f"fitted {name} quantile (GBP)")
        ax.set_ylabel("observed as-if loss (GBP)")
        ax.set_title(f"QQ plot: {name}, losses above {u:,.0f}")
        fig.tight_layout()
        paths.append(outdir / f"qq_{name}.png")
        fig.savefig(paths[-1], dpi=110)
        plt.close(fig)
    d = np.linspace(u, y[-5], 60)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(d, mean_excess(y, d), marker=".", label="empirical")
    ax.plot(d, d / (alpha - 1), ls="--", label=f"Pareto (alpha {alpha:.2f}): d / (alpha - 1)")
    ax.set_xlabel("threshold d (GBP)")
    ax.set_ylabel("mean excess e(d) (GBP)")
    ax.set_title("Mean excess plot")
    ax.legend()
    fig.tight_layout()
    paths.append(outdir / "mean_excess.png")
    fig.savefig(paths[-1], dpi=110)
    plt.close(fig)
    return [str(p_) for p_ in paths]


if __name__ == "__main__":
    df = load_as_if()
    x = df["as_if"].to_numpy()
    u = THRESHOLD
    a = fit_pareto(x, u)
    mu, s = fit_lognormal(x, u)
    res = compare(x, u, a, mu, s)
    print(f"threshold {u:,.0f}: {res['n']} losses   Pareto alpha {a:.3f}   lognormal mu {mu:.3f} sigma {s:.3f}")
    print(json.dumps({k: round(float(v), 3) for k, v in res.items()}, indent=2))
    print("mean excess at 0.5m / 1m / 1.5m:", np.round(mean_excess(x, [5e5, 1e6, 1.5e6]), 0))
    print("plots:", make_plots(x, u, a, mu, s, HERE / "plots"))
