**From:** Priya Raman (Manager)
**To:** you
**Date:** Mon 11 Jan 2027, 09:05
**Subject:** Larkspur rating plan review: kick-off, and the GLMs (Fri 22 Jan)

Happy new year. Larkspur has signed the follow-on work. Your GLM side-question last January is what started it: Daniel's committee wants a **new rating plan**, built on GLMs, for renewals from **1 July 2027**. The pricing committee meets on **Wed 3 March**. Here's the plan:

| Wk | What | Who reads it |
|---|---|---|
| 1-2 | Frequency and severity GLMs (this email) | me, then Sofia |
| 3 | Validation on the 2026 holdout | Daniel, Sofia |
| 4 | Excel rater with a rebalanced base rate | Larkspur IT and pricing |
| 5 | Dislocation and capping | committee pack |
| 6 | Committee memo; the distribution conversation | committee |

**Data.** We model on the signed-off extract we used last year: policies written **2021-2025**, claims as at **31 Dec 2025**. Larkspur has now sent the rating fields we asked for (`data/policy_features.csv`: NCD, annual mileage, payment frequency, vehicle age, gender). They have also sent the **2026 year** as a separate extract. That is our holdout. **Do not look at it or fit to it** until week 3. If the 2026 data shapes the model, the validation proves nothing.

**What I need by Friday 22 Jan**
1. A **frequency** GLM (Poisson, log link, log-exposure offset) on all non-cat claims.
2. A **severity** GLM (Gamma, log link). Think about which claims it should be fitted on: OD and TPBI are very different animals.
3. Your **driver-age bands**, and groupings for NCD and mileage. Choose them from the data, not from last year's bands.
4. A **decision log** in `starter.xlsx`: every factor in or out, every banding and grouping, each with the evidence (p-value, confidence interval, exposure, a plot you looked at). Sofia, Larkspur's Head of Analytics, will read it line by line.

Two notes from the client:

> **Sofia:** *"We've included every field we hold, gender too. Use whatever is predictive. The model should decide, not us."*

> **Daniel:** *"Whatever you do, don't let a handful of big injury claims drive the relativities. Our TPBI large losses land wherever they land."*

Daniel hasn't said how. You could cap claims at some level, exclude large claims, or do something else, and the excess has to come back into the price somewhere. Decide, put the cap in `LargeCap` and `LARGE_CAP`, and justify it in `Decision_LargeLoss`. I'd also like to see Sofia's note handled properly in `Decision_Excluded`.

Year effects: claims inflation, the 2025 IBNR and frequency trend all differ by year. Control for them, but they are not rating factors.

Priya

---

### Deliverables
- `starter.py`: banding functions, `build_frequency_data`, `build_severity_data`, `fit_frequency`, `fit_od_severity`, `od_share`, `plan_relativities`, and your `FREQ_FORMULA` / `SEV_FORMULA` / `LARGE_CAP`.
- `starter.xlsx`: the decision log (5 cells), summary control totals, and your relativity table.
- `python check.py pricing B 1` clean. The decision log is graded with `rubric.md`.

### Skills you'll pick up
- Choosing rating factors: statistical evidence (p-values, CIs, AIC) vs legal and business constraints
- Banding a continuous variable from a one-way plot and the GLM's own confidence intervals
- Year as a control variable (fitted, then left out of the plan)
- Gamma severity GLM with a **log link** (new; primer in hints)
- Large-loss capping and why severity is modelled by peril
- Combining frequency and peril-level severity into one pure-premium relativity
- Model comparison with `res.aic` and a likelihood-ratio test (new; primer in hints)
