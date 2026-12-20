# Planted data-quality issues in `data/harbourline/claims_ops.csv` (SPOILER)

These were planted by `data/harbourline/generate_claims_ops.py` → `plant_issues()`. The numbered issues use **disjoint** sets of claims, so each count is clean. The code-formatting issues are applied randomly on top.

| # | Issue key | Planted | Found by reference | Notes |
|---|---|---|---|---|
| 1 | settlement_before_loss | 18 | 18 | Settlement date 200–400 days *before* the loss, consistent with a year mistyped at entry |
| 2 | settlement_after_valuation | 9 | **15** | 9 planted future dates, **plus 4** of the issue-3 rows whose planted date also fell in 2026 (late-2025 reports + 10–60 days). One row, two issues. |
| 3 | settled_but_open | 14 | 14 | Settlement date present but the core system says Open |
| 4 | missing_handler | 89 (1.5%) | 90 | One orphan row (issue 10) was copied from a missing-handler row |
| 5 | missing_channel | 59 (1.0%) | 59 | |
| 6 | missing_garage_od | 103 (2% of OD) | 103 | **Trap:** all 770 TPBI claims have a blank garage *by design* |
| 7 | invalid_prior_claims | 11 | 11 | Values −1 and 99 (system sentinels) |
| 8 | exact_duplicates | 30 | 30 rows | Extract appended twice for 30 claims |
| 9 | conflicting_duplicates | 12 claims | 24 rows | Same claim_id, second row has a **different handler** (re-assignment history leaking into a one-row-per-claim extract) |
| 10 | orphan_rows | 7 | 7 | claim_ids `C9xxxxxx` that do not exist in core claims; copied from random rows, so they can carry other issues too |
| – | nonstandard_codes | ~8% of channels, ~4% of garages | 687 rows (504 channel, 199 garage; a few rows have both) | Channels: `phone`, `PHONE `, `Tel`, `telephone`, `web`, `WEB`, `Online`, `app`, `Mobile App`, `broker`, `BROKER`, `e-mail`, `EMAIL`. Garages: `g14`, `G-014`, ` G014` |

**The core `claims.csv` and `policies.csv` are clean.** Report before loss, negative amounts and duplicate keys all return 0. A good audit says so explicitly.

## Real signals (not defects) that a careless "cleaning" could destroy
- Garages **G014** and **G027** have far higher confirmed-fraud, reopen and severity rates. The data is genuine, so don't "fix" it.
- Handler **H07** settles slowly and has more reopens. Handler **H03** joined in Oct-2025 and has only ~45 claims.
- These are the stories for P3 and P4.

## The house cleaning rules
These are in `shared/build_clean.py`, which produces `shared/claims_clean.csv` for P2–P5. Exact duplicates are dropped. Conflicting duplicates keep one row with handler set to `UNKNOWN`. Orphans are dropped. Codes are standardised. Impossible or inconsistent settlement dates are blanked. Sentinel prior_claims are blanked.
