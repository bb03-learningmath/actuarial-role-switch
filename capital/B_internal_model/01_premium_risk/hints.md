# P1 hints: read one at a time

<details><summary><b>Hint 1: the expected values first (no random numbers)</b></summary>

- **Lognormal parameters.** `rng.lognormal(mu, sigma)` takes the mean and SD of the *log* of the claim, not of the claim. For a claim with mean m and coefficient of variation cv: `sigma² = ln(1 + cv²)` and `mu = ln(m) − sigma²/2`. Check it: `rng.lognormal(mu, sigma, 1_000_000).mean()` should be close to m.
- **Capped Pareto mean.** For P(X > x) = (xm/x)^α with x ≥ xm, the mean of min(X, cap) is the area under the survival curve up to the cap: `xm + ∫ from xm to cap of (xm/x)^α dx`. Do the integral by hand once; it's a nice SRM refresher.
- **Expected attritional** = policies × frequency × mean severity, per line. **Expected large** = large frequency × capped Pareto mean.
- **Excel:** `SUMIFS(Plan_Value, Plan_Item, "claim_frequency", Plan_Line, "OD")` picks one parameter from the Inputs table. Build the expected cells as formulas.

Expected total ≈ £7.9m, about 64% of GWP.
</details>

<details><summary><b>Hint 2: simulating 10,000 years without a loop</b></summary>

> **Primer: a varying number of claims per year**
> ```python
> counts = rng.poisson(lam, n_sims)                  # claims in each year, e.g. [512, 498, 530, ...]
> sev = rng.lognormal(mu, sigma, counts.sum())       # every claim in every year, in one long array
> year = np.repeat(np.arange(n_sims), counts)        # which year each claim belongs to: 0,0,...,1,1,...
> totals = np.bincount(year, weights=sev, minlength=n_sims)   # sum the claims of each year
> ```
> `np.repeat(sev_mult, counts)` gives each claim its year's severity multiplier in the same way.

> **Primer: the multipliers**
> Gamma with mean 1 and CV c: `rng.gamma(shape=1/c**2, scale=c**2, size=n_sims)`.
> Lognormal with mean 1 and SD s: use your own `lognormal_params(1.0, s)`.
> `lam` can be an array: `rng.poisson(policies * freq * freq_mult)` draws one count per year, each with its own mean.

> **Primer: numpy's Pareto is not your Pareto**
> `rng.pareto(a)` draws from a Pareto II (Lomax), which starts at **0**. The single-parameter Pareto above a threshold is `xm * (1 + rng.pareto(a))`. Then cap it with `np.minimum`.

Draw order in the model solution, if you want to match the official numbers exactly (you don't have to): frequency multipliers, severity multipliers, OD counts, OD severities, TPBI counts, TPBI severities, large counts, large severities.
</details>

<details><summary><b>Hint 3: what to look at before you paste</b></summary>

- The simulated mean should be within about 0.1% of `E_Total`. If it isn't, check the lognormal parameters first and the Pareto second.
- With `parameter_uncertainty=False`, the CV should drop by roughly a sixth. Why doesn't it drop to almost nothing, with 650 claims a year? (Look at the TPBI severity CV.) Why does the parameter part matter more for a bigger book? Try doubling the policies in a copy of the plan.
- **Capital basis.** Unexpected loss (1-in-200 minus *expected* claims) is the usual capital measure. The alternative counts only losses beyond the premium left after expenses, which gives the plan's margin a role. Ask yourself:
  - Where else does that margin show up? (P4 projects own funds using the plan.)
  - What happens to the margin if the plan is wrong?
</details>
