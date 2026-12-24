"""Feed damaged work files to the REAL checker through play.run_checks: does the game survive them?

    python playtest/fuzz_files.py <scratch clone, data generated> <pricing|claims|reinsurance|capital> [A|B]
Overwrites the work files in the clone, so never point it at your own copy.
"""
import shutil
import sys
import time
from pathlib import Path

import openpyxl

clone = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(clone), str(clone / "tools" / "gamedev")]
import play as P  # noqa: E402
from harness import solve  # noqa: E402

assert "scratchpad" in str(clone) or "tmp" in str(clone), "refusing to run outside a scratch clone"


def cells(wb):
    for dn in wb.defined_names.values():
        for sheet, ref in dn.destinations:
            c = wb[sheet][ref.replace("$", "")]
            if not isinstance(c, tuple):
                yield c


def fill(value):
    def f(x):
        wb = openpyxl.load_workbook(x, data_only=True)
        for c in cells(wb):
            try:
                c.value = value
            except AttributeError:
                pass
        wb.save(x)
    return f


def drop_sheets(x):
    wb = openpyxl.load_workbook(x, data_only=True)
    for s in wb.sheetnames[1:]:
        del wb[s]
    wb.save(x)


def rows_cut(x):
    wb = openpyxl.load_workbook(x, data_only=True)
    for ws in wb:
        ws.delete_rows(4, 3)
    wb.save(x)


XLSX = {"blank answers": fill(None), "words in every cell": fill("abc"), "text numbers": fill("1,234"), "minus one": fill(-1), "zero": fill(0),
        "Excel error": fill("#DIV/0!"), "sheets deleted": drop_sheets, "rows deleted": rows_cut,
        "not a workbook": lambda x: x.write_text("hello"), "empty file": lambda x: x.write_bytes(b""), "missing": lambda x: x.unlink()}
PY = {"syntax error": "def (:\n", "empty": "", "missing": None, "raises": "raise ValueError('boom')\n", "calls exit": "import sys\nsys.exit(0)\n"}
rot = P.rotation(sys.argv[2])
t0, n = time.time(), 0
for prob in P.load_game(rot)["problems"]:
    if len(sys.argv) > 3 and prob["letter"] != sys.argv[3]:
        continue
    folder = P.problem_folder(rot, prob)
    x, py = folder / "starter.xlsx", folder / "starter.py"
    sol = next((s for s in sorted((folder / "solutions").glob("*.xlsx")) if s.name != "issues_log.xlsx"), None)

    def attempt(what):
        global n
        n += 1
        try:
            P.run_checks(rot, prob)
        except BaseException as e:  # noqa: BLE001
            tb = e.__traceback__
            while tb.tb_next:
                tb = tb.tb_next
            print(f"{rot['key']} {prob['id']} | {what} | {type(e).__name__}: {str(e)[:110]} | {Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}", flush=True)
    keep_py = py.read_bytes() if py.exists() else None
    if keep_py and x.exists():
        py.write_text("")  # keep the workbook cases fast
    if x.exists() and sol:
        big = sol.stat().st_size > 400_000  # slow to rewrite: structural damage only
        for name, f in XLSX.items():
            if big and name not in ("blank answers", "sheets deleted", "not a workbook", "empty file", "missing"):
                continue
            shutil.copyfile(sol, x)
            try:
                f(x)
            except Exception as e:  # noqa: BLE001
                print("  (fuzzer could not make", name, prob["id"], type(e).__name__, ")")
                continue
            attempt(f"workbook: {name}")
        shutil.copyfile(sol, x)
    if keep_py is not None:
        for name, body in PY.items():
            py.unlink(missing_ok=True)
            if body is not None:
                py.write_text(body)
            attempt(f"starter.py: {name}")
        py.write_bytes(keep_py)
    for t in ("memo.md", "reply.md", "cfo_summary.md", "director_brief.md", "board_note.md", "issues_log.xlsx"):
        if (folder / t).exists():
            old = (folder / t).read_bytes()
            for name, body in {"missing": None, "empty": b"", "not UTF-8": b"caf\xe9 \xff\xfe premium"}.items():
                (folder / t).unlink(missing_ok=True)
                if body is not None:
                    (folder / t).write_bytes(body)
                attempt(f"{t}: {name}")
            (folder / t).write_bytes(old)
print(f"{rot['key']}: {n} damaged submissions in {time.time() - t0:.0f} s")
