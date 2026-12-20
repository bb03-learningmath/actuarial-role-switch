# P2 model answer notes

**Basis:** incurred (paid + case reserve). Open claims sit mostly in recent TPBI, so on a paid basis those claims look artificially cheap. Pricing needs the expected cost, not the cash paid so far.

| Segment | Frequency | Severity (incurred) | Comment |
|---|---|---|---|
| 17–24 | 0.184 | £7,443 | Twice the 35–49 frequency: the classic young-driver loading |
| 25–34 | 0.119 | £6,411 | |
| 35–49 | 0.087 | £8,113 | |
| 50–64 | 0.083 | £7,943 | |
| 65+ | 0.088 | £7,815 | Slight uptick, as expected |
| T1 (metro core) | 0.121 | £7,745 | Highest frequency |
| T6 (highlands) | 0.080 | £6,469 | Lowest |
| VG4 / VG5 | 0.114 / 0.117 | £9,419 / £9,022 | High-value vehicles cost about 30% more, but VG5 < VG4 is noise from a few large TPBI claims. Check the counts before over-reading it. |
| Whole book | 0.1043 | £7,627 | 5,914 claims, 56,682 policy-years, £45.1m incurred |

**Channel:** severity only. App claims average £7,338 against £7,958 for phone, about 8% cheaper. The TPBI share is about 13% for both, so line mix doesn't explain the gap. But one £500k+ injury claim moves a channel's average by around £200–400, and channel isn't randomly assigned (who uses the app?). Present it as "app claims are somewhat cheaper on average", not as "moving customers to the app saves 8%". Frequency by channel is n/a because there's no exposure by channel.

**Tie-out:** 5,914 claims and £45,107,130.10 incurred agree to the penny between COUNTIFS/SUMIFS and pandas.

The model workbook (`freq_sev_solution.xlsx`) uses COUNTIFS/SUMIFS, because PivotTables can't be generated from Python. Your workbook should *also* have the PivotTables. The formulas and the pivots cross-check each other.
