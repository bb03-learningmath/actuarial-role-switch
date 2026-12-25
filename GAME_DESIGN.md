# Game design

`python play.py` turns the role tracks into one placement: an office building with one floor per department.
Pricing and Capital work on Larkspur Motor Insurance, Claims analytics on Harbourline Motor, and Reinsurance for a
cedant, Corvane Motor. All four departments have both variants. It borrows its
mechanics from `actuarial-excel-trio` (missions, bosses, decision cards, habits, a review gate, an office
page) and adapts them to this repo, where the tracks are different roles rather than a ladder.

## Shape

| Trio | Here |
|---|---|
| Course 0–3, unlocked in order | **Departments**, worked from the ground floor up: Pricing → Claims analytics → Reinsurance → Capital. A department's Core (A) opens when the previous department's Core is signed off, so Advanced variants never block the next floor. `play.py switch` moves between open floors |
| One course per level | Each department has **Core (A)** and **Advanced (B)**. A is open; B opens when A's review passes; passing the last variant stamps the passport |
| Ranks per course | Ranks per rotation (`game.json` → `ranks`), one promotion per boss |
| Career rank | **Career title** from passport stamps: New joiner → Specialist → … → Generalist actuary |
| `work.xlsx` copied from the starter | You work in `starter.xlsx` / `starter.py` / `memo.md` as before; `redo` restores them from git |
| Course `check.py` with item results | The existing checker, run quietly: `Report` records `(section, status, label, hint)`. Reinsurance's `_lib/checker.py` and Claims' per-problem `checks.py` (with `shared/checklib.py`) have their own `Report`; `play.py` swaps in a recording subclass |
| Sam's review | The department's reviewer, by Claude (`review <track> <A|B> <n>`); `play.py rate N ready/edits/notyet` records its Status |
| Inspections (new data on a finished model) | Not yet. They need variant data from a **new** generator script with its own seed (see CLAUDE.md) |

## Missions

A mission is a list of check specs matched against the checker's results:

- `"Written premium"`: every check in sections whose name starts with this (case-insensitive).
- `"Inputs::^(Comm|PremTax) ="`: only checks in that section whose label matches the regex.
- `"*"`: everything (bosses use this).

A mission is done when it matches at least one check and none of them FAIL, and the workbook opened
cleanly. Missions are paid in any order; the one shown is the first not done. WARNs never block a mission.

## Bosses, cards, habits

- The boss is done when every check passes, the decision card is answered and the workbook agrees with
  the card (`text:`, `num:lo:hi`, `num:other`, `date:YYYY-MM-DD`, or `label:REGEX`, matched against the
  checker's result labels, which is how the Reinsurance cards read the learner's choice). Cards follow the trio's rule: every option
  is defensible.
- **First try**: the boss passes on the first check after it was shown. A card that disagrees with the files counts as a failed check.
  The card locks (`card_locked`) at the first check where all the boss's checks pass, so the call can't be changed to fit the result; `redo` opens it again. Clearing the last mission and the
  boss in the same run counts.
- **Habits** (from the checker): *stated* = every check whose label mentions "assumption" or "rationale"
  passes; *linked* = no "typed numbers" WARN; *no flags* = no other WARN. Promotion needs `habit_gate` (2).

## XP

Missions 10–30, bosses 50–60, +25 first try, +15 no hints, +10 for making the call on the card.
Redo clears pay nothing but count in the next review.

## One next step, short screens, undo

- `next_step()` in `play.py` decides the single next action. Every terminal screen ends with it (`show_next`) and the
  office page shows it in the bar at the top. New states belong there, not in extra "run this" lines elsewhere.
- `show_mission(brief=True)` is used once a mission is in `prog["seen"]`. Up to three new trade words from
  `glossary.json` are explained per mission (`prog["words"]` remembers which).
- `redo` and `reset` list what is kept and cleared, then ask. `redo` needs a cleared boss: a problem redone before its
  first clear would lose its XP for good. `undo` reads `prog["undo"]` (redo) or `progress_before_reset.json` (reset),
  and keeps the files made since.
- While only the card is open or disagrees, the player isn't "stuck" and isn't sent to the hints.
- If a checker crashes on the learner's files, `run_checks` keeps the finished sections and adds a "Checker stopped" row.
- After changing the game layer: `python -m unittest playtest.test_game`.

## Sound

- `sound.js` synthesises every tune and effect in the browser and is placed inside both pages, so there are no audio files and nothing to download.
- A command names its sounds with `cue("tick")`; the names are the keys of `FX`. `office.draw` writes them, the scene and the page's
  contents to `office_live.js`. An open office page loads that file every 2 seconds and swaps its contents without a reload, because a reload would stop the music.
- `office.scene()` picks the tune: `signoff` when a level has no missions left, `boss` when a boss is next, otherwise the department key. A new
  department needs an entry in `TRACKS`.
- Failure sounds are short and soft, and none is a buzzer: checking unfinished work is normal use.
- After a change: `node playtest/sound.js <office.html>` measures every sound, and `node playtest/live.js <rig base> <name>` plays through the scenes with a tab open.

## Review (sign-off)

`python play.py review` scores the active variant. Per problem: 2 first try, 1 no hints, 1 per habit (6), plus Priya's Status if recorded (ready 2, edits 1,
not yet 0, out of 2). Fraction → Exceptional 85%+, Strong 65%+, Solid 43%+, else Developing. Pass bar in
`game.json` → `pass`. Below it, a development plan names the two weakest problems.

## Office and comics

`office.py` draws `office.html` after every run: the building (floors, Core/Advanced rooms, a lift with
your pin), the current floor plan (one desk per problem), missions, KPI scorecard, staff ID, stickers,
passport, inbox with a mood portrait, the latest comic and an audit desk. Comic strips are saved in
`progress.json` when a problem starts, when a boss clears and at each sign-off; `gallery.html` shows them all.
Strip lines come from `game.json` (`intro`, the boss `scene`/`story`), so they must not quote numbers from `solutions/`.

## Demo videos

`media/demo_<department>_core.mp4` and `media/demo_<department>_advanced.mp4` (eight clips, 20 s each) replay real
`play.py` output and office snapshots from a scripted playthrough on the model answers in a scratch clone. Each
starts from the state a learner would be in: earlier floors signed off, and Core done before an Advanced clip.

## Why this order

Pricing introduces the chain ladder and GLMs. Claims B's logistic regression is a GLM, and Claims A is the gentlest
track, so it follows. Reinsurance B is the first numpy simulation, which Capital's bootstrap then needs. Capital ends on
a board note, so it works as the capstone.

## A variant that isn't written yet

Give it `"building": true` in `game.json` → `variants` (or just no problems). It shows as a hatched room, never
opens, and the passport stamp waits for it. When the track lands, add its problems and drop the flag.

## Adding a rotation

1. Build the track and its checker as usual (`checks/<track>_<letter>.py` with `collect(n)` returning a quiet
   `Report`, like `checks/pricing_A.collect`).
2. Add it to `ROTATIONS` in `play.py` (`tracks: {letter: (folder, module)}`; module `None` means a
   `<track>/<letter>/_lib/checker.py` like Reinsurance's, and `"claims"` a `checks.py` per problem folder).
   Its place in `ROTATIONS` is its place in the unlocking order.
3. Write `<track>/game.json` (copy `pricing/game.json`): `variants`, cast (with `looks` for the portraits), ranks, and problems with `letter`, whose missions whose specs match the
   checker's section names. Run every problem's solution through `play.py` in a scratch clone to confirm
   each mission can complete.
