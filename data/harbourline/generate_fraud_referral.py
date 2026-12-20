"""
Claims-analytics/B add-on: fraud referral economics and the client's current rules.

    data/harbourline/claims_fnol.csv                    one row per core claim: the first-notification estimate
    data/harbourline/fraud_referral_assumptions.csv     SIU (counter-fraud team) cost / saving assumptions
    data/harbourline/manual_referral_rules.csv          Harbourline's current referral rules + historical hit rates

Reads data/harbourline/claims.csv, data/harbourline/policies.csv and data/harbourline/claims_ops.csv (does not change
them). Uses the same SEED as generate_data.py on its OWN substream [SEED, 3], so
nothing in the existing tables moves.

Run from the repo root, after the core and claims_ops generators:
    python data/harbourline/generate_fraud_referral.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from generate_data import SEED

DATA_DIR = Path(__file__).resolve().parent
HIST_START, HIST_END = pd.Timestamp("2019-01-01"), pd.Timestamp("2023-12-31")

# ---------------------------------------------------------------------------
# SIU assumptions (deterministic). Values are Harbourline's own figures.
# ---------------------------------------------------------------------------
ASSUMPTIONS = [
    ("investigation_cost_per_referral", 400.0, "GBP",
     "SIU desk review + field work where needed; blended average cost per referred claim, 2023-2025"),
    ("avg_saving_per_confirmed_fraud", 5200.0, "GBP",
     "average claim payment avoided or reduced when the SIU confirms fraud (repudiation, reduced "
     "settlement, recoveries), net of legal costs"),
    ("investigation_success_rate", 0.85, "ratio",
     "share of genuinely fraudulent claims referred to the SIU that it goes on to confirm"),
    ("siu_capacity_referrals_per_year", 120, "count",
     "referrals per year the SIU can investigate with current headcount (3 FTE)"),
    ("extra_days_to_settle_honest_referral", 21, "days",
     "typical extra time to settle when an honest claim is referred and then cleared"),
    ("honest_delay_cost_per_referral", 75.0, "GBP",
     "CLIENT ESTIMATE, NOT VALIDATED: complaint handling, goodwill payments and extra hire-car days "
     "for an honest customer whose claim is referred and cleared"),
]

# Current manual rules: a claim is referred if ANY rule fires.
RULES = [
    ("R1", "Two or more prior claims declared (last 5 years)", "prior_claims", ">=", 2),
    ("R2", "Loss within 30 days of policy inception", "days_since_inception", "<=", 30),
    ("R3", "Reported more than 60 days after the loss", "report_delay_days", ">", 60),
    ("R4", "Own-damage claim with FNOL estimate above GBP 12,000", "od_fnol_estimate", ">", 12000),
]


def make_fnol(rng, claims):
    """First-notification (FNOL) estimate: the handler's opening reserve, set on the
    day the claim is reported. A noisy view of the eventual cost; for claims that
    later close at nil, a typical estimate for the line (nobody knew it would be nil)."""
    n = len(claims)
    od = (claims["line"] == "OD").to_numpy()
    sig = np.where(od, 0.55, 0.70)
    noise = rng.lognormal(-(sig ** 2) / 2, sig)
    inc = claims["incurred"].to_numpy()
    typical = claims.loc[claims["incurred"] > 0].groupby("line")["incurred"].median()
    base = np.where(inc > 0, inc, claims["line"].map(typical).to_numpy())
    est = np.maximum(np.round(base * noise / 50) * 50, 250.0)
    return pd.DataFrame({"claim_id": claims["claim_id"], "fnol_estimate": est})


def rule_flags(df):
    out = {}
    for rid, _, field, op, thr in RULES:
        if field == "od_fnol_estimate":
            s = df["fnol_estimate"].where(df["line"] == "OD")
        else:
            s = df[field]
        out[rid] = {">=": s >= thr, "<=": s <= thr, ">": s > thr}[op].fillna(False).to_numpy()
    return pd.DataFrame(out, index=df.index)


def make_rules(claims, pol, ops, fnol):
    """Historical hit rates as the client's SIU reports them: closed, non-cat claims
    reported 2019-2023, from the raw claims-system extract (first row per claim)."""
    o = ops.drop_duplicates("claim_id")[["claim_id", "prior_claims", "confirmed_fraud"]]
    o = o.assign(prior_claims=pd.to_numeric(o["prior_claims"], errors="coerce"))
    o.loc[~o["prior_claims"].between(0, 20), "prior_claims"] = np.nan
    d = (claims.merge(o, on="claim_id", how="inner")
         .merge(pol[["policy_id", "inception_date"]], on="policy_id", how="left")
         .merge(fnol, on="claim_id", how="left"))
    d = d[(d["status"] == "Closed") & d["cat_event_id"].isna()
          & d["report_date"].between(HIST_START, HIST_END)].copy()
    d["days_since_inception"] = (d["loss_date"] - d["inception_date"]).dt.days
    d["report_delay_days"] = (d["report_date"] - d["loss_date"]).dt.days
    f = rule_flags(d)
    y = d["confirmed_fraud"].to_numpy()
    rows = []
    for rid, desc, field, op, thr in RULES:
        m = f[rid].to_numpy()
        rows.append((rid, desc, field, op, thr, int(m.sum()), int(y[m].sum()), round(y[m].mean(), 4)))
    anyr = f.any(axis=1).to_numpy()
    rows.append(("ANY", "Referred if any of R1-R4 fires (current process)", "", "", "",
                 int(anyr.sum()), int(y[anyr].sum()), round(y[anyr].mean(), 4)))
    return pd.DataFrame(rows, columns=["rule_id", "description", "field", "operator", "threshold",
                                       "referrals_2019_2023", "confirmed_fraud_2019_2023",
                                       "hit_rate_2019_2023"])


def main():
    rng = np.random.default_rng([SEED, 3])
    claims = pd.read_csv(DATA_DIR / "claims.csv", parse_dates=["loss_date", "report_date"])
    pol = pd.read_csv(DATA_DIR / "policies.csv", parse_dates=["inception_date"])
    ops = pd.read_csv(DATA_DIR / "claims_ops.csv")
    fnol = make_fnol(rng, claims)
    fnol.to_csv(DATA_DIR / "claims_fnol.csv", index=False)
    pd.DataFrame(ASSUMPTIONS, columns=["item", "value", "unit", "basis"]).to_csv(
        DATA_DIR / "fraud_referral_assumptions.csv", index=False)
    rules = make_rules(claims, pol, ops, fnol)
    rules.to_csv(DATA_DIR / "manual_referral_rules.csv", index=False)
    print(f"claims_fnol.csv: {len(fnol):,} rows; manual rules:")
    print(rules[["rule_id", "referrals_2019_2023", "confirmed_fraud_2019_2023", "hit_rate_2019_2023"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
