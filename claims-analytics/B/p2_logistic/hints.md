# P2 hints: read one level at a time

## Hint 1: what the numbers mean
- **Primer: scikit-learn in four lines.** Every model has the same shape:
  ```python
  from sklearn.linear_model import LogisticRegression
  model = LogisticRegression(max_iter=1000)
  model.fit(X_train, y_train)               # learn
  p = model.predict_proba(X_test)[:, 1]     # column 1 = probability of fraud
  ```
  `predict()` gives 0/1 at a hidden 0.5 threshold. You want the probabilities, so that **you** choose the threshold.
- **Primer: confusion matrix.** At a threshold t, every claim is predicted fraud (p ≥ t) or honest. Crossed with the truth that gives four counts: TP (fraud flagged), FP (honest flagged), FN (fraud missed), TN (honest passed).
  - *Precision* = TP / (TP + FP): of the claims we refer, how many are fraud?
  - *Recall* = TP / (TP + FN): of the frauds, how many do we catch?
- **Primer: AUC.** Pick one fraud and one honest claim at random. AUC is the chance the model scores the fraud higher. 0.5 is a coin flip and 1.0 is perfect. It doesn't depend on any threshold, which is why it's the headline for *ranking*.
- Before you model anything, work out what accuracy you'd get by calling every claim honest.

## Hint 2: the mechanics
- **Primer: scaling and pipelines.** The features are on very different scales: days run into the hundreds and the flags are 0/1. `StandardScaler` rescales each one to mean 0 and standard deviation 1. A pipeline makes sure the scaler learns its means from the training data only:
  ```python
  from sklearn.pipeline import make_pipeline
  from sklearn.preprocessing import StandardScaler
  model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
  ```
- `from sklearn.metrics import roc_auc_score`, then `roc_auc_score(y, p)` on probabilities. On 0/1 predictions you get a much worse number.
- Count the confusion matrix with boolean masks, e.g. `tp = ((p >= t) & (y == 1)).sum()`. Return plain `int`s.

## Hint 3: the threshold and the story
- Run `np.quantile(p, [0.5, 0.9, 0.99])` on the test probabilities. If almost nothing reaches 0.5, what does the matrix at 0.5 look like, and what is its accuracy?
- Thresholds worth considering sit near the base rate (about 0.025) up to a few times it. Try three and watch precision and recall trade off. Choose one you can defend in a sentence, e.g. "refers about 1 in 7 claims and catches about half the fraud".
- For Daniel, avoid the words "precision" and "recall" unless you define them. "Of every 100 claims we send to Tom, about 8 turn out to be fraud" is a sentence he can repeat to his ExCo.
