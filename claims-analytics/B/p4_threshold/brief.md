**From:** Tom Ferris (SIU Manager, Harbourline Motor)
**To:** Priya Raman; you
**Cc:** Daniel Okafor
**Subject:** RE: Fraud model: what does it mean for my team?

Priya,

Daniel showed me your lift chart. It's very nice, but I run a team, not a chart. I need to know three things:

1. If I take referrals from your model instead of our four rules, **how many will I get a year**, and how many of them will be fraud?
2. Does it **pay for itself**? Our figures are in `fraud_referral_assumptions.csv`: £400 per investigation, £5,200 saved per confirmed fraud, and we confirm 85% of the real frauds we see.
3. Where should the **cut-off** be? I've got capacity for about 120 investigations a year.

I'd like something I can play with myself. Please make it Excel, not Python.

Tom

> **Priya (forwarding):** Build Tom a calculator in which he sets the model and the threshold, and sees referrals, investigation cost, fraud caught and net savings next to the **current manual rules** on the same 2024–25 claims. Rebuild the rules per claim from the Rules sheet. Don't trust the historical hit rates in the file for the comparison. Add a sweep across thresholds so he can see the shape of the curve, not just one point.
>
> The ambiguity: the file includes an "honest customer delay cost" of £75 per honest claim referred. Daniel's team estimated it, Tom doesn't accept it, and Finance has never validated it. Does it belong in net savings? Make it a switch (`include_delay_cost`), choose your default, and say in your recommendation what changes if Tom is right.
>
> To Tom by **Wednesday 17:00**.

---

**Files:** `starter.xlsx` (Data, Rules, Assumptions, Calculator), `hints.md`, `rubric.md`
**Data:** `B/shared/test_scores.csv` is already loaded in the Data sheet
**Check:** save and close Excel → `python check.py claims B 4`
**Time:** 3–4 hours

**Skills practised**
- COUNTIFS against a **named threshold cell**, plus a model selector and a scenario switch (both familiar)
- Rebuilding business rules as one `OR(...)` formula per row, using named thresholds
- New: **Data Tables** (What-If Analysis) for a threshold sweep
- Break-even thinking: the hit rate at which a referral pays for itself
- Turning model output into the numbers an operations manager plans with
