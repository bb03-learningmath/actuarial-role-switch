# P1 hints: read one at a time

<details><summary><b>Hint 1: the triangle, and getting it into Excel</b></summary>

- `claim_valuations.csv` already holds paid **to date** at each 31 December, so it's cumulative. Don't sum incrementals.
- Bring in `loss_date` and `cat_event_id` from `claims.csv` with `merge(..., on="claim_id", how="left", validate="many_to_one")`. `validate` makes pandas raise an error if a claim_id is duplicated in claims, instead of silently multiplying your rows. Check that `len(out) == len(vals)`.
- A blank `cat_event_id` reads in as NaN, so `df[df["cat_event_id"].isna()]` keeps the non-cat claims.
- The age of the 31 Dec in the accident year itself is 12.
- `pivot_table(index=..., columns=..., values="paid_to_date", aggfunc="sum")`, then `.reindex(index=YEARS, columns=AGES)` so the shape is fixed even if a cell is missing.

> **Primer: `DataFrame.to_clipboard()`**
> `tri.to_clipboard(excel=True, index=False, header=False)` copies just the 7×7 block of numbers as tab-separated text. In Excel, click **Recon!B5** and press **Ctrl+V**. NaN pastes as an empty cell, which is what you want. (Leave the labels out: a triangle with both an index name and a column name copies with *two* header rows, and the paste shifts.) Works on Windows with no extra installs.
> For the ultimates/reserves: `cl[["ultimate", "reserve"]].to_clipboard(excel=True, index=False, header=False)`, then paste at **Recon!B16**.
</details>

<details><summary><b>Hint 2: factors and chain ladder as functions</b></summary>

- Volume-weighted factor j: only the accident years that have **both** ages j and j+1. A boolean mask `tri.iloc[:, j+1].notna()` picks them. Apply the same mask to the numerator and the denominator.
- Latest diagonal: `tri.apply(lambda row: row.dropna().iloc[-1], axis=1)`.
- An AY with k observed ages needs the factors from index k−1 onwards: `np.prod(ldfs[k-1:])`. AY2019 (k=7) gets the empty product (1.0). Then multiply by the tail.
- Return a DataFrame with exactly `latest, cdf, ultimate, reserve` as columns.

Matching "to the pound" means **no rounding anywhere** in your pipeline. Excel works in full double precision, and so does pandas. If you're out by pennies, look for a `round()`.
</details>

<details><summary><b>Hint 3: recon formulas and the basis question</b></summary>

- `Recon_Tri_AbsDiff`: `=SUMPRODUCT(ABS(B5:H11-Client_CL!B5:H11))`. In Microsoft 365 this calculates across the whole block, and blank minus blank is 0. Similar for the ultimates against column D.
- `Recon_Res_Diff`: your total minus `Client_Reserve_Total`.
- Why formulas and not a typed 0? Because next quarter someone will paste new data, and the check has to fail by itself if things stop agreeing.

Basis: **total outstanding** = ultimate − paid. That's everything still to pay, including the case reserves the claims handlers have already set. **IBNR** = ultimate − incurred, which is only the part *on top of* case reserves. Look at the size of the two totals in `Client_CL`. Which one is uncertain? Are case reserves certain to be paid exactly as set?
</details>
