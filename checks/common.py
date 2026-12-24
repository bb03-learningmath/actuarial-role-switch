"""Shared checker plumbing: reporting, workbook access, importing learner code."""
from __future__ import annotations

import importlib.util
import math
import re
import sys
import traceback
from datetime import date, datetime
from pathlib import Path

import openpyxl


class Report:
    """Prints PASS/FAIL/WARN lines and also records them (section, status, label, hint) in `results`.

    play.py builds one with quiet=True and reads `results` to decide which missions are done.
    """

    last: "Report | None" = None  # the newest report: play.py keeps its rows if a check crashes half-way

    def __init__(self, title: str, review_cmd: str = "", quiet: bool = False):
        Report.last = self
        self.title = title
        self.review_cmd = review_cmd
        self.quiet = quiet
        self.n_pass = self.n_fail = self.n_warn = 0
        self.current_section = ""
        self.results: list[tuple[str, str, str, str]] = []
        self._print("=" * 78)
        self._print(title)
        self._print("=" * 78)

    def _print(self, s: str = ""):
        if not self.quiet:
            print(s)

    def section(self, name: str):
        self.current_section = name
        self._print(f"\n-- {name}")

    def check(self, ok: bool, label: str, hint: str | None = None) -> bool:
        ok = bool(ok)
        self.results.append((self.current_section, "PASS" if ok else "FAIL", label, hint or ""))
        if ok:
            self.n_pass += 1
            self._print(f"  PASS  {label}")
        else:
            self.n_fail += 1
            self._print(f"  FAIL  {label}")
            if hint:
                for line in hint.strip().splitlines():
                    self._print(f"        hint: {line}")
        return ok

    def warn(self, label: str, hint: str | None = None):
        self.n_warn += 1
        self.results.append((self.current_section, "WARN", label, hint or ""))
        self._print(f"  WARN  {label}")
        if hint:
            for line in hint.strip().splitlines():
                self._print(f"        note: {line}")

    def info(self, msg: str):
        self._print(f"  ....  {msg}")

    def summary(self) -> int:
        print("\n" + "-" * 78)
        print(f"{self.n_pass} passed, {self.n_fail} failed, {self.n_warn} warnings")
        if self.n_fail == 0:
            print(f"All checks passed. Say '{self.review_cmd or 'review <track> <letter> <n>'}' for a manager review.")
        return 1 if self.n_fail else 0


def to_float(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return None if (isinstance(v, float) and math.isnan(v)) else float(v)
    if isinstance(v, str):
        s = v.strip().replace(",", "")
        pct = s.endswith("%")
        s = s.rstrip("%").strip()
        try:
            x = float(s)
        except ValueError:
            return None
        return x / 100 if pct else x
    return None


def close(a, b, abs_tol=0.0, rel_tol=0.0) -> bool:
    a = to_float(a)
    if a is None or b is None:
        return False
    return abs(a - b) <= max(abs_tol, rel_tol * abs(b))


def fmt(v, kind="num"):
    if v is None:
        return "blank"
    if isinstance(v, str):
        return repr(v[:40])
    if kind == "pct":
        return f"{v:.4%}"
    if kind == "fac":
        return f"{v:.5f}"
    return f"{v:,.2f}"


class Book:
    """A saved workbook, read twice: values (what Excel cached on save) and formulas."""

    def __init__(self, path: Path):
        self.path = path
        self.ok = False
        self.error = None
        if not path.exists():
            self.error = f"{path} not found"
            return
        try:
            self.v = openpyxl.load_workbook(path, data_only=True)
            self.f = openpyxl.load_workbook(path, data_only=False)
            self.ok = True
        except Exception as e:  # noqa: BLE001
            self.error = f"could not open {path.name}: {e} (is it open in Excel with unsaved changes / a lock file?)"

    def _dest(self, nm):
        dn = self.v.defined_names.get(nm)
        if dn is None:
            return None
        for sheet, ref in dn.destinations:
            if sheet not in self.v.sheetnames:  # the sheet was deleted: report the name as missing
                return None
            return sheet, ref.replace("$", "").split(":")[0]
        return None

    def has(self, nm) -> bool:
        return self._dest(nm) is not None

    def get(self, nm):
        d = self._dest(nm)
        if d is None:
            return None
        sheet, ref = d
        return self.v[sheet][ref].value

    def raw(self, nm):
        d = self._dest(nm)
        if d is None:
            return None
        sheet, ref = d
        return self.f[sheet][ref].value

    def num(self, nm):
        return to_float(self.get(nm))

    def text(self, nm) -> str:
        v = self.get(nm)
        return v.strip() if isinstance(v, str) else ("" if v is None else str(v))

    def cell(self, sheet, ref):
        return self.v[sheet][ref].value

    def is_hardcoded(self, nm) -> bool:
        r = self.raw(nm)
        return isinstance(r, (int, float)) and not isinstance(r, bool)

    def uncached(self, names) -> list[str]:
        """Named cells holding a formula but no cached value (file never recalculated/saved by Excel)."""
        out = []
        for nm in names:
            r = self.raw(nm)
            if isinstance(r, str) and r.startswith("=") and self.get(nm) is None:
                out.append(nm)
        return out


def as_date(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)) and 20000 < v < 80000:  # Excel serial
        return date(1899, 12, 30).fromordinal(date(1899, 12, 30).toordinal() + int(v))
    if isinstance(v, str):
        try:
            return datetime.fromisoformat(v.strip()).date()
        except ValueError:
            return None
    return None


