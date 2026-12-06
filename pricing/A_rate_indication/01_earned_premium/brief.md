**From:** Priya Raman (Manager, Actuarial – Insurance Consulting)
**To:** you
**Cc:** Tom Achebe (Senior Consultant)
**Date:** Mon 12 Jan 2026, 08:47
**Subject:** Larkspur rate review: premium and exposure base by Wed 12:00

Hi,

Welcome onto Larkspur. As you know, they've asked us for the overall motor rate indication for this year's review. Before we can do anything on losses, we need a premium and exposure base that we trust. Everything downstream sits on it: on-levelling, loss ratios, the indication. If the base is wrong, all of that is wrong too.

Daniel Reyes (Head of Pricing) has sent the policy extract (`data/policies.csv`, written 2019–2025, as at 31 Dec 2025). Please build:

1. Calendar-year **written premium**, **earned exposure** and **earned premium** for 2019–2025.
2. **Unearned premium** at 31 Dec 2025.
3. A tie-out: written = earned (2019–25) + unearned, to the penny.
4. The same earned numbers in **pandas**. Larkspur's internal audit will open our Excel, and last year Tom found a dragged-down formula that stopped 400 rows short. This year nothing goes out unless the Excel and Python numbers tie exactly.

Use `starter.xlsx` (named yellow cells on Outputs) and `starter.py`. Please don't send me a workbook with typed numbers on the Outputs sheet.

One more thing. Daniel forwarded this from his CFO, Margaret Lin, this morning:

> *"Daniel, what was our 2024 premium? I need it for the board pack on Thursday. M."*

Please answer it in the Outputs sheet, and write down in one or two sentences what you took "premium" to mean. Margaret is precise and won't thank us for a number on the wrong basis.

Need this by **Wednesday 14 Jan, 12:00**. I'll review it after lunch.

Thanks,
Priya

---

### Deliverables
- `starter.xlsx`: Outputs filled (WP / EE / EP by year, UPR, totals), Checks tie-outs at zero, CFO answer + assumption.
- `starter.py`: all four functions working; total EP pasted into `Checks!C8`.
- Run `python check.py pricing A 1` until it's clean.

### Skills you'll pick up
- Pro-rata earning from policy dates (calendar-year earned vs written, exclusive end dates)
- Unearned premium reserve and the written = earned + unearned control total
- `SUMPRODUCT` for a weighted sum without a helper total column (new; primer in hints)
- Mixed references (`K$1`, `$B2`) to fill a year-by-policy grid with one formula
- pandas date arithmetic: `parse_dates`, `.dt.days`, `.dt.year`, `.clip()`
- Excel vs code reconciliation as a working habit
