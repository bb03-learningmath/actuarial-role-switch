**From:** Hannah Okafor
**To:** you
**Cc:** Daniel Reyes
**Date:** Thursday 19 March 2026, 16:40
**Subject:** Corvane: four structures on one chart, by Mon 17:00

Hi,

Great work on the cat cover. Now let's put it all together. Martin has to choose a structure for 2027, and his
board pack goes out next Wednesday. We compare **four structures**, all with the 20% QS unchanged:

| Structure | Per-risk XoL | Cat XoL |
|---|---|---|
| **QS only** | none | none |
| **Current** | 2m xs 1m (£1.35m) + 5m xs 3m (£0.45m) | none |
| **X** | 7m xs 1m, 2 @ 100% (£1.6m) | occurrence 8m xs 3m, 1 @ 100% (£0.3m) |
| **Y** | 5m xs 3m, 1 free (£0.45m) | aggregate 10m xs 6m (£0.22m) |

For each structure I want Corvane's **net result** (after the QS, all XoL premiums, reinstatement premiums and
recoveries) over **100,000 simulated years**, and from it:
- **ceded margin**: XoL premiums + reinstatement premiums − expected recoveries, i.e. what the reinsurance costs
  on average. Halden's profit, broadly.
- **volatility** of the net result
- the expected net result, the 1-in-200 result, and the probability of a loss-making year

Then the classic chart: **ceded margin (x) against volatility (y)**, one point per structure. That's the
"efficient frontier": a structure is worth looking at only if nothing else is both cheaper and less volatile.
Matplotlib in Python, and a native Excel scatter chart in the summary workbook, because Martin's team will want to
play with it.

Use our standard bases (in the starter): Pareto 2.22 above £450k at 8.66 losses a year; the cat event set; and the
QS inures to the cat cover (Halden confirmed it on Tuesday). Attritional losses are fixed at plan: we're comparing
reinsurance, not modelling the whole book.

The judgement call is **what "volatility" means** to Corvane. Standard deviation is the textbook answer. The board
talks about "a really bad year". Choose a measure for the y-axis (`Inputs!B3`), state why, and tell me whether the
choice changes the ranking.

**Monday 17:00.**

Hannah

---
**Files:** `starter.py`, `starter.xlsx`, `reply.md`. Data: `reinsurer_quote_2027.md/.json`, `plan_2026_assumptions.csv`,
`cat_event_set.csv`.

**Skills:** net result model · *new:* common random numbers (one set of simulated years for every structure) ·
reinstatement premium on simulated years · ceded margin vs volatility, std vs tail measure (1-in-200) ·
efficient frontier and dominance · *new:* Excel scatter chart · matplotlib annotation
