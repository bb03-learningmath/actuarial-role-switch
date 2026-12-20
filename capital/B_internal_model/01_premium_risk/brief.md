**From:** Sam Adeyemi (Manager, Capital Modelling)
**To:** you
**Cc:** Ruth Calloway (CRO, Larkspur)
**Date:** Mon 2 Mar 2026, 09:10
**Subject:** Larkspur ORSA: internal model, part 1 (premium risk) by Fri

Good news from the reserve risk work: Ruth's committee accepted it, and Larkspur has now asked us to build a small **internal model** for their first ORSA. There are three risks: reserve (done, capital A), premium and cat. We aggregate them, then stress-test the result against the board's risk appetite. The ORSA goes to the board in April. I've asked for you on it because you know the data.

First, **premium risk**: how much worse than plan could next year's claims on the 2026 business be? The plan and the agreed model parameters are in `data/capital_business_plan_2026.csv`.

- Attritional claims, both lines: frequency-severity. Poisson counts, lognormal severities.
- **Parameter uncertainty**: we don't know next year's true claim rate or inflation. Each simulated year gets one frequency multiplier and one severity multiplier, shared by both lines. The parameters are in the file.
- Large TPBI claims: Poisson count, single-parameter Pareto above £250k, capped as per the file.
- **Seed 2026, 10,000 simulations**, as before. The steps are in the starter's docstrings.

Before you paste anything, check that the simulated mean matches the expected cost you've built in Excel. Also run the model once **without** parameter uncertainty and tell me what it adds. The board will ask why our premium risk is bigger than "the law of large numbers" suggests.

Ruth's note on my plan:

> *"How much capital do we need for premium risk? Our plan already has a margin in it, so I hope it's not much."*

Put the number in `Prem_Capital`, pick the basis in the dropdown, and write down what you've measured it against. Ruth will compare it with last year's standard-formula figure, so it has to be defensible.

By **Friday 6 Mar, 17:00**.

Sam

---

### Deliverables
- `starter.py`: `lognormal_params`, `capped_pareto_mean`, `expected_losses`, `simulate_premium_losses`, `summarise`. Running it writes `premium_sims.csv`
- `starter.xlsx` (`Results`): expected losses as formulas, pasted simulation summary, comparisons, capital on your chosen basis, the assumption, and two sentences on parameter uncertainty
- `python check.py capital B 1` clean

### Skills you'll pick up
- Frequency-severity simulation, and the split between attritional and large losses
- Process risk vs parameter risk: which one diversifies with volume
- `rng.poisson`, `rng.lognormal` (and its parameters), `rng.gamma`, `rng.pareto` *(new)*
- Summing a varying number of claims per year with `np.repeat` + `np.bincount` *(new)*
- Unexpected loss vs underwriting loss as a capital measure
