**From:** Daniel Okafor (Claims Director, Harbourline Motor)
**To:** Priya Raman; you
**Subject:** Unusual claims: list for Friday's claims committee

Priya,

Our internal audit team says we "don't systematically look for unusual claims". They're not wrong. Before Friday's claims committee (**Friday 09:30**), I want to show them we can.

Please give me a list of claims that look unusual on **cost** or on **how long they took to settle**, using simple rules the committee can understand. Nothing black-box. For each one, I need your team's view on whether it's a **genuine concern**, something with a **perfectly good explanation**, or a **data problem**. I'm not sending 300 hail claims to the fraud team.

The committee includes both motor and injury claims people. Make sure the list is fair to both.

Daniel

> **Priya (forwarding):** Use two textbook rules, IQR and z-score, on severity and on settlement time, so the method fits on one slide. Daniel's "fair to both" line is the bit to think about: do you set one threshold for the whole book, or separate thresholds for OD and TPBI? Your call. Record it in `threshold_basis` and be ready to defend it. I need the flagged list with a judgement and reason on every row, plus the one claim you'd escalate first, by **Thursday 16:00**.

---

**Files:** `starter.py` (TODO functions; writes the Flagged sheet), `starter.xlsx` (Flagged and Answers sheets), `hints.md`, `rubric.md`
**Check:** run starter.py → judge rows in Excel → save and close → `python check.py claims A 3`
**Time:** 3–4 hours

**Skills practised**
- New: **log-transforming** skewed amounts before applying symmetric rules; `np.log`, `np.log1p`
- New: IQR fences and z-scores in pandas; `groupby().transform()` to apply a rule *within* each group
- Writing a Python table into an existing workbook (`ExcelWriter(mode="a")`)
- COUNTIF on a review sheet; building a defensible review log
- Judgement: separating **explained** outliers (cat events, serious injury, fast-track) from **concerns** (patterns by garage or handler)
