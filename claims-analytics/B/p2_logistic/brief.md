**From:** Priya Raman (Engagement Manager)
**To:** you
**Cc:** Sam Whitlock
**Subject:** Baseline model for the fraud work

Thanks for the feature table. From here on, use the house version in `B/shared/features.csv` so we're all quoting the same numbers.

Next is a **baseline**: a plain logistic regression we can explain line by line. Anything fancier in P3 has to beat it.

- **Split out of time.** Train on claims reported up to 31 Dec 2023 and test on 2024–25. The model will score *future* claims, so a random split would flatter it: it would let the model learn from claims reported after the ones it is tested on.
- Report the test **AUC**, the **confusion matrix**, **precision** and **recall**.

Daniel's first question will be "how accurate is it?". I need two or three sentences he will understand on why accuracy is the wrong question when fewer than 3 in 100 claims are fraud.

The ambiguity: Daniel asked to "see the confusion matrix". A confusion matrix only exists at a threshold. Show it at the default 0.5, and also at a threshold you choose and can defend (`cm_threshold`). P4 sets the real threshold on cost, so this one only needs to be sensible.

Numbers and the two explanations by **Thursday 16:00**.

Priya

---

**Files:** `starter.py`, `starter.xlsx` (Answers), `hints.md`, `rubric.md`
**Check:** `python starter.py` → copy results into Answers → save and close → `python check.py claims B 2`
**Time:** 3 hours

**Skills practised**
- New: **scikit-learn**: `fit`, `predict_proba`, a `Pipeline` with `StandardScaler`
- New: train/test splits, and why out-of-time is the honest one here
- New: **confusion matrix, precision, recall, ROC and AUC**, and the accuracy trap at a 2–3% base rate
- Explaining a metric to a non-technical director
