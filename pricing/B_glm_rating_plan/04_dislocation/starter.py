"""
P4 - Dislocation: who pays what under the new plan, and the capping rule.

Run it:      python starter.py              (from this folder; writes dislocation_hist.png here)
Check it:    python check.py pricing B 4    (from the repo root)

Fill in every TODO; keep the function names and arguments.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402,F401
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
BOOK_CSV = HERE / "book.csv"
CAP_UP, CAP_DOWN = 0.20, -1.0        # TODO: your cap and floor (-1.0 = no floor). Must match Cap_Up / Cap_Down.


def load_book() -> pd.DataFrame:
    """Given: the renewal book (2026-written, not cancelled) with current_premium and new_relativity."""
    return pd.read_csv(BOOK_CSV)


def premium_change(new, cur) -> np.ndarray:
    """new / cur - 1, element by element (numpy arrays or Series)."""
    # TODO
    raise NotImplementedError


def apply_cap(new, cur, up, down) -> np.ndarray:
    """Capped premium: never more than cur x (1 + up), never less than cur x (1 + down)."""
    # TODO (one numpy call does it; see hints)
    raise NotImplementedError


def solve_base(rel, cur, up, down, target, tol=1e-6) -> float:
    """The base rate at which sum(apply_cap(base x rel, cur, up, down)) = target.
    Total capped premium only goes up as the base goes up, so bisection works."""
    # TODO
    raise NotImplementedError


def plot_histogram(ch, path, up=None, down=None):
    """Histogram of % changes (5-point bins), with the cap/floor marked as vertical lines."""
    # TODO
    raise NotImplementedError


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
