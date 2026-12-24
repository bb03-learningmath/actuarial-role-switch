# P1 hints: read one at a time

<details><summary><b>Hint 1: the idea</b></summary>

Each policy covers the date interval `[start_date, end_date)`. Its premium earns evenly per day. So the premium earned in calendar year *y* is

```
written_premium × (days of cover that fall inside year y) / (total days of cover)
```

and exposure works the same way. "Days inside year *y*" is the overlap of two intervals: `[start, end)` and `[1 Jan y, 1 Jan y+1)`.

The overlap of `[a, b)` and `[c, d)` is `max(0, min(b, d) − max(a, c))`.

Because `end_date` is exclusive, there's no +1 anywhere. A policy from 15-Mar-2023 to 15-Mar-2024 has 366 days (29 February 2024 falls inside it).

On the CFO question: in insurance accounts, "premium" with no qualifier almost always means written premium (GWP). An actuary would usually reach for earned. Pick one, and say which in the assumption cell.
</details>

<details><summary><b>Hint 2: Excel layout</b></summary>

On **Data**, add helper columns to the right of the raw data:

| J | K…Q | R |
|---|---|---|
| `term_days` = end − start | earned days in 2019…2025 (put the year number as a header in row 1) | days unearned at 31-Dec-2025 |

One formula in K2 can fill the whole K2:Q36001 block if you anchor correctly: `$B2`/`$C2` lock the date columns, `K$1` locks the year header row.

```
=MAX(0, MIN($C2, DATE(K$1+1,1,1)) - MAX($B2, DATE(K$1,1,1)))
```

Then in **Calcs** you need Σ premium × earned_days / term_days. That calls for a new function:

> **Primer: `SUMPRODUCT`**
> `=SUMPRODUCT(range1, range2)` multiplies the ranges element by element and adds up the results. You can do arithmetic inside it: `=SUMPRODUCT(H2:H100, K2:K100 / J2:J100)` = Σ Hᵢ·Kᵢ/Jᵢ. All the ranges must be the same size. Use absolute rows (`$2:$36001`) so you can copy it across years.

Written premium by year is a plain `SUMIFS` on `start_date` between `DATE(y,1,1)` and `DATE(y+1,1,1)`.
</details>

<details><summary><b>Hint 3: pandas, and debugging a tie-out that doesn't tie</b></summary>

> **Primer: pandas dates**
> - `pd.read_csv(path, parse_dates=["start_date", "end_date"])` reads those columns as real datetimes.
> - Subtracting two date columns gives timedeltas; `.dt.days` turns them into integers.
> - `.dt.year` extracts the year.
> - `series.clip(upper=some_date)` is an element-wise `MIN(value, some_date)`, and `clip(lower=...)` is `MAX`. `.clip(lower=0)` floors numbers at zero.

Skeleton for one year:
```python
year_start, next_year = pd.Timestamp(y, 1, 1), pd.Timestamp(y + 1, 1, 1)
days = (pol["end_date"].clip(upper=next_year) - pol["start_date"].clip(lower=year_start)).dt.days.clip(lower=0)
```

If written ≠ earned + unearned:
- Check your unearned uses the **day after** the valuation date (`Inputs!B5`).
- Check every SUMPRODUCT range runs to row 36001 (the bug Tom found last year).
- Check the 2019 earned premium is roughly half of 2025's. It should be: there are no 2018-written policies in the extract.
</details>
