"""Reference calculations for track reinsurance/A.

Used by check.py and by tools/build_reinsurance_A.py to build the solution
workbooks. Spoiler warning: these are the answers. Open only after you have
attempted a problem.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "corvane" / "output"
RI = DATA / "reinsurance"

QS = 0.20
L1_RET, L1_LIM = 1_000_000, 2_000_000
L2_RET, L2_LIM = 3_000_000, 5_000_000
REINST_RATES = (1.00, 0.50)          # Layer 1: 1st @100%, 2nd @50%
L1_AAL = L1_LIM * (1 + len(REINST_RATES))
BROKERAGE, RI_EXPENSES, RISK_LOAD = 0.10, 0.05, 0.20
TARGET_QUARTER = "2026Q3"            # manager's chosen basis after problem 1
YEARS = list(range(2019, 2026))


# ------------------------------------------------------------------ data
def ensure_data():
    if not (RI / "large_loss_listing.csv").exists():
        import subprocess
        import sys
        print("data/corvane/output missing: running data/corvane/generate.py ...")
        subprocess.run([sys.executable, str(ROOT / "data" / "corvane" / "generate.py")], check=True)


def load_listing() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(RI / "large_loss_listing.csv", parse_dates=["loss_date", "report_date"])


def load_index() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(RI / "claims_inflation_index.csv")


def load_claims() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(DATA / "claims.csv", parse_dates=["loss_date", "report_date"])


def load_gnpi() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(RI / "gnpi_by_year.csv")


def load_ldfs() -> dict:
    ensure_data()
    d = pd.read_csv(RI / "large_loss_ldfs.csv")
    return dict(zip(d["accident_year"], d["layer_ldf"]))


def load_scenarios() -> dict:
    ensure_data()
    d = pd.read_csv(RI / "claims_inflation_scenarios.csv")
    return dict(zip(d["scenario"], d["annual_rate_2026"]))


def load_programme() -> dict:
    ensure_data()
    return json.loads((RI / "programme_2026.json").read_text())


# ------------------------------------------------------------------ P1
def quarter_key(dates) -> pd.Series:
    d = pd.to_datetime(pd.Series(dates).reset_index(drop=True))
    return d.dt.year.astype(str) + "Q" + d.dt.quarter.astype(str)


def index_map(index: pd.DataFrame, scenario_rate: float | None = None) -> dict:
    """quarter -> index value. With scenario_rate, 2026 quarters are re-projected."""
    m = dict(zip(index["quarter"], index["index"]))
    if scenario_rate is not None:
        base = m["2025Q4"]
        for q in range(1, 5):
            m[f"2026Q{q}"] = base * (1 + scenario_rate) ** (q / 4)
    return m


def as_if(listing: pd.DataFrame, index: pd.DataFrame, target_quarter: str = TARGET_QUARTER,
          scenario_rate: float | None = None) -> pd.DataFrame:
    m = index_map(index, scenario_rate)
    out = listing.copy().reset_index(drop=True)
    out["loss_quarter"] = quarter_key(out["loss_date"])
    out["index_at_loss"] = out["loss_quarter"].map(m)
    out["index_at_target"] = m[target_quarter]
    out["trend_factor"] = out["index_at_target"] / out["index_at_loss"]
    out["as_if_incurred"] = out["incurred"] * out["trend_factor"]
    return out


def p1_answers(target_quarter: str) -> dict:
    lst, idx = load_listing(), load_index()
    a = as_if(lst, idx, target_quarter)
    m = index_map(idx)
    return {
        "P1_TargetIndex": m[target_quarter],
        "P1_TotalHistorical": a["incurred"].sum(),
        "P1_TotalAsIf": a["as_if_incurred"].sum(),
        "P1_AvgFactor": a["as_if_incurred"].sum() / a["incurred"].sum(),
        "P1_Count_Over_1m_Hist": int((a["incurred"] > 1_000_000).sum()),
        "P1_Count_Over_1m_AsIf": int((a["as_if_incurred"] > 1_000_000).sum()),
        "P1_Count_Over_1250k_AsIf": int((a["as_if_incurred"] > 1_250_000).sum()),
        "P1_LargestAsIf": a["as_if_incurred"].max(),
        "P1_CompleteAbove": 250_000 * m[target_quarter] / m["2019Q1"],
    }


# ------------------------------------------------------------------ P2
def layer(x, retention, limit):
    return np.minimum(limit, np.maximum(0.0, np.asarray(x, float) - retention))


def apply_programme(claims: pd.DataFrame, basis: str = "OCCURRENCE", qs=QS,
                    layers=((L1_RET, L1_LIM), (L2_RET, L2_LIM))) -> pd.DataFrame:
    df = claims[["claim_id", "policy_id", "loss_date", "incurred"]].copy()
    df["gross"] = df["incurred"].astype(float)
    df["qs_ceded"] = df["gross"] * qs
    df["net_of_qs"] = df["gross"] - df["qs_ceded"]
    if basis == "OCCURRENCE":
        occ_net = df.groupby(["policy_id", "loss_date"])["net_of_qs"].transform("sum")
        share = np.where(occ_net > 0, df["net_of_qs"] / occ_net.where(occ_net > 0, 1), 0.0)
        base = occ_net
    elif basis == "CLAIM":
        share, base = 1.0, df["net_of_qs"]
    else:
        raise ValueError("basis must be 'CLAIM' or 'OCCURRENCE'")
    names = ["l1_ceded", "l2_ceded"]
    for name, (r, l) in zip(names, layers):
        df[name] = layer(base, r, l) * share
    df["net_retained"] = df["net_of_qs"] - df["l1_ceded"] - df["l2_ceded"]
    return df[["claim_id", "gross", "qs_ceded", "net_of_qs", "l1_ceded", "l2_ceded", "net_retained"]]


def p2_totals(df: pd.DataFrame) -> dict:
    return {"P2_Total_Gross": df["gross"].sum(), "P2_Total_QS": df["qs_ceded"].sum(),
            "P2_Total_L1": df["l1_ceded"].sum(), "P2_Total_L2": df["l2_ceded"].sum(),
            "P2_Total_Net": df["net_retained"].sum()}


# ------------------------------------------------------------------ P3
def time_factor(loss_dates: pd.Series) -> np.ndarray:
    d = pd.to_datetime(loss_dates)
    end = pd.to_datetime((d.dt.year + 1).astype(str) + "-01-01")
    return ((end - d).dt.days / 365).to_numpy()


DEPOSIT_L1 = 1_350_000

# Broker's stress scenarios for problem 3 (as-if gross, 2026 money, dated in 2026)
STRESS = [
    ("S1", "S1-01", "2026-03-15", 4_500_000), ("S1", "S1-02", "2026-09-30", 3_000_000),
    ("S2", "S2-01", "2026-02-01", 5_000_000), ("S2", "S2-02", "2026-05-20", 4_000_000),
    ("S2", "S2-03", "2026-08-10", 2_500_000), ("S2", "S2-04", "2026-11-05", 6_250_000),
    ("S3", "S3-01", "2026-12-01", 3_750_000),
]
PERIODS = [f"AY{y}" for y in YEARS] + ["S1", "S2", "S3"]


def aggregate_layer(losses: pd.DataFrame, retention=L1_RET, limit=L1_LIM, rates=REINST_RATES,
                    deposit=DEPOSIT_L1, time_basis=False, qs=QS):
    """losses: period, loss_ref, loss_date, as_if_gross. Returns (per-loss, per-period)."""
    df = losses.copy().reset_index(drop=True)
    k = len(rates)
    aal = limit * (k + 1)
    df["net_of_qs"] = df["as_if_gross"] * (1 - qs)
    df["layer_loss"] = layer(df["net_of_qs"], retention, limit)
    df["cum_after"] = df.groupby("period")["layer_loss"].cumsum()
    df["cum_before"] = df["cum_after"] - df["layer_loss"]
    df["recovered"] = np.minimum(df["cum_after"], aal) - np.minimum(df["cum_before"], aal)
    tf = time_factor(df["loss_date"]) if time_basis else np.ones(len(df))
    df["time_factor"] = tf
    df["rip"] = 0.0
    for j, rate in enumerate(rates, start=1):
        band = (np.minimum(df["cum_after"], j * limit)
                - np.maximum(df["cum_before"], (j - 1) * limit)).clip(lower=0)
        df[f"reinst_{j}"] = band
        df[f"rip_{j}"] = rate * deposit * band / limit * tf
        df["rip"] += df[f"rip_{j}"]
    g = df.groupby("period")
    per = pd.DataFrame({"layer_loss": g["layer_loss"].sum(), "recovered": g["recovered"].sum(),
                        "rip": g["rip"].sum()})
    per = per.reindex([p for p in PERIODS if p in per.index or p.startswith("AY")], fill_value=0.0)
    per["unrecovered"] = per["layer_loss"] - per["recovered"]
    per["reinstatements_used"] = np.minimum(per["recovered"], k * limit) / limit
    per.index.name = "period"
    return df, per


def p3_inputs() -> pd.DataFrame:
    a = as_if(load_listing(), load_index(), TARGET_QUARTER)
    hist = pd.DataFrame({"period": "AY" + a["accident_year"].astype(str), "loss_ref": a["loss_ref"],
                         "loss_date": a["loss_date"], "as_if_gross": a["as_if_incurred"].round(0)})
    hist = hist.sort_values(["period", "loss_date", "loss_ref"])
    st = pd.DataFrame(STRESS, columns=["period", "loss_ref", "loss_date", "as_if_gross"])
    st["loss_date"] = pd.to_datetime(st["loss_date"])
    return pd.concat([hist, st], ignore_index=True)


def p3_answers(time_basis: bool) -> dict:
    _, per = aggregate_layer(p3_inputs(), time_basis=time_basis)
    hist = per.loc[[p for p in per.index if p.startswith("AY")]]
    ans = {"P3_AAL": L1_AAL, "P3_Hist_LayerLoss": hist["layer_loss"].sum(),
           "P3_Hist_Recovered": hist["recovered"].sum(), "P3_Hist_RIP": hist["rip"].sum()}
    for p in per.index:
        ans[f"P3_Rec_{p}"] = per.loc[p, "recovered"]
        ans[f"P3_RIP_{p}"] = per.loc[p, "rip"]
        ans[f"P3_Unrec_{p}"] = per.loc[p, "unrecovered"]
    return ans


# ------------------------------------------------------------------ P4 / P5
def on_level_factors(gnpi: pd.DataFrame) -> dict:
    rl = dict(zip(gnpi["year"], gnpi["rate_level_index"]))
    return {y: rl[2026] / rl[y] for y in YEARS}


def burning_cost(retention=L1_RET, limit=L1_LIM, scenario="Base", exclude_2020=False,
                 n_reinst=len(REINST_RATES), net_losses: pd.Series | None = None) -> dict:
    """Returns dict with year table and pricing outputs for one layer."""
    scen = load_scenarios()
    lst = load_listing()
    if net_losses is None:
        a = as_if(lst, load_index(), TARGET_QUARTER, scenario_rate=scen[scenario])
        net = a["as_if_incurred"] * (1 - QS)
    else:
        net = net_losses
    years = lst["accident_year"].to_numpy()
    lay = pd.Series(layer(net, retention, limit)).groupby(years).sum().reindex(YEARS, fill_value=0.0)
    gnpi = load_gnpi()
    g = dict(zip(gnpi["year"], gnpi["gnpi"]))
    olf = on_level_factors(gnpi)
    ldf = load_ldfs()
    aal = limit * (1 + n_reinst)
    t = pd.DataFrame({"gnpi": [g[y] for y in YEARS], "olf": [olf[y] for y in YEARS],
                      "layer_loss": lay.to_numpy(), "ldf": [ldf[y] for y in YEARS]}, index=YEARS)
    t["ol_gnpi"] = t["gnpi"] * t["olf"]
    t["developed"] = t["layer_loss"] * t["ldf"]
    t["capped"] = np.minimum(t["developed"], aal)
    t["included"] = [0 if (exclude_2020 and y == 2020) else 1 for y in YEARS]
    t["bc_year"] = t["capped"] / t["ol_gnpi"]
    bc = (t["capped"] * t["included"]).sum() / (t["ol_gnpi"] * t["included"]).sum()
    gnpi26 = g[2026]
    e = bc * gnpi26
    tp = e * (1 + RISK_LOAD) / (1 - BROKERAGE - RI_EXPENSES)
    return {"table": t, "bc": bc, "expected": e, "tp": tp, "rate_on_gnpi": tp / gnpi26,
            "rol": tp / limit, "gnpi26": gnpi26}


def p4_answers(exclude_2020: bool, scenario: str = "Base", quoted=DEPOSIT_L1) -> dict:
    r = burning_cost(scenario=scenario, exclude_2020=exclude_2020)
    ans = {"P4_BC_Rate": r["bc"], "P4_ExpectedLoss": r["expected"], "P4_TechPremium": r["tp"],
           "P4_RateOnGNPI": r["rate_on_gnpi"], "P4_ROL": r["rol"],
           "P4_QuoteVsTech": quoted / r["tp"] - 1}
    for s in ["Low", "Base", "High"]:
        ans[f"P4_TP_{s}"] = burning_cost(scenario=s, exclude_2020=exclude_2020)["tp"]
    return ans


P5_RETENTIONS = (750_000, 1_000_000, 1_500_000)
P5_FIXED_TOP = 3_000_000
P5_PLAN_GROSS_LR = 0.68


def p5_net_losses() -> pd.Series:
    a = as_if(load_listing(), load_index(), TARGET_QUARTER)
    return (a["as_if_incurred"] * (1 - QS)).round(0)


def p5_options(layer_basis: str) -> dict:
    gnpi26 = float(load_gnpi().set_index("year").loc[2026, "gnpi"])
    net = p5_net_losses()
    years = load_listing()["accident_year"].to_numpy()
    l2 = pd.Series(layer(net, L2_RET, L2_LIM)).groupby(years).sum().clip(upper=2 * L2_LIM)
    out = {}
    for r in P5_RETENTIONS:
        lim = P5_FIXED_TOP - r if layer_basis == "FIXED_TOP" else L1_LIM
        res = burning_cost(retention=r, limit=lim, net_losses=net)
        net_prem = gnpi26 - res["tp"]
        net_loss = gnpi26 * P5_PLAN_GROSS_LR - res["expected"]
        # cedant's retained large-loss cost by accident year (as-if, net of QS, undeveloped),
        # after the Layer 1 option (AAL = 3 x limit) and the existing Layer 2
        l1 = pd.Series(layer(net, r, lim)).groupby(years).sum().clip(upper=lim * 3)
        retained = pd.Series(net.to_numpy()).groupby(years).sum() - l1 - l2
        key = f"{r // 1000}k"
        out[key] = {"limit": lim, "recoveries": res["expected"], "premium": res["tp"],
                    "net_lr": net_loss / net_prem, "worst_retained": retained.max(),
                    "net_cost": res["tp"] - res["expected"]}
    return out


def p5_answers(layer_basis: str) -> dict:
    o = p5_options(layer_basis)
    ans = {}
    for key, v in o.items():
        ans[f"P5_Limit_{key}"] = v["limit"]
        ans[f"P5_Rec_{key}"] = v["recoveries"]
        ans[f"P5_Prem_{key}"] = v["premium"]
        ans[f"P5_NetLR_{key}"] = v["net_lr"]
        ans[f"P5_Worst_{key}"] = v["worst_retained"]
    return ans
