# P1 hints: read one at a time

<details><summary><b>Hint 1: data, and choosing bands before modelling</b></summary>

`build_frequency_data` is the pricing A P5 model data with more columns. Keep the 2021-2025 filter, exposure earned to 31-Dec-2025, and non-cat claim counts, then add the rating fields. Merge `policy_features.csv` on `policy_id` (`load_data` already does this).

Choose bands from a **one-way plot by single year of age** before you fit anything:

```python
fd = build_frequency_data(pol, clm)          # with a placeholder band_age for now
g = fd.groupby("driver_age")[["claim_count", "exposure"]].sum()
g["freq"] = g.claim_count / g.exposure
print(g.round(3).to_string())
```

Look for where the level **steps**, and where it only wobbles. A band boundary should sit where the risk changes, not on a round number. Check the exposure in each candidate band too: a band with 200 car-years has a confidence interval wider than the effect you are trying to price.

Do the same for `ncd_years` (0-9) and `annual_mileage`. Mileage takes many values, so group it in 1,000s first with `(fd.annual_mileage // 1000) * 1000`.

> **Primer: banding with `pd.cut`** (as in pricing A, with your own bins)
> `pd.cut(age, bins=[0, 24, 34, 49, 64, 200], labels=[...]).astype(str)`. Bins are right-inclusive, so (24, 34] means 25-34. The first bin must start below the minimum and the last must end above the maximum, or those values become `NaN`.
</details>

<details><summary><b>Hint 2: fitting, testing a factor, severity by peril</b></summary>

> **Primer: a Gamma GLM with a log link**
> ```python
> import statsmodels.api as sm, statsmodels.formula.api as smf
> od = sev[sev.line == "OD"].reset_index(drop=True)
> res = smf.glm(SEV_FORMULA, data=od, family=sm.families.Gamma(sm.families.links.Log())).fit()
> ```
> `sm.families.Gamma()` on its own uses the **inverse** link. Its coefficients don't multiply, so you can't turn them into relativities. Always pass `links.Log()`. Severity models have no offset: each row is one claim.

> **Primer: is a factor worth keeping?**
> - Per level: `res.summary()` shows coefficients, standard errors, p-values and 95% CIs. A CI on the log scale of [-0.05, 0.12] means the relativity could be anywhere from 0.95 to 1.13.
> - Whole factor: fit with and without it and compare **AIC** (`res.aic`, lower is better). Or run a likelihood-ratio test:
>   ```python
>   from scipy import stats
>   lr = 2 * (full.llf - reduced.llf); df = full.df_model - reduced.df_model
>   p = stats.chi2.sf(lr, df)
>   ```
> - Levels with overlapping CIs and out-of-order estimates (e.g. NCD 3 above NCD 2) are candidates to group.

Severity: fit OD and TPBI separately and look at both summaries. One has a factor that works and one has none. In `plan_relativities`, a factor that only moves OD severity should only move the OD share of the cost. `od_share` is that weight.

Year controls: add `C(policy_year)` to frequency and `C(accident_year)` to severity. Then leave them out of the plan relativities. The base rate (week 4) sets the overall level, not the GLM intercept.
</details>

<details><summary><b>Hint 3: the judgement calls Priya will probe</b></summary>

- **Gender.** It *is* predictive here. Since the EU Test-Achats ruling (in force for UK motor since 21 Dec 2012, and kept in UK law), insurers can't charge men and women differently. Exclude it. Don't let another field act as a deliberate stand-in for it, and say this in the log. Sofia's note is a client asking for something you can't do: reply in writing, politely and with the reason.
- **Vehicle age.** Look at the p-value and the AIC change. A factor in a rating plan costs IT build, explanation and maintenance. It has to earn its place.
- **Payment frequency.** Monthly payers can show a real frequency effect, but charging them more is also a conduct question (FCA price-walking and fair-value rules). Keep or drop it, and log the reason either way.
- **Vehicle group in frequency.** What is vehicle group designed to measure? Check its frequency p-values.
- **65+.** If it isn't significantly different from the base, you can still keep it separate if you have a reason. Write the reason down.
- **Large losses.** Count how many claims each candidate cap affects (`(sd.incurred > cap).sum()`). A cap that touches 500 claims changes the shape of severity. A cap that touches 2 does almost nothing. Whatever you remove comes back as a flat load (a percentage on every premium), so the total price still covers it.
- **Correlation.** NCD and age are strongly correlated: most 17-24s have little NCD. Fit age with and without NCD and watch the 17-24 relativity move. That is the pricing A P5 lesson again, and the committee will ask about it.
</details>
