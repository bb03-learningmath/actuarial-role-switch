"""
P4 model solution: dislocation, capping and the re-rebalanced base.

Run it:      python solution.py                         (from this folder; writes dislocation_hist.png)
Check it:    python check.py pricing B 4 --solution     (from the repo root)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
BOOK_CSV = Path(__file__).resolve().parents[1] / "book.csv"
CAP_UP, CAP_DOWN = 0.25, -0.15


def load_book() -> pd.DataFrame:
    """Given: the renewal book with current premium and new relativity (official P3 basis)."""
    return pd.read_csv(BOOK_CSV)


def premium_change(new: np.ndarray, cur: np.ndarray) -> np.ndarray:
    return np.asarray(new) / np.asarray(cur) - 1


def apply_cap(new, cur, up, down) -> np.ndarray:
    cur = np.asarray(cur)
    return np.clip(np.asarray(new), cur * (1 + down), cur * (1 + up))


def solve_base(rel, cur, up, down, target, tol=1e-6) -> float:
    """Base rate at which total CAPPED premium equals target (bisection: total rises with base)."""
    rel, cur = np.asarray(rel), np.asarray(cur)
    lo, hi = 0.0, 10 * target / rel.sum()
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if apply_cap(mid * rel, cur, up, down).sum() < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def plot_histogram(ch, path, up=None, down=None):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist(np.asarray(ch) * 100, bins=np.arange(-50, 145, 5), color="#1f4e79", edgecolor="white")
    for v, lab in ((up, "cap"), (down, "floor")):
        if v is not None:
            ax.axvline(v * 100, color="#c55a11", ls="--", lw=1.5)
            ax.text(v * 100 + 1, ax.get_ylim()[1] * 0.92, f"{lab} {v:+.0%}", color="#c55a11")
    ax.set_xlabel("Premium change at renewal, before capping (%)")
    ax.set_ylabel("Policies")
    ax.set_title("Dislocation: new plan vs current plan, 2026 renewal book")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    bk = load_book()
    target = bk.current_premium.sum() * 1.06
    base0 = target / bk.new_relativity.sum()
    ch = premium_change(base0 * bk.new_relativity, bk.current_premium)
    print(f"uncapped base {base0:,.4f}; median change {np.median(ch):+.2%}; >+20%: {(ch > 0.2).mean():.1%}")
    base = solve_base(bk.new_relativity, bk.current_premium, CAP_UP, CAP_DOWN, target)
    capped = apply_cap(base * bk.new_relativity, bk.current_premium, CAP_UP, CAP_DOWN)
    print(f"capped base {base:,.4f}; total {capped.sum():,.2f} vs target {target:,.2f}")
    plot_histogram(ch, HERE / "dislocation_hist.png", CAP_UP, CAP_DOWN)