def open_book(rep: Report, path: Path, expected_names: list[str]) -> Book | None:
    try:
        shown = path.resolve().relative_to(Path(__file__).resolve().parents[1])
    except ValueError:
        shown = path
    rep.section(f"Workbook: {shown}")
    b = Book(path)
    if not rep.check(b.ok, "workbook opens", b.error):
        return None
    missing = [n for n in expected_names if not b.has(n)]
    if not rep.check(not missing, "all named answer cells present",
                     f"missing names: {', '.join(missing[:8])}{' ...' if len(missing) > 8 else ''}\n"
                     "Don't delete/rename the yellow cells; Formulas > Name Manager shows them. "
                     "If you rebuilt a sheet, re-point the names."):
        return None
    unc = b.uncached(expected_names)
    if not rep.check(not unc, "workbook has calculated values",
                     f"{len(unc)} named cells have formulas but no saved value (e.g. {unc[0] if unc else ''}).\n"
                     "openpyxl reads the values Excel stored at the last save: open the file in Excel, "
                     "make sure calculation is Automatic (Formulas > Calculation Options), Ctrl+S, close, rerun."):
        return None
    return b


def not_started(rep: Report, b: Book, names: list[str], what: str) -> bool:
    """If every named cell is blank, report one FAIL instead of many. Returns True if not started."""
    if all(b.get(n) in (None, "") for n in names):
        rep.check(False, f"{what}: all {len(names)} cells blank ({names[0]} .. {names[-1]})", "not started yet.")
        return True
    return False


def word_count(s: str) -> int:
    return len(re.findall(r"[A-Za-z0-9%.\-']+", s))


def sentences(s: str) -> list[str]:
    s = re.sub(r"\b(e\.g|i\.e|vs|etc|approx)\.", lambda m: m.group(0).replace(".", ""), s.strip())
    s = re.sub(r"(\d)\.(\d)", r"\1<dot>\2", s)
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", s) if p.strip()]
    return parts


def forgiving(mod, filename: str, problem: str = ""):
    """Let a learner's module answer for functions it doesn't have.

    A deleted or renamed function then fails its own check, with a readable reason, and the rest of the checker
    still runs. `problem` is given when the whole file could not be imported.
    """
    def missing(name):
        if name.startswith("_") or name.isupper():
            raise AttributeError(name)

        def stub(*_a, **_k):
            raise LookupError(problem or f"there is no function called {name}() in {filename}")
        stub.__name__ = name
        return stub
    mod.__dict__.setdefault("__getattr__", missing)
    return mod


def import_learner(path: Path, modname: str):
    """Import a learner .py file by path. Returns (module, error_text)."""
    if not path.exists():
        return None, f"{path} not found"
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location(modname, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return forgiving(mod, path.name), None
    except SystemExit:
        return None, "it calls exit() while loading: take that line out, or put it under if __name__ == \"__main__\":"
    except Exception:  # noqa: BLE001
        return None, "importing it raised an error:\n" + traceback.format_exc(limit=3)
    finally:
        sys.path.pop(0)


def call(rep: Report, label: str, fn, *args, **kwargs):
    """Call a learner function; report TODOs and crashes as FAILs. Returns (ok, result)."""
    try:
        return True, fn(*args, **kwargs)
    except NotImplementedError:
        rep.check(False, label, "still a TODO (raises NotImplementedError).")
    except LookupError as e:
        if type(e) is LookupError:  # from forgiving()
            rep.check(False, label, str(e))
        else:
            tb = traceback.extract_tb(e.__traceback__)
            rep.check(False, label, f"crashed with {type(e).__name__}: {e} (line {tb[-1].lineno} in {tb[-1].name})")
    except (Exception, SystemExit) as e:  # noqa: BLE001
        tb = traceback.extract_tb(e.__traceback__)
        where = f" (line {tb[-1].lineno} in {tb[-1].name})" if tb else ""
        rep.check(False, label, f"crashed with {type(e).__name__}: {e}{where}")
    return False, None
