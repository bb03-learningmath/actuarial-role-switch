"""
Capital B / P3(b): aggregation with a Gaussian copula.

Run it:      python starter.py                 (from this folder; a second or two)
Check it:    python check.py capital B 3       (from the repo root)

Inputs:
  ../official_marginals.csv  10,000 stand-alone simulations of each risk, as LOSS IN
                             EXCESS OF EXPECTED (reserve: over the booked best estimate,
                             Base tail; premium: over the plan's expected claims; cat:
                             aggregate over the AAL). Each column was simulated on its
                             own: row 17 of 'reserve' has nothing to do with row 17 of 'cat'.
  data/capital_correlation_proposal.csv   the proposed correlations.

The copula in one paragraph. The stand-alone simulations tell us how big each
risk can get, but not how the risks move together. A Gaussian copula supplies
the "moving together": draw correlated standard normals, turn each into a
uniform with the normal CDF (so each is a rank between 0 and 1), and read each
risk's loss at that rank from its own stand-alone distribution. Big normal ->
high rank -> bad year for that risk, and correlated normals make bad years
coincide. Fill in every TODO and keep the names and arguments.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm  # noqa: F401  (you'll need norm.cdf)

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "data" / "generate.py").exists())
MARGINALS = ROOT / "capital" / "B_internal_model" / "official_marginals.csv"
CORR = ROOT / "data" / "capital_correlation_proposal.csv"
RISKS = ["reserve", "premium", "cat"]
SEED = 2026
N_SIMS = 20_000


# ---------------------------------------------------------------- given
def load_marginals(path=MARGINALS) -> pd.DataFrame:
    return pd.read_csv(path)


# ---------------------------------------------------------------- TODO
def load_correlation(path=CORR, risks=RISKS) -> np.ndarray:
    """3x3 numpy array in the order of `risks`, ones on the diagonal, symmetric."""
    # TODO
    raise NotImplementedError


def var_covar(capitals, corr) -> float:
    """Diversified capital = sqrt(c' R c) for stand-alone capitals c. Same formula as your Excel."""
    # TODO
    raise NotImplementedError


def gaussian_copula(marginals: pd.DataFrame, corr: np.ndarray, n_sims: int = N_SIMS, seed: int = SEED) -> pd.DataFrame:
    """Joint simulations: columns reserve, premium, cat, total (= sum of the three). Length n_sims.

    rng = np.random.default_rng(seed), created HERE, once. Then:
      1. L = Cholesky factor of corr (corr = L @ L.T)
      2. z = (n_sims x 3 independent standard normals) @ L.T     -> correlated normals
      3. u = normal CDF of z                                      -> correlated uniforms
      4. each risk's loss = its stand-alone distribution read at u: np.quantile(marginal, u)
         (default linear method)
    """
    # TODO
    raise NotImplementedError


def summarise_joint(joint: pd.DataFrame) -> dict:
    """{'standalone': {risk: 99.5th pct of that column}, 'sum_standalone', 'diversified'
    (99.5th pct of total), 'benefit' (sum - diversified), 'benefit_pct' (benefit / sum),
    'p90_total' (90th pct of total, i.e. the 1-in-10 combined loss)}"""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    marg = load_marginals()
    corr = load_correlation()
    caps = [np.percentile(marg[k], 99.5) for k in RISKS]
    print("stand-alone 1-in-200:", [f"{c:,.0f}" for c in caps])
    print(f"var-covar diversified: {var_covar(caps, corr):,.0f}")
    joint = gaussian_copula(marg, corr)
    for k, v in summarise_joint(joint).items():
        print(k, v)
    print(joint[RISKS].corr().round(3))
    joint.to_csv(HERE / "joint_sims.csv", index=False)
