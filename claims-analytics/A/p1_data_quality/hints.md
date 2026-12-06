# P1 hints: read one level at a time

## Hint 1: get oriented
- Start by profiling: `ops.shape`, `ops["claim_id"].nunique()`, `ops.isna().sum()`, and `value_counts(dropna=False)` on every text column. Compare the row count with `len(claims)`. If one claim should be one row, what does the gap tell you?
- Not every blank is a defect. Before you call missing garages a problem, look at which **line** they sit on. Would an injury claim have a repairer?
- Masks are the backbone. Each function returns a True/False Series with one value per ops row, so `ops[mask]` shows the problem rows and `mask.sum()` counts them.

## Hint 2: the tools you need
- **Duplicates.** `ops.duplicated()` marks the 2nd, 3rd and later copies of an identical row. A *conflicting* duplicate is a claim_id that is still repeated after `drop_duplicates()`:
  ```python
  dedup = ops.drop_duplicates()
  ids = dedup.loc[dedup["claim_id"].duplicated(keep=False), "claim_id"]
  mask = ops["claim_id"].isin(ids)
  ```
- **Bringing core fields across without breaking alignment.** `merge` returns a new 0..n-1 index and can add rows. Two safer options:
  ```python
  loss = ops["claim_id"].map(claims.set_index("claim_id")["loss_date"])
  # or
  core = ops[["claim_id"]].join(claims.set_index("claim_id"), on="claim_id")
  ```
- **New tool: the `.str` accessor.** This is vectorised text cleaning, like Excel's TRIM/LOWER on a whole column:
  ```python
  s.str.strip().str.lower()            # " PHONE " -> "phone"
  s.str.extract(r"(\d+)", expand=False) # "G-014" -> "014"  (r"(\d+)" = "one or more digits")
  s.str.zfill(3)                       # "14" -> "014"
  ```
  Then `Series.map({"phone": "Phone", "tel": "Phone", ...})` translates the cleaned labels. Anything not in the dict becomes NaN, so check `value_counts()` afterwards to see nothing fell through.

## Hint 3: nearly there
- `settlement_after_valuation` and `settled_but_open` overlap on a few rows, and that's fine. A row can have two problems. Say so in an assumption, because your rows column will not sum to "rows with any issue".
- **Dollar impact.** Collect the distinct affected claim ids, look up their core amount and sum:
  ```python
  ids = ops.loc[mask, "claim_id"].unique()
  claims.set_index("claim_id")["incurred"].reindex(ids).fillna(0).sum()
  ```
  Orphans come out at 0 because there is no core record. Say that, rather than leaving the reader to wonder.
- Look hard at your biggest dollar line before Priya does. Is £4.7m of "nonstandard codes" money at risk, or just money attached to rows with a cosmetic label problem? Your Assumptions sheet (and the rubric) should handle that distinction.
- Also run quick sanity checks on the **core** table (report before loss, negative amounts, duplicate claim_ids). Reporting a clean result is still a finding.
