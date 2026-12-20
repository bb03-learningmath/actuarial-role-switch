# P3 model answer notes (reviewer reference: don't quote)

| | Logistic | GBM (200 trees, depth 2, lr 0.05, subsample 0.8, seed 2026) |
|---|---|---|
| Test AUC | 0.755 | 0.879 |
| Top-decile capture | 36.6% | 68.3% |
| Decile 1 lift | 3.67 | 6.84 |

- Both importance methods put `garage_claims_train` first.
  - Permutation (AUC drop): garage 0.198, log_fnol 0.047, prior_claims 0.016, days_since_inception 0.010.
  - Built-in: garage 0.43, log_fnol 0.24, days_since_inception 0.21.
- Why: G014 (training volume 140; fraud rate in the population 18%) and G027 (113; 29%) sit between ordinary garages of similar volume (G005 = 143, G006 = 127, G007 = 107), all around 1% fraud.
  - The trees isolate those exact values, so the feature works as an **identity code for two repairers**, not a volume effect.
  - It's a genuine network signal: in the data, fraud claims are steered to those garages.
  - It will break if their volume changes, and it scores every customer of those garages highly.
  - At threshold 0.08, 83% of test claims at G014/G027 are referred, and 68 of the 100 honest referrals are their customers.
- A good answer recommends GBM, with caveats: 41 test frauds; the AUC moves about ±0.01 across seeds; the garage effect needs handling (audit the garages, then refit without the feature).
- Stretch result for reviewers: without `garage_claims_train` the GBM falls to AUC 0.722 and 34% top-decile capture, against 0.748 and 37% for logistic. The whole lead is the garage effect. Once the garages are dealt with, the case for GBM over logistic goes too.
