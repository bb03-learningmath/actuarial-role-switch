# P4 model answer notes (reviewer reference: don't quote)

Test period: 1,774 claims reported 2024–25, 41 frauds, years_in_test = 2. Assumptions: £400 per investigation, £5,200 saving, 85% success, capacity 120 a year, £75 delay cost.

- Break-even hit rate: 9.05% without the delay cost, 10.57% with it.
- **Manual rules, recomputed on 2024–25** (the file's 2019–23 figure is 5.75%):
  - 358 referrals (179 a year, 49% over capacity), 24 frauds, 6.7% hit rate;
  - net −£62,170 with the delay cost, −£37,120 without.
- **GBM sweep, net savings with the delay cost:**

| Threshold | 0.03 | 0.04 | 0.05 | 0.06 | 0.08 | 0.10 | 0.12 | 0.15 | 0.20 |
|---|---|---|---|---|---|---|---|---|---|
| Net savings | −£10k | £33k | £38k | £49k | **£57k** | £50k | £49k | £52k | £37k |

  - The top band from 0.06 to 0.15 is flat. The peak is 0.08 either way: £64.5k without the delay cost.
- **Model answer:** GBM, threshold 0.08, delay cost included.
  - 126 referrals (63 a year), 26 frauds, 20.6% hit rate;
  - fraud caught 22.1 against 20.4 for the manual rules;
  - honest customers referred: 100 against 334;
  - net +£57,020 against −£62,170, a swing of about £119k over two years.
- LR peaks at about £14–19k (threshold 0.08), so the model choice matters more than the exact threshold.
- The threshold was picked on the test set, so expect a little less in live use.
