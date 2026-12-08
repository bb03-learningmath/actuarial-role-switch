**From:** Daniel Reyes (Head of Pricing, Larkspur Motor)
**To:** Priya Raman; you
**Date:** Tue 2 Feb 2027, 16:20
**Subject:** New plan: the rater, and the +6%

Thanks both. The holdout charts landed well with Sofia.

The committee has already agreed the overall number in principle: **+6.0% overall** on the business renewing from 1 July 2027. The new plan has to redistribute premium, not change its total.

What I need for IT and for the committee pack:

1. An **Excel rater** for the new plan. Relativity tables I can read, a base rate, and a premium for any policy. IT will build from it, so it must be exact and it must be obvious where each number comes from.
2. The **base rate rebalanced** so that, re-rating the book on the new plan, total premium is exactly 6% above the same book re-rated on the current plan. Re-rate the **2026-written policies** as they are, at a full year each, and don't age anyone. Use the current plan in `rating_plan.csv`, not the premium we actually charged (that has underwriter discretion in it).
3. One **test policy** worked through, which we'll use to sign off IT's build: age 19, T1, vehicle group 4, no NCD, 12,000 miles, pays monthly. The Excel premium must tie to your Python to the penny.

One thing I haven't decided:

> *"Some of those 2026 policies cancelled during the year and won't be at renewal. Not sure whether they belong in the +6% or not. Your call, but tell me which."*

Rater by **Mon 8 Feb**, please.

Daniel

---

> **Priya:** *The relativities are the official ones, already in NewPlan. Choose `Book_Basis` and say why. Then build it properly: a lookup per factor, not 30 nested IFs. Show me Goal Seek, and also the one-line formula that makes Goal Seek unnecessary.*

---

### Deliverables
- `starter.xlsx`: Book rated on both plans (helper columns from column I), Outputs (totals, rebalanced base, check = 0), Rater (test policy), tie-out to Python = 0.00.
- `starter.py`: `lookup`, `rate_policy`, `current_premium`, `rebalance_base`. Paste the test premium it prints into `Python_Test_New`.
- `python check.py pricing B 3` clean.

### Skills you'll pick up
- Approximate-match lookups for bands: `XLOOKUP(..., match_mode -1)` or `INDEX/MATCH(..., 1)` (new; primer in hints)
- `LET` to make a long rating formula readable (new; primer in hints)
- **Goal Seek** to solve for an input, and the algebra that replaces it (new; primer in hints)
- Rebalancing: why the GLM's intercept never becomes the base rate
- A two-system tie-out (Excel vs Python) as sign-off evidence for an IT build
