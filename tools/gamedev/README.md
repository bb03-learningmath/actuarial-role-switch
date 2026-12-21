# Game development tools

Scripts used to build and test the game layer (`play.py`, `office.py`, `<track>/game.json`) and to record the demo
videos. None of them is needed to play. Run them in a **scratch clone**, never in your working copy, because they
overwrite starter files with the model answers.

`<rot>` is a department key from `ROTATIONS` in `play.py`: `pricing`, `claims`, `reinsurance` or `capital`.

| Script | What it does |
|---|---|
| `labels.py <rot> <A\|B> <n>` | Prints every checker result (section, status, label) for a problem's model answer. Mission specs and card `label:` regexes are written against these names. The output contains solution numbers: never copy them into game text. |
| `gamekit.py` | Helpers for writing a `game.json` in Python: `M` builds a mission, `BOSS` a boss, `card` a decision card, `P` a problem holding its missions. |
| `harness.py <clone> solve <folder> <glob>` | Puts a problem's model answer where the learner works: `solutions/*.xlsx` to `starter.xlsx`, a `starter.py` shim that runs `solutions/solution.py`, and the written answers (`memo.md`, `board_note.md` and so on). |
| `drive.py <clone> <rot> [AB\|A\|B]` | Plays a whole rotation on the model answers: solves each problem, runs `play.py`, answers the decision card (trying each option until `play.py` stops reporting that the files disagree with the call), then runs `review`. Set `CAP=<dir>` to keep the review output and office pages. |
| `demo/capture.sh` | Captures one demo clip's material (see its header). |
| `demo/parts.js`, `demo/trim.py` | Cut the building, plan, comics and passport out of the captured office pages. `parts.js <capdir> "<Dept> · A1"` picks that problem's comic strips by caption. |
| `demo/build_demo.py`, `demo/player.html` | Turn a capture into a time-driven 1280×720 page (`demo/<name>.html`). |
| `demo/rec.js` | Screenshots that page 30 times a second for 20 s. Encode the frames with ffmpeg. |

## Full playthrough check

Corvane's data is generated and gitignored, so generate it first (`python data/corvane/generate.py`) and copy it into
the clone. The `printf` line switches off the Claims A2 PivotTable check, in the clone only: the LibreOffice-built model
workbook has no PivotTable, so Claims A would otherwise fail.

```bash
git clone -q . /tmp/sim && cp -r data/corvane/output /tmp/sim/data/corvane/
printf '\n\ndef xlsx_has_pivot(path):  # TEST STUB\n    return True\n' >> /tmp/sim/claims-analytics/A/shared/checklib.py
python tools/gamedev/drive.py /tmp/sim pricing && python tools/gamedev/drive.py /tmp/sim claims \
 && python tools/gamedev/drive.py /tmp/sim reinsurance && python tools/gamedev/drive.py /tmp/sim capital
```

`drive.py` prints one line per problem, normally ending `PROMOTED: you are now <rank>`, and each review should print
`PASSED`. A problem printed as `???` followed by a full screen is usually fine: the boss cleared during the `card`
command, so the run after it had nothing new to report.

## One demo clip

`capture.sh <name> <rot> <folder> <glob> <card> <base clone> <AB|B> [stub]`: `name` labels the output folders,
`folder` is the department folder, `glob` finds problem 1 inside it, `card` is the option number the model answer
takes on problem 1's card, and `base clone` is the starting state. `AB` records a Core clip (A, then B through to the
stamp); `B` plays A off camera first and records Advanced only. `stub` switches off the Claims A2 PivotTable check.

The base clone is a scratch clone with the earlier floors already played, so the building looks the way a learner
would see it. For Capital, for example: `drive.py /tmp/base pricing`, then `claims` (after the stub), then
`reinsurance`.

```bash
mkdir -p /tmp/demo && cd /tmp/demo
T=/path/to/repo/tools/gamedev
$T/demo/capture.sh capital_B capital capital 'B_internal_model/01_*' 1 /tmp/base B
cp cap_capital_B/o1.html cap_capital_B/office_A.html   # a B-only clip has no Core sign-off page, which parts.js expects
node $T/demo/parts.js $PWD/cap_capital_B "Capital · B1"
python $T/demo/trim.py cap_capital_B/img_strip0.png cap_capital_B/img_strip1.png
# build_demo.py <name> <department> <client> <closing line> <variant label>
python $T/demo/build_demo.py capital_B Capital "Larkspur Motor" "All four stamps: Generalist actuary" "Advanced (B)"
mkdir fr && node $T/demo/rec.js $PWD/demo/capital_B.html $PWD/fr 30 20
ffmpeg -y -framerate 30 -i fr/f%04d.png -vf "scale=1280:720:flags=lanczos,format=yuv420p" \
  -c:v libx264 -preset slow -crf 20 -movflags +faststart demo_capital_advanced.mp4
```
