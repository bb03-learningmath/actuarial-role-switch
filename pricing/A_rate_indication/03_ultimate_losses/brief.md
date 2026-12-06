**From:** Priya Raman (Manager)
**To:** you
**Cc:** Kenji Watanabe (Reserving)
**Date:** Mon 19 Jan 2026, 09:05
**Subject:** Larkspur: ultimates and trend by Thu, CFO meeting Fri

Morning,

Losses next. We need **ultimate losses by accident year 2019–2025** and a **loss trend** selection. Margaret (CFO) has asked to walk through trend with us on Friday, so expect challenge.

**Triangle (pandas).** Build the cumulative **incurred** (paid + case) triangle from `data/claim_valuations.csv` + `data/claims.csv`: accident year × development age (12, 24, … 84 months), as at 31 Dec 2025. **Exclude catastrophe claims.** We'll put cat back in through a cat load at the indication stage, so leaving them in would count them twice. Paste the triangle into `starter.xlsx`.

**Development (Excel).** Show the age-to-age factors and a few averages, select LDFs, and get CDFs and ultimates by AY. You choose the selections, but be ready to defend each one.

**Tail.** Kenji says TPBI keeps developing past seven years, but their tail study won't be done until March:

> *"Use something sensible for now and flag it. We'll true it up."*

So the tail factor is your call. Please write down what you picked and why.

**Trend.** Pure premium = ultimate ÷ earned exposure (P1 official numbers are in the sheet). Fit an exponential trend on all AYs and on 2021–2025, then **select** an annual loss trend. The client's claims team gave us some context: repair and BI cost inflation has been running at about 6–7% a year since 2022, and underlying frequency has drifted down about 1% a year outside the COVID period. Margaret will ask why our number isn't just "the fitted line".

Need it by **Thursday 22 Jan, 17:00**.

Priya

---

### Deliverables
- `starter.py`: `load_valuations`, `add_development_age`, `build_triangle`, `latest_diagonal`.
- `starter.xlsx`: Triangle pasted (values), Development (ATAs, averages, selected LDFs, tail, CDFs), Ultimates, trend fits, selected trend + rationale.
- `python check.py pricing A 3` clean.

### Skills you'll pick up
- Building a development triangle with `pivot_table` (new; primer in hints) and exporting with `to_excel`
- Volume-weighted vs simple-average link ratios, LDF selection, tail, CDFs, chain-ladder ultimates
- `INDEX`/`MATCH` to pick each AY's latest diagonal and CDF
- Exponential trend with `LN`, `SLOPE`, `EXP` (new; primer in hints)
- Separating data quality issues (COVID, large losses, immaturity) from genuine trend
