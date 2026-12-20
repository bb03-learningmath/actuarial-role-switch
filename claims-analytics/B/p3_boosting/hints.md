# P3 hints: read one level at a time

## Hint 1: what boosting does, and what "lift" means
- **Primer: gradient boosting.** It builds many small decision trees, one after another. Each tree tries to fix the errors the earlier trees still make. With `max_depth=2` each tree asks at most two yes/no questions, such as "garage volume between 160 and 210, and FNOL estimate above £6k?". A logistic regression gives each feature one straight-line slope. Trees can pick out a *band* of values, or a combination of features.
- **Primer: lift table.** Sort the claims by score, highest first, and cut them into 10 equal groups (deciles). For each decile, count the frauds. *Lift* = the decile's fraud rate ÷ the overall fraud rate. *Cumulative capture* = the share of all frauds found by working down from decile 1. "Top-decile capture of 60%" means that if the SIU looked only at the top 10%, it would find 60% of the fraud.

## Hint 2: the mechanics
```python
from sklearn.ensemble import GradientBoostingClassifier
gb = GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05,
                                subsample=0.8, random_state=2026).fit(train[FEATURES], train[TARGET])
```
- No scaler needed: trees don't care about scale.
- Deciles that match the checker exactly:
  ```python
  rank = pd.Series(score).rank(ascending=False, method="first")
  decile = np.ceil(rank / len(score) * 10).astype(int)
  ```
  Then `groupby(decile)` with `size` and `sum`.
- **Primer: permutation importance.** Shuffle one feature's column in the test set and re-score. The drop in AUC is how much the model relies on that feature:
  ```python
  from sklearn.inspection import permutation_importance
  r = permutation_importance(gb, test[FEATURES], y, scoring="roc_auc", n_repeats=10, random_state=2026)
  r.importances_mean
  ```
  Built-in `gb.feature_importances_` measures how much a feature was used in splits *during training*. It is quicker, and it tends to favour continuous features with many possible split points.

## Hint 3: reading the top driver
- Look at the scores of claims at each garage: `test.groupby("garage_claims_train")["confirmed_fraud"].agg(["size", "mean"])`. Is fraud rising smoothly with garage volume, or concentrated at a couple of specific values? Which garages are those, and why can't a straight-line model use that?
- Then imagine an honest customer whose car went to one of those garages. What score do they get?
- Chart: horizontal bars, top 8 features, the largest in a dark colour and the rest muted, value labels at the bar ends. Write a title that states the finding ("X drives the model"), not a label ("Feature importance").
- Recommendation: quote the AUC and capture for both models. Mention the size of the test set, then make the call.
