# Problem 1: what the reviewer looks for

Follow `../REVIEW.md`. Problem-specific lookouts, roughly in order of importance:

1. **Trend from the loss date, on incurred.** Using the report or payment date, or trending paid only, is a Blocker.
2. **Direction and target.** The factor is index(target) / index(loss), and every factor is above 1. Is the target a 2026
   quarter with a reason? 2026Q3 (mid-point of a losses-occurring year) is the usual answer. 2026Q1 is defensible
   if argued as "inception, conservative to the cedant", but they should know it understates the cost by about 3%.
3. **Formula hygiene.** Is `index_at_target` hard-coded (e.g. `=188.12`) rather than driven by `TargetQuarter`? Do the
   lookups use exact match? Are the formulas consistent down the column?
4. **Weighted average.** Is `P1_AvgFactor` total/total, not AVERAGE(P:P)?
5. **Threshold creep.** Do they understand `P1_CompleteAbove` (about £406k at 2026Q3)? Below it, early years
   are missing losses that would be in the listing today. For a £1m+ layer it doesn't matter, but it matters if
   anyone prices a lower retention (problem 5 tests a £750k net retention, which is £937.5k gross). Strong answers say so.
6. **Open claims.** 64 of the 93 occurrences are open. Trending full incurred from the loss date assumes case reserves
   are set at loss-date cost levels. In practice reserves are often reviewed to current cost, so trending the
   reserve part may double-count inflation. This is a [Stretch] point; reward it if raised.
7. **Tie-out.** Excel and pandas totals agree to the pound, and the reply says so.
8. **Reply.** Score it with `rubric.md`. Typical weaknesses: no number for how many more losses reach the layer, and no caveat.
