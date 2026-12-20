# P1 model answer notes (reviewer reference: don't quote)

- Population: closed, non-cat claims, 5,375 rows, 146 frauds (2.72%).
  - Excluded: 201 open claims (fraud rate 0% by construction: unknown, not honest) and 338 closed cat claims (never fraud; surge process).
  - "include cat" (5,713 rows) is defensible if the learner adds `is_cat`. It inflates AUC (the model learns "cat = honest") without helping the SIU.
- Leakage set: settlement_date, settle_days, settle_month, status, paid, case_reserve, incurred, large_loss_flag, last_payment_date, reopened.
  - `handler_id` should also be excluded. In this data the slow handler H07 gets claims that turn out to be slow, so handler assignment depends on how the claim develops.
- Fairness: driver_age and age_band (age is a protected characteristic under the Equality Act 2010); territory (a postcode-area proxy). Territory has no direct fraud signal in this data, so excluding it costs nothing, which is a good point to notice.
- Time columns (accident_year, *_month) are excluded as "other": the model would learn the period.
- Garage volume is counted on 2019–23 claims, all statuses and lines, excluding 'UNKNOWN'. Counting 2024–25 would put test-period information into training rows.
- Sanity check: fraud rate 5.96% with early_tenure = 1 vs 1.94% without.
