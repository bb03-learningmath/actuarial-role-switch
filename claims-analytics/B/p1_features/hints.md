# P1 hints: read one level at a time

## Hint 1: the "report date" test
- For each column in `claims_clean.csv`, ask two questions. *Does Harbourline know this on the day the claim is reported?* *Could the investigation itself change it?* If the first answer is no, or the second is yes, it's **leakage**. A model trained on leaky columns scores well in testing and then fails in live use, because live claims don't have those values yet.
- Watch the subtle ones. `incurred` looks like severity, but a fraud the SIU repudiates ends up paying less, so the final figure partly reflects the investigation. `fnol_estimate` is the version known on the report date. `handler_id` looks harmless, but claims get passed to particular handlers *because* they're complex or suspicious.
- **Population:** run `claims.groupby("status")["confirmed_fraud"].mean()`. Open claims show exactly 0% fraud. That's not because they're honest: fraud can only be *confirmed* once an investigation closes.
- **Cat claims:** look at fraud by `cat_event_id`. Then think about what the model learns if they stay in, and what the SIU sees during a hailstorm.

## Hint 2: the mechanics
- **Primer: date differences.** `(df["report_date"] - df["loss_date"]).dt.days` gives whole days as integers. Both columns must be datetimes (`load()` already parses them).
- **Primer: dummy variables.** Logistic regression needs numbers, not text. One 0/1 column per category, leaving one category out as the baseline:
  ```python
  df["channel_phone"] = (df["notification_channel"] == "Phone").astype(int)
  ```
- **Garage volume without leakage:** count on the training years only, then look the counts up:
  ```python
  train = all_claims[all_claims["report_date"] <= TRAIN_END]
  counts = train["garage_id"].value_counts().drop("UNKNOWN", errors="ignore")
  df["garage_claims_train"] = df["garage_id"].map(counts).fillna(0).astype(int)
  ```
  Counting all years would carry 2024–25 information into the training rows, and that is exactly the test period.
- `.map()` keeps your rows and their order. `merge()` can reorder them or add rows, and the checker tests row order.

## Hint 3: earlier claims on the same policy, and the log
- Self-merge on `policy_id`, then keep only *other* claims reported *before* this one:
  ```python
  m = df[["claim_id", "policy_id", "report_date"]].merge(
      all_claims[["policy_id", "claim_id", "report_date"]], on="policy_id", suffixes=("", "_o"))
  m = m[(m["claim_id_o"] != m["claim_id"]) & (m["report_date_o"] < m["report_date"])]
  df["policy_prior_claims"] = df["claim_id"].map(m.groupby("claim_id").size()).fillna(0).astype(int)
  ```
- FeatureLog: "Used to derive" means the raw column feeds a feature but doesn't go into the model itself (dates, garage_id). A good reason names *when* the information arrives ("only known at settlement") or *who* it would be unfair to ("age is a protected characteristic").
- Check `claims.groupby("territory")["confirmed_fraud"].mean()` before you defend it. Even if territory added a little AUC, postcode area can stand in for ethnicity. Would those few points be worth defending to Compliance?
- Sanity check: `fraud_rate_early` should be well above `fraud_rate_not_early`. If it isn't, check whether `days_since_inception` has the right sign.
