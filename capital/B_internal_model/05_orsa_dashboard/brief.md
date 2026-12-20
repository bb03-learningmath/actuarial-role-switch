**From:** Ruth Calloway (CRO, Larkspur Motor)
**To:** you
**Cc:** Sam Adeyemi
**Date:** Mon 30 Mar 2026, 07:55
**Subject:** One-page capital dashboard for the ORSA

Thank you both for the last four weeks. I need the headline on **one page** for the board pack. It should be a dashboard I can update each quarter, not a report. Please include:

- own funds, the SCR, and the **solvency ratio** today;
- the ratio after **a 1-in-10 year event**, as our appetite statement puts it;
- where the SCR comes from: reserve, premium, cat, the diversification between them, and other risks, **as a chart**;
- the **RAG status** against each appetite metric (`capital_risk_appetite.csv`), coloured, so Alan can see it from across the room;
- how much the answer depends on the correlations. The board approved the correlation method, not the numbers.

It must print on one landscape page.

On the appetite: "a 1-in-10 year event" was the board's wording last November, and nobody wrote down what it means. Please pick a reading, say why, and make the dashboard follow it.

Finally, three bullets I can read out at the start of the meeting.

By **Thursday 2 April**. I'd like to go through it with you on Friday, and **I'll have some questions on the correlations.**

Ruth

---

### Deliverables
- `starter.xlsx`, sheet `Dashboard`: the yellow named cells, a chart of the risk breakdown, conditional formatting on the RAG cells, fit to one page
- `python check.py capital B 5` clean, then **`review capital B 5`** (Sam) and **`role-play capital B 5`** (Ruth)

### Skills you'll pick up
- Designing a one-page ORSA-style dashboard: headline first, RAG, breakdown, sensitivity
- Excel charts, conditional formatting driven by formulas, print set-up (Scale to Fit) *(new)*
- Live correlation sensitivity with `MMULT` and `MUNIT` *(new)*
- Defending an expert-judgement assumption to a senior client (the role-play)

### The role-play
Say **`role-play capital B 5`** when the dashboard is done. Claude plays Ruth in Friday's meeting. She has read your dashboard and wants the correlations lowered. Bring your numbers. After about six exchanges she steps out of character and gives you feedback against `rubric.md`.
