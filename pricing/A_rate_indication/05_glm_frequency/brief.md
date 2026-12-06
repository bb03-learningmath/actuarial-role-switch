**From:** Priya Raman (Manager)
**To:** you
**Date:** Thu 29 Jan 2026, 11:15
**Subject:** Larkspur: quick GLM side-question (Mon)

Good news: the committee approved the overall change yesterday.

Daniel has a follow-up. Larkspur's rating relativities have always come from **one-way** analyses. Their new head of analytics thinks a GLM would "change the picture", especially for young drivers and the city territory. Before anyone commissions a full GLM project, Daniel wants a quick first look:

- **Claim frequency only**, two factors: **driver age band** (17-24, 25-34, 35-49, 50-64, 65+) and **territory** (T1–T5).
- One-way relativities in Excel (base levels 35-49 and T3), and a **Poisson GLM with a log-exposure offset** in Python (statsmodels).
- A side-by-side table, plus **exactly three sentences** for the pricing committee on why the two differ. They are not statisticians.

Exclude cat claims, because hail and flood frequency isn't driven by driver age. Daniel's only steer on data was:

> *"Use recent experience. The old years aren't representative."*

So choose the experience period, put it in Inputs (and in `starter.py`), and give a one-line reason. Note that exposure has to be earned to 31 Dec 2025: policies written in late 2025 have barely started.

Monday 2 Feb, 12:00 please.

Priya

---

### Deliverables
- `starter.py`: `build_model_data`, `one_way_relativities`, `fit_poisson_glm`, `glm_relativities`.
- `starter.xlsx`: period + reason, one-way relativities via SUMIFS, GLM relativities pasted, 3-sentence explanation.
- `python check.py pricing A 5` clean. The explanation is graded with `rubric.md`.

### Skills you'll pick up
- `statsmodels` formula API: Poisson GLM, log link, exposure offset, treatment (base-level) coding (new; primer in hints)
- `np.log` / `np.exp`, and `pd.cut` for banding (new; primer in hints)
- Reading a GLM summary: coefficients → relativities
- Why one-way relativities double count when rating factors are correlated
- Explaining a modelling result to a non-technical audience in three sentences
