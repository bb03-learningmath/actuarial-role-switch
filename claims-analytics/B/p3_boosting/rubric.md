# P3 rubric: boosting, lift, drivers

Score each row 0–2. **8 or more out of 12** means it's ready for Daniel.

| # | Criterion | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | **Fair comparison** | Different data, split or features | Same setup, one metric | Same split and features, compared on AUC, lift and top-decile capture |
| 2 | **Lift table read correctly** | Deciles upside down | Correct table, no reading | "If the SIU only looks at the top 10% it finds X% of fraud, against Y% with logistic" |
| 3 | **Importance method argued** | Not stated | Stated | Stated, with a reason that fits the question (permutation measures reliance on the test data; built-in favours features with many split points) |
| 4 | **Top driver understood** | Reported as a number | Named | Explains that garage volume is acting as an identifier for two repairers, why logistic can't use it (not monotonic), and what that means for honest customers of those garages |
| 5 | **Chart** | Default title, unsorted | Sorted, label-style title | Sorted, top driver highlighted, title states the finding, direct labels |
| 6 | **Recommendation with uncertainty** | None | Picks the higher AUC | Recommends with numbers and states the test set size (41 frauds) and the explainability cost |

**Common ways to lose marks**
- "GBM is better because it's more complex."
- Not looking at what `garage_claims_train` is really picking up.
- Quoting built-in importance as "how much fraud each feature explains".
