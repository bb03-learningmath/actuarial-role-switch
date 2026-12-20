# P2 hints: read one at a time

<details><summary><b>Hint 1: holdout exposure and losses</b></summary>

A 2025-written policy that runs from Sep-2025 to Sep-2026 earns only its Jan-Sep 2026 days in the holdout. Exposure is the overlap of `[start_date, end_date)` with `[1-Jan-2026, 1-Jan-2027)`:

```python
a, b = pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-01")
days = (hp.end_date.clip(upper=b) - hp.start_date.clip(lower=a)).dt.days.clip(lower=0)
```

Cap each **claim** first, then sum by policy: `hc.incurred.clip(upper=LARGE_CAP)`, then `groupby("policy_id")`. If you cap the policy total instead, a policy with two claims is capped twice as hard.

`score()`: `df["age_band"].map(official["AGE_BAND"])` gives a column of relativities. Multiply the six together. The base rate isn't needed because everything gets normalised.
</details>

<details><summary><b>Hint 2: equal-exposure buckets, and the plots</b></summary>

```python
d = df.assign(k=sort_key).sort_values(["k", "policy_id"], kind="mergesort")
share = d.exposure.cumsum() / d.exposure.sum()
d["bucket"] = np.ceil(share * n).clip(1, n).astype(int)
```

Then `groupby("bucket")` and, for each value column, compute (bucket sum / bucket exposure) divided by (overall sum / overall exposure). 1.00 means the average risk.

> **Primer: matplotlib in five lines**
> ```python
> import matplotlib.pyplot as plt
> fig, ax = plt.subplots(figsize=(7, 4.5))
> ax.plot(t.index, t.capped_loss, "o-", label="Actual")
> ax.plot(t.index, t.pred_new_loss, "s--", label="New plan")
> ax.set_xlabel("..."); ax.set_ylabel("..."); ax.set_title("..."); ax.legend()
> fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
> ```
> - `fig, ax`: build on the axes object `ax`, not on `plt` directly. That scales up once you have more than one chart.
> - Second y-axis (exposure bars behind A/E): `ax2 = ax.twinx(); ax2.bar(x, exposure, color="lightgrey")`.
> - `matplotlib.use("Agg")` at the top writes files without opening a window, which is why it's in the starter.
> - A chart for a client has a title, axis labels with units, a reference line at 1.0 (`ax.axhline(1)`), and no default chart-junk.
</details>

<details><summary><b>Hint 3: reading the results, and the scope question</b></summary>

- **Lift:** does actual rise steadily from Q1 to Q5, and does the predicted line span about the same range? A predicted line much steeper than actual means the plan over-segments, which shows up as dislocation in week 5.
- **Double lift:** in the buckets where the new plan charges *more* than the current one (Q5), is actual high too? A flat current-plan line with a steep actual line means the current plan is missing risk.
- **A/E by factor:** a level far from 1.00 with lots of exposure is a finding. A level far from 1.00 with 40 claims is noise until shown otherwise. Count the claims before you write anything. The 17-24 result will matter in week 6.
- **Scope:** the 2025-written policies were in training, but their **2026 claims** weren't. What matters for a plan going live in mid-2027 is that the test is out-of-*time*. Restricting to new business halves the claims: how much noise does that add? Neither answer is wrong. The reasoning is what's graded.
- **Maturity:** these are 12-month values. TPBI develops much more than OD after 12 months. Which factors does that bias? (Think about which factor moves the OD share of cost.)
</details>
