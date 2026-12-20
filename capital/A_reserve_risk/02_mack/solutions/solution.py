"""Capital A / P2 model solution: Mack standard errors."""
from pathlib import Path

import numpy as np
import pandas as pd

TRIANGLE = Path(__file__).resolve().parents[2] / "paid_triangle_excat.csv"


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


def _parts(tri, ldfs):
    C = tri.to_numpy(dtype=float)
    n = C.shape[1]
    f = np.asarray(ldfs)
    C_hat = C.copy()
    for j in range(n - 1):
        C_hat[:, j + 1] = np.where(np.isnan(C[:, j + 1]), C_hat[:, j] * f[j], C[:, j + 1])
    S = np.array([np.nansum(C[: n - 1 - j, j]) for j in range(n - 1)])
    return C, C_hat, f, S, n


def sigma2(tri: pd.DataFrame, ldfs: list) -> np.ndarray:
    C, _, f, _, n = _parts(tri, ldfs)
    s2 = np.empty(n - 1)
    for j in range(n - 2):
        k = n - 1 - j                       # AYs with both ages
        link = C[:k, j + 1] / C[:k, j]
        s2[j] = np.sum(C[:k, j] * (link - f[j]) ** 2) / (k - 1)
    s2[n - 2] = min(s2[n - 3] ** 2 / s2[n - 4], s2[n - 4], s2[n - 3])
    return s2


def _mse(tri, ldfs, s2):
    C, C_hat, f, S, n = _parts(tri, ldfs)
    U = C_hat[:, -1]
    mse = np.zeros(n)
    for i in range(n):
        js = np.arange(n - 1 - i, n - 1)
        mse[i] = U[i] ** 2 * np.sum(s2[js] / f[js] ** 2 * (1 / C_hat[i, js] + 1 / S[js]))
    return mse, U, f, S, n


def mack_se_by_ay(tri: pd.DataFrame, ldfs: list, s2: np.ndarray) -> pd.Series:
    mse, *_ = _mse(tri, ldfs, s2)
    return pd.Series(np.sqrt(mse), index=tri.index, name="mack_se")


def mack_se_total(tri: pd.DataFrame, ldfs: list, s2: np.ndarray) -> float:
    mse, U, f, S, n = _mse(tri, ldfs, s2)
    total = mse.sum()
    for i in range(n):
        for k in range(i + 1, n):
            js = np.arange(n - 1 - i, n - 1)
            total += 2 * U[i] * U[k] * np.sum(s2[js] / f[js] ** 2 / S[js])
    return float(np.sqrt(total))


if __name__ == "__main__":
    tri = load_triangle()
    f = volume_weighted_ldfs(tri)
    s2 = sigma2(tri, f)
    print("sigma^2:", np.round(s2, 2))
    print(mack_se_by_ay(tri, f, s2).round(0))
    print(f"Total SE: {mack_se_total(tri, f, s2):,.0f}")
