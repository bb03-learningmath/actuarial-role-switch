"""
P1 - Data quality audit of the claims-system extract (data/harbourline/claims_ops.csv).

HOW TO WORK
  * Fill in every function marked TODO. Keep the names and signatures:
    check.py imports this file and tests each function.
  * Every check function takes the RAW ops table (don't drop or clean anything first)
    and returns a boolean Series aligned to ops.index: True = this row has the issue.
  * Run this file to write issues_log.xlsx next to it:
        python starter.py
  * Then, from the repo root:
        python check.py claims A 1

Useful pandas you already know: isna, duplicated, drop_duplicates, isin, merge, groupby.
New this week (see hints.md): .str accessor (strip/lower/extract), Series.map(dict).
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "data" / "harbourline"
VALUATION_DATE = pd.Timestamp("2025-12-31")   # extract / valuation date

# The issues log must use exactly these keys in its 'issue' column.
ISSUE_KEYS = [
    "exact_duplicates", "conflicting_duplicates", "orphan_rows",
    "missing_handler", "missing_channel", "missing_garage_od",
    "settlement_before_loss", "settlement_after_valuation", "settled_but_open",
    "invalid_prior_claims", "nonstandard_codes",
]
VALID_CHANNELS = ["Phone", "Web", "App", "Broker", "Email"]


def load_raw():
    """Return (claims, ops) with date columns parsed. Done for you."""
    claims = pd.read_csv(DATA / "claims.csv",
                         parse_dates=["loss_date", "report_date", "last_payment_date"])
    ops = pd.read_csv(DATA / "claims_ops.csv", parse_dates=["settlement_date"])
    return claims, ops


# ---------- duplicates and keys ----------
def exact_duplicates(ops):
    """TODO: True for every row that is an exact copy of an EARLIER row (not the first)."""
    raise NotImplementedError


def conflicting_duplicates(ops):
    """TODO: True for ALL rows of any claim_id that appears more than once with
    DIFFERENT values (i.e. still duplicated after exact copies are removed)."""
    raise NotImplementedError


def orphan_rows(ops, claims):
    """TODO: True where claim_id does not exist in the core claims table."""
    raise NotImplementedError


# ---------- missing values ----------
def missing_handler(ops):
    """TODO: True where handler_id is missing."""
    raise NotImplementedError


def missing_channel(ops):
    """TODO: True where notification_channel is missing."""
    raise NotImplementedError


def missing_garage_od(ops, claims):
    """TODO: True where garage_id is missing on an OWN-DAMAGE claim.
    (Think: should a missing garage on a TPBI claim count?)
    Careful: a merge can change the row count / index - your mask must stay aligned to ops."""
    raise NotImplementedError


# ---------- impossible / inconsistent dates ----------
def settlement_before_loss(ops, claims):
    """TODO: True where settlement_date is before the core loss_date."""
    raise NotImplementedError


def settlement_after_valuation(ops):
    """TODO: True where settlement_date is after VALUATION_DATE (a date in the future)."""
    raise NotImplementedError


def settled_but_open(ops, claims):
    """TODO: True where a settlement_date exists but the core status is 'Open'."""
    raise NotImplementedError


def invalid_prior_claims(ops):
    """TODO: True where prior_claims is present but not a plausible count (0 to 20)."""
    raise NotImplementedError


# ---------- inconsistent codes ----------
def standardise_channel(s):
    """TODO: map messy channel labels (e.g. 'PHONE ', 'Tel', 'Online', 'e-mail')
    onto VALID_CHANNELS. Missing stays missing."""
    raise NotImplementedError


def standardise_garage(s):
    """TODO: map garage ids like 'g14', 'G-014', ' G014' to 'G014'. Missing stays missing."""
    raise NotImplementedError


def nonstandard_codes(ops):
    """TODO: True where the channel OR garage is present but not already in standard form."""
    raise NotImplementedError


# ---------- issues log ----------
def issue_masks(ops, claims):
    """Done for you once the functions above work."""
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
    """TODO: return a DataFrame with one row per ISSUE_KEYS entry and columns
        issue, rows_affected, claims_affected, <your dollar column>
    The dollar column's name and basis are your call: state it on the Assumptions sheet."""
    raise NotImplementedError


ASSUMPTIONS = [
    # TODO: write your assumptions here as full sentences, one per string.
]


def write_issues_log(path, ops, claims):
    log = build_issues_log(ops, claims)
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        log.to_excel(xw, sheet_name="Issues", index=False)
        pd.DataFrame({"assumption": ASSUMPTIONS}).to_excel(xw, sheet_name="Assumptions", index=False)
    return log


if __name__ == "__main__":
    claims, ops = load_raw()
    log = write_issues_log(HERE / "issues_log.xlsx", ops, claims)
    print(log.to_string(index=False))
