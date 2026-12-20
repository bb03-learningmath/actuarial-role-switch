**From:** Daniel Okafor (Claims Director, Harbourline Motor)
**To:** Priya Raman; you
**Subject:** Monthly claims MI: something I can actually use

Priya,

Every month I get a 40-tab spreadsheet from Finance and a 25-slide deck from Ops, and neither tells me what to do. Before your team rolls off, I'd like two things.

1. **A one-page monthly claims MI dashboard in Excel.** It should show the month's claim numbers and cost, settlements, large losses and fraud, the comparison with the same month last year, and a 12-month trend. My analyst should be able to roll it forward next month by **picking the month from a dropdown**, not by rebuilding it. It has to print on one page, because I take it into the ExCo pre-meet.
2. **A short brief from you to me** (`director_brief.md`, half a page, I read it on my phone) that names **the 3 things I should act on**, with the numbers that justify each one. Use everything your team has found over the last few weeks, not just this month.

Build it for **December 2025** to start, and get it to me by **Friday 17:00**.

Daniel

> **Priya (forwarding):** "The month's claims" can mean claims *reported* in December or claims with an *accident* in December, and those are different numbers. Pick one, set `month_basis` on the dashboard, and state it in the brief. Make the workbook switch if Daniel asks for the other. I'll review the brief against `rubric.md` before it goes, so get it to me by Thursday evening.

---

**Files:** `starter.xlsx` (Data, Exposure, Lists, Dashboard sheets with named yellow cells), `rubric.md`, `hints.md`. Write `director_brief.md` in this folder.
**Check:** save and close Excel → `python check.py claims A 5`
**Time:** 4–5 hours

**Skills practised**
- A selector-driven dashboard: data-validation dropdown, SUMIFS/COUNTIFS/AVERAGEIFS keyed on a **named selector cell**, and a basis switch (your scenario-switch skill, applied to MI)
- New: date keys as text, `EDATE` + `TEXT` + `DATEVALUE` to build a rolling 12-month axis
- One-page layout: KPI block, trend charts, print area, Fit to 1 page
- Executive writing: three actions, each with a number, an owner and an ask
- Pulling the whole engagement together (P1 data quality, P3 garages, P4 handler)
