**From:** Sam Adeyemi (Manager, Capital Modelling)
**To:** you
**Date:** Thu 5 Feb 2026, 09:15
**Subject:** RE: Larkspur reserve risk: Mack next

Nice work on the recon. Kenji was pleasantly surprised it tied out first time.

Before we run thousands of simulations, I want an **analytic benchmark**. The bootstrap's spread should land somewhere near it, and if it doesn't we'll know something's broken. So next is **Mack's standard error**, by accident year and in total.

- Use the **official triangle** in `../paid_triangle_excat.csv` (the starter loads it), with **no tail**. Mack's formulas are for the 84 months we observe. We'll deal with the tail in the capital step.
- The 72–84 period has only one link ratio, so its variance parameter can't be estimated. Use Mack's own extrapolation (it's in the docstring).
- I want the total SE done properly, with the covariance between years, not just the square root of the sum of squares. Put both in the workbook so we can see the difference.

Ruth's deputy asked me for **"the CV by year"** for a slide. You'll need to decide what the CV is relative to and say why in the cell provided. The choice makes a big difference to how the older years look.

Finally, in **exactly two sentences**, tell me what Mack's SE does and doesn't capture. Write it so I can lift it straight into the methodology note. Ruth reads every word.

By **Monday 9 Feb, 12:00**.

Sam

---

### Deliverables
- `starter.py`: `sigma2`, `mack_se_by_ay`, `mack_se_total`
- `starter.xlsx` (`Mack` sheet): pasted SEs, CVs on your chosen basis, the sum-of-squares comparison, the assumption and the 2-sentence explanation
- `python check.py capital A 2` clean

### Skills you'll pick up
- Mack's distribution-free chain ladder: variance parameters, process and parameter error
- Why the total SE is bigger than combining the years as if they were independent (shared estimated factors)
- numpy arrays, boolean masks and `np.nansum` in place of nested loops *(new)*
- Writing a precise two-sentence methodology statement
