# P3 hints: read one at a time

<details><summary><b>Hint 1: lookups for bands</b></summary>

NewPlan lists each factor's rows with `low` and `high`. A banded value (age 19, mileage 12,000) belongs to the **last row whose `low` is ≤ the value**. That's an approximate match on the `low` column. The lows must be sorted ascending, and they are.

> **Primer: approximate-match lookups**
> - `=XLOOKUP(B2, NewPlan!$C$2:$C$6, NewPlan!$E$2:$E$6, "not found", -1)`: match mode **-1** means "exact, or the next *smaller* item". Exactly what bands need.
> - The same with older functions: `=INDEX(NewPlan!$E$2:$E$6, MATCH(B2, NewPlan!$C$2:$C$6, 1))`. The final **1** means "largest value ≤ lookup value".
> - Territory and payment frequency are labels: use exact match (`0` in MATCH, or XLOOKUP's default).
> - Always anchor the table (`$`) and point it at **one factor's rows only**. A lookup range that runs into the next factor's rows returns the wrong relativity without any error.

Current plan: same idea, using CurrentPlan's rows. Test each lookup on the band edges (24, 25, 5,000, 5,001, NCD 4 and 5) before you fill it down 5,900 rows.
</details>

<details><summary><b>Hint 2: rebalancing, Goal Seek, and the algebra</b></summary>

New premium = `New_Base` × (product of 6 relativities). Totalled over the book (the `in_book` flag decides who counts):

`Total_New = New_Base × SUMPRODUCT(in_book, relativity_product)`

You want `Total_New = Target_Premium`. That's one equation in one unknown, so `New_Base = Target_Premium / SUMPRODUCT(in_book, relativity_product)`. That is the one-liner Priya means.

> **Primer: Goal Seek** (Windows: **Data > What-If Analysis > Goal Seek**, or Alt, A, W, G)
> - *Set cell*: `Total_New` · *To value*: type the target number · *By changing cell*: `New_Base`.
> - Goal Seek **types a value** into `New_Base`. It doesn't stay linked: change an input and you have to run it again. That's why the closed form is better here. Goal Seek is the tool for when there isn't one, as in week 5 with capping.
> - It stops at a small tolerance, so `Rebalance_Check` may show pennies. Round the check to 2 dp.

> **Primer: `LET`** (Microsoft 365) names the parts of a long formula:
> ```
> =LET(age, XLOOKUP(Inputs!B8, NewPlan!C2:C6, NewPlan!E2:E6, , -1),
>      terr, XLOOKUP(Inputs!B9, NewPlan!B7:B11, NewPlan!E7:E11),
>      New_Base * age * terr * ...)
> ```
> It's handy for the test policy's one-cell premium. For 5,900 rows, helper columns (one per factor) are easier to audit.
</details>

<details><summary><b>Hint 3: the tie-out, and the cancelled policies</b></summary>

- Python and Excel disagree by a few pence? Check rounding. Neither side should round relativities or premiums before the end. Disagree by pounds? One lookup differs: compare the six relativities one at a time (Rater shows them).
- `Python_Test_New` is a pasted **value** (Ctrl+Alt+V > Values). It's evidence that two independent builds agree. A formula linking it to `Test_New` would just compare Excel with itself.
- **Book basis.** The +6% is a promise about what renewing customers will pay. Who renews? Customers who cancelled in 2026 are mostly gone. Count them (COUNTIF on column H) and look at how much `Target_Premium` moves between the two choices, then how much `New_Base` moves. Explain both in `Assumption_Book`. Daniel will care about the first, IT about the second.
- The test policy's change is very large. Don't adjust anything. Week 5 is where that conversation happens.
</details>
