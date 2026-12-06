"""
P4 - Claim lifecycle: reporting delay, time to settle, reopen rates by handler and garage.

Workflow
  1. Fill the TODO functions (check.py imports and tests them).
  2. `python starter.py` prints your tables and saves lifecycle_chart.png next to this file.
  3. Fill the Answers sheet in starter.xlsx (paste from pandas, or use PivotTables /
     AVERAGEIFS / MEDIAN(IF(...)) on the Claims sheet), save, close.
  4. From the repo root: python check.py claims A 4

Columns you'll use from claims_clean.csv:
  report_delay_days, settle_days (blank = open or unknown settlement), status,
  reopened (0/1, closed claims only), handler_id, garage_id, line
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "shared"

# Your call (brief ambiguity): minimum number of claims before a handler/garage is ranked.
# Must match the 'min_volume' cell on the Answers sheet.
MIN_CLAIMS = 30


def load():
    """Done for you."""
    return pd.read_csv(SHARED / "claims_clean.csv",
                       parse_dates=["loss_date", "report_date", "settlement_date"])


def lifecycle_by(claims, by, min_claims=MIN_CLAIMS):
    """TODO: one row per value of `by` with columns
        n_claims            all claims in the group
        n_closed            status == 'Closed'
        mean_report_delay, median_report_delay   (report_delay_days)
        median_settle_days, p90_settle_days      (settle_days; blanks ignored)
        reopen_rate         reopened / n_closed
        open_share          1 - n_closed / n_claims
        reliable            n_claims >= min_claims
    """
    raise NotImplementedError


def rank_handlers(claims, min_claims=MIN_CLAIMS):
    """TODO: lifecycle_by on handler_id for a like-for-like comparison, keep reliable rows,
    exclude 'UNKNOWN', sort by median_settle_days descending.
    (Think: which claims should be in a handler league table? Look at which handlers
    work which line before you decide.)"""
    raise NotImplementedError


def rank_garages(claims, min_claims=MIN_CLAIMS):
    """TODO: same idea for garage_id (garages only repair OWN-DAMAGE vehicles), sorted by
    reopen_rate descending, 'UNKNOWN' excluded."""
    raise NotImplementedError


def make_chart(claims, path, min_claims=MIN_CLAIMS):
    """TODO: save ONE chart (PNG) that tells one clear story. See hints.md for a matplotlib primer.
    The title should state the finding, not describe the axes."""
    raise NotImplementedError


if __name__ == "__main__":
    claims = load()
    print(rank_handlers(claims).round(3).to_string())
    print(rank_garages(claims).head(8).round(3).to_string())
    make_chart(claims, HERE / "lifecycle_chart.png")
    print("Saved lifecycle_chart.png")
