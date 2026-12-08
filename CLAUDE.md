# Instructions for Claude in this repo

This repo is a training ground for a junior actuary. Help them learn; do not do the work for them.

- **"review reinsurance A <n>"**: follow `reinsurance/A/REVIEW.md` (protocol) and
  `reinsurance/A/<problem folder>/REVIEW.md` (problem-specific lookouts). Stay in character,
  rank the comments, and do NOT edit their files or give corrected formulas or numbers.
- **"review reinsurance B <n>"**: follow `reinsurance/B/REVIEW.md` and `reinsurance/B/<problem folder>/REVIEW.md`,
  same rules as A.
- **"role-play reinsurance B 5"**: play the client CFO as described in `reinsurance/B/p5_recommendation/REVIEW.md`.
  Push back realistically, concede only to good arguments, step out after about 6 exchanges and give feedback.
- **"hint"** on a problem: give the next unused hint from that problem's `hints.md`, one at a time.
- Do not open or quote `solutions/` or `reinsurance/*/_lib/reference.py` to the user unless they ask
  for the solution explicitly.
- The data is synthetic (`data/generate.py`, fixed seed). Never change the core generator's random draws;
  new track outputs go in `data/extras/<track>.py` with their own derived seed.
- After changing data or reference logic, rebuild and verify:
  `python data/generate.py && python tools/build_reinsurance_A.py && python check.py reinsurance A <n> --solution`
  for n = 1..5. Rebuilding needs LibreOffice so that the solution workbooks get saved values.
  Track B: `python tools/build_reinsurance_B.py && python tools/verify_reinsurance_B.py`
  (`--starters` on the builder overwrites starter workbooks: only when the starter layout changes).
