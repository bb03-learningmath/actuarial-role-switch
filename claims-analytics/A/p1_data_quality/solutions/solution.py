"""
P1 - Data quality audit: REFERENCE SOLUTION.

Every check function takes the RAW ops table (and the core claims table where needed)
and returns a boolean mask aligned to ops' index: True = this row has the issue.
Nothing is dropped before flagging, so every issue is measured on the same base.
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[4]
DATA = REPO / "data" / "harbourline"
VALUATION_DATE = pd.Timestamp("2025-12-31")

ISSUE_KEYS = [
    "exact_duplicates", "conflicting_duplicates", "orphan_rows",
    "missing_handler", "missing_channel", "missing_garage_od",
    "settlement_before_loss", "settlement_after_valuation", "settled_but_open",
    "invalid_prior_claims", "nonstandard_codes",
]
VALID_CHANNELS = ["Phone", "Web", "App", "Broker", "Email"]
CHANNEL_MAP = {
    "phone": "Phone", "tel": "Phone", "telephone": "Phone",
    "web": "Web", "online": "Web",
    "app": "App", "mobile app": "App",
    "broker": "Broker",
    "email": "Email", "e-mail": "Email",
}


def load_raw():
    claims = pd.read_csv(DATA / "claims.csv",
                         parse_dates=["loss_date", "report_date", "last_payment_date"])
    ops = pd.read_csv(DATA / "claims_ops.csv", parse_dates=["settlement_date"])
    return claims, ops


def _with_core(ops, claims):
    """Left-join the core fields we need, keeping ops' index and row count."""
    core = claims.set_index("claim_id")[["line", "loss_date", "status", "incurred", "paid"]]
    return ops[["claim_id"]].join(core, on="claim_id")


# ---------- duplicates and keys ----------
def exact_duplicates(ops):
    return ops.duplicated(keep="first")


def conflicting_duplicates(ops):
    dedup = ops.drop_duplicates()
    ids = dedup.loc[dedup["claim_id"].duplicated(keep=False), "claim_id"]
    return ops["claim_id"].isin(set(ids))


def orphan_rows(ops, claims):
    return ~ops["claim_id"].isin(claims["claim_id"])


# ---------- missing values ----------
def missing_handler(ops):
    return ops["handler_id"].isna()


def missing_channel(ops):
    return ops["notification_channel"].isna()


def missing_garage_od(ops, claims):
    core = _with_core(ops, claims)
    return (core["line"] == "OD") & ops["garage_id"].isna()


# ---------- impossible / inconsistent dates ----------
def settlement_before_loss(ops, claims):
    core = _with_core(ops, claims)
    return ops["settlement_date"] < core["loss_date"]


def settlement_after_valuation(ops):
    return ops["settlement_date"] > VALUATION_DATE


def settled_but_open(ops, claims):
    core = _with_core(ops, claims)
    return (core["status"] == "Open") & ops["settlement_date"].notna()


def invalid_prior_claims(ops):
    pc = pd.to_numeric(ops["prior_claims"], errors="coerce")
    return ops["prior_claims"].notna() & ~pc.between(0, 20)


# ---------- inconsistent codes ----------
def standardise_channel(s):
    return s.astype("string").str.strip().str.lower().map(CHANNEL_MAP).astype(object)


def standardise_garage(s):
    digits = s.astype("string").str.extract(r"(\d+)", expand=False)
    out = "G" + digits.str.zfill(3)
    return out.astype(object).where(digits.notna(), None)


def nonstandard_codes(ops):
    ch = ops["notification_channel"]
    ga = ops["garage_id"]
    bad_ch = ch.notna() & ~ch.isin(VALID_CHANNELS)
    bad_ga = ga.notna() & (ga != standardise_garage(ga))
    return bad_ch | bad_ga


# ---------- issues log ----------
def issue_masks(ops, claims):
    return {
        "exact_duplicates": exact_duplicates(ops),
        "conflicting_duplicates": conflicting_duplicates(ops),
        "orphan_rows": orphan_rows(ops, claims),
        "missing_handler": missing_handler(ops),
        "missing_channel": missing_channel(ops),
        "missing_garage_od": missing_garage_od(ops, claims),
        "settlement_before_loss": settlement_before_loss(ops, claims),
        "settlement_after_valuation": settlement_after_valuation(ops),
        "settled_but_open": settled_but_open(ops, claims),
        "invalid_prior_claims": invalid_prior_claims(ops),
        "nonstandard_codes": nonstandard_codes(ops),
    }


def build_issues_log(ops, claims):
    """Dollar impact = core incurred on the distinct affected claims (orphans have no
    core record, so their impact is 0 and the note says so)."""
    inc = claims.set_index("claim_id")["incurred"]
    total_inc = claims["incurred"].sum()
    rows = []
    for key, mask in issue_masks(ops, claims).items():
        mask = pd.Series(mask, index=ops.index).fillna(False).astype(bool)
        ids = pd.Index(ops.loc[mask, "claim_id"].unique())
        dollars = float(inc.reindex(ids).fillna(0).sum())
        rows.append({
            "issue": key,
            "rows_affected": int(mask.sum()),
            "claims_affected": int(len(ids)),
            "incurred_affected": round(dollars, 2),
            "pct_of_total_incurred": round(dollars / total_inc, 4),
        })
    return pd.DataFrame(rows)


ASSUMPTIONS = [
    "Dollar impact = core incurred (paid + case reserve at 31-Dec-2025) of the DISTINCT claims affected.",
    "Duplicates: 'exact' = whole row repeated (count the extra copies only). 'Conflicting' = same "
    "claim_id with different values (all rows of the claim counted) - these are a different risk "
    "(which handler is right?) from simple double-counting.",
    "Missing garage is only an issue for OD claims; TPBI claims have no repairer by design.",
    "Settlement dates: before loss date or after the 31-Dec-2025 extract date are impossible; a "
    "settlement date on a claim the core system shows as Open is inconsistent.",
    "prior_claims outside 0-20 (e.g. -1, 99) treated as system sentinels, not real counts.",
    "Orphan rows have no core claim, so no dollar impact can be attached; they inflate counts only.",
    "Core claims.csv was also checked (report before loss, negative amounts, dup keys): no issues.",
]


def write_issues_log(path, ops, claims):
    log = build_issues_log(ops, claims)
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        log.to_excel(xw, sheet_name="Issues", index=False)
        pd.DataFrame({"assumption": ASSUMPTIONS}).to_excel(xw, sheet_name="Assumptions", index=False)
        for key, mask in issue_masks(ops, claims).items():
            ex = ops[pd.Series(mask, index=ops.index).fillna(False).astype(bool)].head(50)
            ex.to_excel(xw, sheet_name=key[:31], index=False)
    return log


if __name__ == "__main__":
    claims, ops = load_raw()
    log = write_issues_log(HERE / "issues_log.xlsx", ops, claims)
    print(log.to_string(index=False))
