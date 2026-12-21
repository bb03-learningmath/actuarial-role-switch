"""Build a time-driven demo player (demo/<rot>.html) from captured play.py output and office snapshots."""
import json, re, sys
from pathlib import Path

rot, title, client, nxt = sys.argv[1:5]
sub = sys.argv[5] if len(sys.argv) > 5 else ""
adv = sub.startswith("Advanced")
cap = Path(f"cap_{rot}").resolve()  # run from the work dir that holds cap_<name>/
T = lambda f: (cap / f).read_text().rstrip("\n").splitlines()

def first_chunk(lines, n):
    return lines[:n]

# t4 ends with the next problem's intro: keep up to the separator after PROMOTED/Next
t4 = T("t4_cleared.txt")
cut = next(i for i, l in enumerate(t4) if l.startswith("  Next:")) + 1
t4 = t4[:cut]
t2 = T("t2_progress.txt")
t1 = T("t1_intro.txt")
rv = T("review_B.txt")
ra = T("review_B.txt" if adv else "review_A.txt")
pa = next(l for l in ra if "PASSED" in l)

scenes = [
    # start, end, step label, layout, command, output lines, image, caption
    dict(t0=0.0, t1=2.4, kind="title"),
    dict(t0=2.4, t1=6.2, step="1 · A problem lands on your desk", layout="stack", cmd="python play.py", out=t1[:t1.index(next(l for l in t1 if l.startswith(" MISSION"))) + 2], img="img_strip0.png"),
    dict(t0=6.2, t1=9.4, step="2 · Do it in Excel + Python, the checker ticks missions", layout="side", cmd="python play.py", out=t2,
         img="img_plan2.png", pre="# filled starter.xlsx and starter.py, saved"),
    dict(t0=9.4, t1=11.9, step="3 · The boss: make the judgement call", layout="full", cmd="python play.py card", out=T("t3_card.txt")),
    dict(t0=11.9, t1=15.0, step="4 · Boss cleared: XP, promotion and a new comic", layout="stack", cmd="python play.py", out=t4, img="img_strip1.png"),
    dict(t0=15.0, t1=17.6, step="5 · Finish Advanced (B): the passport stamp" if adv else "5 · Sign off Core (A), unlock Advanced (B), finish B", layout="side", cmd="python play.py review", out=rv,
         img="img_buildingB.png", pre="# ... 4 problems later" if adv else "# ... 9 problems later", note=pa.strip()),
    dict(t0=17.6, t1=20.0, kind="end", img="img_passport.png", img2="img_stripB.png"),
]

def cls(l):
    if re.search(r"PASSED|PROMOTED|\[x\]", l): return "g"
    if re.search(r"BOSS|DECISION CARD|ON HOLD", l): return "a"
    if l.startswith("====") or l.startswith("----"): return "d"
    if re.match(r"\s+(\w+): \"", l): return "q"
    if re.search(r"ACTUARIAL ROLE SWITCH|^ MISSION|^ PROBLEM|REVIEW:", l): return "h"
    if re.search(r"\[ \]|hint:", l): return "r"
    if re.match(r"\s+\d\. ", l): return "o"
    return ""

for s in scenes:
    if "out" in s:
        s["out"] = [[cls(l), l] for l in s["out"]]

page = (Path(__file__).parent / "player.html").read_text()
page = page.replace("__DATA__", json.dumps(dict(scenes=scenes, sub=sub, title=title, client=client, nxt=nxt, cap=str(cap),
                                               building0="img_building0.png")))
Path("demo").mkdir(exist_ok=True); Path(f"demo/{rot}.html").write_text(page)
print("wrote", f"demo/{rot}.html")
