"""
Capital B / P1 model solution: premium risk for the 2026 plan year.

    python solution.py        (from this folder)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "data" / "generate.py").exists())
PLAN = ROOT / "data" / "capital_business_plan_2026.csv"
SEED = 2026
N_SIMS = 10_000


def load_plan(path=PLAN) -> dict:
    df = pd.read_csv(path)
    return {(i, ln): float(v) for i, ln, v in zip(df["item"], df["line"], df["value"])}


def lognormal_params(mean: float, cv: float) -> tuple:
    sigma = np.sqrt(np.log(1 + cv ** 2))
    return np.log(mean) - sigma ** 2 / 2, sigma


def capped_pareto_mean(xm: float, alpha: float, cap: float) -> float:
    # E[min(X, cap)] = xm + integral from xm to cap of (xm/x)^alpha dx
    return xm + xm / (alpha - 1) * (1 - (xm / cap) ** (alpha - 1))


def expected_losses(plan: dict) -> dict:
    n = plan[("policies", "ALL")]
    od = n * plan[("claim_frequency", "OD")] * plan[("mean_severity", "OD")]
    tp = n * plan[("claim_frequency", "TPBI")] * plan[("mean_severity", "TPBI")]
    lg = plan[("large_frequency", "TPBI")] * capped_pareto_mean(
        plan[("large_threshold", "TPBI")], plan[("large_pareto_alpha", "TPBI")], plan[("large_cap", "TPBI")])
    return {"OD": od, "TPBI": tp, "large": lg, "total": od + tp + lg}


def simulate_premium_losses(plan: dict, n_sims: int = N_SIMS, seed: int = SEED,
                            parameter_uncertainty: bool = True) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    # 1. one "kind of year" per simulation, shared by both lines
    if parameter_uncertainty:
        cv = plan[("frequency_param_cv", "ALL")]
        freq_mult = rng.gamma(1 / cv ** 2, cv ** 2, n_sims)               # mean 1, CV cv
        sev_mult = rng.lognormal(*lognormal_params(1.0, plan[("inflation_param_sd", "ALL")]), n_sims)
    else:
        freq_mult = np.ones(n_sims)
        sev_mult = np.ones(n_sims)
    sim_id = np.arange(n_sims)
    out = {}
    # 2. attritional: Poisson counts, lognormal severities, summed per simulation
    for line in ("OD", "TPBI"):
        lam = plan[("policies", "ALL")] * plan[("claim_frequency", line)] * freq_mult
        counts = rng.poisson(lam)
        mu, sigma = lognormal_params(plan[("mean_severity", line)], plan[("severity_cv", line)])
        sev = rng.lognormal(mu, sigma, counts.sum()) * np.repeat(sev_mult, counts)
        out[f"attritional_{line}"] = np.bincount(np.repeat(sim_id, counts), weights=sev, minlength=n_sims)
    # 3. large: Poisson count, single-parameter Pareto above the threshold, capped
    xm, alpha, cap = plan[("large_threshold", "TPBI")], plan[("large_pareto_alpha", "TPBI")], plan[("large_cap", "TPBI")]
    n_large = rng.poisson(plan[("large_frequency", "TPBI")], n_sims)
    x = np.minimum(xm * (1 + rng.pareto(alpha, n_large.sum())), cap)   # numpy's pareto is Lomax: add 1
    out["large"] = np.bincount(np.repeat(sim_id, n_large), weights=x, minlength=n_sims)
    df = pd.DataFrame(out)
    df["total"] = df.sum(axis=1)
    return df


def summarise(x) -> dict:
    x = np.asarray(x, dtype=float)
    return {"mean": x.mean(), "sd": x.std(ddof=1), "p75": np.percentile(x, 75), "p90": np.percentile(x, 90),
            "p95": np.percentile(x, 95), "p995": np.percentile(x, 99.5)}


def plot(sims: pd.DataFrame, expected: float, path=HERE / "premium_losses.png") -> Path:
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(sims["total"] / 1e6, bins=80, color="#4472C4")
    for v, lab, ls in ((expected, "Expected (plan)", "-"), (np.percentile(sims["total"], 99.5), "1-in-200", "--")):
        ax.axvline(v / 1e6, color="black", linestyle=ls, label=f"{lab}: £{v / 1e6:.2f}m")
    ax.set_title("Larkspur 2026: simulated attritional + large claims (10,000 years)")
    ax.set_xlabel("Claims cost (GBP m)")
    ax.set_ylabel("Simulated years")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


if __name__ == "__main__":
    plan = load_plan()
    e = expected_losses(plan)
    print({k: round(v) for k, v in e.items()})
    sims = simulate_premium_losses(plan)
    s = summarise(sims["total"])
    for k, v in s.items():
        print(f"{k:>5}: {v:,.0f}")
    s0 = summarise(simulate_premium_losses(plan, parameter_uncertainty=False)["total"])
    print(f"CV with parameter uncertainty {s['sd'] / s['mean']:.2%}, without {s0['sd'] / s0['mean']:.2%} (SD without: {s0['sd']:,.0f})")
    print(f"premium risk capital (99.5th - expected) {s['p995'] - e['total']:,.0f}")
    sims.to_csv(HERE / "premium_sims.csv", index=False)
    print("wrote", plot(sims, e["total"]))
