# P2 rubric: workbook build and assumption

Score each row 0–2. **8 or more out of 12** is ready for Priya's review.

| # | Criterion | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | **Basis chosen and defended** | Not stated | Stated | Stated with the reason: open claims, mostly recent TPBI, look cheap on paid. Severity cells switch on `sev_basis`. |
| 2 | **Frequency done right** | ÷ policy count or ÷ claims | ÷ exposure, but segments don't add up to the total | ÷ earned exposure, and each segment table sums to the whole book |
| 3 | **Channel handled honestly** | Invented a channel frequency | Left blank, no explanation | n/a, *and* explains that channel is a claim attribute with no exposure, while still answering the "app is cheaper" severity question |
| 4 | **Tie-out** | None | Totals compared by eye | Formula tie-out lines at exactly 0 for both count and £ |
| 5 | **Pivot usability** | No pivots | Pivots exist but are hard to read | One pivot per segment, clear field names, number formats, no stray "(blank)" rows. Pricing could click into them. |
| 6 | **Sense-check** | None | A comment on one segment | Spots the 17–24 frequency gradient and the noisy small-segment severities, and flags them as talking points |

**Common ways to lose marks**
- Hard-coded numbers typed into Answers with no link to the pivots or data.
- Severity that silently changes basis between the pivot (incurred) and the formulas (paid).
- Frequencies written as 10.4 when the cell means 0.104.
