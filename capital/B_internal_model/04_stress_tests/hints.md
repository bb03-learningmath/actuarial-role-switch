# P4 hints: read one at a time

<details><summary><b>Hint 1: the scenario losses</b></summary>

- **Inflation, one-off reading:** every unpaid pound costs 5% more. Loss = 5% × (claims provision + expected 2026 attritional claims).
- **Inflation, persistent reading:** a payment made t years from now costs (1.05)ᵗ − 1 more. The payout table gives payments by year and t. Loss = `SUMPRODUCT(Payout, (1+Infl_Shock)^Payout_T - 1)`, plus 5% of the 2026 attritional claims. Excel raises a whole range to a power inside `SUMPRODUCT` with no special keystrokes.
- **Cat:** one cell. Then work out its return period as a single event from P2. Is it a 1-in-10, or something rarer?
- **Reserve:** the tail multiplies *ultimates* (capital A, P4), so the tail part is (paid + no-tail reserve) × (1.060 − 1.030). Then add 10% of the AY2024 and AY2025 reserves.
- Own funds after = projected end-2026 own funds − loss. Ratio = own funds after / SCR.
- RAG: `=IF(D6<SR_Limit,"Red",IF(D6<SR_Trigger,"Amber","Green"))`.
</details>

<details><summary><b>Hint 2: the reverse stress test</b></summary>

- Algebra: (OF_Proj − L) / SCR = 150% → L = OF_Proj − 1.5 × SCR. Or put a trial loss in `RS_Loss`, set `RS_SR` to the ratio formula, and run **Data > What-If Analysis > Goal Seek**: set cell `RS_SR`, to value `1.5`, by changing `RS_Loss`. Both should agree to the pound.
- Return period of a combined loss ≥ L: `COUNT(Joint_Total)/COUNTIF(Joint_Total,">="&B3)`.
- Is the appetite met? Compare the **1-in-10** combined loss (90th percentile of `Joint_Total`) with L.
</details>

<details><summary><b>Hint 3: the grid with a Data Table</b></summary>

> **Primer: a two-variable Data Table**
> A Data Table recalculates ONE formula for every combination of two inputs.
> 1. Put two *input cells* somewhere on the sheet, e.g. a trial cat loss in J3 and a trial reserve % in J4. Put a formula in J5 that uses them: `=(OF_Proj-J3-J4*BE_Reserve)/SCR`.
> 2. The table's corner cell (A11, top-left of the grid) must **refer to that formula**: `=J5`. Row 11 already holds the reserve percentages and column A the cat losses.
> 3. Select A11:G17 → **Data > What-If Analysis > Data Table**. Row input cell: `J4` (the percentages run along the row). Column input cell: `J3`. OK.
> 4. Excel fills B12:G17 with `{=TABLE(J4,J3)}`. Leave the table alone; to change it, change the inputs.
> If calculation is set to "Automatic except data tables", press F9 before saving.

Then **Home > Conditional Formatting > New Rule > Use a formula**: `=B12<SR_Limit` red, `=B12<SR_Trigger` amber. The frontier is where the colour changes. Ordinary formulas in the grid are fine too; the checker reads values.

For the narrative: no single named scenario breaks the limit, so which *pairs* do? Read them off the grid.
</details>
