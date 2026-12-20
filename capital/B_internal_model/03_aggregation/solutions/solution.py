"""
Capital B / P3 model solution: aggregation with a Gaussian copula.

    python solution.py        (from this folder)
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "data" / "generate.py").exists())
MARGINALS = ROOT / "capital" / "B_internal_model" / "official_marginals.csv"
CORR = ROOT / "data" / "capital_correlation_proposal.csv"
RISKS = ["reserve", "premium", "cat"]
SEED = 2026
N_SIMS = 20_000


def load_marginals(path=MARGINALS) -> pd.DataFrame:
    return pd.read_csv(path)


def load_correlation(path=CORR, risks=RISKS) -> np.ndarray:
    df = pd.read_csv(path)
    m = np.eye(len(risks))
    for a, b, r in df[["risk_1", "risk_2", "correlation"]].itertuples(index=False):
        i, j = risks.index(a), risks.index(b)
        m[i, j] = m[j, i] = r
    return m


def var_covar(capitals, corr) -> float:
    c = np.asarray(capitals, dtype=float)
    return float(np.sqrt(c @ corr @ c))


def gaussian_copula(marginals: pd.DataFrame, corr: np.ndarray, n_sims: int = N_SIMS, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    chol = np.linalg.cholesky(corr)                       # corr = L @ L.T
    z = rng.standard_normal((n_sims, len(RISKS))) @ chol.T   # correlated standard normals
    u = norm.cdf(z)                                         # correlated uniforms
    out = pd.DataFrame({k: np.quantile(marginals[k].to_numpy(), u[:, i]) for i, k in enumerate(RISKS)})
    out["total"] = out[RISKS].sum(axis=1)
    return out


def summarise_joint(joint: pd.DataFrame) -> dict:
    st = {k: float(np.percentile(joint[k], 99.5)) for k in RISKS}
    tot = sum(st.values())
    div = float(np.percentile(joint["total"], 99.5))
    return {"standalone": st, "sum_standalone": tot, "diversified": div, "benefit": tot - div,
            "benefit_pct": (tot - div) / tot, "p90_total": float(np.percentile(joint["total"], 90))}


if __name__ == "__main__":
    marg = load_marginals()
    corr = load_correlation()
    caps = [np.percentile(marg[k], 99.5) for k in RISKS]
    vc = var_covar(caps, corr)
    print("stand-alone:", [f"{c:,.0f}" for c in caps], f"sum {sum(caps):,.0f}")
    print(f"var-covar diversified {vc:,.0f}  benefit {1 - vc / sum(caps):.1%}")
    joint = gaussian_copula(marg, corr)
    s = summarise_joint(joint)
    print(f"copula diversified {s['diversified']:,.0f}  benefit {s['benefit_pct']:.1%}  1-in-10 total {s['p90_total']:,.0f}")
    print("copula stand-alone:", {k: round(v) for k, v in s["standalone"].items()})
    print("realised Pearson correlations of the simulated losses:")
    print(joint[RISKS].corr().round(3))
    joint.to_csv(HERE / "joint_sims.csv", index=False)
