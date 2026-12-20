**From:** Ruth Calloway (CRO, Larkspur Motor)
**To:** Sam Adeyemi; you
**Date:** Mon 16 Feb 2026, 07:52
**Subject:** Reserve risk capital: one exhibit, please, by Thursday

Sam, team,

Thank you for the distribution. Now I need it turned into **capital**, on one exhibit I can take to the Risk Committee pre-meet on Friday.

Our definition (it's in `data/capital_requirement_definition.csv`, and the regulator's is the same in substance): *hold enough own funds that there's no more than a 1-in-200 chance of running out over the next 12 months*. For reserve risk on its own, I'm happy with the simple version: **99.5th percentile of reserves minus the best estimate**. The best estimate is what's on our balance sheet: the reserving team's chain ladder.

What I'd like to see:

1. **Capital, and how it compares with own funds**, using the balance sheet in the `Inputs` sheet. Show the share of own funds it uses and what's left after a 1-in-200 shock.
2. **A tail switch.** Kenji's tail is provisional (1.030; the study lands in March). I want Low (1.000), Base (1.030) and High (1.060) at the flick of a dropdown, and a small table with all three side by side. A higher tail is also a higher best estimate, so please make own funds move with it. They're on the booked 1.030 basis today.
3. **How bad would the tail have to be** before reserve risk used half our own funds? I'd rather know that number than guess at it.

The simulations you sent are without the tail, and I gather the tail applies to ultimates. Sam can explain the mechanics.

One thing I can't resolve myself. I've read that the bootstrap measures something different from the regulator's 12 months. I need a clear statement of what we've assumed about that, and whether it makes the number too high or too low.

Thursday **19 Feb, 17:00** please.

Ruth

---

### Deliverables
- `starter.xlsx`: build `Calcs` as you like; fill the yellow `Exhibit` cells (live figures, sensitivity table, check cell, Goal Seek result, assumption). Save with the switch on **Base**.
- `python check.py capital A 4` clean

### Skills you'll pick up
- From a reserve distribution to a capital requirement; adjusting own funds for a change in the best estimate
- A scenario switch driving a whole exhibit, plus a side-by-side sensitivity table that ties back to it
- **Goal Seek** *(new; primer in hints)*; optionally `LET` *(new)*
- `PERCENTILE.INC` over a 10,000-row range
- One-year vs ultimate view of reserve risk
