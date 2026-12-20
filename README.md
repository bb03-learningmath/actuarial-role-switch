# actuarial-role-switch

Practice tracks for moving into an actuarial role. Four role tracks share one synthetic motor insurer, **Larkspur Motor Insurance** (fictional):

| Track | Status |
|---|---|
| [`pricing/`](pricing/README.md) | **A: Rate indication**, 5 problems |
| `reinsurance/` | not yet built |
| [`capital/`](capital/README.md) | **A: Reserve risk**, 5 problems; **B: Internal model and stress testing**, 5 problems + CRO role-play |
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
python check.py capital A 1
```

This prints PASS/FAIL per item, with a hint for each FAIL. Add `--solution` to check the model answer instead. Then type `review pricing A 1` (or `review capital A 1`, `review capital B 1`) to Claude for a manager review. Capital B ends with `role-play capital B 5`.

## Layout

```
data/       shared synthetic data + generator (see data/README.md)
pricing/    pricing track (README, REVIEW protocol, problems)
capital/    capital track (README, REVIEW protocol, problems)
checks/     checker code and reference calculations (reading it = reading the solutions)
tools/      maintainer scripts: build starters/solutions, inspect a workbook
check.py    checker entry point
```

Maintainers: `python tools/build_pricing_A.py` rebuilds and recalculates the solution workbooks (needs LibreOffice). Add `--starters` only if you mean to overwrite the starter files. The same applies to `python tools/build_capital_A.py` and `python tools/build_capital_B.py`.
