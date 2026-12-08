# Problem 1: model answer notes

Assumptions: `THRESHOLD = 450_000`, `CHOSEN_MODEL = "PARETO"` (see `solution.py`, plots in `plots/`).

| Threshold | n | Pareto alpha | lognormal mu | lognormal sigma | AIC Pareto | AIC lognormal |
|---|---|---|---|---|---|---|
| 250k (incomplete) | 93 | 1.53 | 12.14 | 0.94 | 2543.4 | 2514.6 |
| 406k (completeness) | 51 | 2.24 | 11.70 | 1.51 | 1384.2 | 1384.2 |
| **450k** | **40** | **2.22** | **11.72** | **1.59** | **1095.4** | **1091.9** |
| 500k | 27 | 1.87 | 12.11 | 1.64 | 759.7 | 761.0 |

Mean excess at £0.5m / £1m / £1.5m: £0.65m / £1.90m / £2.16m.
Losses above £2m (at 450k): observed 2; Pareto 1.45; lognormal 2.20.

What it means for Layer 1 (2m xs 1m on the 80% share, so ≥ £1.25m gross), per large loss above 450k:
Pareto ≈ £62.7k, lognormal ≈ £93k. The model choice is worth about ±£0.25m a year on Layer 1's expected loss at
~8.7 large losses a year. Problem 2 uses the Pareto (manager's basis: alpha 2.22, u = 450k).

Either choice can score full marks. The reasoning is what counts (see `../REVIEW.md` point 4).
