# actuarial-role-switch

Practice tracks for moving into an actuarial role: four departments, each with a core (A) and an advanced (B) variant. All clients are fictional.

| Track | Variant A (core) | Variant B (advanced) | Client |
|---|---|---|---|
| [`pricing/`](pricing/README.md) | Rate indication, 5 problems | GLM rating plan and rate change, 5 problems | Larkspur Motor (`data/`) |
| [`reinsurance/`](reinsurance/README.md) | Treaty mechanics and burning cost, 5 problems | Simulation pricing and programme design, 5 problems | Corvane Motor, a cedant (`data/corvane/`) |
| [`claims-analytics/`](claims-analytics/README.md) | Claims MI and outliers, 5 problems | Fraud referral model, 5 problems | Harbourline Motor (`data/harbourline/`) |
| [`capital/`](capital/README.md) | Reserve risk, 5 problems | Internal model and stress testing, 5 problems + CRO role-play | Larkspur Motor (`data/`) |

Reinsurance was written against its own cedant, Corvane Motor. Generate its data once with `python data/corvane/generate.py` (about 5 seconds, writes `data/corvane/output/`, not committed).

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

## Playing it as a game

```bash
python play.py
```

`play.py` turns the tracks into one placement in an office building, one floor per department. Each department is a **rotation** with a **Core (A)** and an **Advanced (B)** variant: B opens when A's review passes, and passing B stamps your passport. You start on the ground floor and work up: **Pricing → Claims analytics → Reinsurance → Capital**. Signing off a department's Core (A) also opens the next department's Core, so you can leave an Advanced variant for later. In each variant, every problem is split into short **missions** that end in a **boss** (the brief's real deliverable), and you earn XP and ranks as you go. It runs the same checker as `check.py`, so nothing about the work changes: you still build in `starter.xlsx` / `starter.py` / `memo.md`.

- **What to do next** is always the last thing on the screen (`NEXT`) and the yellow bar on the office page, with the command to type. The first check of a mission shows its full text; later checks show only what is still open. `python play.py mission` shows it all again.
- **Trade words** such as UPR or TPBI are explained the first time you meet them. `python play.py words` lists the ones in your problem, `python play.py words tail` looks one up. They live in `glossary.json`.
- **Missions** are checker sections in bite-sized order, each an email from someone on the engagement. Run `python play.py` after every save; it pays XP for anything newly passing and tells you what's next.
- **Bosses** need every check to pass, plus a **decision card** for the brief's deliberate ambiguity (`python play.py card`). Every option is defensible; the only wrong move is a workbook that disagrees with your call. You can change your call until a check finds every one of the boss's checks passing; then it locks, and the files have to match it.
- **Promotion** after a boss needs 2 of 3 habits, read from the checker: *stated it* (assumption cells written), *linked* (no typed numbers in answer cells), *no flags* (no judgement warnings).
- **Bonuses:** +25 XP if the boss passes on the first check after you've seen it, +15 if you didn't use `python play.py hint` on that problem.
- **Reviews still come from Claude.** After a boss, say `review <track> <A|B> <n>` (e.g. `review claims B 3`), then record the reviewer's Status: `python play.py rate <n> ready|edits|notyet`.
- **Sign-off.** When every boss is down, `python play.py review` scores the rotation. Solid or better with habits at 60%+ stamps your passport; below that you get a development plan and `python play.py redo <n>` restarts the weakest problem (your old files are kept as `*_attempt1.*`). It says what you keep and what you clear, and asks first. `python play.py undo` takes back the last redo or reset.
- **Your calls.** `python play.py calls` lists every decision card you answered, as practice for defending your judgement.
- **Office.** `python play.py office` opens `office.html`: the building, your floor plan, missions, inbox, staff ID, stickers, passport and the latest comic strip. `gallery.html` keeps every strip. Leave the tab open: it updates itself after each command.
- **Sound.** The ♪ button on the office page turns the music on (it starts off) and the effects on or off, with a volume for each. The music follows the scene: one tune per floor, and others for a boss, a finished level and the comic gallery. The same panel plays every tune and effect. Browsers stay silent until you click the page once. With two office tabs open, only the one you used last makes sound.
- **Demos** (20 seconds each, one per variant): Pricing: [Core](media/demo_pricing_core.mp4), [Advanced](media/demo_pricing_advanced.mp4) · Claims analytics: [Core](media/demo_claims_core.mp4), [Advanced](media/demo_claims_advanced.mp4) · Reinsurance: [Core](media/demo_reinsurance_core.mp4), [Advanced](media/demo_reinsurance_advanced.mp4) · Capital: [Core](media/demo_capital_core.mp4), [Advanced](media/demo_capital_advanced.mp4).

If `starter.py` has a typo or a missing function, only the checks that need it fail; the workbook checks still run.

Other commands: `status`, `open`, `switch` (list departments or move to an open one), `reset`. Game state is in `career.json` and `<department>/progress.json`, ignored by git. Design notes: [`GAME_DESIGN.md`](GAME_DESIGN.md).

## Checking your work

```bash
python check.py pricing A 1
python check.py claims B 2
python check.py reinsurance A 3
python check.py capital A 1
```

This prints PASS/FAIL per item, with a hint for each FAIL. Add `--solution` to check the model answer instead. Then type `review pricing A 1` (or `review capital A 1`, `review capital B 1`) to Claude for a manager review. Capital B ends with `role-play capital B 5`.

## Layout

```
data/       Larkspur synthetic data + generator (see data/README.md); data/corvane/ and data/harbourline/ for the other clients
pricing/    pricing track (README, REVIEW protocol, problems)
claims-analytics/  claims track (README; each problem has its own REVIEW.md and checks.py)
reinsurance/       reinsurance track (README, REVIEW protocol per variant, _lib checker)
capital/    capital track (README, REVIEW protocol, problems)
checks/     checker code and reference calculations (reading it = reading the solutions)
tools/      maintainer scripts: build starters/solutions, inspect a workbook
playtest/   test rig: scripted players, damaged-file tests and regression tests (see docs/playtest-1.md)
check.py    checker entry point
play.py     the game layer (missions, XP, ranks, cards, sign-off); office.py draws office.html, sound.js is its sound
*/game.json one per department: missions, cast, cards, ranks
```

Maintainers: `python tools/build_pricing_A.py` (and `build_pricing_B.py`) rebuilds and recalculates the solution workbooks (needs LibreOffice). Add `--starters` only if you mean to overwrite the starter files. The same applies to `python tools/build_capital_A.py` and `python tools/build_capital_B.py`.
