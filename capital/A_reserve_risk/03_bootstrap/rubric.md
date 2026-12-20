# P3 rubric: the "worst case" assumption (Results!B22)

Score each line 0–2. 5+ out of 6 is ready to send to Ruth.

| # | Criterion | 2 = | 0 = |
|---|---|---|---|
| 1 | **Interpretation stated** | Says what "worst case" was taken to mean and links the number to it | Number with no definition |
| 2 | **Reasoned** | Ties it to the 1-in-200 definition and/or the instability of the maximum (seed and simulation count) | "It's the biggest number" |
| 3 | **Ruth-ready** | Plain enough for a CRO to quote, and says the true worst case is unbounded in principle | Technical, or claims a hard upper limit |

The review also covers the code: one `default_rng(seed)` per call, numpy (not pandas) inside the loop, the sense checks against chain ladder and Mack, and a histogram that someone could put in a board pack.
