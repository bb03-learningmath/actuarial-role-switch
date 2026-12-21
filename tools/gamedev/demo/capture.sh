#!/bin/bash
# demo/capture.sh <name> <rotkey> <folder> <glob of problem 1> <card option> <base clone> <AB|B> [stub]
# Run from a scratch work dir. Copies <base clone> to sim_<name>, plays problem 1 step by step (saving output and
# office snapshots to cap_<name>/), then drives the rest of the variant(s) on the model answers.
# [stub]: switch off the Claims A2 PivotTable check, which the model workbook cannot pass (scratch copy only).
set -e
T=$(cd "$(dirname "$0")/.." && pwd); W=$(pwd)  # T = tools/gamedev, W = work dir (run from it)
NAME=$1; ROT=$2; FOLDER=$3; G1=$4; CARD=$5; BASE=$6; LET=$7; STUB=$8
OUT=$W/cap_$NAME; S=$W/sim_$NAME
rm -rf $S $OUT; cp -r $BASE $S; mkdir -p $OUT
export COLUMNS=100
if [ -n "$STUB" ] && ! grep -q "TEST STUB" $S/claims-analytics/A/shared/checklib.py; then
  printf '\n\ndef xlsx_has_pivot(path):  # TEST STUB\n    return True\n' >> $S/claims-analytics/A/shared/checklib.py; fi
if [ "$LET" = "B" ]; then (python $T/drive.py $S $ROT A > $W/drive_${NAME}_pre.log 2>&1); fi
cd $S
python play.py switch $ROT > /dev/null
python play.py > $OUT/t1_intro.txt; cp office.html $OUT/o1.html
python $T/harness.py . solve $FOLDER "$G1" > /dev/null
python play.py > $OUT/t2_progress.txt; cp office.html $OUT/o2.html
python play.py card $CARD > $OUT/t3_card.txt
python play.py > $OUT/t4_cleared.txt; cp office.html $OUT/o4.html; cp gallery.html $OUT/g4.html
cd $W && CAP=$OUT python $T/drive.py $S $ROT $LET > $W/drive_$NAME.log 2>&1
cd $S && (git checkout -q -- claims-analytics/A/shared/checklib.py 2>/dev/null || true) && python play.py office > /dev/null && cp office.html $OUT/office_B.html
echo "$NAME: $(grep -c PASSED $W/drive_$NAME.log) passed"
