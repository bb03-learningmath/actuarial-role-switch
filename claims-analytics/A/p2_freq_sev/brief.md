**From:** Daniel Okafor (Claims Director, Harbourline Motor)
**To:** Priya Raman; you
**Subject:** Average cost by segment: need it for the reinsurance and pricing session on Tuesday

Priya, team,

Thanks for the extract audit. We've agreed the cleaning rules with Claims Ops, and the cleaned table is in the shared folder (`shared/claims_clean.csv`, plus `shared/exposure_clean.csv` for policies).

On **Tuesday at 10:00** I'm in a joint session with Pricing and our reinsurance broker. I want one view of **how often claims happen and what they cost** for each of these:
- driver age band
- territory
- vehicle group
- notification channel, because our digital team keeps telling me app claims are cheaper

Cover all accident years 2019–2025 and both lines together, and count every reported claim, nil claims included. Pricing will rebuild the numbers in their own tool, so I need them **in Excel with PivotTables they can click into**. Your team should cross-check them in Python so we're not arguing about whose totals are right.

For "what they cost", give me the average cost per claim. You'll know better than me which cost figure to use. Just make sure the Pricing team uses the same one.

Daniel

> **Priya (forwarding):** Build the pivots in `starter.xlsx`, and fill the Answers sheet (named cells, don't move them) so I can drop the numbers into the deck. Tie Excel to pandas on the Answers sheet, and I want to see a zero on both tie-out lines. I need it Monday 17:00 to review. Choose the cost basis, write one line on the Answers sheet saying why, and make your severity cells switch if Pricing wants the other one.

---

**Files:** `starter.xlsx` (Claims, Exposure, Answers sheets), `starter.py` (TODO functions), `hints.md`, `rubric.md`
**Check:** save in Excel, close, then `python check.py claims A 2`
**Time:** 3–4 hours

**Skills practised**
- PivotTables: Count and Sum, value fields shown as average, slicing by segment; GETPIVOTDATA or SUMIFS for linking answers
- COUNTIFS/SUMIFS with an **IF switch on a named cell** (your scenario-switch skill)
- Frequency = claims ÷ **earned exposure**, not ÷ policy count
- pandas `groupby().agg()` with named aggregations; reindexing to a fixed segment order
- Tie-outs: reconciling two independent builds to zero
- Spotting when a requested metric cannot be computed (no exposure for a claim-level attribute)
