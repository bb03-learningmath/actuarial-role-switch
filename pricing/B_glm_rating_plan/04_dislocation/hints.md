# P4 hints: read one at a time

<details><summary><b>Hint 1: the distribution</b></summary>

Per policy: `new = New_Base_Official × new_relativity`, `change = new / current − 1`.

- Median: `MEDIAN`. Shares: `COUNTIF(range, ">0.2") / COUNT(range)`.
- Buckets: `COUNTIFS(change, ">="&lower, change, "<"&upper)` (lower bound inclusive). The first and last buckets have one bound only. They must add up to the number of policies: there's a check cell for that.
- By age band, the **premium-weighted** change is `SUMIFS(new, band, x) / SUMIFS(current, band, x) − 1`. The average of the % changes gives each policy equal weight. Which one tells the committee what the segment pays in total?

> **Primer: `FREQUENCY` / dynamic arrays (optional).** `=FREQUENCY(change_range, {-0.2;-0.1;0;0.1;0.2;0.3})` spills 7 counts in one formula in Microsoft 365. Careful: FREQUENCY counts values **≤** each bound, so its edges are upper-*inclusive*, the opposite of the buckets here. Know which convention you used and say so on the chart.
</details>

<details><summary><b>Hint 2: capping, Goal Seek, and Data Tables</b></summary>

Capped premium: `=MIN(MAX(Base_Final*rel, cur*(1+Cap_Down)), cur*(1+Cap_Up))`.

If `Base_Final = New_Base_Official`, capped total < target: you are giving premium away. To fund it, raise `Base_Final` until `Total_Capped = Target_Premium`. There's no closed form now (who is capped depends on the base), so this is a job for **Goal Seek**: Set `Total_Capped`, To value: the target, By changing `Base_Final`.

> **Primer: one-variable Data Table** (Windows: **Data > What-If Analysis > Data Table**)
> 1. Build *one* cell that computes the capping cost from a cap in some input cell, say `X1` = 20%.
> 2. Lay out the caps 10%...30% down a column, and in the cell **above-right** of the first cap put `=` that cost cell.
> 3. Select the block (caps + formula column), then Data Table > **Column input cell** = `X1`.
> 4. Excel fills the column with `{=TABLE(,X1)}`. It re-runs your one formula once per cap.
>
> Data Tables recalculate on every change, so they can slow a big book down: *Formulas > Calculation Options > Automatic except for Data Tables*, then F9 to refresh. Copy the results to the `CapSens_` cells **as values**, or link to them.
>
> There's also a one-formula way: `SUMPRODUCT((new > cur*(1+c)) * (new − cur*(1+c)))` is the premium given up by a cap `c`. Either is fine. The Data Table is the skill worth having.
</details>

<details><summary><b>Hint 3: Python, and the funding decision</b></summary>

> **Primer: numpy for this problem**
> - `np.clip(new, cur*(1+down), cur*(1+up))` applies cap and floor to every policy at once. No loop.
> - Bisection: total capped premium rises with the base. Start with `lo = 0`, `hi = something surely too big`, and halve the interval until `hi − lo` is tiny:
>   ```python
>   while hi - lo > tol:
>       mid = (lo + hi) / 2
>       if total(mid) < target: lo = mid
>       else: hi = mid
>   ```
>   That's what Goal Seek does too, in a smarter way.
> - Histogram: `ax.hist(change * 100, bins=np.arange(-50, 145, 5))`, with `ax.axvline(cap * 100, ls="--")` to show the cap.

Funding:
- **Re-solve** (others pay): the committee gets its +6%, but customers who weren't capped pay *more* than the plan says. By how much? Compare `Base_Final` with `New_Base_Official`.
- **Don't re-solve**: everyone pays at most the plan, but the committee gets less than +6%. How much less? That's `Shortfall`.
- A **floor** on decreases pays for part of the cap. It also means some over-charged customers stay over-charged for another year. Is that fair? (Think FCA fair value.)
- Whatever you choose, show how many policies hit the cap, and what happens at the *next* renewal.
</details>
