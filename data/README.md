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

## Pricing track B additions

### rating_plan.csv: Larkspur's current rating plan (effective 1 Jan 2026)
`factor, level, low, high, value, effective_date`. Premium = BASE × AGE_BAND × TERRITORY × VEHICLE_GROUP relativities. `low`/`high` give the age range of each band (65+ runs to 99) and the vehicle group number. The BASE row is the 2026 base rate, which includes every rate change up to and including +2.5% on 1 Jan 2026. Written premium in the policy files equals plan premium × an underwriting adjustment of about ±4%, pro-rated for cancellations.

### policy_features.csv: extra rating fields, one row per policy in policies.csv
| column | meaning |
|---|---|
| ncd_years | years of no-claims discount, 0-9 (9 = 9 or more) |
| annual_mileage | declared annual mileage, nearest 500 (1,000-30,000) |
| payment_frequency | `Annual` or `Monthly` |
| vehicle_age | years, 0-15 |
| gender | `M` / `F`: **held for monitoring only; cannot be used to price** (UK/EU gender ruling, 2012) |

### holdout_policies_2026.csv and holdout_claims_2026.csv: the AY2026 holdout extract
Sent separately from the modelling extract. Valued at **31 Dec 2026**.
- **holdout_policies_2026.csv**: every policy **in force during 2026**. That means 2025-written policies (same rows as in policies.csv, plus their features) and new business written in 2026 (`P036001` onwards, priced on the 2026 plan). Columns: policies.csv columns + policy_features.csv columns.
- **holdout_claims_2026.csv**: non-cat claims with a **loss date in 2026**, reported by 31 Dec 2026: `claim_id` (`H...`), `policy_id, line, loss_date, report_date, paid_to_date, case_reserve, incurred, status, large_loss_flag`. There were no catastrophe events in 2026.

The 2026 claims on 2025-written policies come from the same simulation as claims.csv. They are the claims that happened after the first extract's cutoff, so the two extracts are one consistent history.

## Capital track additions

Both tables are deterministic (no random stream).

### capital_balance_sheet.csv (simplified, as at 31 Dec 2025)
`item, category, amount, note`. Categories are `asset`, `liability`, `total`
and `own_funds`.

| item | meaning |
|---|---|
| cash, government_bonds, corporate_bonds, premium_receivables, other_assets | assets at market value |
| claims_provision | best estimate of outstanding claims, as booked: **paid chain ladder, ex-cat, volume-weighted all-year LDFs, tail 1.030**, undiscounted. Cat claims are fully paid at 31 Dec 2025. |
| premium_provision | best estimate for unexpired cover (78% of UPR) |
| risk_margin, other_liabilities | as supplied by the client |
| own_funds | total assets − total liabilities |

If a different best estimate replaced `claims_provision`, own funds would move
pound for pound in the opposite direction.

### capital_requirement_definition.csv
`parameter, value, note`. A regulator-style capital requirement, stated
simply: **99.5% Value at Risk over one year**. Hold enough own funds that there
is no more than a 1-in-200 chance of running out over the next 12 months.
The file also gives the simplified stand-alone reserve risk measure used by
the capital track (99.5th percentile of reserves minus the best estimate) and,
for context only, the client's last-return capital for all other risks
(`scr_excl_reserve_risk`).

## Capital track B additions

`capital_cat_event_set.csv` comes from its own random stream (`cat_event_set`). The other three are deterministic.

### capital_business_plan_2026.csv
`item, line, value, type, note`, long format. Look values up by (item, line).
- **type = plan:** the client's 2026 plan.
  - `policies`, plus `gross_written_premium` by line (2025 written premium × 1.025 approved rate × 1.04 growth).
  - `expected_attritional_loss_ratio` by line (= policies × frequency × mean severity / GWP) and `expected_large_loss_ratio`.
  - `expense_ratio` (all expenses incl. ULAE, % GWP), `cat_load` (3% of GWP, the pricing assumption), and `investment_return` / `investment_income` (2% on cash and bonds).
- **type = model:** the agreed premium risk parameters.
  - Attritional: `claim_frequency`, `mean_severity` and `severity_cv` by line (lognormal).
  - Parameter uncertainty, one draw per year for both lines: `frequency_param_cv` (gamma multiplier, mean 1) and `inflation_param_sd` (lognormal multiplier, mean 1).
  - Large TPBI: `large_threshold`, `large_frequency` (Poisson), `large_pareto_alpha` (single-parameter Pareto above the threshold) and `large_cap` (per claim).
  - `other_risks_capital`: market, counterparty and operational capital. These risks are not modelled internally.

### capital_cat_event_set.csv
One row per modelled event: `event_id, peril, territories, annual_rate, mean_loss, sd_loss, max_loss`.
- Each event occurs Poisson(`annual_rate`) times a year.
- Its loss per occurrence lies in [0, `max_loss`] with the given mean and SD. Track B uses a scaled beta.
- AAL = Σ rate × mean ≈ 3.2% of 2026 GWP.

### capital_correlation_proposal.csv
`risk_1, risk_2, correlation, rationale, source`: the proposed correlations between reserve, premium and cat risk (expert judgement).

### capital_risk_appetite.csv
`metric, statement, limit, early_warning_trigger, direction, status, rag_rule`.
- `direction = min`: the metric must stay above the limit. `direction = max`: it must stay below.
- Red = limit breached; Amber = between the trigger and the limit; Green otherwise.

## Other clients

Two tracks use their own synthetic insurer, kept in subfolders so nothing here changes:

- `data/corvane/`: Corvane Motor, the reinsurance cedant (`python data/corvane/generate.py`, output not committed).
- `data/harbourline/`: Harbourline Motor, the claims-analytics client (CSVs committed; see its README).
