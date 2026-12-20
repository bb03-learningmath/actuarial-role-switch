"""
P1 model answer: claim-level fraud features (SPOILER - try starter.py first).

Run from the repo root:   python claims-analytics/B/p1_features/solutions/solution.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
B = HERE.parents[1]
REPO = B.parents[1]
A_SHARED = REPO / "claims-analytics" / "A" / "shared"
DATA = REPO / "data" / "harbourline"

TRAIN_END = pd.Timestamp("2023-12-31")      # claims reported on/before this date = training period
EARLY_TENURE_DAYS = 60
CHANNELS = ["Phone", "Web", "App", "Broker"]   # Email and Unknown are the baseline (all zeros)

FEATURES = [
    "report_delay_days", "days_since_inception", "early_tenure", "prior_claims",
    "log_fnol_estimate", "is_tpbi", "channel_phone", "channel_web", "channel_app",
    "channel_broker", "garage_claims_train", "garage_unknown", "policy_prior_claims",
    "vehicle_group_num",
]
KEEP = ["claim_id", "policy_id", "line", "report_date", "fnol_estimate", "confirmed_fraud"]

POPULATION_BASIS = "exclude cat"   # the brief's ambiguity; "include cat" adds an is_cat feature


def load():
    """Cleaned claims from track A plus the FNOL estimate."""
    claims = pd.read_csv(A_SHARED / "claims_clean.csv",
                         parse_dates=["loss_date", "report_date", "settlement_date", "inception_date",
                                      "last_payment_date"])
    fnol = pd.read_csv(DATA / "claims_fnol.csv")
    return claims.merge(fnol, on="claim_id", how="left", validate="one_to_one")


def modelling_population(claims, include_cat=False):
    """Closed claims only: an open claim's confirmed_fraud = 0 means 'not known yet'.
    Cat-event claims go through the surge process and are never fraud in this data."""
    pop = claims[claims["status"] == "Closed"]
    if not include_cat:
        pop = pop[pop["cat_event_id"].isna()]
    return pop.copy()


def add_features(pop, all_claims, include_cat=False):
    """Features known on the day the claim is reported. Returns a copy of pop with FEATURES."""
    df = pop.copy()
    df["report_delay_days"] = (df["report_date"] - df["loss_date"]).dt.days
    df["days_since_inception"] = (df["loss_date"] - df["inception_date"]).dt.days
    df["early_tenure"] = (df["days_since_inception"] <= EARLY_TENURE_DAYS).astype(int)
    df["prior_claims"] = df["prior_claims"].fillna(0).astype(int)   # 11 invalid sentinels blanked in A
    df["log_fnol_estimate"] = np.log(df["fnol_estimate"])
    df["is_tpbi"] = (df["line"] == "TPBI").astype(int)
    for ch in CHANNELS:
        df[f"channel_{ch.lower()}"] = (df["notification_channel"] == ch).astype(int)

    # Garage volume, counted on TRAINING-period claims only (counting 2024-25 claims
    # would let test-period information into a training feature).
    train_claims = all_claims[all_claims["report_date"] <= TRAIN_END]
    counts = train_claims["garage_id"].value_counts()
    counts = counts.drop("UNKNOWN", errors="ignore")
    df["garage_claims_train"] = df["garage_id"].map(counts).fillna(0).astype(int)
    df["garage_unknown"] = ((df["line"] == "OD") & (df["garage_id"] == "UNKNOWN")).astype(int)

    # Other claims on the same policy reported strictly before this one (known at FNOL)
    hist = all_claims[["policy_id", "claim_id", "report_date"]]
    m = df[["claim_id", "policy_id", "report_date"]].merge(hist, on="policy_id", suffixes=("", "_o"))
    m = m[(m["claim_id_o"] != m["claim_id"]) & (m["report_date_o"] < m["report_date"])]
    df["policy_prior_claims"] = df["claim_id"].map(m.groupby("claim_id").size()).fillna(0).astype(int)

    df["vehicle_group_num"] = df["vehicle_group"].str[2:].astype(int)
    if include_cat:
        df["is_cat"] = df["cat_event_id"].notna().astype(int)
    return df


def feature_columns(include_cat=False):
    return FEATURES + (["is_cat"] if include_cat else [])


def build(include_cat=False):
    claims = load()
    pop = modelling_population(claims, include_cat)
    feats = add_features(pop, claims, include_cat)
    return feats[KEEP + feature_columns(include_cat)].reset_index(drop=True)


# The FeatureLog: every raw column, the decision, and why.
FEATURE_LOG = [
    ("claim_id", "Excluded - other", "Identifier: carries no information about behaviour."),
    ("policy_id", "Used to derive", "Links claims on the same policy -> policy_prior_claims."),
    ("line", "Used to derive", "Known at FNOL -> is_tpbi."),
    ("loss_date", "Used to derive", "Known at FNOL -> report_delay_days, days_since_inception."),
    ("report_date", "Used to derive", "FNOL date: defines the train/test split and the 'as at' point."),
    ("last_payment_date", "Excluded - leakage", "Only known once payments are made, after any investigation."),
    ("settlement_date", "Excluded - leakage", "Settlement happens after the referral decision; fraud claims settle differently."),
    ("status", "Excluded - leakage", "Outcome state at extract date; used only to define the population (closed)."),
    ("paid", "Excluded - leakage", "Paid to date reflects the investigation outcome (repudiated claims pay less)."),
    ("case_reserve", "Excluded - leakage", "Reserve at extract date, revised after investigation."),
    ("incurred", "Excluded - leakage", "Final cost is not known at FNOL; fnol_estimate is the at-FNOL view."),
    ("large_loss_flag", "Excluded - leakage", "Derived from final incurred."),
    ("cat_event_id", "Excluded - other", "Used to define the population (cat claims excluded: surge process, never fraud)."),
    ("handler_id", "Excluded - leakage", "Assigned during handling; slow handlers get complex/referred claims, so it encodes the outcome."),
    ("notification_channel", "Used to derive", "Known at FNOL -> channel dummies (Email/Unknown baseline)."),
    ("garage_id", "Used to derive", "Repairer chosen at FNOL -> garage_claims_train, garage_unknown (counts from training years only)."),
    ("prior_claims", "Used", "Declared by the policyholder at FNOL; invalid values treated as 0."),
    ("reopened", "Excluded - leakage", "Only known after the claim was closed and reopened."),
    ("confirmed_fraud", "Target", "The label: confirmed by investigation."),
    ("inception_date", "Used to derive", "Known -> days_since_inception, early_tenure."),
    ("driver_age", "Excluded - fairness", "Age is a protected characteristic; referral must not turn on it."),
    ("age_band", "Excluded - fairness", "Same as driver_age."),
    ("territory", "Excluded - fairness", "Postcode area can proxy ethnicity; adds little fraud signal."),
    ("vehicle_group", "Used to derive", "Known at FNOL -> vehicle_group_num."),
    ("accident_year", "Excluded - other", "Calendar time: the model would learn the period, not behaviour."),
    ("accident_month", "Excluded - other", "Calendar time, as accident_year."),
    ("report_month", "Excluded - other", "Calendar time, as accident_year."),
    ("settle_month", "Excluded - leakage", "Derived from settlement_date."),
    ("report_delay_days", "Used", "Known at FNOL."),
    ("settle_days", "Excluded - leakage", "Derived from settlement_date."),
    ("fnol_estimate", "Used to derive", "Opening estimate on the report date -> log_fnol_estimate."),
]


if __name__ == "__main__":
    f = build()
    print(f"{len(f):,} rows, {int(f['confirmed_fraud'].sum())} frauds ({f['confirmed_fraud'].mean():.2%})")
    print(f[FEATURES].describe().T[["mean", "min", "max"]].round(2))
