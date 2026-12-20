# P2 rubric: written cells (EP!B26 and B28)

Score each line 0–2. 6+ out of 8 is ready to send.

| # | Criterion | 2 = | 0 = |
|---|---|---|---|
| 1 | **Basis stated** | Says AEP or OEP, quotes the 1-in-200 on both bases, and nets off the AAL | One number, no basis |
| 2 | **Reasoned** | Links the choice to the one-year, all-events capital definition; says where OEP *is* the right measure (per-event reinsurance, single-event appetite) | "AEP is bigger so it's prudent" with nothing else |
| 3 | **Cat load** | Compares the AAL with the 3% load in £ and %, and says who should act on any gap | "Looks fine" |
| 4 | **Back-test** | (in the review) Knows the return periods of the 2021 and 2024 events and whether they make the event set credible | Not looked at |

The review also covers the code: superposition rather than 48 loops, `np.maximum.at` (or an equivalent) for the OEP, zero for years without events, and percentiles at 1 − 1/RP.
