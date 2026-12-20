# P1 rubric: issues log and assumptions (written work)

`check.py` covers the numbers. This rubric covers what Priya will judge: can she defend the log in front of the Claims Director? Score each row 0–2. A score of **8 or more out of 12** is ready to send.

| # | Criterion | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | **Dollar basis stated and justified** | Not stated | Stated ("incurred") with no reason | Stated and justified, e.g. incurred includes case reserves so it reflects the exposure on open claims; paid would understate open TPBI |
| 2 | **"Impact" interpreted sensibly** | Every £ treated as money at risk | Some caveat | Distinguishes *money at risk* (duplicates double-counting, wrong handler) from *money attached to rows with a cosmetic issue* (codes), and explains why the £4.7m codes line is not a £4.7m problem |
| 3 | **Design vs defect** | Missing TPBI garages counted as defects | Excluded with no comment | Excluded *and* explained (injury claims have no repairer) |
| 4 | **Duplicates handled precisely** | One "duplicates" line | Exact and conflicting split | Split, with the different risk explained: exact = double counting; conflicting = which handler is right? |
| 5 | **Overlaps and orphans disclosed** | Silent | One of them mentioned | Both: the overlap of after-valuation with settled-but-open, and orphans having no £ |
| 6 | **Flag, don't fix** | Source data altered or rows dropped before flagging | – | All issues measured on the raw extract; any proposed cleaning rule is written as a *recommendation* for the client to agree |

**Common ways to lose marks**
- A rows column with no distinct-claims column, which counts the same claim twice.
- Percentages of total incurred with no denominator stated.
- Assumptions written as notes to self ("dups – exact only?") instead of sentences a client can read.
