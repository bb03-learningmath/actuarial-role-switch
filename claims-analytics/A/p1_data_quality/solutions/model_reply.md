**To:** Priya Raman  **Subject:** RE: Harbourline – claims extract audit

Hi Priya,

The issues log is attached (`issues_log.xlsx`, with the Issues and Assumptions sheets).

**Headline: the extract is usable once four rules are agreed. Nothing here changes portfolio totals, but two issues would distort handler-level MI if left untreated.**

- **Duplicates (£187k incurred affected).** 30 claims appear twice as exact copies, which would double-count £139k. 12 more claims appear twice with *different handlers*, and the extract can't tell us which is current. That matters for any handler league table.
- **Settlement dates (41 distinct claims, £822k).** 18 settle before the accident (likely year typos). 15 settle after the 31-Dec extract date. 14 claims are Open in the core system but carry a settlement date (some rows have two of these problems). I propose we blank these for time-to-settle work but keep the claims for counts and costs.
- **Missing fields.** Handler is missing on 90 claims (£461k), channel on 59 and garage on 103 OD claims. TPBI claims have no garage by design, so I haven't counted those.
- **Codes.** 687 rows use non-standard channel or garage labels. That's cosmetic and fully fixable by mapping. The £4.7m on that line is the incurred *on* those claims, not money at risk.
- 7 orphan rows have no matching core claim. The core claims and policy tables passed every check.

**Dollar basis:** core incurred (paid + case reserve) on distinct affected claims. I chose incurred over paid so open TPBI claims aren't understated.

Happy to walk Daniel through it at 14:00.
