# P3 hints: read one at a time

<details><summary><b>Hint 1: the deterministic part (do this before any random numbers)</b></summary>

1. **Fitted cumulative**: on each AY's latest diagonal, fitted = actual. Step left by dividing by the factor: `fit[i, j] = fit[i, j+1] / f[j]`.
2. **Fitted incrementals**: difference along each row, with the first column unchanged. `to_incremental()` is given.
3. **Residuals**: `(actual incremental − fitted incremental) / sqrt(fitted incremental)`. Use `to_incremental(tri)` for the actuals.
4. **phi** = sum of squared residuals / (N − p). N = 28 observed cells. p = 13: 7 AY levels + 6 development parameters.
5. **Pool**: multiply by `sqrt(N/(N-p))` and drop the two residuals that are exactly 0. AY2019 at 84 and AY2025 at 12 are fitted perfectly, because each is the only cell in its row or column.

Check: there should be 26 values in the pool, and the residuals should look roughly centred on zero. Print them.
</details>

<details><summary><b>Hint 2: one simulation, step by step</b></summary>

> **Primer: reproducible random numbers in numpy**
> ```python
> rng = np.random.default_rng(seed)          # one generator, created once per call
> rng.choice(pool, size=28)                  # 28 draws WITH replacement (the default)
> rng.gamma(shape, scale)                    # mean = shape*scale, variance = shape*scale^2
> ```
> Same seed, same calls in the same order → identical numbers, every time, on every machine. Never use `np.random.seed()` or `np.random.normal()` (the old global generator) in this code.
> For a gamma with mean mu and variance phi×mu: shape = mu/phi, scale = phi.

Inside the loop over simulations:
1. `q = np.zeros((7, 7)); q[observed] = m + r * np.sqrt(m)`, where `observed = tri.notna().to_numpy()`, `m` = the 28 fitted incrementals in the same order, and `r` = 28 draws from the pool.
2. `C = np.cumsum(q, axis=1)` gives the pseudo cumulative triangle. Re-estimate the 6 volume-weighted factors on it, using only the observed rows of each column pair.
3. For each AY i ≥ 1, start from `C[i, n-1-i]` and walk forward: `mu = c * (f_star[j] - 1)`, `c += mu`. Draw a gamma for each mu, and add it to that simulation's total.

10,000 simulations of a 7×7 loop should take a few seconds. If it takes minutes, you're probably using pandas inside the loop. Convert to numpy first.
</details>

<details><summary><b>Hint 3: summary, histogram and "worst case"</b></summary>

> **Primer: percentiles**
> `np.percentile(sims, 99.5)` uses linear interpolation between order statistics. That is exactly Excel's `PERCENTILE.INC`, so the two will agree to the penny.

> **Primer: a presentable histogram**
> ```python
> import matplotlib
> matplotlib.use("Agg")                     # draw to file, no window
> import matplotlib.pyplot as plt
> fig, ax = plt.subplots(figsize=(8, 4.5))
> ax.hist(sims / 1e6, bins=80)
> ax.axvline(value / 1e6, linestyle="--", label="...")
> ax.set_xlabel("Total reserve (GBP m)"); ax.legend(frameon=False)
> fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
> ```

Sense checks before you paste: the mean should be within a percent or so of the chain ladder, and the SD should be in the same ballpark as Mack's SE.

"Worst case": run your code with seed 7 and compare the **maximum** with your seed-2026 run, then compare the 99.5th percentiles. Which would you be comfortable seeing quoted in board minutes? Which matches the definition in `data/capital_requirement_definition.csv`?
</details>
