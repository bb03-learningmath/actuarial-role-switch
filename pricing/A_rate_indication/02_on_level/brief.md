**From:** Priya Raman (Manager)
**To:** you
**Date:** Wed 14 Jan 2026, 16:20
**Subject:** RE: Larkspur rate review: on-level premium by Fri

Nice work on the premium base: it tied first time.

Next step is on-levelling. Larkspur's earned premium was written at a mix of rate levels: they've taken nine changes since 2019, mostly increases. To compare losses to premium on a like-for-like basis, we need every calendar year's earned premium restated at **current rate level**.

Daniel sent the history: `data/rate_changes.csv`. Please use the **parallelogram method** in Excel. We do have policy-level data, so extension of exposures is possible in principle. But their Appointed Actuary wants the standard method so she can follow it, and we only have overall average changes, not the full rating tables.

`starter.xlsx` has the official CY earned premium from P1 in Inputs. Please give me the average rate level and on-level factor for each CY, and the on-level earned premium.

Daniel's covering note says:

> *"Rate history attached. Bring it all to current rate level please. FYI the board signed off +2.5% from 1 Jan in November. That's in the file too."*

So it's in the file but not yet in force on any policy in the extract. Please decide whether "current" includes it, wire that choice to the `IncludeApproved` switch so we can flip it, and write down your reasoning. Getting this wrong moves the indication by roughly the size of the change, and the committee will notice.

Assume annual policies, written evenly through each year. Changes apply to policies **written** on or after the effective date.

By **Friday 16 Jan, 17:00** please.

Priya

---

### Deliverables
- `starter.xlsx`: rate table pasted, switch set, parallelogram areas in Calcs, Outputs filled, assumption written.
- `python check.py pricing A 2` clean.

### Skills you'll pick up
- Rate level index and on-level factors (current ÷ average rate level)
- Parallelogram geometry for annual policies on a calendar-year earned basis
- Translating a piecewise formula into nested `IF`s and checking it at the boundaries
- Building a model switch (Y/N data validation) that drives the calculation
- Judging "current rate level" when an approved change is pending
