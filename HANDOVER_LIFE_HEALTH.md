# Handover: building a life and health version

This note is for a fresh Claude session asked to build a game like this one for life and health insurance. It says
what this repo contains, which parts to reuse, the rules the content follows, what went wrong while building it,
and a draft design for the life and health version. The draft design is a proposal: confirm it with the user before
building.

Read these alongside it, all in this repo: `GAME_DESIGN.md` (game mechanics in detail), `CLAUDE.md` (the rules every session in this
repo follows), `README.md` (the learner's view) and `tools/gamedev/README.md` (test and demo tooling).

## 1. What this repo is

A self-study course for a maths and stats graduate moving into general insurance actuarial work, played as a
placement in an office building. There are four departments, one floor each, unlocked in this order:

| Floor | Department | Core (A) | Advanced (B) | Fictional client |
|---|---|---|---|---|
| 1 | Pricing | Rate indication | GLM rating plan and rate change | Larkspur Motor |
| 2 | Claims analytics | Claims MI and outliers | Fraud referral model | Harbourline Motor |
| 3 | Reinsurance | Treaty mechanics and burning cost | Simulation pricing and programme design | Corvane Motor |
| 4 | Capital | Reserve risk | Internal model and stress testing | Larkspur Motor |

Each department has two variants, Core (A) and Advanced (B), with five problems each. A problem is a short email
brief with a deliberate ambiguity, plus a starter Excel workbook and/or Python file that the learner completes. A
checker marks the files.

`python play.py` is the game over that checker. Its terms, used throughout this note:
- **Mission**: one slice of a problem (a few related checks). It pays XP when all its checks pass.
- **Boss**: the last mission of each problem, the deliverable the brief asked for. It needs every check to pass.
- **Decision card**: the boss's judgement call on the brief's ambiguity. The learner picks an option, and the boss
  clears only when the files agree with it.
- **Habits**: stating assumptions, linking cells instead of typing numbers, and avoiding checker warnings. A boss
  promotes the learner one rank only with two of the three.
- **Review**: `play.py review` scores a finished variant and signs it off. Signing off Core opens that floor's
  Advanced variant and the next floor's Core. Signing off both variants stamps a **passport**; the career title
  rises with each stamp, up to "Generalist actuary" at four.
- The office page (`office.html`) and comic strips illustrate all of this. Claude plays each department's manager
  for in-character reviews, and the client in a role-play at problem 5 of each Advanced variant.

`GAME_DESIGN.md` has the exact rules and XP values.

The learner profile in `CLAUDE.md` belongs to this user. Ask whether it still holds for the new course.

## 2. What to reuse

Recommendation: build the life and health course in a **new repository** and copy the game engine into it. Mixing two
practice areas in one building would break the single career path (one passport, four stamps).

The new session needs read access to this repo (`bb03-learningmath/actuarial-role-switch`) to copy files; ask the
user to attach it.

Copy as is:
- `play.py`, `office.py`: the game and the illustrated office page.
- `check.py` and `checks/common.py`: the command-line router and the `Report` class that checkers record results in.
- `GAME_DESIGN.md`, and one track's `REVIEW.md` (for example `capital/REVIEW.md`) as a template for the manager
  persona and review protocol.
- `tools/inspect_workbook.py`: lists a workbook's named cells as FORMULA / TYPED / EMPTY, which reviews rely on.
- `tools/gamedev/`: the playthrough driver, solve harness, `game.json` helpers and the demo-video pipeline.

Change in `play.py` and `office.py` (everything below is hard-coded for general insurance):
- `ROTATIONS` in `play.py`: one entry per department, in unlock order.
- `CAREER_TITLES` in `play.py` (ends at "Generalist actuary") and the `stamps .../4` in the status line `play.py`
  prints, if the floor count changes.
- `FLOOR_ORDER` in `office.py` (top floor first) and the "Larkspur, Corvane ... are fictional" footer.
- The usage text at the top of `play.py`, which lists the department keys.

`play.py` runs each track's checker through an adapter that collects its results. The standard one imports
`checks/<dept>_<A|B>.py` and calls `collect()`. Delete the other two, `_lib_checker` (Reinsurance) and
`_claims_checks` (Claims analytics): they exist only because those tracks were built in separate sessions with their
own checker designs. In the new repo, give every track the layout in section 3 and the checker interface in section 4.

`play.py redo N` restores a problem's starter files from git, so files the learner creates (memos, logs) are moved
aside to `_attemptN` copies instead. Keep that behaviour if a new track has the learner create files.

## 3. How a track is built

Each track follows the same contract, and the game depends on it.

```
<department>/
  README.md
  REVIEW.md       the manager persona and review protocol (and any role-play), read by Claude
  game.json       the missions, bosses, cards, cast, ranks and story lines for play.py
  A_<topic>/01_<slug>/ ... 05_<slug>/
    brief.md      email from the manager: task, deadline, deliverables, one deliberate ambiguity
    starter.xlsx  named yellow answer cells on an Outputs/Answers sheet; inputs on other sheets
    starter.py    functions with TODO bodies and fixed signatures (the checker imports them)
    hints.md      "## Hint 1: ..." blocks, read by python play.py hint
    rubric.md     scoring for any written part (memo, note, two sentences)
    solutions/    solution.xlsx (recalculated), solution.py, and memo/board_note answers
  B_<topic>/...

Repo level:
checks/<dept>_<A|B>.py         the checker; exposes run() and collect(n, solution=False)
checks/<dept>_<A|B>_spec.py    named cells, allowed choices, tolerances
checks/reference_<dept>_<A|B>.py  the reference calculation the checker compares against
tools/build_<dept>_<A|B>.py    builds the starter and solution workbooks; recalculates with LibreOffice
data/generate.py               synthetic data
```

Rules carried over from this repo, which the user agreed to:
- **Never do the learner's work.** Reviews point and ask; they never give the formula, the code or a number from
  `solutions/`. Game text (missions, cards, comic lines) never contains solution numbers.
- **Data is append-only.** `data/generate.py` uses one random stream per table. Never change an existing output,
  because every track's answers depend on it. New tables get new streams.
- **The checker reads cached values** (`openpyxl`, `data_only=True`), so solution workbooks must be recalculated
  (LibreOffice headless) and the learner must save in Excel.
- **Model answers pass every check and starters fail.** Verify both whenever a checker or solution changes.
- Excel is Microsoft 365 on Windows 11: give Windows paths and shortcuts. Introduce a new tool (Data Tables, Goal
  Seek, LET, numpy simulation) only when a problem needs it, with a short primer.

## 4. What a checker must emit for the game to work

`play.py` reads the checker's results as `(section, status, label, hint)` and matches them by name, so the checker's
wording is part of the game's interface.

- **Sections** become missions. A mission spec is a section-name prefix, optionally `::label regex`
  (`"Scenarios::^S1_"`). Renaming a section or label can silently break a mission: after any change, run
  `python tools/gamedev/labels.py <dept> <A|B> <n>` and a full playthrough.
- A checker opens a section with `rep.section("Name")` and records results with `rep.check(ok, label, hint)` and
  `rep.warn(label, hint)`. `run()` prints the report for `check.py`; `collect(n, solution=False)` returns a quiet
  `Report` (no printing) whose `.results` holds the tuples above, for `play.py`.
- A boss's spec is `"*"`, meaning every check. Sections starting with `Workbook` hold the open/named-cells/has-values checks. They gate every mission and are left
  out of the boss's `*`.
- **The decision card reads a label.** Give each brief's ambiguity a named cell with a data-validation list (for
  example `Capital_Basis`), and have the checker emit a passing check labelled `Capital_Basis = <choice>`. Each card option in
  `game.json` then has a `match` such as `label:^Capital_Basis = Expected loss` (see `capital/game.json`). Every option must be defensible. The checker should
  accept any listed choice and compute the dependent answer on that basis.
