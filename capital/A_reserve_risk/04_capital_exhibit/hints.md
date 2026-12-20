# P4 hints: read one at a time

<details><summary><b>Hint 1: get the tail mechanics right first</b></summary>

The simulations are reserves **without** a tail. A tail factor t multiplies the **ultimate**, not the reserve:

> ultimate = paid to date + reserve → with tail: (paid + reserve) × t → reserve with tail = (paid + reserve) × t − paid

Apply that to the best estimate (`CL_Reserve_NoTail`) and to the 99.5th percentile of `Sims`. Because the tail is applied the same way to every simulation, the 99.5th percentile of the "with-tail" reserves is just the formula applied to the 99.5th percentile without tail. You don't need a second 10,000-row column, though building one is a good check.

Look up the tail with the switch: `=INDEX(Inputs!B22:B25, MATCH(Tail_Scenario, Inputs!A22:A25, 0))`, or `XLOOKUP`.

`=PERCENTILE.INC(Sims, Conf_Level)`. `Sims` is a named range, so you don't have to select 10,000 rows.
</details>

<details><summary><b>Hint 2: own funds and the sensitivity table</b></summary>

- The balance sheet carries the claims provision at the booked basis (tail 1.030). If our best estimate is higher than that, liabilities go up and own funds go down by the same amount: **adjusted own funds = booked own funds − (BE − booked claims provision)**. On Base the adjustment should be (almost exactly) zero. If it isn't, your BE isn't on the booked basis.
- Capital = 1-in-200 reserve − BE. Share = capital / adjusted own funds. Headroom = adjusted own funds − capital.
- The sensitivity table must **not** use the switch. Each row uses its own tail (`Tail_Low`, `Tail_Base`, `Tail_High`), so all three show at once.
- The check cell: live capital minus the row that matches the switch, using `INDEX`/`MATCH` on the scenario name, wrapped in `IFERROR(...,0)` for Custom.

> **Primer: LET (optional)**
> `=LET(t, Tail_Used, p, Paid_Total, (p + CL_Reserve_NoTail) * t - p)` names intermediate values inside one formula. It's handy when the same input appears three times, and it's easier to audit than a long nested formula.
</details>

<details><summary><b>Hint 3: Goal Seek, and the horizon assumption</b></summary>

> **Primer: Goal Seek** (Data > What-If Analysis > Goal Seek)
> It changes **one input cell** until **one formula cell** hits a target value.
> 1. Set the switch to **Custom** so the model reads `Tail_Custom`.
> 2. Set cell: your live % of own funds (`RR_Pct_OF`). To value: `0.5`. By changing cell: `Tail_Custom` (Inputs!B25).
> 3. OK. Read off the tail, then **type** it into `GoalSeek_Tail`, to 4+ decimals. Goal Seek leaves no formula behind, so the typed value is your record.
> 4. Put the switch back to **Base** and Custom back to 1.030 before you save.
> The changing cell must feed the target cell through formulas. If Goal Seek says "may not have found a solution", the switch probably isn't on Custom.

Horizon: the regulator's 12-month view asks how much our *estimate* could worsen over 2026, given what we'd learn in 2026. The bootstrap you ran asks how far the *final total* could be from today's estimate. Which is bigger, and so is using the bootstrap prudent or not? What would you need to do to get a true one-year figure? Look up "actuary-in-the-box" or "re-reserving".
</details>
