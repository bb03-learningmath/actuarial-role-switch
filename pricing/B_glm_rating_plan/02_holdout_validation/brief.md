**From:** Priya Raman (Manager)
**To:** you
**Cc:** Sofia Brandt (Head of Analytics, Larkspur)
**Date:** Mon 25 Jan 2027, 08:40
**Subject:** Larkspur: does the new plan actually work? (Fri 29 Jan)

Thanks for the GLMs. I've taken your relativities through review with mine, and we've agreed an **official** set: `official_relativities.csv` at the top of this track. Use it from here on. That way week 3 doesn't depend on any one person's week 2.

Now the test Daniel actually cares about. The model has never seen 2026, so score the **2026 holdout** with both the new plan and the current one, and show:

1. A **lift chart** for the new plan: sort the holdout by predicted loss cost, cut it into 5 equal-exposure quintiles, and plot actual against predicted.
2. A **double-lift chart**: sort by the *ratio* new/current, so the buckets are where the two plans disagree most. Plot actual, new and current. Whichever plan tracks actual is the better one.
3. **Actual vs expected by factor** for the new plan (at least age band and territory), so we can see where it's off.

Charts as PNGs from matplotlib (Sofia will put them in her own deck), with the numbers in `starter.xlsx`.

The holdout is `data/holdout_policies_2026.csv` and `holdout_claims_2026.csv`: accident year 2026, valued at **31 Dec 2026**. It holds every policy in force during 2026, which means the rest of the term for policies written in 2025 as well as new business written in 2026. Cap claims at the official £100k, the same as in training. Compare loss cost (capped incurred per car-year), because that's what a premium has to pay for.

Sofia raised one question, and I'd like your view on it:

> **Sofia:** *"Should the holdout include the 2025 renewals at all? Those policies were in the training data. Wouldn't 2026 new business only be cleaner?"*

Think it through and choose `Holdout_Scope`. Give the reason in `Assumption_Scope`. Then write a short conclusion Daniel could read: does the new plan beat the current one, and what should he not read too much into?

Friday 29 Jan, please.

Priya

---

### Deliverables
- `starter.py`: `build_holdout`, `score`, `expected_losses`, `bucket_table`, `ae_by_factor`, and the three plot functions. Running it writes `lift.png`, `double_lift.png` and `ae_age.png`.
- `starter.xlsx`: scope and reason, control totals, lift / double-lift / A/E values, conclusion.
- `python check.py pricing B 2` clean. The conclusion is graded with `rubric.md`.

### Skills you'll pick up
- Out-of-time validation and why it beats a random split for pricing
- Lift and double-lift charts (equal-exposure buckets) and how to read them
- Actual vs expected by factor; normalising so overall A/E = 1
- **matplotlib**: line charts, twin axes, saving figures (new; primer in hints)
- Saying how much a 590-claim holdout can and can't prove
