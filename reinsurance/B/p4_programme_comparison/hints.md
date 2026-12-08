# Problem 4: hints

## Hint 1: one world, four contracts
- Simulate the years **once** and run every structure on the *same* years. This is "common random numbers". If X and
  Y were run on different random years, part of the difference between them would be simulation noise. On the same
  years the noise mostly cancels, and the comparison is much sharper than either number alone.
- Everything except large and cat losses is fixed. So the volatility comes from (a) large losses that stay with
  Corvane, (b) cat losses that stay with Corvane, and (c) reinstatement premiums, which are paid exactly when things go
  wrong.
- **Ceded margin** is a cost on average. **Volatility** is what you buy with it. The chart shows the price of stability.
  For the volatility measure: does the board lose sleep over a year that is *better* than plan? What does standard
  deviation do with those years?

## Hint 2: method
1. `simulate_portfolio`: your problem 2 (large losses) and problem 3 (cat events) code, in one function, using the one
   `rng` it is given.
2. `xol_cover`: layer per loss → `np.bincount` by year → cap at the AAL. Reinstatement premium for reinstatement j at rate r:
   `r × deposit × clip(min(annual, j×limit) − (j−1)×limit, 0, limit) / limit`. Same idea as reinsurance/A problem 3,
   with no time adjustment and simulated years instead of real ones.
3. `net_results`: start from the fixed part (premium kept, QS commission, expenses, attritional), subtract 80% of
   large and cat, then for each cover add recoveries and subtract deposit + reinstatement premium.
4. `metrics`: means for premium, recoveries, margin and net result; `np.quantile(net, 0.005)` for the 1-in-200 result;
   shortfall = mean − that.

**Excel scatter chart (365).** Select D2:D5, hold Ctrl and select K2:K5, then Insert > Charts > Scatter. To label
the points: click the series, then the **+** button > Data Labels > More Options > Label Contains: *Value From
Cells* = A2:A5, and untick Y Value. Add axis titles (+ > Axis Titles). Change `VolMeasure` and the chart should
redraw. If it doesn't, column K isn't driven by the switch.

**matplotlib labels.** `ax.annotate(name, (x, y), textcoords="offset points", xytext=(8, 6))` for each point.

## Hint 3: nearly the code
```python
fixed = gep*(1-qs) + gep*qs*comm - gep*er - gep*alr*(1-qs)
retained = np.bincount(sim["large_year"], (1-qs)*sim["large"], n) + np.bincount(sim["cat_year"], (1-qs)*sim["cat"], n)
for ret, lim, reinst, dep in structure["per_risk"]:
    r, rip = xol_cover(sim["large_year"], (1-qs)*sim["large"], n, ret, lim, reinst, dep)
    rec += r; prem += dep + rip
# cat: "occurrence" -> xol_cover on (1-qs)*sim["cat"]; "aggregate" -> one layer on the yearly total, no rip
net_result = fixed - retained + rec - prem
```
Excel: `J2 =IF(C2=0,"",D2/C2)`, `K2 =IF(VolMeasure="STD",F2,H2)`, `L2 =$K$2-K2`, `M2 =IF(L2<=0,"",D2/(L2/1000000))`.
A structure is dominated if another one has a lower (or equal) margin *and* lower volatility.
