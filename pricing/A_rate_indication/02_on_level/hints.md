# P2 hints: read one at a time

<details><summary><b>Hint 1: the idea</b></summary>

**Rate level index.** Start at 1.000 and multiply by (1 + change) at each change you include. The current index is the last one.

**Average rate level for a calendar year.** It's the average index the earned premium in that year was written at. With annual policies written evenly, draw time on the x-axis and "fraction of the policy earned" on the y-axis. Each policy is a diagonal line, and the CY is a 1×1 square. A rate change is a diagonal line through its effective date, and it splits the square into pieces. The area of each piece is the share of that CY's earned premium written at that rate level.

**On-level factor** = current index ÷ CY average index.

**The approved change.** The question is what rate level will be in force when the new rates start. If you exclude the change and Larkspur then takes the indicated change on top of the already-approved 2.5%, they've counted it twice.
</details>

<details><summary><b>Hint 2: the formula</b></summary>

Measure time in years from 1 Jan of the CY. Let *x* = (effective date as a decimal year) − CY. For a change on 1 Apr 2022 and CY 2022, x = 0.25. For CY 2023, x = −0.75.

The share of the CY written **on or after** the change:

| x | share after |
|---|---|
| x ≤ −1 | 1 |
| −1 < x ≤ 0 | 1 − (x+1)²/2 |
| 0 < x < 1 | (1 − x)²/2 |
| x ≥ 1 | 0 |

Sanity checks before you build the grid: x = 0 gives ½, x = −1 gives 1, and x = 1 gives 0.

Decimal year: `=YEAR(d)+(MONTH(d)-1)/12` works because every change here is on the 1st of a month.
</details>

<details><summary><b>Hint 3: the neat way to build it</b></summary>

Instead of computing the area of every piece, note that

```
average level = 1 + Σ_k  share_after(change k) × (level_k − level_{k−1})
```

Every policy starts at 1.000 and picks up each step it was written after. So in **Calcs**:

- Row of decimal effective dates (one column per change).
- Row of step sizes (`level_k − level_{k−1}`). An excluded change has step 0, which is how the switch works: `included = IF(OR(status="implemented", IncludeApproved="Y"),1,0)` and `level_k = level_{k-1} × (1 + pct × included)`.
- Grid: CY down, changes across, nested `IF` share formula with `$A9` and `B$5` anchors.
- Average = `1 + SUMPRODUCT(grid row, step row)`.

Check: CY2025's average should land somewhere between the index at 1 Jul 2024 and the index at 1 Jul 2025.
</details>
