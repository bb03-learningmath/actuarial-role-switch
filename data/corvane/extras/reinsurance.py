"""Reinsurance-track extras. Derived only from the core tables (no new random
draws today; if one is ever needed use rng = np.random.default_rng([seed, 101])
so the core stream is untouched)."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

LISTING_THRESHOLD = 250_000
QS_CESSION = 0.20
INFLATION_SCENARIOS = {"Low": 0.03, "Base": 0.06, "High": 0.10}
# Reserving team's large-loss development factors to ultimate (IBNR + IBNER),
# to be applied to the annual as-if layer loss of each accident year.
LAYER_LDF = {2019: 1.00, 2020: 1.00, 2021: 1.02, 2022: 1.05, 2023: 1.10, 2024: 1.20, 2025: 1.45}

PROGRAMME = {
    "treaty_year": 2026,
    "period": "Losses occurring 1 Jan 2026 - 31 Dec 2026",
    "currency": "GBP",
    "quota_share": {"cession": QS_CESSION, "ceding_commission": 0.275,
                    "scope": "All motor business, all heads of damage",
                    "event_limit": None},
    "inuring": "The quota share inures to the benefit of the XoL: XoL retentions and limits apply to the cedant's 80% retained share.",
    "xol_layers": [
        {"name": "Layer 1", "retention": 1_000_000, "limit": 2_000_000,
         "reinstatements": [{"number": 1, "rate": 1.00}, {"number": 2, "rate": 0.50}],
         "annual_aggregate_limit": 6_000_000, "deposit_premium": 1_350_000,
         "basis": "Each and every loss (definition of Loss: wording to follow from broker)"},
        {"name": "Layer 2", "retention": 3_000_000, "limit": 5_000_000,
         "reinstatements": [{"number": 1, "rate": 0.00}],
         "annual_aggregate_limit": 10_000_000, "deposit_premium": 450_000,
         "basis": "Each and every loss (definition of Loss: wording to follow from broker)"},
    ],
    "note": "Losses above GBP 8m (net of QS) any one loss fall back to the cedant.",
}

PROGRAMME_MD = """# 2026 Reinsurance programme (cedant: motor book) - summary of placement slip

All amounts GBP. Period: losses occurring 1 Jan 2026 - 31 Dec 2026.

## 1. Quota share
- Cession: 20% of all motor business (all heads of damage), premiums and losses.
- Ceding commission: 27.5% of ceded premium.
- No event limit.

## 2. Per-risk excess of loss (protects the cedant's net retention)
The quota share **inures to the benefit** of the XoL: the XoL retention and limit
apply to the cedant's 80% retained share of each Loss, i.e. after QS recoveries.

| Layer | Cover | Reinstatements | Annual aggregate limit | Deposit premium |
|---|---|---|---|---|
| Layer 1 | 2,000,000 xs 1,000,000 | 2: 1st @ 100%, 2nd @ 50% additional premium | 6,000,000 | 1,350,000 |
| Layer 2 | 5,000,000 xs 3,000,000 | 1 free | 10,000,000 | 450,000 |

- Basis: each and every Loss. *Definition of "Loss": wording to follow from broker.*
- Losses above 8,000,000 (net of QS) any one Loss fall back to the cedant.
- Reinstatement premium: as per slip above, calculated on the deposit premium.
"""


def build(ctx):
    out = ctx["out"] / "reinsurance"
    out.mkdir(exist_ok=True)
    claims = ctx["claims"]

    # ---------------- large loss listing, one row per occurrence (all heads)
    c = claims.copy()
    c["accident_year"] = c["loss_date"].dt.year
    g = c.groupby("occ_id")
    occ = pd.DataFrame({
        "policy_id": g["policy_id"].first(),
        "loss_date": g["loss_date"].first(),
        "report_date": g["report_date"].min(),
        "accident_year": g["accident_year"].first(),
        "n_claims": g["claim_id"].count(),
        "claim_ids": g["claim_id"].apply(lambda s: ";".join(sorted(s))),
        "tpbi_incurred": c[c["line"] == "TPBI"].groupby("occ_id")["incurred"].sum(),
        "od_incurred": c[c["line"] == "OD"].groupby("occ_id")["incurred"].sum(),
        "paid_to_date": g["paid_to_date"].sum(),
        "case_reserve": g["case_reserve"].sum(),
        "incurred": g["incurred"].sum(),
        "status": g["status"].apply(lambda s: "Open" if (s == "Open").any() else "Closed"),
        "cat_event_id": g["cat_event_id"].first(),
    }).fillna({"tpbi_incurred": 0.0, "od_incurred": 0.0})
    ll = occ[occ["incurred"] >= LISTING_THRESHOLD].sort_values(["loss_date", "policy_id"]).reset_index(drop=True)
    ll.insert(0, "loss_ref", [f"LL{y}-{i:03d}" for y, i in
                              zip(ll["accident_year"], ll.groupby("accident_year").cumcount() + 1)])
    for col in ["tpbi_incurred", "od_incurred", "paid_to_date", "case_reserve", "incurred"]:
        ll[col] = ll[col].round(2)
    ll.to_csv(out / "large_loss_listing.csv", index=False, date_format="%Y-%m-%d")

    # ---------------- inflation index incl. 2026 base projection + scenarios
    idx = ctx["index"].copy()
    idx["status"] = "Actual"
    last = idx["index"].iloc[-1]
    proj = [{"quarter": f"2026Q{q}", "year": 2026, "q": q,
             "index": round(last * (1 + INFLATION_SCENARIOS["Base"]) ** (q / 4), 2),
             "status": "Projected (Base)"} for q in range(1, 5)]
    pd.concat([idx, pd.DataFrame(proj)], ignore_index=True).to_csv(out / "claims_inflation_index.csv", index=False)
    pd.DataFrame([{"scenario": k, "annual_rate_2026": v} for k, v in INFLATION_SCENARIOS.items()]
                 ).to_csv(out / "claims_inflation_scenarios.csv", index=False)

    # ---------------- GNPI by year (earned, net of QS) + 2026 plan
    pby = ctx["premium_by_year"].copy()
    rl, level = {}, 1.0
    for y, r in ctx["rate_changes"].items():
        level *= 1 + r
        rl[y] = level
    gwp26 = round(pby["gross_written_premium"].iloc[-1] * 1.05 * (1 + ctx["rate_changes"][2026]), -4)
    gep26 = round((pby["gross_written_premium"].iloc[-1] + gwp26) / 2, -4)
    pby = pd.concat([pby, pd.DataFrame([{"year": 2026, "gross_written_premium": gwp26,
                                         "gross_earned_premium": gep26,
                                         "earned_vehicle_years": round(pby["earned_vehicle_years"].iloc[-1] * 1.05, 0)}])],
                    ignore_index=True)
    pby["basis"] = np.where(pby["year"] == 2026, "Plan", "Actual")
    pby["gnpi"] = (pby["gross_earned_premium"] * (1 - QS_CESSION)).round(2)
    pby["rate_level_index"] = pby["year"].map(rl).round(6)
    pby.to_csv(out / "gnpi_by_year.csv", index=False)

    pd.DataFrame([{"accident_year": y, "layer_ldf": f} for y, f in LAYER_LDF.items()]
                 ).to_csv(out / "large_loss_ldfs.csv", index=False)
    (out / "programme_2026.json").write_text(json.dumps(PROGRAMME, indent=2))
    (out / "programme_2026.md").write_text(PROGRAMME_MD)
