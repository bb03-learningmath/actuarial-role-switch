# Shared data: Corvane Motor (synthetic)

`python data/corvane/generate.py` writes everything below to `data/corvane/output/`, which is gitignored. It is fully
deterministic (`SEED = 25` in `generate.py`) and takes about 10 seconds. Every role track reads these files.

**Corvane Motor** is a UK private-car insurer that writes annual policies from 1 Jan 2019, growing about 5% a year
(38k policies in 2019, 51k in 2025). All amounts are in GBP. **Valuation date: 31 Dec 2025.** Claims reported
after that date are not in the data, which is the IBNR.

## Core tables (`data/corvane/output/`)

### policies.csv: one row per policy (309,397 rows)
| column | meaning |
|---|---|
| policy_id | `P0000001`... in inception order |
| inception_date, expiry_date | annual policies; expiry = inception + 365 days |
| cancellation_date | blank unless cancelled mid-term (about 7%) |
| exposure | vehicle-years written (term in force / 365) |
| earned_exposure | vehicle-years earned up to the valuation date |
| driver_age, territory (T1-T6), vehicle_group (1-10) | rating factors |
| written_premium | premium for the period in force (pro-rata if cancelled) |

### claims.csv: one row per claim (about 28k rows)
| column | meaning |
|---|---|
| claim_id | `C0000001`... in report order |
| policy_id | links to policies |
| line | `OD` own damage or `TPBI` third-party bodily injury |
| loss_date, report_date | accident date and the date it was notified |
| first_payment_date, last_payment_date | from claim_payments (blank if nothing paid yet) |
| settlement_date | blank while open |
| status | Open / Closed at valuation |
| paid_to_date, case_reserve, incurred | incurred = paid + case reserve, at valuation |
| large_loss_flag | 1 if this claim's incurred >= 250,000 |
| cat_event_id | catastrophe event (flood, storm, hail) or blank |

**One accident can produce several claims.** These are an OD claim plus one or two TPBI claimants, and they share
`policy_id` and `loss_date`. There is no occurrence id; derive it from those two columns, which identify an
occurrence uniquely. TPBI claims include a heavy-tailed large-loss component that runs into several £m.
Lockdown in 2020–Q1 2021 cuts claim frequency.

### claim_payments.csv: payment transactions
`payment_id, claim_id, payment_date, amount`. These sum to `paid_to_date` for payments up to the valuation date.

### Other core tables
- `claims_inflation_index.csv`: quarterly claims inflation index, 2015Q1 = 100, actual to 2025Q4
  (`quarter` like `2019Q3`, `year`, `q`, `index`). Inflation peaked at about 11% a year in 2023.
- `rate_changes.csv`: average written rate change effective 1 Jan each year (2026 = planned).
- `premium_by_year.csv`: gross written premium (by underwriting year), gross earned premium and
  earned vehicle-years (by calendar year).
- `cat_events.csv`: catastrophe event ids, names, dates and territory.

## Reinsurance extras (`data/corvane/output/reinsurance/`, built by `data/corvane/extras/reinsurance.py`)

| file | content |
|---|---|
| `large_loss_listing.csv` | broker-style listing: **one row per occurrence** (all claims and heads combined) with incurred >= 250,000 at valuation. Includes `claim_ids`, the TPBI/OD split, paid, reserve and status. |
| `claims_inflation_index.csv` | the core index plus 2026Q1–Q4 projected at the Base scenario (`status` column) |
| `claims_inflation_scenarios.csv` | 2026 claims inflation: Low 3%, Base 6%, High 10% |
| `gnpi_by_year.csv` | earned premium, **GNPI** (gross net premium income = earned premium net of the 20% QS), rate level index, plus a 2026 plan row |
| `large_loss_ldfs.csv` | reserving team's development factors to ultimate for the annual layer loss, by accident year |
| `programme_2026.md` / `.json` | the 2026 programme: 20% QS and a per-risk XoL in two layers (QS inures to the XoL) |

## Reinsurance track B extras (`data/corvane/output/reinsurance/`, built by `data/corvane/extras/reinsurance_b.py`)

Own random stream `default_rng([25, 102])`; adds files only (nothing above changes).

| file | content |
|---|---|
| `cat_event_set.csv` | stochastic catastrophe event set, 2,000 events: `event_id, peril, territory, annual_rate, event_loss`. `annual_rate` = expected occurrences a year (total 1.2); `event_loss` = loss to the whole motor portfolio, gross of the QS, 2026 money, from £0.5m to £25m. Sorted largest loss first. Events are independent Poisson processes. |
| `reinsurer_quote_2027.md` / `.json` | Halden Re's indicative quote for the 2027 renewal: Programme X (7m xs 1m per risk + 8m xs 3m cat occurrence) and Programme Y (5m xs 3m per risk + 10m xs 6m cat aggregate), with the current programme for reference. The cat basis (QS inuring or not) is deliberately left open. |
| `plan_2026_assumptions.csv` | 2026 plan used for the net result: gross earned premium, QS cession and commission, expense ratio, attritional loss ratio (losses other than large ≥ £450k as-if and cat), plan gross loss ratio |

## Extending the data for a new track
Add `data/corvane/extras/<track>.py` with a `build(ctx)` function (see `reinsurance.py`). If it needs randomness, use
`np.random.default_rng([ctx["seed"], <track number>])`. **Never** add draws to the core stream in
`generate.py`: that would change every existing file and break every checker.
