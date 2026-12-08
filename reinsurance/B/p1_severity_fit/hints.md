# Problem 1: hints

Take one at a time. Try for 20 minutes before opening the next.

## Hint 1: what are you fitting, and to which losses?
- **Threshold.** The broker listed occurrences with incurred **≥ £250k in nominal money** at valuation. A 2019Q1 loss
  of £240k was never listed, yet in 2026Q3 money it would be worth far more than £250k. So above which **as-if** amount
  can you be sure every accident year is complete? (You computed this number in reinsurance/A problem 1.) Below it,
  the early years are missing losses, and the fit is biased towards too heavy a tail. Why too heavy?
- **The models are conditional on X > u.** The Pareto with scale `u` describes X given X > u. The lognormal here is
  fitted to the *excess* Y = X − u, so it describes the same thing. That makes the log-likelihoods comparable.
- **Choosing.** AIC is one input. The QQ plots show *where* each curve fails: the body or the tail. The layer sits
  at £1.25m+ gross, so which part of the curve matters most? How many data points are there up there?

## Hint 2: method (and two new tools)
**scipy primer.** `scipy.stats` has an object per distribution with the same methods:
`.fit(data, ...)` (maximum likelihood), `.pdf`/`.logpdf`, `.cdf`, `.sf` (= 1 − cdf, survival), `.ppf` (inverse cdf,
the quantile). Shape parameters come first, then `loc` and `scale`. To fix a parameter, pass `floc=` or `fscale=`.
```python
from scipy import stats
alpha, loc, scale = stats.pareto.fit(y, floc=0, fscale=u)    # P(X > x) = (u/x)^alpha
s, loc, scale = stats.lognorm.fit(y - u, floc=0)              # sigma = s, mu = log(scale)
stats.lognorm.sf(2e6 - u, s, scale=np.exp(mu))                # P(X > 2m)
```
Without `floc=0` scipy fits an extra location shift and you get nonsense (or a warning).

**matplotlib primer.** One chart = one figure with one axis:
```python
import matplotlib
matplotlib.use("Agg")                # write files without a screen
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(5, 5))
ax.scatter(theoretical, observed)   # QQ: model quantiles on x, sorted data on y
ax.plot([lo, hi], [lo, hi])         # the y = x line
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("..."); ax.set_ylabel("..."); ax.set_title("...")
fig.savefig(path, dpi=110); plt.close(fig)
```
To see a chart on screen while you work, use `plt.show()` instead of `savefig`. Leave the `Agg` line out for that.

**Steps.**
1. `y = sorted losses above u`, `p_i = (i − 0.5)/n`.
2. Pareto quantile: `u * (1 − p)^(−1/alpha)`. Lognormal quantile: `u + stats.lognorm.ppf(p, sigma, scale=exp(mu))`.
3. Mean excess: for each d, the average of `x − d` over x > d. For a Pareto it is the straight line `d/(alpha − 1)`.
   For a lognormal it bends (concave). Read the empirical plot only where there are 5+ points above d.

## Hint 3: nearly the code
```python
def fit_pareto(x, u):
    y = np.asarray(x, float); y = y[y > u]
    return stats.pareto.fit(y, floc=0, fscale=u)[0]          # check: len(y) / np.log(y / u).sum()

def fit_lognormal(x, u):
    y = np.asarray(x, float); y = y[y > u] - u
    s, _, scale = stats.lognorm.fit(y, floc=0)
    return np.log(scale), s

def mean_excess(x, thresholds):
    x = np.asarray(x, float)
    return np.array([(x[x > d] - d).mean() if (x > d).any() else np.nan for d in thresholds])
```
A threshold just above the completeness point (round it up a little, so the losses right at the cut are complete)
keeps about 40 losses. Try two or three thresholds and watch how alpha and sigma move. That movement is part of your answer.
