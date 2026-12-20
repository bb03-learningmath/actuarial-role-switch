# Problem 3: hints

## Hint 1: two curves, two covers
- **OEP** (occurrence exceedance probability) answers "how big is the *largest single event* in a year?"
  **AEP** (aggregate) answers "how big is the *year's total*?" They are equal for a year with one event and differ
  when a year has several. An occurrence cover responds to the first question, an aggregate cover to the second.
- **The OEP needs no simulation.** Events are independent Poisson processes. The number of events in a year with a
  loss ≥ x is Poisson with mean λ(x) = the sum of the rates of those events. So
  P(largest event ≥ x) = 1 − exp(−λ(x)). With the events sorted largest first, λ(x) is a running total of the rate.
  The AEP has no such shortcut: it depends on how events add up, so you simulate.
- **The basis question.** NET: the cover sits on Corvane's 80% share, so it attaches at a £3.75m gross event and
  Corvane keeps all recoveries. GROSS (common account): it attaches at a £3m gross event, but the QS reinsurer takes
  20% of each recovery. Who pays the premium in each case? Which matches the per-risk XoL wording?

## Hint 2: method
**Python.**
```python
counts = rng.poisson(rate.sum(), n_years)                        # events in each year
pick = rng.choice(len(rate), size=counts.sum(), p=rate / rate.sum())
year = np.repeat(np.arange(n_years), counts)
gross = loss[pick]
```
By year: `np.bincount(year, weights=..., minlength=n_years)` sums. For the largest event, start from
`np.zeros(n_years)` and call `np.maximum.at(out, year, gross)`. Years with no event stay at 0.
Occurrence cover: layer each event, then sum by year, then cap at the AAL (8m × 2). Aggregate cover: sum by year
first, then one layer.
Return period T ↔ quantile 1 − 1/T: `np.quantile(annual["gross_max"], 1 - 1/T)`.

**Excel.** Events!F:J, one formula per column, filled down 2,000 rows (double-click the fill handle):
covered loss → layer loss → cumulative rate → EP = 1 − EXP(−cum) → RP = 1/EP. For the OEP at return period T, find
the first row (largest loss first) where EP ≥ 1/T. EP rises down the sheet, so the number of rows with EP < 1/T,
plus 1, is that row. In 365, XLOOKUP with match mode 1 ("exact or next larger") does it in one go.

**Paste values.** In Excel 365: copy from the CSV, then select the target and press Ctrl+Alt+V, then V, then Enter
(Paste Special > Values).

## Hint 3: nearly the formulas
```
Events!F2  =E2*CoverShare            G2 =MIN(Occ_Lim,MAX(0,F2-Occ_Ret))
Events!H2  =SUM($D$2:D2)             I2 =1-EXP(-H2)            J2 =1/I2
RP!B2      =INDEX(Ev_Loss,COUNTIF(Ev_EP,"<"&1/A2)+1)       or  =XLOOKUP(1/A2,Ev_EP,Ev_Loss,,1)
Summary    P3_EL_Occ_Analytic =SUMPRODUCT(Ev_Rate,Ev_OccLayer)*RecShare
```
Python, per year: `occ_rec = np.minimum(np.bincount(year, occ_layer, n_years), aal) * rec_share`.
Why might the simulated OEP at 1-in-100 differ from the event-set OEP by 5% when 1-in-10 ties exactly? Think about
how many simulated years lie beyond the 1-in-100 point, and how steep the curve is there.
