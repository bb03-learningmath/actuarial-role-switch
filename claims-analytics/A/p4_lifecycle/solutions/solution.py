"""P4 - Claim lifecycle by handler and garage: REFERENCE SOLUTION.

Definitions (house view - the brief leaves the open-claim treatment to you):
    report_delay_days = report_date - loss_date (all claims)
    settle_days       = settlement_date - report_date, CLOSED claims with a valid settlement
                        date only (open claims are censored: we don't know their final duration,
                        so we report open_share alongside rather than pretend)
    reopen_rate       = reopened / closed claims
    reliable          = n_claims >= min_claims   (too-small groups are shown, never ranked)
Handlers are compared on OD only: TPBI is handled by a separate injury team whose claims
take ~7x longer, so a mixed league table just ranks the injury team last.
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = Path(__file__).resolve().parents[2] / "shared"
MIN_CLAIMS = 100


def load():
    return pd.read_csv(SHARED / "claims_clean.csv",
                       parse_dates=["loss_date", "report_date", "settlement_date"])


def lifecycle_by(claims, by, min_claims=MIN_CLAIMS):
    df = claims.assign(closed=(claims["status"] == "Closed").astype(int))
    g = df.groupby(by)
    out = pd.DataFrame({
        "n_claims": g.size(),
        "n_closed": g["closed"].sum(),
        "mean_report_delay": g["report_delay_days"].mean(),
        "median_report_delay": g["report_delay_days"].median(),
        "median_settle_days": g["settle_days"].median(),
        "p90_settle_days": g["settle_days"].quantile(0.9),
        "reopen_rate": g["reopened"].sum() / g["closed"].sum(),
    })
    out["open_share"] = 1 - out["n_closed"] / out["n_claims"]
    out["reliable"] = out["n_claims"] >= min_claims
    return out


def rank_handlers(claims, min_claims=MIN_CLAIMS):
    od = claims[(claims["line"] == "OD") & (claims["handler_id"] != "UNKNOWN")]
    t = lifecycle_by(od, "handler_id", min_claims)
    return t[t["reliable"]].sort_values("median_settle_days", ascending=False)


def rank_garages(claims, min_claims=MIN_CLAIMS):
    od = claims[(claims["line"] == "OD") & (claims["garage_id"] != "UNKNOWN")]
    t = lifecycle_by(od, "garage_id", min_claims)
    return t[t["reliable"]].sort_values("reopen_rate", ascending=False)


def headline(claims, min_claims=MIN_CLAIMS):
    h = rank_handlers(claims, min_claims)
    gr = rank_garages(claims, min_claims)
    closed = claims["status"] == "Closed"
    return {
        "median_settle_od": float(claims.loc[claims["line"] == "OD", "settle_days"].median()),
        "median_settle_tpbi": float(claims.loc[claims["line"] == "TPBI", "settle_days"].median()),
        "reopen_rate_overall": float(claims.loc[closed, "reopened"].mean()),
        "slowest_handler": h.index[0],
        "slowest_handler_median": float(h["median_settle_days"].iloc[0]),
        "highest_reopen_garage": gr.index[0],
        "highest_reopen_garage_rate": float(gr["reopen_rate"].iloc[0]),
    }


def make_chart(claims, path, min_claims=MIN_CLAIMS):
    """One message, one measure: OD median days to settle by handler, H07 highlighted."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    h = rank_handlers(claims, min_claims).sort_values("median_settle_days")
    worst = h["median_settle_days"].idxmax()
    others = h.drop(worst)
    ratio = h.loc[worst, "median_settle_days"] / others["median_settle_days"].median()
    reopen_x = h.loc[worst, "reopen_rate"] / others["reopen_rate"].median()

    accent, grey, ink, ink2 = "#257de0", "#c4c4c4", "#191919", "#666666"
    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=150)
    colors = [accent if i == worst else grey for i in h.index]
    ax.barh(h.index, h["median_settle_days"], color=colors, height=0.6)
    for y, (hid, r) in enumerate(h.iterrows()):
        lab = f"{r['median_settle_days']:.0f} days"
        if hid == worst:
            lab += f"  ·  {r['reopen_rate']:.0%} reopened"
        ax.text(r["median_settle_days"] + 0.8, y, lab, va="center", fontsize=9,
                color=ink if hid == worst else ink2, fontweight="bold" if hid == worst else "normal")
    ax.set_title(f"{worst} takes {ratio:.1f}x as long to settle own-damage claims as peers\n"
                 f"and {reopen_x:.0f}x as many of its closed claims are reopened",
                 loc="left", fontsize=12, color=ink)
    ax.set_xlabel("Median days from report to settlement (closed OD claims, 2019-2025)",
                  color=ink2, fontsize=9)
    ax.text(0, -0.16, f"Handlers with at least {min_claims} OD claims. Open claims excluded from the "
            "median (censored). Source: Harbourline claims extract, 31-Dec-2025.",
            transform=ax.transAxes, fontsize=7.5, color=ink2)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(grey)
    ax.tick_params(colors=ink2, length=0)
    ax.set_xlim(0, h["median_settle_days"].max() * 1.45)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    claims = load()
    print(rank_handlers(claims).round(3).to_string())
    print(rank_garages(claims).head(6).round(3).to_string())
    print(headline(claims))
    make_chart(claims, HERE / "lifecycle_chart.png")