- **Habits come from labels.** "Stated" (assumptions written down) counts checks whose label mentions assumption, explained, rationale, reason or
  decision. "Linked" fails on a WARN containing "typed numbers", "hard-coded" or "not formulas". Any other WARN loses
  "no flags". Emit those checks deliberately: an "assumption stated" check per ambiguity, and a typed-numbers WARN
  on answer cells.

## 5. Lessons from building this one

- Build every track to one checker design from the start. Three designs grew up here, and merging them cost two
  adapters and several fixes.
- Shared files conflict when tracks are built on parallel branches. `check.py`, `CLAUDE.md`, `README.md`,
  `requirements.txt` and `data/README.md` each conflicted on every merge. Keep each track's registration to one line
  in each of them.
- A model answer built in LibreOffice cannot contain an Excel PivotTable, so a "used a PivotTable" check can only
  be tested by stubbing it in a scratch clone. Prefer checks a model answer can pass.
- A separate fictional client per department kept data generators independent and made merges painless.
- Write `game.json` from a small Python script (`tools/gamedev/gamekit.py`) rather than by hand, and write the
  missions against `labels.py` output from the model answers.
- Test the game on the model answers end to end with `tools/gamedev/drive.py`. Every boss should promote and every
  review should pass; a playthrough is the only check that a mission spec, a card regex and an unlock all work together.
