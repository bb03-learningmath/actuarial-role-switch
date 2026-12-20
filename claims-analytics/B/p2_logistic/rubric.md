# P2 rubric: baseline and the accuracy trap

Score each row 0–2. **7 or more out of 10** means it's ready to show Priya.

| # | Criterion | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | **Honest split** | Random split, or fitted on everything | Out-of-time, with no reason given | Out-of-time, explaining why random would flatter the model (claims from later dates in training) |
| 2 | **Metrics correct** | Precision and recall mixed up, or AUC computed on 0/1 predictions | Correct but unexplained | Correct, each defined in one plain sentence |
| 3 | **Accuracy trap explained** | Reports accuracy as good news | Says accuracy is misleading | Shows that "always honest" scores the same accuracy and catches nothing, and that the 0.5 model *is* that model here |
| 4 | **Threshold argued** | 0.5 only | A threshold with no reason | A threshold tied to the base rate, the referral volume or the SIU workload, and flagged as provisional until P4 |
| 5 | **Director-ready wording** | Jargon | Partly translated | Daniel could repeat it: "of every 100 claims we send Tom, about N are fraud, and we catch about M% of all fraud" |

**Common ways to lose marks**
- Calling a 97.7% accurate model "very good".
- Reading `predict()` output (0/1 at 0.5) and wondering why recall is zero.
- Reporting training-set AUC.
