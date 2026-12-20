**From:** Sam Adeyemi (Manager, Capital Modelling)
**To:** you
**Cc:** Ruth Calloway (CRO, Larkspur)
**Date:** Mon 9 Feb 2026, 10:05
**Subject:** Larkspur reserve risk: the distribution (bootstrap) by Fri

Mack looks sensible. Now for the main event: an **ODP bootstrap** of the paid triangle, giving a full distribution of the total reserve.

- Official triangle, no tail, same as Mack.
- Method: England & Verrall. Scaled Pearson residuals, resample, re-fit the chain ladder, gamma process variance. The steps are in the starter's docstrings, and Hint 2 walks through them. Follow them exactly, because the reserving team will want to replicate it.
- **Seed 2026, 10,000 simulations.** Everyone on the job uses the same seed, so our numbers agree across workbooks. Please make sure the same seed always gives the same answer.
- I need the **mean, 75th, 95th and 99.5th percentiles**, and a **histogram** I can drop into the pack. Paste the stats into `starter.xlsx` next to the chain ladder and Mack figures. If the bootstrap mean is far from the chain ladder, or its spread is miles from Mack, stop and tell me before you go further.

Ruth replied to my plan on Friday:

> *"Fine, but what I really want to know is the worst case. What's the worst it could be?"*

Put a number in `WorstCase_Answer` and write down what you've taken "worst case" to mean. She'll quote it.

By **Friday 13 Feb, 17:00**.

Sam

---

### Deliverables
- `starter.py`: `fitted_incrementals`, `pearson_residuals`, `scale_parameter`, `residual_pool`, `bootstrap_reserves`, `summarise`, `plot_histogram`; running it writes `reserve_histogram.png` and `bootstrap_sims.csv`
- `starter.xlsx` (`Results`): pasted statistics, comparison formulas, worst-case number and assumption
- `python check.py capital A 3` clean

### Skills you'll pick up
- The ODP bootstrap: fitted values, Pearson residuals, scale parameter, degrees-of-freedom adjustment, process vs parameter error
- `np.random.default_rng(seed)`, `rng.choice`, `rng.gamma`: reproducible simulation *(new)*
- `np.percentile` and its match with Excel's `PERCENTILE.INC` *(new)*
- A presentable matplotlib histogram with reference lines *(new)*
- Sense-checking a simulation against an analytic benchmark
