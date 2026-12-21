"""Print every checker result (section, status, label) for one problem's model answer.

    python tools/gamedev/labels.py <rotation-key> <A|B> <n>

Use it while writing game.json: mission specs and card `label:` regexes match these names.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import play  # noqa: E402

key, letter, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
res = play.run_checks(play.rotation(key), {"letter": letter, "n": n}, solution=True)
sec = None
for r in res:
    if r[0] != sec:
        sec = r[0]
        print(f"## {sec}")
    print(f"   {r[1]} {r[2][:110]}")
