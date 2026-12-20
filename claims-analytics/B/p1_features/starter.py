"""
P1 - Claim-level fraud features, as known on the day the claim is reported.

Workflow
  1. Fill the TODO functions. check.py imports this file and tests them.
  2. `python starter.py` (from this folder or the repo root) prints your answers and writes
     my_features.csv next to this file.
  3. In starter.xlsx: fill the FeatureLog (a decision and reason for every raw column) and the
     Answers sheet. Save, close.
  4. From the repo root: python check.py claims B 1

Definitions the checker uses (the brief and hints explain why):
  * Population: CLOSED claims only. If INCLUDE_CAT is False, also drop cat-event claims.
  * report_delay_days    = report_date - loss_date, in days
  * days_since_inception = loss_date - inception_date, in days
  * early_tenure         = 1 if days_since_inception <= 60, else 0
  * prior_claims         = as declared; blank (invalid in the raw extract) -> 0; integer
  * log_fnol_estimate    = ln(fnol_estimate)
  * is_tpbi              = 1 if line == 'TPBI'
  * channel_phone / channel_web / channel_app / channel_broker = 1 if notification_channel is that
    channel (Email and Unknown are the baseline: all four are 0)
  * garage_claims_train  = number of claims in the WHOLE cleaned claims table (any status, any line,
    cat or not) with report_date <= TRAIN_END at the same garage_id. 0 for TPBI (no garage) and
    for garage 'UNKNOWN'.
  * garage_unknown       = 1 if an OD claim has garage_id 'UNKNOWN'
  * policy_prior_claims  = number of OTHER claims on the same policy_id (whole claims table)
    reported strictly before this claim's report_date
  * vehicle_group_num    = 1..5 from 'VG1'..'VG5'
  * is_cat               = 1 if cat_event_id is present (ONLY when INCLUDE_CAT is True)
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
A_SHARED = REPO / "claims-analytics" / "A" / "shared"
DATA = REPO / "data" / "harbourline"

TRAIN_END = pd.Timestamp("2023-12-31")
EARLY_TENURE_DAYS = 60
FEATURES = [
    "report_delay_days", "days_since_inception", "early_tenure", "prior_claims",
    "log_fnol_estimate", "is_tpbi", "channel_phone", "channel_web", "channel_app",
    "channel_broker", "garage_claims_train", "garage_unknown", "policy_prior_claims",
    "vehicle_group_num",
]

# The brief's ambiguity: keep cat-event claims in the modelling population (True) or not (False).
# Must match 'population_basis' on the Answers sheet ("include cat" / "exclude cat").
INCLUDE_CAT = False


def load():
    """Done for you: track A's cleaned claims + the FNOL estimate (one row per claim)."""
    claims = pd.read_csv(A_SHARED / "claims_clean.csv",
                         parse_dates=["loss_date", "report_date", "settlement_date", "inception_date",
                                      "last_payment_date"])
    fnol = pd.read_csv(DATA / "claims_fnol.csv")
    return claims.merge(fnol, on="claim_id", how="left", validate="one_to_one")


def modelling_population(claims, include_cat=False):
    """TODO: return a COPY of the claims you can learn from (see the definitions above)."""
    raise NotImplementedError


def add_features(pop, all_claims, include_cat=False):
    """TODO: return a COPY of pop with every column in FEATURES added (plus is_cat if include_cat).

    pop        = your modelling population (one row per claim)
    all_claims = the full cleaned claims table: use it for garage_claims_train and
                 policy_prior_claims, which depend on OTHER claims.
    Keep pop's rows and their order."""
    raise NotImplementedError


if __name__ == "__main__":
    claims = load()
    pop = modelling_population(claims, INCLUDE_CAT)
    feats = add_features(pop, claims, INCLUDE_CAT)
    cols = FEATURES + (["is_cat"] if INCLUDE_CAT else [])
    y = feats["confirmed_fraud"]
    early = feats["early_tenure"] == 1
    print(f"rows {len(feats):,}  frauds {int(y.sum())}  fraud rate {y.mean():.2%}")
    print(f"open claims excluded {int((claims['status'] == 'Open').sum())}")
    print(f"fraud rate early_tenure=1: {y[early].mean():.2%}   early_tenure=0: {y[~early].mean():.2%}")
    print(feats[cols].describe().T[["mean", "min", "max"]].round(2))
    feats[["claim_id", "report_date", "confirmed_fraud"] + cols].to_csv(HERE / "my_features.csv", index=False)
    print("wrote my_features.csv")
