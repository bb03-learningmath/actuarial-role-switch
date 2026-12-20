# P2 hints: read one at a time

<details><summary><b>Hint 1: the deterministic part</b></summary>

- **AAL** = Σ annual_rate × mean_loss. No simulation needed: it's the expected value of a compound Poisson sum. In Excel: `SUMPRODUCT(Ev_Rate, Ev_Mean)`.
- **Beta by method of moments.** Work with the damage ratio d = loss / max_loss, which lies in [0, 1].
  - Its mean is m = mean / max and its variance is v = (sd / max)².
  - A Beta(a, b) has mean a/(a+b) and variance m(1−m)/(a+b+1).
  - Solve for a and b. Write c = a + b; then c = m(1−m)/v − 1, a = m·c, b = (1−m)·c.
  - It needs v < m(1−m). Check that every event in the file satisfies this.
</details>

<details><summary><b>Hint 2: one Poisson process, not 48</b></summary>

> **Primer: superposition**
> 48 independent Poisson processes with rates λ₁ … λ₄₈ behave like ONE Poisson process with rate Λ = Σλ, where each occurrence is event k with probability λₖ/Λ. So:
> ```python
> counts = rng.poisson(rate.sum(), n_sims)                          # events per year
> which = rng.choice(len(events), size=counts.sum(), p=rate / rate.sum())
> loss = rng.beta(a[which], b[which]) * max_loss[which]
> year = np.repeat(np.arange(n_sims), counts)
> ```

> **Primer: largest per year**
> `np.bincount(year, weights=loss)` gives the totals (AEP). For the maximum, start from zeros and let numpy update in place:
> ```python
> occ = np.zeros(n_sims)
> np.maximum.at(occ, year, loss)     # occ[year[i]] = max(occ[year[i]], loss[i]) for every i
> ```
> Years with no events keep 0, which is correct.

The model solution draws counts, then `which`, then the beta draws, in that order.
</details>

<details><summary><b>Hint 3: EP table, history and the "one number"</b></summary>

- A 1-in-RP loss has an annual exceedance probability of 1/RP, so it is the **(1 − 1/RP)** percentile: 1-in-200 → 99.5th. In Excel: `PERCENTILE.INC(Sims_Agg, 1-1/A9)`.
- **Return period of a historical loss** = 10,000 / (number of simulated years with a single event at least that big). In Excel: `COUNT(Sims_Occ)/COUNTIF(Sims_Occ,">="&B23)`. Both should be "plausible but not routine".
- **OEP or AEP?** Read the definition in `data/capital_requirement_definition.csv`. What does own funds care about: the biggest event, or everything that happens in the 12 months? When would OEP be the right number? (Think about how a per-event reinsurance treaty works.)
- **Net of what?** The plan already budgets for an average cat year, through the cat load in the premium. Capital covers the excess over the expected cost. Use the AAL from the event set, not the simulated mean, because it's exact.
</details>