- Check each demo clip frame by frame before encoding. The first set here showed another department's comics.
- This environment's network cannot reach most websites, including actuarial bodies' table downloads. Plan on
  synthetic tables (section 7).

## 6. Draft design for life and health

To confirm with the user. Four departments, each with Core (A) and Advanced (B), five problems each.

Each Advanced variant ends, as here, with a client role-play at problem 5.

| Floor | Department | Core (A) | Advanced (B) |
|---|---|---|---|
| 1 | Experience analysis | Mortality and lapse A/E study: exposure, actual vs expected by band, credibility | Poisson GLM for mortality or lapse; select vs ultimate; a basis recommendation |
| 2 | Protection pricing | Term assurance premium from a table: commutation or cashflow, expenses, profit margin | Profit test: cashflows, reserves, IRR, NBV, sensitivities; critical illness or income protection add-on |
| 3 | Health | Group medical claims: completion factors (IBNR), PMPM cost, trend, renewal rate | Claims cost model by cell, high-cost claimant pooling, a renewal negotiation role-play |
| 4 | Valuation and capital | Reserving: BEL by policy, IFRS 17 GMM building blocks (BEL, risk adjustment, CSM roll-forward) | Solvency II life stresses (mortality, longevity, lapse up/down/mass, expense), aggregation, an ORSA board note |

Why this order: experience analysis produces the assumptions pricing uses; pricing builds the cashflow engine that
valuation reuses; health sits in the middle as the claims-heavy floor; valuation and capital is the capstone, like
Capital here.

Candidate deliberate ambiguities (good decision cards):
- Age definition: last birthday vs nearest birthday.
- A/E by lives vs by amounts.
- Exposure: central vs initial.
- What counts as a lapse (non-payment within the grace period, paid-up policies).
- Profit criterion: IRR vs NBV, and at which risk discount rate.
- Completion factors: which months are too immature to trust.
- Trend: annual vs compounding, and which year it is applied from.
- IFRS 17 risk adjustment: confidence level vs cost of capital.
- Mass lapse stress: which policies it applies to.

Alternative layouts to offer the user: a pensions and annuities floor (longevity, bulk annuity pricing) in place of
Health; or separate life and health buildings, four floors each.

## 7. Data

Plan one synthetic client per department, as here: for example a protection writer, a group health insurer and a
life company with an in-force book. Names must be invented; check they don't match a real insurer.

The standard tables (CMI, SOA, national life tables) can't be downloaded here. Generate a mortality basis from a
Gompertz–Makeham law with stated parameters, label it synthetic in `data/README.md`, and simulate deaths and lapses
from it with a deliberate gap between the "true" and the "expected" basis, so that A/E studies find something.

## 8. Build order

1. Agree the design (section 6) and the clients with the user. Write the new repo's `CLAUDE.md` first, with the rules in
   section 3 and the learner profile.
2. Copy the engine (section 2) and strip the general-insurance specifics.
3. Write `data/generate.py` with one stream per table. Commit the outputs if they are small.
4. Build one variant (floor 1, Core) end to end: briefs, starters, spec, reference, checker with `collect()`, build
   tool, solutions, `REVIEW.md`. Check that model answers pass and starters fail.
5. Write its `game.json` with `gamekit.py` against `labels.py` output, add it to `ROTATIONS`, and run
   `drive.py` in a scratch clone (a throwaway `git clone` of the repo, because the tools overwrite starter files
   with the model answers; see `tools/gamedev/README.md`).
6. Repeat per variant. Mark variants that aren't written yet with `"building": true` in `game.json` so the building
   can be played before it is complete.
7. Record demos with `tools/gamedev/demo/` once a department has both variants.

## 9. Prompt to start the fresh session

Create the new repository first (or ask the fresh session to offer one), then start the session on it with:

```
I want to build a life and health insurance version of my actuarial-role-switch game, in this new repo.
Attach bb03-learningmath/actuarial-role-switch and read HANDOVER_LIFE_HEALTH.md, GAME_DESIGN.md, CLAUDE.md and
tools/gamedev/README.md there first. Then propose the departments, clients and problem list (section 6 is a starting point) and wait
for my go-ahead before building anything.
```
