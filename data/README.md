# Shared data: Harbourline Motor (synthetic)

All role tracks in this repo share one **synthetic** UK-style private motor insurer, *Harbourline Motor*. None of the data is real. Amounts are in £.

| Setting | Value |
|---|---|
| Seed | `SEED = 20260101` (in `generate_data.py`) |
| Policies | ~64k annual policy terms incepting 2019-01-01 to 2025-12-31 |
| Valuation / extract date | **2025-12-31** (claims reported after this are not in the data) |
| Lines | `OD` = own damage, `TPBI` = third-party bodily injury |

The CSVs are committed, so you don't need to regenerate them. To rebuild them from the repo root:

```bash
python data/generate_data.py
```

```bash
python data/generate_claims_ops.py
```

Run the core generator first. Output is deterministic for a given numpy version. The committed CSVs are the reference, and every checker reads those.

## Core tables (clean, shared by all tracks)

### `policies.csv`: one row per policy term
| column | meaning |
|---|---|
| policy_id | `P000001`… |
| inception_date, expiry_date | 12-month term (expiry = inception + 364 days) |
| cancellation_date | blank unless cancelled mid-term (~6%) |
| earned_exposure | policy-years earned up to the earlier of expiry, cancellation or 2025-12-31 |
| driver_age | main driver age at inception (17–88) |
| territory | `T1` Metro core, `T2` Metro outer, `T3` Large towns, `T4` Rural, `T5` Coastal, `T6` Highlands |
| vehicle_group | `VG1` (small) … `VG5` (high value / performance) |
| written_premium | gross written premium for the term (pro-rated if cancelled) |

### `claims.csv`: one row per claim (linked by `policy_id`)
| column | meaning |
|---|---|
| claim_id | `C0000001`…, in report-date order |
| line | `OD` or `TPBI` |
| loss_date, report_date | accident date and the date the insurer was notified |
| last_payment_date | latest payment; blank if nothing paid |
| status | `Closed` / `Open` at 2025-12-31 |
| paid, case_reserve | cumulative paid and outstanding case estimate at valuation |
| incurred | paid + case_reserve |
| large_loss_flag | 1 if incurred > £100,000 |
| cat_event_id | blank, or `CAT01` hail 2020-07-14 (T3), `CAT02` flood 2022-02-27 (T5), `CAT03` hail 2023-11-05 (T1), `CAT04` windstorm 2025-03-19 (T2, T3) |

Includes nil claims (closed at £0) and claims that are open with nothing paid yet.

## Track add-ons (only ADD files, never change the core tables)

### `claims_ops.csv`: claims-analytics track (`generate_claims_ops.py`)
This is the claim-level extract from the claims-handling system, keyed by `claim_id`. It is **raw and deliberately messy**: claims-analytics/A problem 1 is the audit.

| column | meaning |
|---|---|
| claim_id | should match `claims.csv` (one row per claim *in principle*) |
| handler_id | `H01`–`H09` motor OD team, `H10`–`H12` injury (TPBI) specialists |
| notification_channel | how the claim was first notified: Phone / Web / App / Broker / Email |
| garage_id | approved repairer `G001`–`G040`; **OD only** (TPBI claims have no garage by design) |
| settlement_date | date the claim was settled/closed; blank if open |
| prior_claims | number of prior claims declared by the policyholder (last 5 years) |
| reopened | 1 if the claim was closed and later reopened |
| confirmed_fraud | 1 if an investigation confirmed fraud (~2.5% of claims) |

The planted data-quality problems are documented in
`claims-analytics/A/p1_data_quality/solutions/PLANTED_ISSUES.md`. Don't open it before you've attempted P1.
