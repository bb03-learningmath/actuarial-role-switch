"""
P2 model solution: validate the official plan on the 2026 holdout year.

Run it:      python solution.py                         (from this folder; writes the PNGs next to it)
Check it:    python check.py pricing B 2 --solution     (from the repo root)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = Path(__file__).resolve().parents[4] / "data"
TRACK = Path(__file__).resolve().parents[2]
SCOPE = "All AY2026"            # or "2026-written only": must match Holdout_Scope in the workbook
LARGE_CAP = 100_000             # official cap, as in P1
N_BUCKETS = 5
PLAN_COLS = {"AGE_BAND": "age_band", "TERRITORY": "territory", "VEHICLE_GROUP": "vehicle_group",
             "NCD_GROUP": "ncd_group", "MILEAGE_BAND": "mileage_band", "PAYMENT_FREQUENCY": "payment_frequency"}


# ---------------------------------------------------------------- given
def load_holdout():
    hp = pd.read_csv(DATA / "holdout_policies_2026.csv", parse_dates=["start_date", "end_date"])
    hc = pd.read_csv(DATA / "holdout_claims_2026.csv", parse_dates=["loss_date", "report_date"])
    return hp, hc


def load_official() -> dict:
    t = pd.read_csv(TRACK / "official_relativities.csv", dtype={"level": str})
    return {f: dict(zip(g.level, g.relativity)) for f, g in t.groupby("factor")}


def load_current_plan():
    rp = pd.read_csv(DATA / "rating_plan.csv", dtype={"level": str})
    base = float(rp.loc[rp.factor == "BASE", "value"].iloc[0])
    rels = {f: dict(zip(g.level, g.value)) for f, g in rp[rp.factor != "BASE"].groupby("factor")}
    return base, rels


def band_policies(df: pd.DataFrame) -> pd.DataFrame:
    """Official banding (same as the official relativities)."""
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
    if scope == "2026-written only":
        hp = hp[hp.start_date.dt.year == 2026]
    hp = hp.copy()
    term = (hp.end_date - hp.start_date).dt.days
    a, b = pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-01")
    days = (hp.end_date.clip(upper=b) - hp.start_date.clip(lower=a)).dt.days.clip(lower=0)
    hp["exposure"] = hp.written_exposure * days / term
    hp["claim_count"] = hp.policy_id.map(hc.groupby("policy_id").size()).fillna(0).astype(int)
    hp["capped_loss"] = hp.policy_id.map(hc.assign(c=hc.incurred.clip(upper=LARGE_CAP))
                                         .groupby("policy_id").c.sum()).fillna(0.0)
    return band_policies(hp[hp.exposure > 0]).reset_index(drop=True)


def score(df, official, current) -> pd.DataFrame:
    df = df.copy()
    df["pred_new"] = 1.0
    for f, col in PLAN_COLS.items():
        df["pred_new"] *= df[col].map(official[f])
    df["pred_current"] = 1.0
    for f in ("AGE_BAND", "TERRITORY", "VEHICLE_GROUP"):
        df["pred_current"] *= df[PLAN_COLS[f]].map(current[f])
    return df


def expected_losses(df) -> pd.DataFrame:
    df = df.copy()
    total = df.capped_loss.sum()
    for c in ("pred_new", "pred_current"):
        e = df.exposure * df[c]
        df[c + "_loss"] = e * total / e.sum()
    return df


def bucket_table(df, sort_key, value_cols, n=N_BUCKETS) -> pd.DataFrame:
    d = df.assign(_k=np.asarray(sort_key, dtype=float)).sort_values(["_k", "policy_id"], kind="mergesort")
    cum = d.exposure.cumsum() / d.exposure.sum()
    d["bucket"] = np.clip(np.ceil(cum * n - 1e-12), 1, n).astype(int)
    g = d.groupby("bucket")
    out = pd.DataFrame({"exposure": g.exposure.sum()})
    for c in value_cols:
        out[c] = (g[c].sum() / g.exposure.sum()) / (d[c].sum() / d.exposure.sum())
    return out


def ae_by_factor(df, col) -> pd.Series:
    g = df.groupby(col)[["capped_loss", "pred_new_loss"]].sum()
    return g.capped_loss / g.pred_new_loss


def plot_lift(t, path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    x = t.index
    ax.plot(x, t.capped_loss, "o-", label="Actual (holdout)", color="#1f4e79", lw=2)
    ax.plot(x, t.pred_new_loss, "s--", label="New plan predicted", color="#c55a11", lw=2)
    ax.axhline(1, color="grey", lw=0.8)
    ax.set_xticks(x)
    ax.set_xlabel("Quintile of new-plan predicted loss cost (equal exposure)")
    ax.set_ylabel("Loss cost relative to holdout average")
    ax.set_title("Lift chart: new plan, AY2026 holdout")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_double_lift(t, path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    x = t.index
    ax.plot(x, t.capped_loss, "o-", label="Actual", color="#1f4e79", lw=2)
    ax.plot(x, t.pred_new_loss, "s--", label="New plan", color="#c55a11", lw=2)
    ax.plot(x, t.pred_current_loss, "^:", label="Current plan", color="#7f7f7f", lw=2)
    ax.axhline(1, color="grey", lw=0.8)
    ax.set_xticks(x)
    ax.set_xlabel("Quintile of new / current premium ratio (equal exposure)")
    ax.set_ylabel("Loss cost relative to holdout average")
    ax.set_title("Double lift: new vs current plan, AY2026 holdout")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_ae(ae: pd.Series, exposure: pd.Series, path):
    fig, ax1 = plt.subplots(figsize=(7, 4.5))
    ax2 = ax1.twinx()
    ax2.bar(range(len(ae)), exposure.reindex(ae.index), color="#d9d9d9", width=0.6)
    ax2.set_ylabel("Exposure (car-years)")
    ax1.set_zorder(ax2.get_zorder() + 1)
    ax1.patch.set_visible(False)
    ax1.plot(range(len(ae)), ae.values, "o-", color="#1f4e79", lw=2)
    ax1.axhline(1, color="#c55a11", lw=1, ls="--")
    ax1.set_xticks(range(len(ae)), ae.index)
    ax1.set_ylabel("Actual / expected (new plan)")
    ax1.set_xlabel("Driver age band")
    ax1.set_title("Actual vs expected by age band, AY2026 holdout")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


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
