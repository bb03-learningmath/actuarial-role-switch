# P3 hints: read one at a time

<details><summary><b>Hint 1: the triangle in pandas</b></summary>

`claim_valuations.csv` has one row per claim per year-end, with paid and incurred **to date**, so the values are already cumulative. You need to:

1. Attach `loss_date` and `cat_event_id` from `claims.csv` with `merge(..., on="claim_id", how="left")`.
2. `accident_year = loss_date.dt.year`, `dev_age = (valuation_date.dt.year − accident_year + 1) × 12`.
3. Drop cat claims: `df[df["cat_event_id"].isna()]`. A blank in the CSV reads as NaN.
4. Pivot.

> **Primer: `pivot_table`**
> `df.pivot_table(index="accident_year", columns="dev_age", values="incurred", aggfunc="sum")`
> It's a `groupby(["accident_year","dev_age"]).sum()` laid out as a grid. Combinations with no data come out as NaN, which is what you want for the future cells.
> `tri.to_excel("triangle_incurred.xlsx")` writes it out. Open it, copy B2:H8, and Paste Special > Values into `Triangle!B5`.

Latest diagonal: `tri.apply(lambda row: row.dropna().iloc[-1], axis=1)`.
</details>

<details><summary><b>Hint 2: development in Excel</b></summary>

- Link ratio = next age ÷ this age, for each AY that has both.
- **Volume-weighted** = SUM(next-age column) ÷ SUM(this-age column), over the **same** AYs only. Leave out the diagonal AY in the denominator.
- Selections: look at the spread of the individual link ratios and the averages. Is anything distorted, like the 2022 large TPBI loss? Is a recent change in case reserving showing up? Choose one LDF per column.
- CDFs run right to left: CDF₈₄ = tail, CDF₇₂ = LDF₇₂₋₈₄ × CDF₈₄, and so on.
- Ultimate = latest diagonal × CDF at the AY's age. AY 2025 is at 12 months, AY 2019 at 84. Use `INDEX(row, age/12)` for the latest value and `INDEX/MATCH` on the age header for the CDF.

Tail: the 60–72 and 72–84 factors tell you how much is still moving, and TPBI settles over years. A tail of 1.00 says "nothing more will develop". Is that what you believe?
</details>

<details><summary><b>Hint 3: trend</b></summary>

> **Primer: exponential trend in Excel**
> If pure premium grows at rate *t* a year, then `LN(pp) = a + LN(1+t) × year`, which is a straight line. So:
> `=EXP(SLOPE(LN-range, year-range)) - 1`
> `SLOPE(known_ys, known_xs)` is the least-squares slope (y first!). Add a column `=LN(H4)` beside pure premium.
> `=LOGEST(pp-range, year-range) - 1` gives the same answer in one go.

Now look at the data before selecting. 2020 and the first half of 2021 had lockdowns. AY2022 has the large loss. AY2025 is at 12 months with a big CDF on it. Which fitted number reflects the *future*? The claims team's numbers (severity +6–7%, frequency about −1%) combine to roughly (1.065 × 0.99) − 1. A good rationale names which data points you discounted and why, and what external evidence you leaned on.
</details>
