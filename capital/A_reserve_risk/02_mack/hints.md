# P2 hints: read one at a time

<details><summary><b>Hint 1: the shape of the calculation</b></summary>

Mack (1993) gives a mean squared error for each AY's reserve with two parts:

- **process error**: the future payments are random even if we knew the true factors (the `1/C_hat[i,j]` term);
- **parameter (estimation) error**: the factors themselves are estimated from a handful of link ratios (the `1/S[j]` term).

`sigma2[j]` measures how much the individual link ratios scatter around the volume-weighted factor, weighted by the size of the AY. With 7 AYs you have 6 link ratios for 12–24, 5 for 24–36, and so on, down to 1 for 72–84. That's why the last one needs extrapolating.

> **Primer: numpy instead of loops**
> `C = tri.to_numpy(dtype=float)` gives a 7×7 array with `nan` in the future cells.
> `C[:k, j]` = the first k rows of column j. For period j, `k = n - 1 - j` rows have both ages.
> `np.nansum(x)` sums while ignoring NaN. `np.sum(a * b)` multiplies element by element and sums.
> `np.arange(n - 1 - i, n - 1)` gives AY i's future periods as an index array, so `s2[js] / f[js]**2` is one line.
</details>

<details><summary><b>Hint 2: C_hat and S</b></summary>

- **C_hat**: copy the triangle and fill each future cell with the previous cell × f[j], column by column, left to right. On the latest diagonal C_hat = actual.
- **S[j]**: the sum of column j over the AYs that also have column j+1. It's the same denominator as the volume-weighted factor.
- **U[i]**: C_hat in the last column (no tail).
- For AY i, the future periods run from j = n−1−i (its current age) up to n−2. AY2019 has none, so its SE is 0. AY2020 has one.

Sanity check: the SEs should rise sharply for recent years, and AY2025's should be the biggest.
</details>

<details><summary><b>Hint 3: the total, the CV and the two sentences</b></summary>

- Total: start from `sum(mse)`, then for every pair i < k add `2 * U[i] * U[k] * sum_j s2[j]/f[j]**2/S[j]`, with j running over the **older** year i's future periods. Every year is projected with the same estimated factors, so their errors are positively correlated. That's why the total is bigger than `SQRT(SUMSQ(...))`.
- CV: dividing by the ultimate makes AY2020 look almost certain however uncertain its (small) reserve is. Which denominator says something about the money we haven't paid yet?
- Two sentences: (1) what the SE measures, in terms of *estimation* and *randomness*, under the chain-ladder assumptions; (2) what sits outside the triangle and therefore outside the SE. Don't explain the formula. Explain what the number means.
</details>
