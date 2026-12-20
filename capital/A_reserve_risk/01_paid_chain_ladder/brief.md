**From:** Sam Adeyemi (Manager, Capital Modelling)
**To:** you
**Cc:** Kenji Watanabe (Larkspur Reserving)
**Date:** Mon 2 Feb 2026, 08:40
**Subject:** Larkspur reserve risk: step 1, rebuild the paid chain ladder by Wed

Morning,

Larkspur's CRO, Ruth Calloway, has asked us for an independent view of **reserve risk** for the ORSA that goes to the board in March. Over the next three weeks we'll take their reserves from a single number to a distribution, and from there to a capital figure.

Everything later depends on this first step. Kenji's team gave us their **Q4 paid chain ladder** (sheet `Client_CL` in `starter.xlsx`: ex-cat, volume-weighted all-year factors, provisional tail of 1.030). We can't bootstrap a spreadsheet, so I need the same calculation in **Python**, and it has to **match their Excel to the pound**. If we're even £50 out on any year, Ruth's first question will be "whose numbers are these?", and we'll lose the room before we've started.

What I need:

1. **pandas**: build the cumulative paid triangle from `data/claim_valuations.csv` + `data/claims.csv`, using the same basis as Kenji (cat claims excluded, AY × 12…84 months). Then the volume-weighted factors and a `chain_ladder()` that takes a tail.
2. **Recon**: paste your triangle, ultimates and reserves into the `Recon` sheet. Build formula checks that prove that every cell, every ultimate and the total agree with `Client_CL` to under £1.
3. **One number for me.** Ruth asked on Friday: *"What's the reserve we're holding capital against?"* I didn't have a clean answer. Put the figure in the `Answer` sheet, choose the basis from the dropdown, and tell me in a sentence or two why that's the right basis. Kenji's sheet shows both totals.

Don't edit `Client_CL`. It's their file, and the whole point is that we reproduce it.

Need it by **Wednesday 4 Feb, 17:00**.

Sam

---

### Deliverables
- `starter.py`: `load_paid_valuations`, `build_paid_triangle`, `ata_factors`, `chain_ladder`
- `starter.xlsx`: `Recon` sheet filled in with live difference checks; `Answer` sheet with basis, number and assumption
- `python check.py capital A 1` clean

### Skills you'll pick up
- Building a paid development triangle with `merge` + `pivot_table`, and keeping future cells as NaN
- Volume-weighted factors and a chain ladder with a tail, written as reusable functions
- Reconciling code to a client spreadsheet to the pound; `DataFrame.to_clipboard()` *(new)*
- Formula-based reconciliation checks with `SUMPRODUCT(ABS(...))`
- Total outstanding vs IBNR, and why the difference matters for capital
