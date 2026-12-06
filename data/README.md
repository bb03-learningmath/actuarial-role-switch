# Shared data: Larkspur Motor Insurance (fictional)

A synthetic UK-style private motor book shared by all four role tracks
(pricing, reinsurance, capital, claims-analytics). Nothing here is real.

Regenerate from the repo root:

```bash
python data/generate.py
```

The generator uses a fixed master seed and gives **each table its own random
stream** (seed + table name). That means a later track can add a new table
without moving any existing number. Rules for anyone extending it:

- Only **add** sections and outputs. Never edit an existing section's logic,
  constants or stream name, or every track's answers will move.
- After regenerating, `git diff --stat data/` should show changes only in your
  new files.

Data extract date: **31 Dec 2025**. Claims that occurred but weren't reported
by then are not in the extract (that's IBNR).

The extract covers policies **written 2019-2025**. The book is older than
that, but earlier business isn't in this extract. Calendar year 2019 therefore
holds only the earned premium of 2019-written policies, about half a normal
year.

## Core tables

### policies.csv (one row per policy)
| column | meaning |
|---|---|
| policy_id | `P000001`... |
| start_date | first day of cover |
| end_date | **exclusive**: cover runs `start_date <= t < end_date`. Annual policies end on the anniversary (2023-03-15 to 2024-03-15 is 365 days of cover). For cancelled policies this is the cancellation date. |
| written_exposure | car-years written. 1.0 for a full annual policy; for a cancelled policy, days in force / full-term days |
| driver_age | age of main driver at inception |
| territory | T1 (urban core) to T5 (rural) |
| vehicle_group | 1 (cheapest to repair) to 5 |
| written_premium | premium written, **net of any cancellation refund** (pro-rata). Includes the rate level in force at `start_date`. |
| cancelled | Y/N |

Earning convention: premium and exposure earn evenly per day over
`[start_date, end_date)`.

### claims.csv (one row per claim, snapshot as at 31 Dec 2025)
| column | meaning |
|---|---|
| claim_id, policy_id | keys; `policy_id` links to policies.csv |
| line | `OD` own damage, `TPBI` third-party bodily injury |
| loss_date, report_date | accident date and date notified |
| first_payment_date, last_payment_date | blank if nothing paid yet |
| paid_to_date, case_reserve | as at 31 Dec 2025 |
| incurred | paid_to_date + case_reserve |
| status | open / closed |
| large_loss_flag | Y if incurred >= 250,000 at the extract date |
| cat_event_id | blank unless the claim belongs to a catastrophe event (`CAT2021-HAIL`, `CAT2024-FLOOD`) |

### claim_payments.csv
One row per payment: `claim_id, payment_date, amount`. Payments up to 31 Dec 2025 only.

### claim_valuations.csv (year-end snapshots for triangles)
One row per claim for **every** 31 December from the year it was reported up to
2025, including years after it closed (a closed claim keeps its final paid and
has zero case). Columns: `claim_id, valuation_date, paid_to_date,
case_reserve, incurred, status`.

Development age in months for a claim with accident year AY at valuation year
VY is `(VY - AY + 1) * 12`, so the 31 Dec of the accident year is age 12.

## Pricing track additions

### rate_changes.csv
| column | meaning |
|---|---|
| effective_date | applies to policies **written** on/after this date |
| pct_change | overall average rate change, e.g. 0.04 = +4% |
| status | `implemented`, or `approved_not_yet_effective` |
| description | free text |

The rate level before the first listed change is the base, index 1.000.

### pricing_expense_profit_assumptions.csv
`item, value, type, basis`: commission, premium tax and other variable
acquisition costs (% of premium), fixed general expense ratio, ULAE as % of
loss, profit and contingencies, cat load, and rates-in-effect and policy-term
lengths in months.
