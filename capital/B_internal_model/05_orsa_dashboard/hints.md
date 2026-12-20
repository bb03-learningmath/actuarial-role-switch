# P5 hints: read one at a time

<details><summary><b>Hint 1: the numbers</b></summary>

- Everything you need is on `Inputs`; the dashboard should only *refer* to it.
- SCR = copula insurance SCR + other risks (the internal model's answer from P3). Ratio today = own funds at 31 Dec 2025 / SCR.
- Ratio after a 1-in-10 event: the event happens *during* 2026, so start from **projected** end-2026 own funds: (OF_Proj − 1-in-10 loss) / SCR.
- `Dash_Loss_1in10` should follow the `Basis_1in10` dropdown: a nested `IF`, or `XLOOKUP` on a small table of the three bases.
- RAG for the ratios: Red below the limit, Amber below the trigger, else Green. **Cat is the other way round**: lower is better, so Red *above* the limit.
</details>

<details><summary><b>Hint 2: chart, colour, one page</b></summary>

> **Primer: a breakdown chart**
> Select the breakdown labels and values (reserve, premium, cat, diversification, other, SCR) → **Insert > Charts > Waterfall** (or a clustered column). In a waterfall, right-click the SCR bar → **Set as total**. Diversification should be a *negative* number so the bars add up.

> **Primer: conditional formatting on text**
> Select the RAG cells → **Home > Conditional Formatting > Highlight Cells Rules > Text that Contains…** → "Red" → custom format with a red fill. Repeat for Amber and Green.

> **Primer: one page**
> **Page Layout > Orientation: Landscape**, then **Scale to Fit: Width 1 page, Height 1 page**. Set the print area around the dashboard (**Page Layout > Print Area > Set Print Area**). Check with Ctrl+P.
</details>

<details><summary><b>Hint 3: the correlation sensitivity, and preparing for Ruth</b></summary>

> **Primer: scaling a correlation matrix in one formula**
> `k*In_Corr + (1-k)*MUNIT(3)` multiplies every off-diagonal correlation by k and keeps the 1s on the diagonal (`MUNIT(3)` is the 3×3 identity). Put it inside your P3 formula: `=SQRT(SUMPRODUCT(MMULT(k*In_Corr+(1-k)*MUNIT(3),In_Caps)*In_Caps))+In_Other`.

The sensitivity uses var-covar because it can be recalculated live in Excel. The headline uses the copula. Say so on the page.

Before Friday:
- What does halving the correlations do to the 1-in-10 RAG? (`Inputs` has the copula numbers at ×0.5.) That is exactly why Ruth will ask.
- For each correlation, what *evidence* supports it? Which one is weakest? Look at how the reserve triangle treats cat claims (capital A, P1).
- What would you need to see before agreeing to a lower number? Are there honest alternatives to "no"? (Sensitivity disclosure, a validation exercise, a correlation study using the 2021 and 2024 years.)
- What would the regulator think of correlations lowered the week a metric turned Red?
</details>
