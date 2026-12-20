"""Capital A / P3 model solution: ODP bootstrap (England & Verrall)."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TRIANGLE = HERE.parents[1] / "paid_triangle_excat.csv"
SEED = 2026
N_SIMS = 10_000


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


def fitted_incrementals(tri: pd.DataFrame, ldfs: list) -> pd.DataFrame:
    fit = tri.copy() * np.nan
    n = tri.shape[1]
    for i, ay in enumerate(tri.index):
        k = n - 1 - i
        fit.iloc[i, k] = tri.iloc[i, k]
        for j in range(k - 1, -1, -1):
            fit.iloc[i, j] = fit.iloc[i, j + 1] / ldfs[j]
    return to_incremental(fit)


def pearson_residuals(tri: pd.DataFrame, fitted_inc: pd.DataFrame) -> pd.DataFrame:
    return (to_incremental(tri) - fitted_inc) / np.sqrt(fitted_inc)


def _n_p(resid):
    return int(resid.notna().to_numpy().sum()), 2 * resid.shape[0] - 1


def scale_parameter(resid: pd.DataFrame) -> float:
    n_obs, p = _n_p(resid)
    return float(np.nansum(resid.to_numpy() ** 2) / (n_obs - p))


def residual_pool(resid: pd.DataFrame) -> np.ndarray:
    n_obs, p = _n_p(resid)
    r = resid.to_numpy()[resid.notna().to_numpy()] * np.sqrt(n_obs / (n_obs - p))
    return r[np.abs(r) > 1e-8]


def bootstrap_reserves(tri: pd.DataFrame, n_sims: int = N_SIMS, seed: int = SEED) -> np.ndarray:
    rng = np.random.default_rng(seed)
    f = volume_weighted_ldfs(tri)
    m_inc = fitted_incrementals(tri, f)
    resid = pearson_residuals(tri, m_inc)
    phi = scale_parameter(resid)
    pool = residual_pool(resid)
    observed = tri.notna().to_numpy()
    m = m_inc.to_numpy()[observed]                 # 28 fitted incrementals, row by row
    n = tri.shape[1]
    out = np.empty(n_sims)
    for s in range(n_sims):
        q = np.zeros((n, n))
        q[observed] = m + rng.choice(pool, size=m.size) * np.sqrt(m)
        C = np.cumsum(q, axis=1)                    # zeros beyond the diagonal: never used below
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


def summarise(sims: np.ndarray) -> dict:
    return {"mean": float(np.mean(sims)), "sd": float(np.std(sims, ddof=1)),
            "p75": float(np.percentile(sims, 75)), "p95": float(np.percentile(sims, 95)),
            "p995": float(np.percentile(sims, 99.5)), "max": float(np.max(sims))}


def plot_histogram(sims: np.ndarray, path=HERE / "reserve_histogram.png", cl_reserve: float = None) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    s = summarise(sims)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(sims / 1e6, bins=80, color="#8DA9C4", edgecolor="white", linewidth=0.3)
    ax.axvline(s["mean"] / 1e6, color="#1B3A5C", lw=1.5, label=f"Mean {s['mean'] / 1e6:.2f}m")
    ax.axvline(s["p995"] / 1e6, color="#B03A2E", lw=1.5, ls="--", label=f"99.5th pct {s['p995'] / 1e6:.2f}m")
    if cl_reserve is not None:
        ax.axvline(cl_reserve / 1e6, color="#555555", lw=1, ls=":", label=f"Chain ladder {cl_reserve / 1e6:.2f}m")
    ax.set_title(f"Larkspur paid reserves, ex-cat, no tail: ODP bootstrap ({len(sims):,} simulations)")
    ax.set_xlabel("Total reserve (GBP m)")
    ax.set_ylabel("Number of simulations")
    ax.legend(frameon=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


if __name__ == "__main__":
    tri = load_triangle()
    f = volume_weighted_ldfs(tri)
    r = pearson_residuals(tri, fitted_incrementals(tri, f))
    print(f"phi = {scale_parameter(r):,.1f}")
    sims = bootstrap_reserves(tri)
    for k, v in summarise(sims).items():
        print(f"{k:>5}: {v:,.0f}")
    pd.DataFrame({"reserve": sims}).to_csv(HERE / "bootstrap_sims.csv", index=False)
    lat = tri.apply(lambda r_: r_.dropna().iloc[-1], axis=1)
    n_obs = tri.notna().sum(axis=1)
    cl = float((lat * n_obs.map(lambda k: np.prod(f[k - 1:])) - lat).sum())
    print("wrote", plot_histogram(sims, cl_reserve=cl))
