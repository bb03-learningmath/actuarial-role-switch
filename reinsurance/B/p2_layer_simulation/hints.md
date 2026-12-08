# Problem 2: hints

## Hint 1: what is being simulated?
One simulated year is one possible 2026: a random number of large losses, each with a random size. The layer sees
each loss separately (per risk), but the AAL works on the **year's total**. So you need per-loss amounts *and* a way
to add them up by year.
- **Frequency on exposure.** Count losses above £450k by accident year, then divide by vehicle-years for the
  same years. Is the 2025 count low compared with the others? How long do large bodily-injury claims take to be
  reported? (Look at `report_date − loss_date` in the listing.) If 2025 is incomplete, including it biases λ down.
- **Severity.** Inverse transform: if U is uniform, then `u · U^(−1/α)` has P(X > x) = (u/x)^α. Check it yourself.
- **The gap with the burning cost** has several causes. Think about: what the burning cost includes that the
  severity fit doesn't (development), how many layer losses it rests on (and one of them is huge), and what problem
  1 said about the Pareto tail versus the data.

## Hint 2: method (and a new tool)
**numpy random primer.** Make one generator and pass it around:
```python
rng = np.random.default_rng(2026)   # same seed -> same numbers, every time
rng.poisson(8.7, size=5)            # e.g. [ 9  7 11  8  6]
rng.random(3)                       # uniform on [0, 1)
```
Don't call `np.random.seed` or the old `np.random.poisson`: they use a hidden global generator.
`rng.pareto(a)` is a trap. It draws the *Lomax* distribution (Pareto shifted to start at 0), so `u * rng.pareto(a)` is
wrong and `u * (1 + rng.pareto(a))` is right.

**Vectorising.** 100,000 years with a Python loop takes minutes. With arrays it takes a fraction of a second:
```python
counts = rng.poisson(lam, n_years)               # losses in each year
year = np.repeat(np.arange(n_years), counts)     # [0, 0, 0, 1, 1, 3, ...] one label per loss
x = ...                                          # counts.sum() severities
annual = np.bincount(year, weights=layer_loss, minlength=n_years)   # sum by year
```
**Simulation error.** The standard error of the mean is std/√N. Quote the mean to a precision that fits it.

**Sanity check.** For a Pareto, `P(attach)` has a closed form: the number of losses above £1.25m gross is Poisson
with mean λ(u/1.25m)^α, so P(at least one) = 1 − exp(−λ(u/1.25m)^α). Your simulation should agree to about 0.3%.

## Hint 3: nearly the code
```python
counts = rng.poisson(lam, n_years)
x = u * (1.0 - rng.random(counts.sum())) ** (-1.0 / alpha)
year = np.repeat(np.arange(n_years), counts)
per_loss = np.minimum(limit, np.maximum(0.0, (1 - qs) * x - retention))
annual = np.minimum(np.bincount(year, weights=per_loss, minlength=n_years), aal)
```
For the gap: the burning cost table in reinsurance/A problem 4 shows the developed and undeveloped layer losses by
year. Work out how much of the £5.6m capped total comes from LDFs and how much from the single 2023 loss.
