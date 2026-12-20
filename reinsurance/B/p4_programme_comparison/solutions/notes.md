# Problem 4: model answer notes

Assumption: `VOL_MEASURE = "SHORTFALL_200"`. 100,000 years, seed 2026 (`solution.py`; values in `solution.xlsx`).

| | E[RI premium] | E[recoveries] | Ceded margin | E[net result] | Std | 1-in-200 result | Shortfall | P(loss) |
|---|---|---|---|---|---|---|---|---|
| QS only | 0 | 0 | 0 | 1,934,064 | 3,399,043 | -11,914,515 | 13,848,579 | 19.9% |
| Current | 2,147,214 | 669,472 | 1,477,742 | 456,323 | 2,983,921 | -11,594,582 | 12,050,905 | 37.1% |
| X | 2,056,569 | 764,578 | 1,291,991 | 642,073 | 2,673,260 | -7,337,734 | 7,979,807 | 34.7% |
| Y | 670,000 | 194,099 | 475,901 | 1,458,163 | 2,947,240 | -7,560,133 | 9,018,296 | 25.2% |

Reference at 1,000,000 years (seed 1): shortfall QS only 14.2m, Current 12.4m, X 8.2m, Y 9.1m. The 1-in-200 moves by
±£0.3m between seeds; the ranking does not.

Margin per £1 of expected recovery: Current 2.21, X 1.69, Y 2.45 (cat cover is dear per £ recovered but cheap per £
of tail removed). Margin per £1m of shortfall removed: Current £0.82m, X £0.22m, Y £0.10m.
