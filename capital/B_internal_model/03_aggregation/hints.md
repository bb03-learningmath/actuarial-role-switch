# P3 hints: read one at a time

<details><summary><b>Hint 1: variance-covariance in Excel</b></summary>

> **Primer: MMULT and array maths**
> `MMULT(A, B)` multiplies matrices: rows of A by columns of B. Here `Corr` is 3×3 and `Caps` is the 3×1 column of stand-alone capitals, so `MMULT(Corr, Caps)` is 3×1.
> Then `MMULT(Corr, Caps) * Caps` multiplies element by element, and `SUMPRODUCT(...)` adds it up, which gives c′Rc. Wrap it in `SQRT`.
> In Microsoft 365 you can type the formula normally and press Enter, with no Ctrl+Shift+Enter. To see the intermediate step, type `=MMULT(Corr,Caps)` in an empty cell: it "spills" into three cells.

Sanity bounds: diversified capital lies between √(Σc²) (all correlations 0) and Σc (all 1). Build `VC_Independent` and check that your answer falls between the two.
</details>

<details><summary><b>Hint 2: the copula, step by step</b></summary>

> **Primer: correlated normals with Cholesky**
> If L is lower-triangular with L·Lᵀ = R, and z is a row of independent N(0,1) draws, then z·Lᵀ has correlation matrix R.
> ```python
> L = np.linalg.cholesky(R)                        # R = L @ L.T
> z = rng.standard_normal((n_sims, 3)) @ L.T       # rows of correlated normals
> ```
> `@` is matrix multiplication in numpy. Check with `np.corrcoef(z, rowvar=False)`; it should be close to R.

> **Primer: from normals to losses**
> ```python
> from scipy.stats import norm
> u = norm.cdf(z)                                   # each column uniform on (0,1), still "correlated"
> reserve = np.quantile(marg["reserve"], u[:, 0])   # read the reserve loss at that rank
> ```
> `np.quantile` with the default linear method is the inverse of the empirical CDF, i.e. Excel's PERCENTILE.INC.

Each column of your output should reproduce its stand-alone distribution: the 99.5th percentile of `joint["cat"]` ≈ £1.30m. Only the *joint* behaviour is new.
</details>

<details><summary><b>Hint 3: why they differ, and what to do with other risks</b></summary>

Questions to write your paragraph from:
- When is √(c′Rc) exactly right? (Think: if every risk were normal, the 1-in-200 would be mean + 2.58σ, and σ's combine through R.) Is cat normal? Plot a histogram of each column of `official_marginals.csv`.
- The copula's R acts on the **normal scores**. What correlation do the *losses* end up with? Compare `joint[RISKS].corr()` with R.
- Does a Gaussian copula make extreme years cluster? (Search for "tail dependence".) If bad reserve and bad premium years tend to come together in a crisis, which way does that push *both* answers?
- Which way does the gap go here, and by how much?

**Other risks:** adding them on top assumes they're perfectly correlated with insurance risk. Treating them as independent gives the lowest answer. Which can you defend with evidence you actually have? The checker accepts either if the arithmetic matches.
</details>
