# P1 rubric: the written cells (Results!B32 and B34)

Score each line 0–2. 6+ out of 8 is ready to send.

| # | Criterion | 2 = | 0 = |
|---|---|---|---|
| 1 | **Basis stated** | Says what the capital is measured against (expected claims or the premium net of expenses) and gives the figure on the other basis | Number with no basis |
| 2 | **Reasoned** | Links the choice to where the plan margin is counted (own funds projection) and warns about double counting, or about relying on a margin that may not exist | "It's the standard way" |
| 3 | **Parameter vs process** | Quotes both CVs and says which part averages out with volume and which doesn't | Describes the code instead of the risk |
| 4 | **Ruth-ready** | Plain enough to answer "why is it bigger than last year?" without a formula | Jargon (lognormal, Poisson, Gamma) with no translation |

The review also covers the code: one `default_rng(seed)` per call, no Python loop over years, the threshold + Lomax fix, and whether you checked the simulated mean against the expected cost before pasting.
