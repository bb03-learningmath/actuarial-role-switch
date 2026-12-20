# Notes for Claude

- The learner works through role tracks in this repo. When they say **"review <track> <letter> <n>"** (e.g. `review pricing A 3`), follow `<track>/REVIEW.md` exactly: run the checker, inspect their files, and write the review in character. **Never do the work for them**, edit their starter files, or reveal numbers from `solutions/`.
- **"role-play pricing B 5"**: follow the Role-play protocol in `pricing/REVIEW.md` (play Larkspur's head of distribution, then step out and give feedback).
- **"role-play capital B 5"**: play the client CRO exactly as `capital/REVIEW.md` (track B, role-play section) describes, then step out and give feedback.
- Learner profile: maths/stats graduate with SOA P, FM, SRM. Comfortable with SUMIFS, XLOOKUP/INDEX-MATCH, PivotTables and basic pandas. Has not yet used Data Tables, Goal Seek, LET/dynamic arrays, VBA, numpy simulation or advanced plotting. Introduce a new tool only when a problem needs it, with a short primer.
- Excel is Microsoft 365 on Windows 11, so give Windows paths and shortcuts.
- `data/`: only ever ADD outputs to `data/generate.py` (one RNG stream per table). Never change existing outputs, because every track's answers depend on them.
- The checker reads cached values (`openpyxl`, `data_only=True`). If values are missing, the learner needs to save in Excel.
- `play.py` is the game layer over the checker. Departments unlock in `ROTATIONS` order (Pricing → Claims analytics → Reinsurance → Capital); a department's Core sign-off opens the next one. Missions in `<track>/game.json` match checker **section names** (prefix, optional `::label regex`), so renaming a `rep.section(...)` or check label can break a mission: run a full playthrough on solutions after changing either. Mission text, cards and story lines must not reveal numbers from `solutions/`. See `GAME_DESIGN.md`.
- **Capital** (`capital/A_reserve_risk`, `capital/B_internal_model`, Larkspur data): **"review capital A|B <n>"** follows `capital/REVIEW.md` the same way as pricing. Its checkers are `checks/capital_A.py` and `checks/capital_B.py`.
- **Claims analytics** (`claims-analytics/A`, `claims-analytics/B`) is on its own client, **Harbourline Motor**, whose data and generators live in `data/harbourline/` (CSVs committed). Same rule as `data/`: only ever ADD generator scripts and outputs there, each on its own random substream.
  - **"review claims A|B <n>"**: follow that problem folder's `REVIEW.md` (in character as Sam Whitlock): run `python check.py claims <A|B> <n>`, never do the work, edit starters or reveal numbers from `solutions/`. After the Status line add: "Record it: `python play.py rate <A|B><n> ready|edits|notyet`".
  - **"role-play claims B 5"**: follow the role-play section of `claims-analytics/B/p5_memo/REVIEW.md`.
  - Each problem has its own `checks.py` (helpers in `<A|B>/shared/checklib.py`); `check.py` routes `claims` there.
- **Reinsurance** (`reinsurance/A`, `reinsurance/B`) was built on its own synthetic cedant, **Corvane Motor**, whose generator lives in `data/corvane/` and writes `data/corvane/output/` (gitignored; run `python data/corvane/generate.py`). Never change its core random draws; new reinsurance extras go in `data/corvane/extras/<track>.py` with their own derived seed. Its checkers are `reinsurance/<A|B>/_lib/checker.py` (routed by `check.py`).
  - **"review reinsurance A|B <n>"**: follow `reinsurance/<A|B>/REVIEW.md` and the problem folder's `REVIEW.md`. Same rules as pricing: in character, ranked, no edits to their files, no corrected formulas or numbers.
  - **"role-play reinsurance B 5"**: play the client CFO as `reinsurance/B/p5_recommendation/REVIEW.md` describes; push back, concede only to good arguments, step out after about 6 exchanges with feedback.
  - Don't open or quote `solutions/` or `reinsurance/*/_lib/reference.py` unless asked for the solution.
  - After changing reinsurance data or reference logic: `python data/corvane/generate.py && python tools/build_reinsurance_A.py` then `python check.py reinsurance A <n> --solution` for n = 1..5 (needs LibreOffice); track B: `python tools/build_reinsurance_B.py && python tools/verify_reinsurance_B.py`.

