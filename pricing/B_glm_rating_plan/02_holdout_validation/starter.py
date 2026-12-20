"""
P2 - Validate the official new plan on the 2026 holdout year.

Run it:      python starter.py              (from this folder; writes lift.png, double_lift.png, ae_age.png here)
Check it:    python check.py pricing B 2    (from the repo root)

Fill in every TODO; keep the function names and arguments.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                      # write files, don't open windows
import matplotlib.pyplot as plt  # noqa: E402,F401
import numpy as np  # noqa: E402,F401
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = Path(__file__).resolve().parents[3] / "data"
TRACK = Path(__file__).resolve().parents[1]
SCOPE = "All AY2026"            # TODO decide: "All AY2026" or "2026-written only". Must match Holdout_Scope.
LARGE_CAP = 100_000             # official cap, as in P1
N_BUCKETS = 5
PLAN_COLS = {"AGE_BAND": "age_band", "TERRITORY": "territory", "VEHICLE_GROUP": "vehicle_group",
             "NCD_GROUP": "ncd_group", "MILEAGE_BAND": "mileage_band", "PAYMENT_FREQUENCY": "payment_frequency"}


# ---------------------------------------------------------------- given
def load_holdout():
    """(holdout policies: everything in force during 2026, holdout claims: AY2026 as at 31-Dec-2026)."""
    hp = pd.read_csv(DATA / "holdout_policies_2026.csv", parse_dates=["start_date", "end_date"])
    hc = pd.read_csv(DATA / "holdout_claims_2026.csv", parse_dates=["loss_date", "report_date"])
    return hp, hc


def load_official() -> dict:
    """{"AGE_BAND": {"17-24": 1.778, ...}, "TERRITORY": {...}, ...} from official_relativities.csv."""
    t = pd.read_csv(TRACK / "official_relativities.csv", dtype={"level": str})
    return {f: dict(zip(g.level, g.relativity)) for f, g in t.groupby("factor")}


def load_current_plan():
    """(base rate, {"AGE_BAND": {...}, "TERRITORY": {...}, "VEHICLE_GROUP": {...}}) from rating_plan.csv."""
    rp = pd.read_csv(DATA / "rating_plan.csv", dtype={"level": str})
    base = float(rp.loc[rp.factor == "BASE", "value"].iloc[0])
    rels = {f: dict(zip(g.level, g.value)) for f, g in rp[rp.factor != "BASE"].groupby("factor")}
    return base, rels


def band_policies(df: pd.DataFrame) -> pd.DataFrame:
    """Adds the official age_band, ncd_group, mileage_band; makes vehicle_group a string."""
    df = df.copy()
    df["age_band"] = pd.cut(df.driver_age, [0, 24, 34, 49, 64, 200],
                            labels=["17-24", "25-34", "35-49", "50-64", "65+"]).astype(str)
    df["ncd_group"] = pd.cut(df.ncd_years, [-1, 0, 1, 4, 99], labels=["0", "1", "2-4", "5+"]).astype(str)
    df["mileage_band"] = pd.cut(df.annual_mileage, [-1, 5000, 10000, 15000, 10 ** 7],
                                labels=["0-5000", "5001-10000", "10001-15000", "15001+"]).astype(str)
    df["vehicle_group"] = df.vehicle_group.astype(str)
    return df


# ---------------------------------------------------------------- the work
def build_holdout(hp, hc, scope=SCOPE) -> pd.DataFrame:
    """One row per holdout policy with exposure > 0 in 2026, with columns
      policy_id, exposure (car-years earned 1-Jan-2026 to 31-Dec-2026), claim_count,
      capped_loss (sum over its claims of min(incurred, LARGE_CAP)), and the banded factor columns.
    scope "2026-written only" keeps only policies that started in 2026."""
    # TODO
    raise NotImplementedError


def score(df, official, current) -> pd.DataFrame:
    """Adds pred_new = product of the six official relativities, and
    pred_current = product of the current plan's age, territory and vehicle-group relativities.
    (Relativities only: the base rate cancels out once we normalise.)"""
    # TODO
    raise NotImplementedError


def expected_losses(df) -> pd.DataFrame:
    """Adds pred_new_loss and pred_current_loss = exposure x pred_..., each scaled so it sums to
    total capped_loss (so overall actual/expected = 1 for both plans)."""
    # TODO
    raise NotImplementedError


def bucket_table(df, sort_key, value_cols, n=N_BUCKETS) -> pd.DataFrame:
    """Sort by sort_key ascending (ties broken by policy_id), cut into n buckets of EQUAL EXPOSURE:
    bucket = ceil(n x cumulative exposure / total exposure), 1..n.
    Return a DataFrame indexed 1..n with column 'exposure' and, for each c in value_cols,
        (sum c / sum exposure in the bucket) / (sum c / sum exposure overall)."""
    # TODO
    raise NotImplementedError


def ae_by_factor(df, col) -> pd.Series:
    """Actual (capped_loss) / expected (pred_new_loss), summed by level of col."""
    # TODO
    raise NotImplementedError


def plot_lift(t, path):
    """Line chart: actual and new-plan predicted by quintile. Title, axis labels, legend."""
    # TODO (primer in hints.md)
    raise NotImplementedError


def plot_double_lift(t, path):
    """Line chart: actual, new plan and current plan by quintile of new/current."""
    # TODO
    raise NotImplementedError


def plot_ae(ae, exposure, path):
    """A/E by age band; ideally with exposure as grey bars on a second axis."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    hp, hc = load_holdout()
    base, cur = load_current_plan()
    h = expected_losses(score(build_holdout(hp, hc), load_official(), cur))
    print(f"{SCOPE}: {len(h):,} policies, exposure {h.exposure.sum():,.2f}, claims {h.claim_count.sum()}, "
          f"capped loss {h.capped_loss.sum():,.2f}")
    lift = bucket_table(h, h.pred_new, ["capped_loss", "pred_new_loss"])
    dl = bucket_table(h, h.pred_new / h.pred_current, ["capped_loss", "pred_new_loss", "pred_current_loss"])
    print("Lift\n", lift.round(4), "\nDouble lift\n", dl.round(4))
    for col in ("age_band", "territory"):
        print(f"A/E by {col}\n", ae_by_factor(h, col).round(4))
    plot_lift(lift, HERE / "lift.png")
    plot_double_lift(dl, HERE / "double_lift.png")
    plot_ae(ae_by_factor(h, "age_band"), h.groupby("age_band").exposure.sum(), HERE / "ae_age.png")
    print("charts written to", HERE)
