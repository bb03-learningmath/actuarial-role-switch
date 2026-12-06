# P4 model answer notes

**Assumptions (on the Answers sheet)**
- *Open claims:* time-to-settle is the median over closed claims with a valid settlement date. Open claims are censored (their final duration is unknown), so the open share is reported alongside.
- *Minimum volume:* **100 claims.** Every OD handler except H03 clears it comfortably (about 580–670 each). H03 joined in Oct-2025, has about 40 claims, and its few *closed* claims are by construction the quick ones. Its 23-day median and 13% reopen rate are both artefacts. Show it, don't rank it.
- *Like for like:* handlers are compared on OD claims only. H10–H12 are the injury team, with a median of about 190 days against about 29 for OD.

**Headlines**
| Metric | Value |
|---|---|
| Median report → settle, OD | 29 days |
| Median report → settle, TPBI | 191 days |
| Reopen rate (closed claims) | 5.8% |
| Slowest OD handler | **H07**: 52 days median (peers 26–29), 13% reopened (peers 4–5%) |
| Highest-reopen garage (≥ 100 claims) | **G027**: 16.7%, then G014 at 13.0% (all others ≤ 8.2%) |

Reporting delay is flat across handlers (a median of 3–4 days for every handler). That's expected, because reporting happens *before* a handler is assigned. It's a useful control: it shows H07's book isn't different on the way in.

**The chart** (`lifecycle_chart.png`): sorted horizontal bars of OD median settlement days by handler. H07 is the only coloured bar, its reopen rate is in its label, and the title carries the message: *"H07 takes 1.9x as long to settle own-damage claims as peers and 3x as many of its closed claims are reopened"*. One measure, one axis, and a method footnote.

**Link to P3:** G014 and G027 lead on reopens *and* on cost outliers and confirmed fraud. That is three independent signals pointing at the same two repairers.

**Persistence check (before naming anyone):** H07's median is 50–55 days in *every* report year 2019–2025, against 26–29 for the rest of the OD team. This is not one bad quarter.
