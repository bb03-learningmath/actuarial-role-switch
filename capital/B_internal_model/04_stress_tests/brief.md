**From:** Sam Adeyemi (Manager, Capital Modelling)
**To:** you
**Cc:** Ruth Calloway (CRO, Larkspur)
**Date:** Mon 23 Mar 2026, 08:40
**Subject:** Larkspur ORSA part 4: stress tests and a reverse stress test

The ORSA needs to show how the balance sheet holds up under named scenarios, and what it would take to break the board's risk appetite. The appetite (`data/capital_risk_appetite.csv`) says:

> *"The solvency ratio should remain above 150% after a 1-in-10 year event over the plan year."*

(Red below 150%, Amber below 170%.) Everything official is pre-filled in `starter.xlsx`: projected end-2026 own funds (31 Dec 2025 plus the expected 2026 result), the SCR from P3 (copula + other risks), the reserve by accident year, the expected payout of the claims provision, and the 20,000 joint simulations. **Hold the SCR at its pre-stress level**, which is the usual simplification at this stage. Say so in the ORSA.

**Three named scenarios.** For each, give the loss to own funds, own funds after, the solvency ratio after, its RAG, and how often the model expects a combined loss at least that big:
1. **Inflation shock.** Claims inflation runs 5 points above plan.
2. **Cat.** The largest flood in the event set (Inputs shows which) happens at its maximum modelled loss.
3. **Reserve deterioration.** Kenji's tail study lands at the High tail (1.060), and TPBI claims on accident years 2024–2025 need 10% more reserve.

**Reverse stress test.**
- What loss takes the ratio to exactly 150%? Use Goal Seek, or solve it.
- How likely is a loss that size, according to the joint simulations? Is the appetite met today?
- Build a two-way grid: cat loss (rows) × reserve deterioration as % of the provision (columns), showing the solvency ratio, shaded so the breaking frontier jumps out. A **Data Table** is the natural tool.
- Then write the narrative. What plausibly breaks us, how likely is it, and what could management do?

Ruth's only comment on scenario 1:

> *"5 points of inflation, fine. For how long, though?"*

Pick a reading, write it down, and know what the other reading would give.

By **Friday 27 Mar, 17:00**.

Sam

---

### Deliverables
- `starter.xlsx`: `Scenarios` and `Reverse` sheets completed (yellow cells), the inflation assumption and the reverse stress narrative
- `python check.py capital B 4` clean

### Skills you'll pick up
- Scenario design and translating a scenario into a £ impact on own funds
- Inflation applied to a payout pattern: level shift vs compounding *(new)*
- Reverse stress testing: Goal Seek, plus a likelihood from the model
- **Data Tables** (What-If Analysis) and conditional formatting on a grid *(new)*
- Return periods from simulations with `COUNTIF`
