"""
Capital A / P2: Mack standard error of the paid chain-ladder reserve.

Run it:      python starter.py                 (from this folder)
Check it:    python check.py capital A 2       (from the repo root)

Works on the OFFICIAL ex-cat paid triangle (../paid_triangle_excat.csv), so a
slip in P1 doesn't carry over. NO tail factor here: Mack is run on the
84-month triangle; the tail is dealt with in P4.

Notation (Mack 1993), with n = 7 accident years i = 0..6 and ages j = 0..6:
  C[i, j]   cumulative paid, f[j] the volume-weighted factor from age j to j+1
  C_hat     the triangle completed with the chain ladder (future cells = C * f ...)
Fill in every TODO and keep the function names and arguments.
"""
from pathlib import Path

import numpy as np
import pandas as pd

TRIANGLE = Path(__file__).resolve().parents[1] / "paid_triangle_excat.csv"


# ---------------------------------------------------------------- given
def load_triangle(path=TRIANGLE) -> pd.DataFrame:
    """Official triangle: index = accident year 2019..2025, columns = ages 12..84 (ints), NaN = future."""
    tri = pd.read_csv(path, index_col="accident_year")
    tri.columns = tri.columns.astype(int)
    return tri


def volume_weighted_ldfs(tri: pd.DataFrame) -> list:
    out = []
    for j in range(tri.shape[1] - 1):
        both = tri.iloc[:, j + 1].notna()
        out.append(tri.iloc[:, j + 1][both].sum() / tri.iloc[:, j][both].sum())
    return out


# ---------------------------------------------------------------- TODO
def sigma2(tri: pd.DataFrame, ldfs: list) -> np.ndarray:
    """Mack's variance parameters sigma^2[j], j = 0..5 (one per development period).

    For j with at least 2 link ratios (j = 0..4):
        sigma2[j] = 1/(k-1) * sum_i C[i,j] * (C[i,j+1]/C[i,j] - f[j])^2
    where the sum is over the k accident years that have both ages.
    The last period (72-84) has only ONE link ratio, so use Mack's extrapolation:
        sigma2[5] = min(sigma2[4]^2 / sigma2[3], sigma2[3], sigma2[4])
    """
    # TODO
    raise NotImplementedError


def mack_se_by_ay(tri: pd.DataFrame, ldfs: list, s2: np.ndarray) -> pd.Series:
    """Standard error of each accident year's reserve (index = accident year).

    mse[i] = U[i]^2 * sum over the FUTURE periods j of AY i  (j = n-1-i .. n-2) of
                 s2[j] / f[j]^2 * ( 1 / C_hat[i, j]  +  1 / S[j] )
    U[i]  = chain-ladder ultimate (no tail)
    S[j]  = sum of C[k, j] over the accident years k that have age j+1 observed
    C_hat[i, j] = actual C[i, j] on the latest diagonal, projected value after it.
    SE = sqrt(mse). AY2019 (fully developed) has SE 0.
    """
    # TODO
    raise NotImplementedError


def mack_se_total(tri: pd.DataFrame, ldfs: list, s2: np.ndarray) -> float:
    """Standard error of the TOTAL reserve.

    mse_total = sum_i mse[i]
              + sum over pairs i < k of  2 * U[i] * U[k] * sum_{j = n-1-i}^{n-2} s2[j] / f[j]^2 / S[j]
    The second term exists because every AY is projected with the SAME estimated factors.
    """
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    tri = load_triangle()
    f = volume_weighted_ldfs(tri)
    s2 = sigma2(tri, f)
    print("sigma^2:", np.round(s2, 2))
    se = mack_se_by_ay(tri, f, s2)
    print(se.round(0))
    print(f"Total SE: {mack_se_total(tri, f, s2):,.0f}")
    # se.to_clipboard(excel=True) copies the column for pasting into starter.xlsx
