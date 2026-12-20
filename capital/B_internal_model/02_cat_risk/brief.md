**From:** Sam Adeyemi (Manager, Capital Modelling)
**To:** you
**Date:** Mon 9 Mar 2026, 08:50
**Subject:** Larkspur ORSA part 2: cat risk

Premium risk looks good. Next is **catastrophe risk**.

Larkspur licenses an event set from a cat modelling vendor: 48 modelled UK weather events (flood, hail, windstorm, freeze), each with an annual rate, a mean loss, an SD and a maximum loss for Larkspur's motor book. It's in `data/capital_cat_event_set.csv`.

- Simulate **10,000 years, seed 2026**. In each year, each event happens a Poisson number of times. When an event happens, its loss is uncertain (secondary uncertainty): use a beta distribution on [0, max loss] with the event's mean and SD.
- I need the **AAL** and the exceedance curves at 1-in-5 to 1-in-250: **OEP**, the largest single event in the year, and **AEP**, the year's total. Paste the simulations into the workbook and build the table with formulas, so the reserving team can see where each number comes from.
- Two sense checks:
  1. **The pricing team's cat load.** It's 3% of premium. Does the event set agree?
  2. **The two cat events in the claims data** (the 2021 hail and the 2024 flood). How rare does the event set think each was? If the model calls the 2024 flood a 1-in-500, nobody at Larkspur will believe a word of it.

Ruth, on the call this morning:

> *"Just give me the 1-in-200 cat loss. One number."*

There are two candidates. Pick the one that belongs in a one-year capital requirement, say why in `Assumption_Cat`, and net off what's already in the plan.

By **Friday 13 Mar, 17:00**.

Sam

---

### Deliverables
- `starter.py`: `beta_params`, `aal`, `simulate_cat`, `ep_table`. Running it writes `cat_sims.csv`
- `starter.xlsx`: the pasted `Sims`, then on `EP` the AAL, the exceedance table, the cat capital on your basis, the return periods of the two historical events, the assumption, and a comment on the cat load
- `python check.py capital B 2` clean

### Skills you'll pick up
- Event loss tables, AAL, OEP vs AEP, return periods
- Secondary uncertainty with a beta distribution: method of moments *(new)*
- Simulating a compound Poisson process from an event set; `rng.choice(p=...)`, `rng.beta`, `np.maximum.at` *(new)*
- Back-testing a model against history
