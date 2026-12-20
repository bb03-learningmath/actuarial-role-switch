# P3 rubric: SCR!B7 (other risks) and SCR!B9 (why the methods differ)

Score each line 0–2. 8+ out of 10 is ready for Ruth.

| # | Criterion | 2 = | 0 = |
|---|---|---|---|
| 1 | **Numbers** | Quotes both diversified figures and both benefits (£ and %), consistent with the workbook | No numbers |
| 2 | **Normality** | Says var-covar is exact only for normal / elliptical risks and links that to the skew of premium and especially cat | "Different method" |
| 3 | **What R acts on** | Notes that the copula correlation acts on normal scores (ranks), so the realised loss correlation differs from R | Missing |
| 4 | **Tail dependence** | Says a Gaussian copula has no tail dependence, so both methods may understate the total if extremes cluster, and names a test (t-copula, stress scenario) | Missing, or claims the copula is "more accurate" without qualification |
| 5 | **Other risks** | Chooses a treatment, gives the £ effect of the alternative, and doesn't claim a diversification credit it can't evidence | Silent, or adds a credit with no source |

The review also covers the build: `MMULT` in the cell (no pasted √c′Rc), the `VC_Independent` bound, Cholesky the right way round, and the realised correlations checked against R.
