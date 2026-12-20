"""End-to-end verification for track reinsurance/B.

    python tools/verify_reinsurance_B.py

1. runs data/corvane/generate.py twice: outputs are byte-identical (fixed seed), and the files track A depends on
   are unchanged by the track B extras (compared with a run without data/corvane/extras/reinsurance_b.py)
2. opens every starter.xlsx with openpyxl, and with LibreOffice headless if installed
3. imports every starter.py (must import cleanly even with TODOs)
4. runs  check.py reinsurance B <n> --solution  for every problem: all must pass
5. runs  check.py reinsurance B <n>  on the untouched starters: all must fail cleanly (no crash)
6. runs  check.py reinsurance A <n> --solution: track A still passes
"""
import hashlib
import importlib.util
import pathlib
import shutil
import subprocess
import sys
import tempfile

import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
TRACK = ROOT / "reinsurance" / "B"
ok = True


def step(msg, cond):
    global ok
    ok &= bool(cond)
    print(("  OK    " if cond else "  FAIL  ") + msg)


def digest(folder, exclude=()):
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file() and p.name not in exclude:
            h.update(p.relative_to(folder).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()


B_FILES = ("cat_event_set.csv", "reinsurer_quote_2027.json", "reinsurer_quote_2027.md", "plan_2026_assumptions.csv")

print("1. generator")
with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as c:
    for d in (a, b):
        subprocess.run([sys.executable, str(ROOT / "data" / "corvane" / "generate.py"), "--out", d], check=True, capture_output=True)
    step("two runs give identical files", digest(pathlib.Path(a)) == digest(pathlib.Path(b)))
    step("same as data/corvane/output", (ROOT / "data/corvane/output").exists() and digest(pathlib.Path(a)) == digest(ROOT / "data/corvane/output"))
    # a copy of data/ without the track B extra: everything else must be identical
    data_copy = pathlib.Path(c) / "data"
    shutil.copytree(ROOT / "data" / "corvane", data_copy, ignore=shutil.ignore_patterns("output", "__pycache__", "reinsurance_b.py"))
    out_c = pathlib.Path(c) / "out"
    subprocess.run([sys.executable, str(data_copy / "generate.py"), "--out", str(out_c)], check=True, capture_output=True)
    step("track B extras only ADD files (all other outputs unchanged)",
         digest(out_c) == digest(pathlib.Path(a), exclude=B_FILES))

print("2. starters open")
soffice = shutil.which("soffice") or shutil.which("libreoffice")
for x in sorted(TRACK.glob("p*/starter.xlsx")):
    try:
        wb = openpyxl.load_workbook(x)
        step(f"{x.relative_to(ROOT)} opens in openpyxl ({len(wb.sheetnames)} sheets, {len(wb.defined_names)} names)", True)
    except Exception as e:  # noqa: BLE001
        step(f"{x.relative_to(ROOT)}: {e}", False)
    if soffice:
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run([soffice, "--headless", "--calc", "--convert-to", "xlsx", "--outdir", td, str(x)],
                               capture_output=True)
            step(f"{x.parent.name}/{x.name} opens in LibreOffice", r.returncode == 0 and (pathlib.Path(td) / x.name).exists())

print("3. starter.py files import")
for p in sorted(TRACK.glob("p*/starter.py")):
    spec = importlib.util.spec_from_file_location("s_" + p.parent.name, p)
    try:
        spec.loader.exec_module(importlib.util.module_from_spec(spec))
        step(f"{p.relative_to(ROOT)} imports", True)
    except Exception as e:  # noqa: BLE001
        step(f"{p.relative_to(ROOT)}: {e}", False)


def run_check(track, n, solution):
    args = [sys.executable, str(ROOT / "check.py"), "reinsurance", track, str(n)] + (["--solution"] if solution else [])
    r = subprocess.run(args, capture_output=True, text=True)
    last = [ln for ln in r.stdout.splitlines() if "passed" in ln]
    return r, (last[-1] if last else r.stderr[-300:])


print("4. checker passes on the B solutions")
for n in range(1, 6):
    r, last = run_check("B", n, True)
    step(f"problem {n}: {last}", r.returncode == 0)

print("5. checker on the untouched B starters: fails cleanly")
for n in range(1, 6):
    r, last = run_check("B", n, False)
    step(f"problem {n}: {last}", r.returncode == 1 and "Traceback" not in r.stderr)

print("6. track A still passes")
for n in range(1, 6):
    r, last = run_check("A", n, True)
    step(f"A problem {n}: {last}", r.returncode == 0)

print("\nALL GOOD" if ok else "\nSOMETHING FAILED")
sys.exit(0 if ok else 1)
