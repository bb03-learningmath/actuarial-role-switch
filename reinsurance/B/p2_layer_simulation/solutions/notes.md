# Problem 2: model answer notes

Assumption: `EXCLUDE_2025 = True`.

| | 2025 out (model) | 2025 in |
|---|---|---|
| lambda (losses > £450k, 2026) | 8.656 | 7.329 |
| Expected loss (no AAL, closed form) | £542.2k | £459.1k |
| Expected loss (simulation, AAL £6m) | ≈ £541k | ≈ £459k |
| Standard deviation | ≈ £0.81m | ≈ £0.75m |
| P(attach) (closed form) | 59.2% | 53.2% |
| 1-in-100 | ≈ £3.4m | ≈ £3.1m |

The AAL barely bites: the mean falls by less than £1k. P(attach) closed form: 1 − exp(−λ(450k/1.25m)^2.22).

Gap with the burning cost (reinsurance/A P4: £1.016m expected loss from £5.58m capped layer losses):
undeveloped £4.58m (LDF effect +£1.0m). The 2023 £7.92m as-if loss: net £6.34m → full £2m layer, ×1.10 LDF.
Lognormal sensitivity (mu 11.72, sigma 1.59 on the excess): ≈ £0.81m.

Checker tolerances: means within 4 simulation SEs of a high-precision reference, P(attach) within 4 binomial SEs.
