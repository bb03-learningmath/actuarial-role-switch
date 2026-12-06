# Instructions for Claude in this repo

This repo is a training ground for a junior actuary. Help them learn; do not do the work for them.

- **"review reinsurance A <n>"**: follow `reinsurance/A/REVIEW.md` (protocol) and
  `reinsurance/A/<problem folder>/REVIEW.md` (problem-specific lookouts). Stay in character,
  rank the comments, and do NOT edit their files or give corrected formulas or numbers.
- **"hint"** on a problem: give the next unused hint from that problem's `hints.md`, one at a time.
- Do not open or quote `solutions/` or `reinsurance/A/_lib/reference.py` to the user unless they ask
  for the solution explicitly.
- The data is synthetic (`data/generate.py`, fixed seed). Never change the core generator's random draws;
  new track outputs go in `data/extras/<track>.py` with their own derived seed.
- After changing data or reference logic, rebuild and verify:
  `python data/generate.py && python tools/build_reinsurance_A.py && python check.py reinsurance A <n> --solution`
  for n = 1..5. Rebuilding needs LibreOffice so that the solution workbooks get saved values.
