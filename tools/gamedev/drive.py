"""Drive a full playthrough of one department in a scratch clone, using the model answers."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import solve

clone = Path(sys.argv[1]); rot = sys.argv[2]; letters_ = sys.argv[3] if len(sys.argv) > 3 else "AB"
def play(*a):
    r = subprocess.run([sys.executable, "play.py", *a], cwd=clone, capture_output=True, text=True, timeout=1800)
    return r.stdout + r.stderr
print(play("switch", rot).strip())
g = None
sys.path.insert(0, str(clone)); import play as P
R = P.rotation(rot)
g = json.loads(P.game_path(R).read_text())
for v in letters_:
    if v not in R["tracks"]:
        continue
    for prob in [p for p in g["problems"] if p["letter"] == v]:
        folder = P.problem_folder(R, prob)
        solve(folder)
        out = play()
        card = next((m for m in prob["missions"] if m.get("boss")), {}).get("card")
        if card:
            # the card locks once the checks have passed, so find the option the model answer follows first
            rows = P.run_checks(R, prob)
            fits = [i for i in range(len(card["options"])) if not P.card_mismatch(R, prob, card, i, rows)]
            play("card", str(fits[0] + 1))
            out = play()
        promo = [l.strip() for l in out.splitlines() if "[x] BOSS" in l or "PROMOTED" in l or "ON HOLD" in l or "Boss:" in l]
        print(f"{prob['id']}: " + " | ".join(promo) if promo else f"{prob['id']}: ???\n{out}")
    rv = play("review"); print(rv)
    import os, shutil
    cap = os.environ.get("CAP")
    if cap:
        Path(cap, f"review_{v}.txt").write_text(rv); shutil.copyfile(clone / "office.html", Path(cap, f"office_{v}.html"))
        if v == "A":
            Path(cap, "t_B_intro.txt").write_text(play())
