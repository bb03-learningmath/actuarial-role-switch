# P3 model answer notes

**Method (one slide):** two rules, IQR fences (1.5 × IQR) and z-score > 3, applied to **ln(incurred)** and **ln(1 + settlement days)**, **separately for OD and TPBI**. Nil claims and open claims aren't tested because they have no cost or settlement time to judge.

| Rule | Per-line (house) | Global |
|---|---|---|
| Severity IQR | 44 | 150 |
| Severity z | 22 | 57 |
| Settle-time IQR | 51 | 217 |
| Settle-time z | 24 | 64 |
| **Any rule** | **95** | **318** |

**Why per-line.** On a global basis, TPBI (median settlement of about 190 days, against about 29 for OD) floods the settlement-time list. Most of the 318 are just "injury claims take longer". Meanwhile genuinely odd OD repairs hide inside the TPBI-inflated spread. Per-line compares a bumper with bumpers.

**Judgements (95):** 48 explained, 47 genuine concern, 0 data issue (the data was cleaned in P1).

| Family | n | Label |
|---|---|---|
| Low-cost outliers (glass, excess-only) | 24 | Explained |
| Fast-track, settled in ≤ 3 days | 17 | Explained |
| Cat-event claims | 4 | Explained |
| Serious-injury TPBI | 3 | Explained (note: check reserve adequacy) |
| Slow OD, no obvious driver | 18 | Concern: ask for file notes |
| High OD cost, no obvious driver | 13 | Concern: desk review of estimate |
| High cost at G014/G027 | 7 | Concern |
| H07 slow settlements | 5 | Concern (pattern: see P4) |
| Confirmed fraud | 4 | Concern: would the rule have caught it earlier? |

**Patterns:** G014 and G027 handle about 7% of OD claims but account for about 12% of flagged claims (11 of 95). H07 handles about 12% of OD claims and about 11% of flagged claims (10 of 95), and its concerns are mostly about *time*: the P4 story.

**Top escalation:** C0002603. It's a £58k own-damage repair (about 18× the median OD claim) at G014, handled by H07, and fraud was later confirmed. Every red flag lines up. The committee question is "why did it take until settlement to find out?"
