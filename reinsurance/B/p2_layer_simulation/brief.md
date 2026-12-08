**From:** Hannah Okafor
**To:** you
**Cc:** Daniel Reyes
**Date:** Wednesday 11 March 2026, 14:05
**Subject:** Re: Corvane severity curve. Now simulate Layer 1, by Fri 10:00

Thanks, that's a good piece of work. We'll go with the **Pareto above £450k, alpha 2.22** as our base curve (it's
in the starter, so you don't need your own numbers).

Next, the **frequency-severity simulation** for Layer 1 (2m xs 1m, QS inures, 2 reinstatements, so AAL £6m):

1. **Frequency.** The expected number of losses above £450k (as-if) in 2026: losses per vehicle-year from the
   history × 2026 plan vehicle-years. Poisson.
2. **Simulate 100,000 years** with numpy. In each year, draw the number of losses, draw a Pareto severity for each,
   take 80% (QS), put it through the layer, sum by year, cap at the AAL.
3. Give me the **expected annual loss to the layer, the standard deviation, the probability that the layer is hit
   at all in a year**, and the 1-in-100 year.
4. **Compare with January's burning cost** (expected loss £1.02m) and **explain the gap**. Martin will see two
   numbers for the same layer from the same team, so the explanation has to be clear and honest. Don't just
   say "the simulation is better".

The judgement call: look at the count of losses above £450k by accident year. **2025** looks quiet. Is it a good
year, or is it just not reported yet? Decide whether 2025 belongs in the frequency, state it in `starter.py`
(`EXCLUDE_2025`), and give me one line on why.

Seed the generator (`SEED = 2026`) so we can reproduce your numbers. **Friday 10:00.**

Hannah

---
**Files:** `starter.py` (TODO functions), `reply.md`.

**Skills:** Poisson frequency on exposure · *new:* `numpy.random.default_rng`, vectorised Monte Carlo
(`poisson`, `random`, `np.repeat`, `np.bincount`) · inverse-transform sampling (Pareto) · AAL in a simulation ·
simulation standard error · reconciling a simulation to a burning cost
