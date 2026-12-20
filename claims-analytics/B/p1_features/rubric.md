# P1 rubric: feature table and FeatureLog

Score each row 0–2. **8 or more out of 12** means the table is ready to model on.

| # | Criterion | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | **Population** | Open claims included | Closed only, with no reason given | Closed only, explaining that an open claim's 0 means "not known yet"; the cat decision is argued (what it does to the model and to the SIU in a surge) |
| 2 | **Leakage caught** | Post-investigation columns used | Obvious ones excluded (settlement, paid) but subtle ones missed (`incurred` vs `fnol_estimate`, `handler_id`, `reopened`) | Every column passes the "known on the report date, not shaped by the investigation" test, and the reasons say *when* each one becomes known |
| 3 | **No look-ahead inside features** | Garage counts over all years | Training-years counts, but no reason given | Training-years counts, with an explanation of what counting 2024–25 would do to the test result; policy history uses only earlier claims |
| 4 | **Fairness exclusions** | Age or territory used | Excluded, generic reason | Excluded, saying which is a protected characteristic and which is a proxy; notes that excluding them doesn't guarantee fair outcomes (P5) |
| 5 | **Features are sensible** | Columns wrong or misaligned | Correct, no sanity check | Correct, and checked (early-tenure fraud rate vs the rest; ranges; no negative day counts) |
| 6 | **Log is usable by Compliance** | Blank or one-word reasons | All filled, uneven | One clear line per column, readable by someone who has never seen the data |

**Common ways to lose marks**
- Using `incurred` "because severity matters". It does, and `fnol_estimate` is the version known on the report date.
- Treating `cat_event_id` as leakage. It's known within days of the event. The question is whether those claims belong in the population at all.
- Long reasons that never say *when* the information arrives.
