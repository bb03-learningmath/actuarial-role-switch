"""
Capital A / P3: ODP bootstrap of the paid triangle (England & Verrall).

Run it:      python starter.py                 (from this folder; ~10 s)
Check it:    python check.py capital A 3       (from the repo root)

Works on the OFFICIAL ex-cat paid triangle (../paid_triangle_excat.csv), with no tail.
Fill in every TODO and keep the function names and arguments.

The method in one paragraph. The chain ladder gives a FITTED incremental for
every observed cell. The gaps between actual and fitted (scaled Pearson
residuals) tell us how noisy the data is. We build thousands of "pseudo"
triangles by putting the residuals back in at random, re-run the chain
ladder on each (parameter uncertainty), and add random noise to each
projected future payment (process uncertainty). The spread of the resulting
reserves is the reserve distribution.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TRIANGLE = HERE.parent / "paid_triangle_excat.csv"
SEED = 2026
N_SIMS = 10_000


# ---------------------------------------------------------------- given
def load_triangle(path=TRIANGLE) -> pd.DataFrame:
    tri = pd.read_csv(path, index_col="accident_year")
    tri.columns = tri.columns.astype(int)
    return tri


def volume_weighted_ldfs(tri: pd.DataFrame) -> list:
    out = []
    for j in range(tri.shape[1] - 1):
        both = tri.iloc[:, j + 1].notna()
        out.append(tri.iloc[:, j + 1][both].sum() / tri.iloc[:, j][both].sum())
    return out


def to_incremental(cum: pd.DataFrame) -> pd.DataFrame:
    inc = cum.diff(axis=1)
    inc.iloc[:, 0] = cum.iloc[:, 0]
    return inc


# ---------------------------------------------------------------- TODO: deterministic part
def fitted_incrementals(tri: pd.DataFrame, ldfs: list) -> pd.DataFrame:
    """Fitted INCREMENTAL paid for every observed cell (NaN in future cells).

    Work BACKWARDS from each AY's latest diagonal: fitted cumulative at the latest
    age = actual; at the age before = that / f[j]; and so on to age 12. Then
    difference to incrementals.
    """
    # TODO
    raise NotImplementedError


def pearson_residuals(tri: pd.DataFrame, fitted_inc: pd.DataFrame) -> pd.DataFrame:
    """Unscaled Pearson residuals r = (actual incremental - fitted) / sqrt(fitted). NaN in future cells."""
    # TODO
    raise NotImplementedError


def scale_parameter(resid: pd.DataFrame) -> float:
    """phi = sum(r^2) / (N - p): N = number of observed cells (28), p = parameters (2n - 1 = 13)."""
    # TODO
    raise NotImplementedError


def residual_pool(resid: pd.DataFrame) -> np.ndarray:
    """1-D array to sample from: observed residuals x sqrt(N / (N - p)) (degrees-of-freedom
    adjustment), with the residuals that are exactly zero removed (|r| < 1e-8)."""
    # TODO
    raise NotImplementedError


# ---------------------------------------------------------------- TODO: simulation
def bootstrap_reserves(tri: pd.DataFrame, n_sims: int = N_SIMS, seed: int = SEED) -> np.ndarray:
    """Simulated TOTAL reserve (all AYs), one value per simulation. Length n_sims.

    rng = np.random.default_rng(seed) -- create it HERE, once, so the same seed
    always gives the same answer. Then for each simulation:
      1. draw N residuals from the pool WITH replacement; pseudo incremental in each
         observed cell = fitted + r* x sqrt(fitted)
      2. cumulate the pseudo triangle and re-estimate volume-weighted factors f*
      3. from the PSEUDO triangle's latest diagonal, project expected cumulative paid
         forward with f*; expected future incremental mu = C x (f* - 1)
      4. process noise: each future incremental ~ Gamma(shape = mu/phi, scale = phi),
         which has mean mu and variance phi x mu. If mu <= 0, just use mu.
      5. simulated reserve = sum of the simulated future incrementals
    """
    # TODO
    raise NotImplementedError


def summarise(sims: np.ndarray) -> dict:
    """{'mean', 'sd', 'p75', 'p95', 'p995', 'max'}. Use np.percentile's default
    (linear) method, which is what Excel's PERCENTILE.INC does. sd with ddof=1."""
    # TODO
    raise NotImplementedError


def plot_histogram(sims: np.ndarray, path=HERE / "reserve_histogram.png", cl_reserve: float = None) -> Path:
    """Histogram of simulated reserves with vertical lines at the mean and the 99.5th
    percentile (and the chain-ladder reserve if given). Title, axis labels in GBP m. Save to path."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    tri = load_triangle()
    f = volume_weighted_ldfs(tri)
    m = fitted_incrementals(tri, f)
    r = pearson_residuals(tri, m)
    print(f"phi = {scale_parameter(r):,.1f}")
    sims = bootstrap_reserves(tri)
    for k, v in summarise(sims).items():
        print(f"{k:>5}: {v:,.0f}")
    pd.DataFrame({"reserve": sims}).to_csv(HERE / "bootstrap_sims.csv", index=False)
    print("wrote", plot_histogram(sims))
