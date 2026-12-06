# P5 hints: read one at a time

<details><summary><b>Hint 1: model data</b></summary>

One row per policy started in your period:

- **exposure** = written_exposure × (days in force up to and including 31-Dec-2025) / term days. Cap the end date at 1-Jan-2026 with `.clip(upper=...)`, as in P1.
- **claim_count**: filter non-cat claims, `groupby("policy_id").size()`, then `policies["policy_id"].map(counts).fillna(0)`.

> **Primer: `pd.cut`**
> `pd.cut(df["driver_age"], bins=[0, 24, 34, 49, 64, 200], labels=["17-24","25-34","35-49","50-64","65+"])`
> Bins are right-inclusive: (24, 34] is 25-34. Add `.astype(str)` so the result behaves like normal text.

One-way: `groupby("age_band")[["claim_count","exposure"]].sum()`, frequency = claims / exposure, relativity = frequency / frequency of the base level. In Excel it's the same with `SUMIFS` on the aggregated Data sheet, using criteria `">="&YearFrom` and `"<="&YearTo` on policy_year.

On the period: you're trading credibility (more years) against relevance (recent years). Note which years lockdowns affected.
</details>

<details><summary><b>Hint 2: the GLM</b></summary>

> **Primer: statsmodels Poisson GLM**
> ```python
> import numpy as np
> import statsmodels.api as sm
> import statsmodels.formula.api as smf
>
> formula = 'claim_count ~ C(age_band, Treatment("35-49")) + C(territory, Treatment("T3"))'
> model = smf.glm(formula, data=df, family=sm.families.Poisson(), offset=np.log(df["exposure"]))
> res = model.fit()
> print(res.summary())
> ```
> - `C(...)` treats the column as categorical. `Treatment("35-49")` makes 35-49 the base level, with coefficient 0 and relativity 1.
> - Poisson uses a **log link**: log(expected claims) = intercept + age effect + territory effect + log(exposure). The offset is the log(exposure) term. It has its coefficient fixed at 1, so the model is about frequency per car-year.
> - Relativity = `np.exp(coefficient)`. `res.params` is a Series indexed by names like `C(territory, Treatment("T3"))[T.T1]`.

Pull the level out of the name with `name.split("[T.")[1].rstrip("]")`.
</details>

<details><summary><b>Hint 3: why they differ</b></summary>

Use the pivot below (or make one in Excel) to look at exposure by age band **within** each territory. Who lives in T1?

```python
pd.crosstab(md["territory"], md["age_band"], values=md["exposure"], aggfunc="sum", normalize="index")
```

A one-way analysis of territory compares T1's frequency with T3's, but T1 has many more 17-24 drivers. Some of the "T1 effect" is really an age effect, and the age one-way has the same problem in reverse. If you multiply the two one-way relativities together, the young-driver-in-T1 premium gets charged twice. The GLM fits both factors at once.

Three sentences for a committee: (1) what you see, (2) why, in plain words, (3) so what for their rates.
</details>
