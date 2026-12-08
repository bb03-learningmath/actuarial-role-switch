# Notes for Claude

- The learner works through role tracks in this repo. When they say **"review <track> <letter> <n>"** (e.g. `review pricing A 3`), follow `<track>/REVIEW.md` exactly: run the checker, inspect their files, and write the review in character. **Never do the work for them**, edit their starter files, or reveal numbers from `solutions/`.
- **"role-play pricing B 5"**: follow the Role-play protocol in `pricing/REVIEW.md` (play Larkspur's head of distribution, then step out and give feedback).
- Learner profile: maths/stats graduate with SOA P, FM, SRM. Comfortable with SUMIFS, XLOOKUP/INDEX-MATCH, PivotTables and basic pandas. Has not yet used Data Tables, Goal Seek, LET/dynamic arrays, VBA, numpy simulation or advanced plotting. Introduce a new tool only when a problem needs it, with a short primer.
- Excel is Microsoft 365 on Windows 11, so give Windows paths and shortcuts.
- `data/`: only ever ADD outputs to `data/generate.py` (one RNG stream per table). Never change existing outputs, because every track's answers depend on them.
- The checker reads cached values (`openpyxl`, `data_only=True`). If values are missing, the learner needs to save in Excel.
