"""
Capital B / P2 model solution: catastrophe risk from the event set.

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
EVENTS = ROOT / "data" / "capital_cat_event_set.csv"
SEED = 2026
N_SIMS = 10_000
RETURN_PERIODS = [5, 10, 25, 50, 100, 200, 250]


def load_events(path=EVENTS) -> pd.DataFrame:
    return pd.read_csv(path)


def beta_params(mean, sd, max_loss):
    """Method of moments on the damage ratio loss / max_loss in [0, 1]."""
    m = np.asarray(mean) / np.asarray(max_loss)
    v = (np.asarray(sd) / np.asarray(max_loss)) ** 2
    c = m * (1 - m) / v - 1
    return m * c, (1 - m) * c


def aal(events: pd.DataFrame) -> float:
    return float((events["annual_rate"] * events["mean_loss"]).sum())


def simulate_cat(events: pd.DataFrame, n_sims: int = N_SIMS, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rate = events["annual_rate"].to_numpy()
    mx = events["max_loss"].to_numpy()
    # all events together are a Poisson process with rate sum(rate); each occurrence
    # is event k with probability rate_k / sum(rate)
    counts = rng.poisson(rate.sum(), n_sims)
    which = rng.choice(len(events), size=counts.sum(), p=rate / rate.sum())
    a, b = beta_params(events["mean_loss"].to_numpy(), events["sd_loss"].to_numpy(), mx)
    loss = rng.beta(a[which], b[which]) * mx[which]          # secondary uncertainty
    year = np.repeat(np.arange(n_sims), counts)
    agg = np.bincount(year, weights=loss, minlength=n_sims)
    occ = np.zeros(n_sims)
    np.maximum.at(occ, year, loss)                          # largest single event per year
    return pd.DataFrame({"aggregate": agg, "max_event": occ, "n_events": counts})


def ep_table(sims: pd.DataFrame, return_periods=RETURN_PERIODS) -> pd.DataFrame:
    rows = []
    for rp in return_periods:
        q = 100 * (1 - 1 / rp)
        rows.append({"return_period": rp, "OEP": np.percentile(sims["max_event"], q),
                     "AEP": np.percentile(sims["aggregate"], q)})
    return pd.DataFrame(rows).set_index("return_period")


def plot_ep(ep: pd.DataFrame, path=HERE / "cat_ep_curve.png") -> Path:
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(ep.index, ep["AEP"] / 1e6, marker="o", label="Aggregate (all events in a year)")
    ax.plot(ep.index, ep["OEP"] / 1e6, marker="s", label="Largest single event")
    ax.set_xscale("log")
    ticks = [r for r in ep.index if r != 250]          # 250 would collide with 200
    ax.set_xticks(ticks, [f"1-in-{r}" for r in ticks])
    ax.minorticks_off()
    ax.set_title("Larkspur 2026: catastrophe exceedance curves (10,000 simulated years)")
    ax.set_ylabel("Loss (GBP m)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


if __name__ == "__main__":
    ev = load_events()
    print(f"AAL (event set) {aal(ev):,.0f}")
    sims = simulate_cat(ev)
    print(f"AAL (simulated) {sims['aggregate'].mean():,.0f}")
    ep = ep_table(sims)
    print(ep.round(0))
    print(f"1-in-200 AEP - AAL: {ep.loc[200, 'AEP'] - aal(ev):,.0f}")
    sims[["aggregate", "max_event"]].to_csv(HERE / "cat_sims.csv", index=False)
    print("wrote", plot_ep(ep))
