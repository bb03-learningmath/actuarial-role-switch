"""End-to-end verification for track reinsurance/A.

    python tools/verify_reinsurance_A.py

1. runs data/corvane/generate.py twice and checks the outputs are byte-identical (fixed seed)
2. opens every starter.xlsx with openpyxl, and with LibreOffice headless if installed
3. imports every starter.py (it must import cleanly even with TODOs)
4. runs  check.py reinsurance A <n> --solution  for every problem: all must pass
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
TRACK = ROOT / "reinsurance" / "A"
ok = True


def step(msg, cond):
    global ok
    ok &= bool(cond)
    print(("  OK    " if cond else "  FAIL  ") + msg)


def digest(folder):
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(folder).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()


print("1. generator is deterministic")
with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
    for d in (a, b):
        subprocess.run([sys.executable, str(ROOT / "data" / "corvane" / "generate.py"), "--out", d], check=True, capture_output=True)
    step("two runs give identical files", digest(pathlib.Path(a)) == digest(pathlib.Path(b)))
    step("same as data/corvane/output", (ROOT / "data/corvane/output").exists() and digest(pathlib.Path(a)) == digest(ROOT / "data/corvane/output"))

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
            step(f"{x.name} opens in LibreOffice", r.returncode == 0 and (pathlib.Path(td) / "starter.xlsx").exists())

print("3. starter.py files import")
for p in sorted(TRACK.glob("p*/starter.py")):
    spec = importlib.util.spec_from_file_location("s_" + p.parent.name, p)
    try:
        spec.loader.exec_module(importlib.util.module_from_spec(spec))
        step(f"{p.relative_to(ROOT)} imports", True)
    except Exception as e:  # noqa: BLE001
        step(f"{p.relative_to(ROOT)}: {e}", False)

print("4. checker passes on solutions")
for n in range(1, 6):
    r = subprocess.run([sys.executable, str(ROOT / "check.py"), "reinsurance", "A", str(n), "--solution"],
                       capture_output=True, text=True)
    last = [ln for ln in r.stdout.splitlines() if "passed" in ln]
    step(f"problem {n}: {last[-1] if last else r.stderr[-300:]}", r.returncode == 0)

print("\nALL GOOD" if ok else "\nSOMETHING FAILED")
sys.exit(0 if ok else 1)
