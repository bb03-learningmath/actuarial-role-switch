# Problem 3: what the reviewer looks for

1. **OEP from the event set.** Cumulative rate with the largest event first, EP = 1 − exp(−cum rate). Using
   EP = cum rate (no exponential) is a Major: it is close for rare events, but wrong at 1-in-2 to 1-in-5, and it shows
   they don't know where the formula comes from. Sorting smallest first is a Blocker.
2. **Occurrence vs aggregate mechanics.** Occurrence: layer per event → sum → AAL (16m). Aggregate: sum the covered
   losses → one layer. Applying the aggregate layer per event, or capping the occurrence per event at the AAL, is a
   Blocker. The checker tests both on a 6-year example.
3. **Basis.** NET (QS inures) is the model answer: consistent with the per-risk wording, and Corvane pays all the
   premium. GROSS is defensible if they spot the common-account consequence (the QS reinsurer gets 20% of the
   recoveries, so should it pay 20% of the premium?). Graded on reasoning. If the Python BASIS and the Excel switch
   disagree, that's a Major.
4. **Reading the RP table** (NET basis, 100,000 years). Net cat AEP with no cover: about £2.5m (1-in-10), £5.6m
   (1-in-50), £11.8m (1-in-200). With the occurrence cover: about £2.5m / £4.2m / £6.1m. With the aggregate: about
   £2.5m / £5.6m / £6.0m. Key insights:
   - the **aggregate** does nothing until the year's covered cat total passes £6m. That is about a 1-in-60 year, so it is
     tail-only protection.
   - the **occurrence** starts earlier (an event above £3.75m gross, about 1-in-28 for at least one) but does
     nothing for a year of several mid-sized events.
   - both bring the 1-in-200 net down from about £12m to about £6m.
5. **Tie-out.** Simulated vs event-set OEP within 1–2% to 1-in-50. At 1-in-100 it is noisier (about 5%), because
   only about 1,000 of the 100,000 years are beyond that point and the curve is steep. Good answers say this, not
   "the simulation is wrong".
6. **Pricing.** Premium / expected recovery is about 3.0× (occurrence) and 3.3× (aggregate). That is normal for
   remote cat layers: the reinsurer charges for capital, not for expected loss. [Stretch] compares this with
   Layer 1 (about 2.5× at £1.35m against £0.54m) and asks which is better value *per unit of tail risk removed*.
   That question is problem 4.
7. **[Stretch]** The event-set occurrence EL (about £97.8k) ignores the AAL. The simulated EL with the AAL is about the
   same, because two £8m+ recoveries in one year almost never happen. Says so.
