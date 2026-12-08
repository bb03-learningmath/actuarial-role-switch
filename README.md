# actuarial-role-switch

Practice tracks for moving into an actuarial role. Four role tracks share one synthetic motor insurer, **Larkspur Motor Insurance** (fictional):

| Track | Status |
|---|---|
| [`pricing/`](pricing/README.md) | **A: Rate indication**, 5 problems · **B: GLM rating plan and rate change**, 5 problems |
| `reinsurance/` | not yet built |
| `capital/` | not yet built |
| `claims-analytics/` | not yet built |

## Setup (Windows 11)

Install Python 3.11+ from python.org (tick "Add python.exe to PATH"). Then, in a terminal in this folder:

```bash
py -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

The data is already in `data/`. To rebuild it (same numbers every time):

```bash
python data/generate.py
```

## Checking your work

```bash
python check.py pricing A 1
```

This prints PASS/FAIL per item, with a hint for each FAIL. Add `--solution` to check the model answer instead. Then type `review pricing A 1` to Claude for a manager review.

## Layout

```
data/       shared synthetic data + generator (see data/README.md)
pricing/    pricing track (README, REVIEW protocol, problems)
checks/     checker code and reference calculations (reading it = reading the solutions)
tools/      maintainer scripts: build starters/solutions, inspect a workbook
check.py    checker entry point
```

Maintainers: `python tools/build_pricing_A.py` (and `build_pricing_B.py`) rebuild and recalculate the solution workbooks (needs LibreOffice). Add `--starters` only if you mean to overwrite the starter files.
