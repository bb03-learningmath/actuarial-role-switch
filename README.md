# actuarial-role-switch

Practice tracks that simulate a year-one actuarial analyst in different roles, all on
**one synthetic UK motor insurer** (the "cedant", Corvane Motor). Each track is a set of
realistic problems: an email brief with a deadline and a deliberate ambiguity, a starter
workbook and/or Python file, escalating hints, an automatic checker, model solutions,
and an in-character review.

| Track | Variant | Status |
|---|---|---|
| Reinsurance | A: Treaty mechanics and burning cost | ready ([reinsurance/README.md](reinsurance/README.md)) |
| Reinsurance | B: Simulation pricing and programme design | ready ([reinsurance/README.md](reinsurance/README.md#variant-b-simulation-pricing-and-programme-design)) |
| Three further role tracks | - | to be added (they will reuse `data/`) |

## Setup (Windows 11, Microsoft 365)

```bash
python -m pip install -r requirements.txt
```

```bash
python data/generate.py
```

The generator takes about 10 seconds and writes `data/output/` (not committed; same seed, so the files
are identical every time). See [data/README.md](data/README.md).

## Working a problem

1. Read `brief.md`. Decide on and record the assumption it forces you to make (green cell).
2. Work in `starter.xlsx` (save it in Excel) and/or `starter.py`.
3. Check your work:

```bash
python check.py reinsurance A 1
```

4. Stuck? `hints.md` has three hints, each more explicit than the last. Take one at a time.
5. When the checker passes, ask Claude: **review reinsurance A 1** (or **review reinsurance B 1**). You get
   ranked comments from a reinsurance manager, not the answers. Variant B, problem 5 adds a client role-play:
   **role-play reinsurance B 5**.
6. Compare with `solutions/` last.

Tip: commit your work on your own branch before you start, so you can always get back to the clean starter
(`git checkout -- <file>`).

## Repo layout

```
check.py                     one checker for all tracks:  python check.py <track> <variant> <n>
data/generate.py             shared synthetic data (fixed seed) + track extras in data/extras/
reinsurance/A/pN_*/          one folder per problem (B the same)
reinsurance/A/_lib/          reference model + checker (spoilers)
tools/build_reinsurance_A.py rebuilds starter/solution workbooks from data/output
tools/build_reinsurance_B.py reruns the B solutions and rebuilds their workbooks
tools/verify_reinsurance_*.py end-to-end checks (generator, starters, checker on solutions)
```
