# P3 hints: read one level at a time

## Hint 1: why log, and what "fair to both" means
- Claim costs are **right-skewed**: most are a few thousand pounds and a handful run to six figures. Run `claims["incurred"].describe()` and compare the mean with the median. Both rules assume the bulk of the data is roughly symmetric. On raw £, almost every TPBI claim looks extreme and no low outlier can ever exist.
- **Primer: log-transform.** `np.log(x)` turns multiplicative spread into additive spread: £1k → 6.9, £10k → 9.2, £100k → 11.5. Each ×10 adds the same step. Settlement days are skewed too, so use `np.log1p(days)` = ln(1 + days), which is safe when days = 0.
- `np.log(0)` is `-inf`. Nil claims (£0) aren't "unusual cost", they're withdrawn claims. Set them to NaN before the log so they are simply not tested.
- "Fair to both" is a hint about **OD and TPBI**. A £40k claim is extreme for a bumper and routine for an injury. Try both bases and look at what changes on the list.

## Hint 2: the mechanics
```python
q1, q3 = s.quantile(0.25), s.quantile(0.75)
iqr = q3 - q1
flag = (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)    # NaN compares False: not flagged

z = (s - s.mean()) / s.std()                           # pandas std = sample std
flag = z.abs() > 3
```
- **Primer: apply a rule within groups.** `transform` runs your function on each group and returns a result **aligned to the original rows**:
  ```python
  df["sev_iqr"] = df.groupby("line")["log_incurred"].transform(iqr_flags)
  ```
- `python starter.py` writes the Flagged sheet into `starter.xlsx` and keeps your other sheets. It **overwrites** Flagged each time, so finish the Python before you start typing judgements.
- Answers: `=COUNTIF(Flagged!K:K, TRUE)` counts a boolean column, and `=COUNTIF(Flagged!P:P, "Explained")` counts a label.

## Hint 3: judging about 100 rows without losing a day
- Sort the list and work in **families**, not row by row. Use Excel filters on cat_event_id, line, garage_id, handler_id, confirmed_fraud and settle_days.
  - Cat-event claims are explained by the event.
  - Big TPBI is serious injury: explained, but a reserve check is worth noting.
  - Tiny claims flagged as *low* outliers (glass, excess-only) carry no cost concern.
  - Settled in 0–3 days is fast-track working as designed.
  - **What's left is your concern list.** Do any garages or handlers keep appearing? Compare their share of the flagged list with their share of all claims.
- A z-score of 3 on a log scale is about ×20 the typical cost. If a "concern" is a £15 claim, re-read your rule.
- Your top escalation should be the claim where a pattern, a pound amount and a red flag line up.
