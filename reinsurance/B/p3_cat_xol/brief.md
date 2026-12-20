**From:** Hannah Okafor
**To:** you
**Cc:** Daniel Reyes
**Date:** Monday 16 March 2026, 09:10
**Subject:** Corvane cat cover: occurrence or aggregate? Thu 12:00

Hi,

Thanks for Friday's note. Martin read the gap explanation twice and said it was the first time someone had explained
a burning cost to him properly.

Next, the gap in today's programme that nobody talks about: **Corvane buys no catastrophe cover.** The per-risk XoL
doesn't help in a flood or a hailstorm. Those are hundreds of own-damage claims of £3k each, and no single claim gets
near £1m. So far the worst event cost about £1.6m (Storm Eunice, 2022). Halden Re's modelling team has sent a
**stochastic event set** (`cat_event_set.csv`): 2,000 possible events, each with an annual rate and a loss to
Corvane's whole portfolio.

Halden has quoted two cat covers (see the quote):
- **Occurrence:** 8m xs 3m each and every event, 1 reinstatement @ 100%, £300k
- **Aggregate:** 10m xs 6m on the year's total cat losses, no reinstatement, £220k

Please:
1. **Python:** simulate 100,000 years of cat events from the event set and work out, for each year, the gross loss,
   the largest event, and what each cover pays.
2. **Excel:** the **OEP** curve straight from the event set (no simulation needed: you'll see why), and a
   **return-period table** (2 to 250 years) with gross OEP/AEP and Corvane's net cat loss with no cover, with the
   occurrence cover and with the aggregate cover. Tie the simulated OEP back to the event-set OEP.
3. A short reply: what each cover does at the return periods the board cares about, when the aggregate beats the
   occurrence and the other way round, and what each costs per £1 of expected recovery.

The judgement call: the quote says the cat retention is "each and every event" but is **silent on whether the
quota share inures**. Does £3m mean £3m of the event, or £3m of Corvane's 80%? Pick a basis, state it
(Excel `Inputs!B3` and `starter.py`), and tell me what the other reading would change.

**Thursday 12:00.**

Hannah

---
**Files:** `starter.py`, `starter.xlsx`, `reply.md`. Data: `cat_event_set.csv`, `reinsurer_quote_2027.md`.

**Skills:** event sets (ELT) and Poisson occurrence · OEP vs AEP, exceedance probability, return periods ·
occurrence vs aggregate XoL · common account vs net retained basis · quantiles from a simulation ·
COUNTIF/INDEX (or XLOOKUP) on a sorted curve · simulation-vs-analytic tie-out
