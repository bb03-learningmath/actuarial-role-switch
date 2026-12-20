"""Problem 4 - compare four reinsurance structures: cost of reinsurance vs volatility of the net result.

Run:   python reinsurance/B/p4_programme_comparison/starter.py   (writes summary.csv and frontier.png)
Check: python check.py reinsurance B 4

Your manager's versions of problems 1-3 are fixed below. All four structures keep the 20% quota share;
they differ only in the XoL covers on top of it.
"""
import json
import pathlib

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "check.py").exists())
RI = ROOT / "data" / "corvane" / "output" / "reinsurance"

# TODO 0: your assumption - the SAME as Excel Inputs!B3.  "STD" or "SHORTFALL_200"
VOL_MEASURE = None

# Manager's basis (problems 1-3). Halden Re confirmed: the QS inures to the cat cover too ("NET").
U, ALPHA, LAMBDA = 450_000, 2.22, 8.66
QS = 0.20
N_YEARS = 100_000
SEED = 2026


def load_plan() -> dict:
    """Given: {item: value} from plan_2026_assumptions.csv (GEP, QS, commission, expense and attritional ratios)."""
    d = pd.read_csv(RI / "plan_2026_assumptions.csv")
    return dict(zip(d["item"], d["value"].astype(float)))


def load_events() -> pd.DataFrame:
    return pd.read_csv(RI / "cat_event_set.csv")


def load_structures() -> dict:
    """Given: the four structures, from the reinsurer's quote.
    per_risk: list of (retention, limit, reinstatement rates, deposit premium), applied to each large loss x 80%
    cat:      None, or (kind, retention, limit, reinstatement rates, deposit premium), kind "occurrence"
              (per event, on 80% of the event) or "aggregate" (on the year's total of 80% of events)."""
    q = json.loads((RI / "reinsurer_quote_2027.json").read_text())

    def pr(layers):
        return [(x["retention"], x["limit"], tuple(x["reinstatements"]), x["deposit_premium"]) for x in layers]

    def cat(c):
        return (c["type"], c["retention"], c["limit"], tuple(c["reinstatements"]), c["deposit_premium"])

    X, Y, C = q["programmes"]["X"], q["programmes"]["Y"], q["current_for_reference"]
    return {"QS only": {"per_risk": [], "cat": None},
            "Current": {"per_risk": pr(C["per_risk"]), "cat": None},
            "X": {"per_risk": pr(X["per_risk"]), "cat": cat(X["cat"])},
            "Y": {"per_risk": pr(Y["per_risk"]), "cat": cat(Y["cat"])}}


def simulate_portfolio(n_years, rng, events) -> dict:
    """Simulate n_years ONCE, to be reused for every structure (common random numbers).
    Return {"n": n_years, "large_year": ..., "large": ..., "cat_year": ..., "cat": ...}:
      large: gross Pareto(U, ALPHA) losses, LAMBDA a year (Poisson), labelled by year   (your problem 2)
      cat:   gross event losses from the event set, labelled by year                    (your problem 3)
    Draw the large losses first, then the cat events.
    TODO
    """
    raise NotImplementedError


def xol_cover(year, losses, n_years, retention, limit, reinstatements, deposit) -> tuple:
    """A per-loss (or per-event) XoL. `losses` are already on the covered basis (80% of gross).
    Return (recoveries, rip): two arrays of length n_years.
      recoveries = the layer losses summed by year, capped at the AAL = limit x (1 + number of reinstatements)
      rip        = reinstatement premium, pro rata to amount only: for reinstatement j (1, 2, ...) at rate r_j,
                   r_j x deposit x (the part of the year's layer total between (j-1) x limit and j x limit) / limit
    (Same mechanics as reinsurance/A problem 3, but on simulated years.)
    TODO
    """
    raise NotImplementedError


def net_results(sim: dict, structure: dict, plan: dict) -> pd.DataFrame:
    """One row per simulated year with columns recoveries, ri_premium, net_result (all GBP).

    net_result = GEP x (1 - QS)                         premium kept
               + GEP x QS x ceding commission           commission from the QS reinsurer
               - GEP x expense ratio                    Corvane's own expenses
               - GEP x attritional loss ratio x (1-QS)  attritional losses (fixed: no volatility modelled)
               - (1-QS) x (large + cat losses in the year)
               + XoL recoveries - XoL premiums (deposit + reinstatement premiums)
    Per-risk layers apply to each large loss x (1-QS). An occurrence cat cover applies to each event x (1-QS);
    an aggregate cat cover applies to the year's total of events x (1-QS), with no reinstatement premium.
    TODO
    """
    raise NotImplementedError


def metrics(df: pd.DataFrame) -> dict:
    """Return a dict with:
        expected_ri_premium, expected_recoveries
        ceded_margin         = mean(ri_premium - recoveries): the expected cost of the reinsurance
        expected_net_result  = mean(net_result)
        std                  = standard deviation of net_result (ddof=1)
        result_1in200        = the 0.5% quantile of net_result (a 1-in-200 bad year)
        shortfall_200        = expected_net_result - result_1in200
        p_loss               = probability that net_result < 0
    TODO
    """
    raise NotImplementedError


def plot_frontier(summary: pd.DataFrame, measure: str, path) -> None:
    """Scatter chart: x = ceded margin (£m), y = your volatility measure (£m), one labelled point per structure.
    Save it to `path` (PNG). See the hints for annotating points.
    TODO
    """
    raise NotImplementedError


if __name__ == "__main__":
    plan, events, structures = load_plan(), load_events(), load_structures()
    rng = np.random.default_rng(SEED)
    sim = simulate_portfolio(N_YEARS, rng, events)
    summary = pd.DataFrame({name: metrics(net_results(sim, s, plan)) for name, s in structures.items()}).T
    summary.index.name = "structure"
    cols = ["expected_ri_premium", "expected_recoveries", "ceded_margin", "expected_net_result", "std",
            "result_1in200", "shortfall_200", "p_loss"]
    summary = summary[cols]
    pd.set_option("display.width", 200)
    print(summary.to_string(float_format=lambda v: f"{v:,.3f}" if abs(v) < 1 else f"{v:,.0f}"))
    summary.to_csv(HERE / "summary.csv")
    plot_frontier(summary, VOL_MEASURE, HERE / "frontier.png")
    print("written summary.csv (paste into Excel Summary!B2:I5) and frontier.png")
