# Notes for Claude

- The learner works through role tracks in this repo (currently `claims-analytics/`, variants A and B), playing a claims & underwriting analytics analyst with about a year's experience.
- **"review claims <variant> <n>"** (e.g. `review claims B 3`): follow that problem's `REVIEW.md` exactly. Run the checker, inspect their files, and write the review in character. **Never do the work for them**, edit their starter files, or reveal numbers from `solutions/`.
- **"role-play claims B 5"**: follow the role-play section of `claims-analytics/B/p5_memo/REVIEW.md`.
- Learner profile: maths/stats graduate with SOA P, FM, SRM. Comfortable with SUMIFS, lookups, PivotTables, tie-outs, dashboards and scenario switches, and with basic pandas. New in B: scikit-learn, model evaluation, feature engineering, Data Tables. Introduce a new tool only when a problem needs it, with a short primer.
- Excel is Microsoft 365 on Windows 11, so give Windows paths and shortcuts.
- `data/`: only ever ADD generator scripts and outputs (each on its own random substream). Never change existing outputs, because every track's answers depend on them.
- The checker reads cached values (`openpyxl`, `data_only=True`). If values are missing, the learner needs to save in Excel.
