**From:** Priya Raman (Manager)
**To:** you
**Date:** Tue 9 Feb 2027, 10:10
**Subject:** Larkspur: who pays what? Dislocation pack (Mon 15 Feb)

Rater signed off, thank you. The test policy goes up about 80%, and that's exactly what the committee will ask about. A +6% average says nothing about the customer whose premium doubles.

Next is the **dislocation analysis** for the committee pack. Use the renewal book in `book.csv` / the Book sheet: 2026-written policies that didn't cancel, with current-plan premium and new-plan relativity. Use the official new base rate from week 4 on Inputs.

1. **Distribution of premium changes**, policy by policy: median, share above +20%, share below -10%, the biggest increase, and counts in the seven buckets on Summary. Add a histogram from Python for the pack.
2. **By age band**: average change (premium-weighted) and the share of policies up more than 20%. Young drivers will be the headline.
3. **A capping rule** for this renewal: a cap on increases, and if you want one, a floor on decreases. Capped customers move to the full new rate over later renewals.
4. **Cap sensitivity** for the committee: how much premium we give up with a cap of 10%, 15%, 20%, 25% and 30% (official base, no floor, no re-solve). A **Data Table** is the right tool. See the hints.

Your call, and Daniel will push on it:

> *The committee approved +6%. A cap means some customers pay less than the new plan says. Does somebody else make that up, or do we tell the committee they're getting less than 6% this year?*

Set `Cap_Up`, `Cap_Down` and `Base_Final` to match your answer, and explain it in `Assumption_Funding` with the numbers.

Monday 15 Feb. The memo follows straight after.

Priya

---

### Deliverables
- `starter.xlsx`: per-policy change and capped premium (Book, from column F), Summary, capping inputs and funding note.
- `starter.py`: `premium_change`, `apply_cap`, `solve_base`, `plot_histogram`. Running it writes `dislocation_hist.png`.
- `python check.py pricing B 4` clean. The funding decision is graded with `rubric.md`.

### Skills you'll pick up
- Dislocation analysis: distribution, tails, and the segments that drive them
- Premium-weighted vs simple averages of % changes
- Capping and flooring rules, and the off-balance they create
- **Goal Seek** on a non-linear problem: re-solving the base with a cap in force
- **Data Tables** for one-input sensitivity (new; primer in hints)
- numpy vectorised maths (`np.clip`) and a bisection solver (new; primer in hints)
