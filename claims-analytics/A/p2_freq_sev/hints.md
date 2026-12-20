# P2 hints: read one level at a time

## Hint 1: what's actually being asked
- **Frequency** = number of claims ÷ **earned exposure** (policy-years). A policy that incepted in Oct-2025 has earned only about 0.25 years by 31-Dec-2025, so dividing by a *count of policies* understates its exposure. Use `earned_exposure`.
- **Severity** = total £ ÷ number of claims. You choose incurred or paid (the brief's ambiguity). Ask yourself which claims are still open, and which basis treats them fairly. `df.groupby("line")["case_reserve"].sum()` is a quick way to see where the reserves sit.
- Read the segment list again. Three segments are **policy** attributes and one is a **claim** attribute. Can you calculate a frequency for something that isn't on the policy?

## Hint 2: the mechanics
**pandas**
```python
g = claims.groupby("age_band").agg(claim_count=("claim_id", "size"),
                                   amount=("incurred", "sum"))
g["exposure"] = exposure.groupby("age_band")["earned_exposure"].sum()   # aligns on the index
g["frequency"] = g["claim_count"] / g["exposure"]
g = g.reindex(["17-24", "25-34", "35-49", "50-64", "65+"])               # fixed order
```
**Excel**
- Insert > PivotTable on the Claims sheet: Rows = age_band, Values = Count of claim_id and Sum of incurred. Build a second PivotTable on Exposure with Sum of earned_exposure. Repeat for each segment, or swap the Rows field.
- To pull a pivot value into a fixed cell, type `=` and click the pivot cell. Excel writes a `GETPIVOTDATA(...)` for you. COUNTIFS/SUMIFS directly on the data is also fine, and it's how the pivot and the formulas cross-check each other.
- **The switch.** Severity reads the named cell `sev_basis`:
  `=IF(sev_basis="paid", SUMIFS(Claims!H:H, Claims!D:D, A6), SUMIFS(Claims!I:I, Claims!D:D, A6)) / B6`

## Hint 3: tie-out and traps
- Paste the **values** from `totals()` into `pd_count` and `pd_amount`. `tie_count_diff` and `tie_amount_diff` should be formulas (Excel total minus pandas total) that give exactly 0. If they don't, look for a filter left on in a pivot, a "(blank)" row, or a different basis on each side.
- For channel, leave frequency as `n/a` and say why in your assumption. "App claims are cheaper" is a **severity** question, and you *can* answer that.
- Before you send: does the frequency gradient by age make sense? Does VG5 cost more than VG1? When a segment moves against your intuition, check its claim count. A few large TPBI claims can swing a small segment's average. That's a talking point for Tuesday, not an error.
- Your checker reads **saved** values. Save in Excel, close the file, then run the check.
