**From:** Daniel Reyes (Head of Pricing, Larkspur Motor)
**To:** Priya Raman; you
**Date:** Fri 23 Jan 2026, 14:32
**Subject:** Pricing committee 28 Jan: indication please

Priya, and hello to the new member of the team!

Thanks for the session with Margaret this morning. The committee meets **Wednesday 28 Jan**, and I need the overall indication in its papers by **Tuesday 27 Jan, 10:00**.

What I need:
- The overall indicated rate change (loss ratio method), based on AY 2021–2025.
- Our expense and profit assumptions are in the file I sent before (`pricing_expense_profit_assumptions.csv`). Please use those. The cat load is from our cat model.
- Margaret wants to see how much the answer depends on trend. Please show Low / Base / High with one switch, using 3.5% and 8.0% for Low and High and your own selection for Base.
- A short email I can paste straight into the committee paper: the number, what drives it, and the key assumptions. No more than a page.

Timing: the new rates will go live as soon as we can after committee sign-off. IT have said "Q1 or Q2". I'll try to get a firmer date from them, but I don't want to hold the papers for it.

Thanks,
Daniel

---

> **Priya (forwarded):** *Pick an effective date, put it in `EffDate`, and say clearly in the email what you've assumed. The number moves with it. The official on-level premium and ultimates are pre-filled in Inputs so this doesn't depend on your P2/P3 answers. I want to see it Monday evening.*

---

### Deliverables
- `starter.xlsx`: expense block filled from the CSV, effective date + assumption, Base trend, scenario switch driving everything, Low/Base/High summary pasted as values.
- `memo.md`: the email to Daniel (150–300 words). Graded with `rubric.md`.
- `python check.py pricing A 4` clean.

### Skills you'll pick up
- Loss ratio method: trended, developed, on-level loss ratio vs permissible loss ratio
- Variable vs fixed expenses, and why fixed expenses go in the numerator
- Trend periods from average accident date to average accident date
- A scenario switch with a data-validation dropdown and `INDEX`/`MATCH`, plus a values-only scenario summary
- Writing an indication for a non-technical committee: number first, assumptions explicit
