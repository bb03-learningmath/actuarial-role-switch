"""Small helpers shared by every problem's checks.py (not something you need to edit)."""
import importlib.util
import math
import sys
import traceback
from pathlib import Path

import openpyxl

PASS = "PASS"
FAIL = "FAIL"


class Report:
    def __init__(self, title):
        self.title = title
        self.n_pass = 0
        self.n_fail = 0
        print("=" * 72)
        print(title)
        print("=" * 72)

    def check(self, ok, label, hint=""):
        if ok:
            self.n_pass += 1
            print(f"  PASS  {label}")
        else:
            self.n_fail += 1
            print(f"  FAIL  {label}")
            if hint:
                for line in hint.strip().splitlines():
                    print(f"        -> {line}")
        return bool(ok)

    def info(self, msg):
        print(f"  INFO  {msg}")

    def section(self, name):
        print(f"\n-- {name}")

    def summary(self):
        total = self.n_pass + self.n_fail
        print("\n" + "-" * 72)
        verdict = "ALL CHECKS PASSED" if self.n_fail == 0 else f"{self.n_fail} check(s) failed"
        print(f"{self.n_pass}/{total} passed - {verdict}")
        return self.n_fail == 0


def load_module(path, name):
    """Import a .py file by path (adds its folder to sys.path for local imports)."""
    path = Path(path)
    learner = name.endswith("_student")
    if not path.exists() and not learner:
        raise FileNotFoundError(path)
    problem = ""
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        if not learner:
            raise
        line = getattr(e, "lineno", None) or next((t.lineno for t in reversed(traceback.extract_tb(e.__traceback__))
                                                   if t.filename == str(path)), None)
        problem = f"{path.name} was not found" if isinstance(e, FileNotFoundError) and not path.exists() else \
            f"{path.name} doesn't run: {type(e).__name__}: {e}" + (f" (line {line})" if line else "")
        mod = type(sys)(name)
    finally:
        sys.path.pop(0)
    if learner:  # a missing function fails its own check; the workbook checks still run
        from checks.common import forgiving
        forgiving(mod, path.name, problem)
    return mod


def call(report, label, fn, *args, **kwargs):
    """Call a student function; turn NotImplementedError / crashes into a FAIL."""
    try:
        return True, fn(*args, **kwargs)
    except NotImplementedError:
        report.check(False, label, f"{fn.__name__}() still raises NotImplementedError - it's a TODO.")
    except LookupError as e:
        report.check(False, label, str(e) if type(e) is LookupError else f"{fn.__name__}() crashed: {type(e).__name__}: {e}")
    except (Exception, SystemExit) as e:  # noqa: BLE001
        tb = traceback.format_exc(limit=2).strip().splitlines()[-1]
        report.check(False, label, f"{fn.__name__}() crashed: {type(e).__name__}: {e}\n{tb}")
    return False, None


def close(a, b, rel=0.005, abs_=1e-6):
    try:
        a = float(a)
        b = float(b)
    except (TypeError, ValueError):
        return False
    if math.isnan(a) or math.isnan(b):
        return False
    return abs(a - b) <= max(abs_, rel * abs(b))


class NamedCells:
    """Read defined names from a saved workbook.

    values[name]  -> cached value (data_only=True), or list of values for a range
    uncached      -> names whose cell has a formula but no saved value
    missing       -> names asked for but not defined
    """

    def __init__(self, path):
        self.path = Path(path)
        self.wb_v = openpyxl.load_workbook(self.path, data_only=True)
        self.wb_f = openpyxl.load_workbook(self.path, data_only=False)
        self.uncached = set()

    def _cells(self, wb, name):
        dn = wb.defined_names.get(name)
        if dn is None:
            # sheet-scoped names
            for ws in wb.worksheets:
                if name in ws.defined_names:
                    dn = ws.defined_names[name]
                    break
        if dn is None:
            return None
        out = []
        for sheet, coord in dn.destinations:
            rng = wb[sheet][coord.replace("$", "")]
            if isinstance(rng, tuple):
                for row in rng:
                    if isinstance(row, tuple):
                        out.extend(row)
                    else:
                        out.append(row)
            else:
                out.append(rng)
        return out

    def has(self, name):
        return self._cells(self.wb_v, name) is not None

    def get(self, name, as_list=False):
        cv = self._cells(self.wb_v, name)
        if cv is None:
            return None
        cf = self._cells(self.wb_f, name)
        vals = []
        for v_cell, f_cell in zip(cv, cf):
            v = v_cell.value
            f = f_cell.value
            f = getattr(f, "text", f)  # ArrayFormula -> its text
            if v is None and isinstance(f, str) and f.startswith("="):
                self.uncached.add(name)
            vals.append(v)
        if as_list or len(vals) > 1:
            return vals
        return vals[0]


UNCACHED_HINT = (
    "The cell has a formula but no saved value. openpyxl can only read values that Excel\n"
    "calculated and saved: open the workbook in Excel, let it calculate, press Ctrl+S, close it,\n"
    "then re-run the checker."
)


def xlsx_has_chart(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        return any(n.startswith("xl/charts/chart") for n in z.namelist())


def xlsx_has_pivot(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        return any(n.startswith("xl/pivotTables/") for n in z.namelist())


def num(x):
    """float(x), or None if blank / not a number (a typed '68%' string is handled)."""
    if x is None:
        return None
    try:
        s = str(x).strip().replace(",", "").replace("£", "")
        if s.endswith("%"):
            return float(s[:-1]) / 100
        v = float(s)
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def near(got, expected, tol):
    g = num(got)
    return g is not None and abs(g - float(expected)) <= tol
