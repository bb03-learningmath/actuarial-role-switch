"""
Reference cleaning for claims-analytics/A.  (SPOILER for problem 1 - finish P1 first.)

Builds the analysis-ready tables used by problems 2-5, so everyone starts P2-P5
from the same numbers, whatever you decided in P1:

    shared/claims_clean.csv     one row per core claim, ops + policy segments joined
    shared/exposure_clean.csv   policies with age band (for frequency denominators)
    shared/exposure_monthly.csv earned exposure by calendar month (for the P5 MI pack)

Run from anywhere:   python claims-analytics/A/shared/build_clean.py

Cleaning rules (the "house" assumptions - yours in P1 may differ, that's fine):
  1. Drop exact duplicate rows.
  2. Conflicting duplicates (same claim_id, different handler): the extract has no
     timestamp, so we cannot tell which row is current. Keep one row and set
     handler_id to 'UNKNOWN' (trust neither). Counts and dollars are unaffected.
  3. Drop orphan rows (claim_id not in core claims.csv).
  4. Standardise notification_channel to Phone/Web/App/Broker/Email (missing -> 'Unknown').
  5. Standardise garage_id to 'G' + 3 digits; missing on OD -> 'UNKNOWN'; TPBI -> blank.
  6. settlement_date before loss_date, after the 2025-12-31 valuation date, or present
     on a claim that is Open in the core system -> set to blank (unknown). The claim is
     kept for counts and severity but drops out of time-to-settle statistics.
  7. Missing handler -> 'UNKNOWN'. prior_claims outside 0-20 -> blank.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DATA = REPO / "data" / "harbourline"
VALUATION_DATE = pd.Timestamp("2025-12-31")

CHANNEL_MAP = {
    "phone": "Phone", "tel": "Phone", "telephone": "Phone",
    "web": "Web", "online": "Web",
    "app": "App", "mobile app": "App",
    "broker": "Broker",
    "email": "Email", "e-mail": "Email",
}
AGE_BANDS = ["17-24", "25-34", "35-49", "50-64", "65+"]


def age_band(age):
    return pd.cut(age, bins=[0, 24, 34, 49, 64, 200], labels=AGE_BANDS).astype(str)


def standardise_channel(s):
    return s.astype("string").str.strip().str.lower().map(CHANNEL_MAP).astype(object)


def standardise_garage(s):
    digits = s.astype("string").str.extract(r"(\d+)", expand=False)
    out = "G" + digits.str.zfill(3)
    return out.astype(object).where(digits.notna(), None)


def load_core():
    claims = pd.read_csv(DATA / "claims.csv",
                         parse_dates=["loss_date", "report_date", "last_payment_date"])
    pol = pd.read_csv(DATA / "policies.csv",
                      parse_dates=["inception_date", "expiry_date", "cancellation_date"])
    ops = pd.read_csv(DATA / "claims_ops.csv", parse_dates=["settlement_date"])
    return claims, pol, ops


def build():
    claims, pol, ops = load_core()
    # conflicting duplicates need the pre-dedup view
    dedup = ops.drop_duplicates()
    dedup = dedup[dedup["claim_id"].isin(claims["claim_id"])]
    conflict_ids = set(dedup.loc[dedup["claim_id"].duplicated(keep=False), "claim_id"])
    ops = dedup.sort_values(["claim_id", "handler_id"]).drop_duplicates("claim_id", keep="first").copy()
    ops.loc[ops["claim_id"].isin(conflict_ids), "handler_id"] = "UNKNOWN"

    ops["notification_channel"] = standardise_channel(ops["notification_channel"]).fillna("Unknown")
    ops["garage_id"] = standardise_garage(ops["garage_id"])
    ops["handler_id"] = ops["handler_id"].fillna("UNKNOWN")
    pc = pd.to_numeric(ops["prior_claims"], errors="coerce")
    ops["prior_claims"] = pc.where(pc.between(0, 20))

    df = claims.merge(ops, on="claim_id", how="left", validate="one_to_one")
    df = df.merge(pol[["policy_id", "inception_date", "driver_age", "territory", "vehicle_group"]],
                  on="policy_id", how="left", validate="many_to_one")
    od = df["line"] == "OD"
    df.loc[od & df["garage_id"].isna(), "garage_id"] = "UNKNOWN"

    bad = (
        (df["settlement_date"] < df["loss_date"])
        | (df["settlement_date"] > VALUATION_DATE)
        | ((df["status"] == "Open") & df["settlement_date"].notna())
    )
    df.loc[bad, "settlement_date"] = pd.NaT

    df["age_band"] = age_band(df["driver_age"])
    df["accident_year"] = df["loss_date"].dt.year
    df["accident_month"] = df["loss_date"].dt.to_period("M").astype(str)
    df["report_month"] = df["report_date"].dt.to_period("M").astype(str)
    df["settle_month"] = df["settlement_date"].dt.to_period("M").astype(str).replace("NaT", "")
    df["report_delay_days"] = (df["report_date"] - df["loss_date"]).dt.days
    df["settle_days"] = (df["settlement_date"] - df["report_date"]).dt.days
    df["cat_event_id"] = df["cat_event_id"].fillna("")

    cols = [
        "claim_id", "policy_id", "line", "loss_date", "report_date", "last_payment_date",
        "settlement_date", "status", "paid", "case_reserve", "incurred", "large_loss_flag",
        "cat_event_id", "handler_id", "notification_channel", "garage_id", "prior_claims",
        "reopened", "confirmed_fraud", "inception_date", "driver_age", "age_band", "territory",
        "vehicle_group", "accident_year", "accident_month", "report_month", "settle_month",
        "report_delay_days", "settle_days",
    ]
    df = df[cols].sort_values("claim_id").reset_index(drop=True)

    expo = pol[["policy_id", "inception_date", "driver_age", "territory", "vehicle_group",
                "earned_exposure", "written_premium"]].copy()
    expo["age_band"] = age_band(expo["driver_age"])

    # Monthly earned exposure (policy-days in each calendar month / 365)
    end = pol["expiry_date"].where(pol["cancellation_date"].isna(), pol["cancellation_date"])
    end = end.clip(upper=VALUATION_DATE)
    months = pd.period_range("2019-01", "2025-12", freq="M")
    rows = []
    s = pol["inception_date"].to_numpy()
    e = end.to_numpy()
    for m in months:
        m0 = np.datetime64(m.start_time.normalize())
        m1 = np.datetime64(m.end_time.normalize())
        lo = np.maximum(s, m0)
        hi = np.minimum(e, m1)
        days = (hi - lo).astype("timedelta64[D]").astype(int) + 1
        rows.append((str(m), round(float(np.clip(days, 0, None).sum()) / 365.0, 2)))
    expo_m = pd.DataFrame(rows, columns=["month", "earned_exposure"])
    return df, expo, expo_m


def main():
    df, expo, expo_m = build()
    fmt = "%Y-%m-%d"
    df.to_csv(HERE / "claims_clean.csv", index=False, date_format=fmt)
    expo.to_csv(HERE / "exposure_clean.csv", index=False, date_format=fmt)
    expo_m.to_csv(HERE / "exposure_monthly.csv", index=False)
    print(f"claims_clean.csv: {len(df):,} claims | exposure_clean.csv: {len(expo):,} policies"
          f" | exposure_monthly.csv: {len(expo_m)} months")


def load_clean():
    """Convenience loader for P2-P5 (parses dates)."""
    return pd.read_csv(
        HERE / "claims_clean.csv",
        parse_dates=["loss_date", "report_date", "last_payment_date", "settlement_date",
                     "inception_date"],
        keep_default_na=True,
    )


if __name__ == "__main__":
    main()
