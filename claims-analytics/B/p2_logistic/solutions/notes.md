# P2 model answer notes (reviewer reference: don't quote)

- Split: train 3,601 claims (105 frauds), reported 2019–23; test 1,774 claims (41 frauds), reported 2024–25.
- Logistic (scaled, default C): test AUC 0.755. No test claim reaches 0.5: the 99th percentile score is about 0.11.
  - At 0.5: TP 0, FP 0, FN 41, TN 1,733. Accuracy 97.69%, identical to "always honest". Recall 0.
- Model answer threshold 0.05 (about twice the base rate): TP 19, FP 222, FN 22, TN 1,511.
  - Precision 7.9%, recall 46.3%, accuracy 86.3%.
  - Accuracy *falls* while the model becomes useful. That's the point to make to Daniel.
- Coefficients per standard deviation: early_tenure +0.42, log_fnol_estimate +0.32, prior_claims +0.32, policy_prior_claims −0.33 (very few non-zero values, so treat it as noise), garage_claims_train −0.12.
  - Logistic can't use the garage effect: fraud is concentrated at two specific mid-volume garages, not rising with volume.
