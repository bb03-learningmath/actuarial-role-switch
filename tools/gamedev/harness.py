"""Test harness: in a scratch clone, 'solve' a problem by putting the model answer where the learner works.

    python harness.py <clone> solve <rotation> <problem-folder-glob>
"""
import shutil, sys
from pathlib import Path

SHIM = '''import pathlib as _p, runpy as _r
_g = _r.run_path(str(_p.Path(__file__).resolve().parent / "solutions" / "solution.py"))
globals().update({k: v for k, v in _g.items() if not k.startswith("__")})
'''

def solve(folder: Path, parts=("xlsx", "py", "text")):
    sol = folder / "solutions"
    if "xlsx" in parts:
        for x in sol.glob("*.xlsx"):
            # issues_log.xlsx keeps its name; any other answer workbook stands in for starter.xlsx
            shutil.copyfile(x, folder / (x.name if x.name == "issues_log.xlsx" else "starter.xlsx"))
    if "py" in parts and (sol / "solution.py").exists():
        (folder / "starter.py").write_text(SHIM)
        import subprocess
        subprocess.run([sys.executable, "starter.py"], cwd=folder, capture_output=True, timeout=900)
        for png in sol.glob("*.png"):
            shutil.copyfile(png, folder / png.name)
    if "text" in parts:
        for name in ("memo.md", "reply.md", "cfo_summary.md", "director_brief.md", "board_note.md"):
            if (sol / name).exists():
                shutil.copyfile(sol / name, folder / name)

if __name__ == "__main__":
    clone, cmd, rot, pat = sys.argv[1:5]
    parts = sys.argv[5].split(",") if len(sys.argv) > 5 else ("xlsx", "py", "text")
    hits = sorted(Path(clone, rot).glob(pat))
    assert len(hits) == 1, hits
    solve(hits[0], parts)
    print("solved", hits[0].relative_to(clone), parts)
