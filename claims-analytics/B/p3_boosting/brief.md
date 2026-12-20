**From:** Sam Whitlock (Analytics Manager)
**To:** you
**Cc:** Priya Raman
**Subject:** Can a tree model beat the baseline?

Nice baseline. Now try **gradient boosting** on the same features and the same split, and tell me honestly whether it's better.

"Better" for the SIU means: **if they can only look at the top 10% of scores, how much of the fraud is in there?** So alongside AUC, give me a **decile lift table** and **top-decile capture** for both models.

Daniel will ask "what's it looking at?". Give me a chart of what drives the model, with a title that says what the reader should conclude. Then look hard at the top driver. Is it something you'd be comfortable defending to Ruth in Compliance?

The ambiguity: "which features drive it" has two standard answers. One is the model's built-in importance: how much each feature was used in splits during training. The other is **permutation importance**: how much test AUC drops when you shuffle a feature. They don't always agree. Pick one (`importance_method`) and be ready to say why it answers Daniel's question.

Recommend LR or GBM. If the gain is small, say so. With 41 frauds in the test set, small gains are noise.

Results by **Monday 12:00**.

Sam

---

**Files:** `starter.py` (paste your P2 functions into the marked section), `starter.xlsx` (Answers; the script writes the Lift and Importance sheets), `hints.md`, `rubric.md`
**Check:** `python starter.py` → fill Answers → save and close → `python check.py claims B 3`
**Time:** 3–4 hours

**Skills practised**
- New: **gradient boosting** (`GradientBoostingClassifier`) and why trees find effects a straight line can't
- New: **lift / gains tables** and top-decile capture, which are how a fraud team reads a model
- New: **permutation importance** vs built-in importance
- A matplotlib bar chart with a message title and one highlighted bar
- Judgement: what a strong feature is really measuring, and whether that's fair
