"""
The game layer for the role tracks: rotations, missions, XP, ranks, decision cards, comic strips and sign-offs.

    python play.py             check your current mission, collect XP, see what's next
    python play.py status      show progress without checking anything
    python play.py hint        show the next hint for the current problem (costs the "no hints" bonus)
    python play.py card        answer the decision card for the current boss
    python play.py open        open the current problem's workbook in Excel
    python play.py office      redraw office.html and open it in your browser (gallery.html has every comic)
    python play.py review      end-of-variant review: pass Core (A) to open Advanced (B), pass B for the stamp
    python play.py rate N S    record your manager's Status for problem N: ready, edits or notyet
    python play.py redo N      start problem N again from a fresh starter (keeps your old files)
    python play.py switch [R]  list departments, or move to R (pricing, claims, reinsurance, capital)
    python play.py reset       start the current rotation's game again (asks first; your files stay)

Departments open in order, Pricing -> Claims analytics -> Reinsurance -> Capital: each one's Core (A)
opens when the previous department's Core is signed off. N can be a number (current variant) or an id like B3. Save and close your workbook in Excel before running it:
the checker reads the values Excel stored at the last save. Game state lives in career.json (root) and
progress.json (one per rotation).
"""
from __future__ import annotations

import contextlib
import difflib
import importlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import warnings
import webbrowser
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore")
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

LINE = "-" * 72
# The four departments, in unlocking order: each department's Core (A) opens once the previous
# department's Core is signed off. A track is (sub-folder, checker): a module name with collect(n),
# "claims" for claims-analytics (a checks.py per problem folder), or None for a track with its own
# _lib/checker.py (reinsurance).
ROTATIONS = [
    {"key": "pricing", "name": "Pricing", "folder": "pricing",
     "tracks": {"A": ("A_rate_indication", "checks.pricing_A"), "B": ("B_glm_rating_plan", "checks.pricing_B")}},
    {"key": "claims", "name": "Claims analytics", "folder": "claims-analytics",
     "tracks": {"A": ("A", "claims"), "B": ("B", "claims")}},
    {"key": "reinsurance", "name": "Reinsurance", "folder": "reinsurance", "tracks": {"A": ("A", None), "B": ("B", None)}},
    {"key": "capital", "name": "Capital", "folder": "capital", "tracks": {"A": ("A_reserve_risk", "checks.capital_A"),
                    "B": ("B_internal_model", "checks.capital_B")}},
]
CAREER_TITLES = ["New joiner", "Specialist", "Two-role analyst", "Three-role analyst", "Generalist actuary"]
RATINGS = ["Developing", "Solid", "Strong", "Exceptional"]
COMMANDS = ("play", "status", "hint", "card", "open", "office", "review", "rate", "redo", "switch", "reset", "help")
STATUS_POINTS = {"ready": 2, "edits": 1, "notyet": 0}
STATUS_TEXT = {"ready": "Ready to send", "edits": "Ready after small edits", "notyet": "Not yet"}
WORK_FILES = ("starter.xlsx", "starter.py", "memo.md", "reply.md", "cfo_summary.md",
              "issues_log.xlsx", "director_brief.md", "board_note.md")
# Habits are read from the checker's own lines (game.json "habits" can override these).
HABITS = {
    "stated": r"assumption|explained|rationale|reason|decided|decision",
    "stated_sections": r"^assumption",
    "typed": r"typed numbers|hard-?coded|not formulas",
    "ignore_warn": r"graded with rubric|is graded with|quality of the writ",
}


# ------------------------------------------------------------------ state
def rotation(key):
    return next((r for r in ROTATIONS if r["key"] == key), None)


def game_path(rot):
    return ROOT / rot["folder"] / "game.json"


def built(rot):
    return game_path(rot).exists()


def load_game(rot):
    return json.loads(game_path(rot).read_text(encoding="utf-8"))


def load_career():
    p = ROOT / "career.json"
    c = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    c.setdefault("current", next(r["key"] for r in ROTATIONS if built(r)))
    c.setdefault("stamps", [])
    return c


def save_career(c):
    (ROOT / "career.json").write_text(json.dumps(c, indent=1), encoding="utf-8")


def load_progress(rot):
    p = ROOT / rot["folder"] / "progress.json"
    prog = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    for k, v in {"xp": 0, "rank": 0, "done": [], "problems": {}, "log": [], "strips": [], "variants_passed": []}.items():
        prog.setdefault(k, v)
    return prog


def save_progress(rot, prog):
    (ROOT / rot["folder"] / "progress.json").write_text(json.dumps(prog, indent=1), encoding="utf-8")


def pstate(prog, pid):
    st = prog["problems"].setdefault(pid, {})
    for k, v in {"hints": 0, "boss_runs": 0, "stuck": 0, "card": None, "boss_passed": False, "promoted": False,
                 "habits": None, "first_try": False, "redo": False, "attempt": 1, "status": None}.items():
        st.setdefault(k, v)
    return st


def career_xp():
    return sum(load_progress(r).get("xp", 0) for r in ROTATIONS if built(r))


def career_title(career):
    return CAREER_TITLES[min(len(career["stamps"]), len(CAREER_TITLES) - 1)]


def letters(game):
    return list(game.get("variants", {"A": {}}).keys())


def being_built(game, v):
    """A variant listed in game.json but not written yet (shown as a locked room)."""
    return bool(game.get("variants", {}).get(v, {}).get("building")) or not problems_of(game, v)


def unlocked(game, prog):
    """Variants open to play: A always, each later one once the one before is signed off."""
    out = []
    for i, v in enumerate(letters(game)):
        if being_built(game, v):
            break
        if i == 0 or letters(game)[i - 1] in prog["variants_passed"]:
            out.append(v)
    return out


def active_variant(game, prog):
    """The variant being worked on: the first unlocked one not yet signed off (or the last open one)."""
    open_ = unlocked(game, prog)
    for v in open_:
        if v not in prog["variants_passed"]:
            return v
    return open_[-1] if open_ else letters(game)[0]


def previous_department(rot):
    i = ROTATIONS.index(rot)
    return ROTATIONS[i - 1] if i else None


def department_open(rot):
    """Pricing is always open; each later department opens when the one before has its Core signed off."""
    prev = previous_department(rot)
    if prev is None:
        return True
    if not built(prev):
        return department_open(prev)
    g = load_game(prev)
    return letters(g)[0] in load_progress(prev)["variants_passed"]


def next_department(rot):
    i = ROTATIONS.index(rot)
    return ROTATIONS[i + 1] if i + 1 < len(ROTATIONS) else None


def variant_label(game, v):
    info = game.get("variants", {}).get(v, {})
    return f"{info.get('level', v)} ({v}): {info.get('title', '')}".rstrip(": ")


def problems_of(game, v):
    return [p for p in game["problems"] if p["letter"] == v]


def boss_of(prob):
    return next(m for m in prob["missions"] if m.get("boss"))


def current(game, prog):
    """(problem, mission) to work on: a problem being redone first, else the active variant's next one."""
    for prob in game["problems"]:
        st = prog["problems"].get(prob["id"], {})
        if st.get("redo") and not st.get("boss_passed"):
            m = next((m for m in prob["missions"] if m["id"] not in prog["done"]), boss_of(prob))
            return prob, m
    v = active_variant(game, prog)
    probs = problems_of(game, v)
    for prob in probs:
        st = prog["problems"].get(prob["id"], {})
        if st.get("boss_passed") and not st.get("promoted"):
            return prob, boss_of(prob)
    for prob in probs:
        for m in prob["missions"]:
            if m["id"] not in prog["done"]:
                return prob, m
    return None, None


def whole(text):
    return text.isascii() and text.isdigit()


def find_problem(game, prog, arg):
    a = str(arg).upper()
    v = active_variant(game, prog)
    return next((p for p in game["problems"] if p["id"] == a or (whole(a) and p["letter"] == v and p["n"] == int(a))), None)


def problem_folder(rot, prob):
    sub, _ = rot["tracks"][prob["letter"]]
    base = ROOT / rot["folder"] / sub
    hits = sorted(base.glob(f"{prob['n']:02d}_*")) + sorted(base.glob(f"p{prob['n']}_*"))
    return hits[0] if hits else base / f"{prob['n']:02d}"


def rel(p):
    try:
        return str(Path(p).relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(p)


def who(game, key):
    return game["cast"].get(key, "You" if key == "you" else key.title())


def first_name(game, key):
    return who(game, key).split()[0].rstrip(",")


def rank_name(game, prog):
    return game["ranks"][min(prog["rank"], len(game["ranks"]) - 1)]


# ------------------------------------------------------------------ running the checker
_LIBS = {}


def _lib_checker(rot, letter):
    """Import <rotation>/<letter>/_lib/checker.py under a unique package name (A and B are both '_lib')."""
    key = (rot["key"], letter)
    if key not in _LIBS:
        d = ROOT / rot["folder"] / rot["tracks"][letter][0] / "_lib"
        name = f"_game_{rot['key']}_{letter}_lib"
        spec = importlib.util.spec_from_file_location(name, d / "__init__.py", submodule_search_locations=[str(d)])
        pkg = importlib.util.module_from_spec(spec)
        sys.modules[name] = pkg
        spec.loader.exec_module(pkg)
        ck = importlib.import_module(f"{name}.checker")
        base = ck.Report

        class Recorder(base):  # same interface, but records instead of printing
            made = []

            def __init__(self, *a, **k):
                self.results, self._sec = [], ""
                type(self).made.append(self)
                super().__init__(*a, **k)

            def section(self, name):
                self._sec = name

            def ok(self, msg):
                self.n_pass += 1
                self.results.append((self._sec, "PASS", str(msg), ""))

            def fail(self, msg, hint=""):
                self.n_fail += 1
                self.results.append((self._sec, "FAIL", str(msg), str(hint or "")))

            def warn(self, msg, *a):
                self.n_warn += 1
                self.results.append((self._sec, "WARN", str(msg), ""))

            def done(self):
                return self

        ck.Report = Recorder
        _LIBS[key] = ck
    return _LIBS[key]


def _claims_checks(rot, prob, solution, made):
    """claims-analytics: each problem folder has a checks.py importing Report from <letter>/shared/checklib.py."""
    shared = str(ROOT / rot["folder"] / prob["letter"] / "shared")
    sys.modules.pop("checklib", None)  # A and B each have their own checklib
    sys.path.insert(0, shared)
    try:
        import checklib

        class Recorder(checklib.Report):
            def __init__(self, title):
                self.title, self.n_pass, self.n_fail, self.results, self._sec = title, 0, 0, [], ""
                made.append(self)

            def section(self, name):
                self._sec = name

            def check(self, ok, label, hint=""):
                self.n_pass += bool(ok)
                self.n_fail += not ok
                self.results.append((self._sec, "PASS" if ok else "FAIL", str(label), "" if ok else str(hint or "").strip()))
                return bool(ok)

            def info(self, msg):
                pass

            def summary(self):
                return self.n_fail == 0

        checklib.Report = Recorder
        folder = problem_folder(rot, prob)
        spec = importlib.util.spec_from_file_location(f"_game_claims_{prob['letter']}_{prob['n']}", folder / "checks.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.run(folder, solutions=solution)
        return made[-1].results if made else []
    finally:
        sys.path.remove(shared)
        sys.modules.pop("checklib", None)


def run_checks(rot, prob, solution=False):
    """Run the track's checker quietly. Returns a list of (section, status, label, hint)."""
    _, module = rot["tracks"][prob["letter"]]
    made = []  # reports started, so that a crash half-way still leaves the rows before it
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            if module == "claims":
                return _claims_checks(rot, prob, solution, made)
            if module:
                from checks.common import Report
                Report.last = None
                try:
                    return importlib.import_module(module).collect(prob["n"], solution=solution).results
                finally:
                    made += [Report.last] if Report.last else []
            ck = _lib_checker(rot, prob["letter"])
            ck.Report.made = made
            if hasattr(ck, "R") and hasattr(ck.R, "ensure_data"):
                ck.R.ensure_data()
            return ck.CHECKS[prob["n"]](solution).results
    except (Exception, SystemExit) as e:  # noqa: BLE001
        if solution or not made:
            raise
        rows = made[-1].results
        last = rows[-1][0] if rows else ""  # the section it died in may be half-checked: leave it out
        return [r for r in rows if r[0] != last] + [(STOPPED, "FAIL", crash_reason(e), CRASH_HINT.format(
            cmd=f"python check.py {rot['key']} {prob['letter']} {prob['n']}"))]


STOPPED = "Checker stopped"
CRASH_HINT = "the checks after this point didn't run. Details: {cmd}"


def crash_reason(e):
    """One readable line for a checker that tripped over the learner's files."""
    text = str(e).strip().strip("'\"")
    sheet = re.search(r"Worksheet (.+?) does not exist", text)
    if sheet:
        return f"the sheet '{sheet.group(1)}' is missing from your workbook: put it back under that name"
    if type(e).__name__ in ("BadZipFile", "InvalidFileException"):
        return "your workbook can't be read: open it in Excel and save it again as .xlsx"
    if isinstance(e, PermissionError):
        return "a file is locked: close it in Excel and run this again"
    if isinstance(e, SystemExit):
        return "your Python file calls exit() while it is being checked: take that line out"
    return f"the checker couldn't read one of your answers ({type(e).__name__}: {text[:90]})"


def matching(results, spec):
    """Results a mission's check spec covers. Spec: '*', 'Section prefix', or 'Section prefix::label regex'."""
    if spec == "*":
        return [r for r in results if not r[0].startswith("Workbook")] or results
    sec, _, pat = spec.partition("::")
    out = [r for r in results if r[0].lower().startswith(sec.lower())]
    if pat:
        out = [r for r in out if re.search(pat, r[2], re.I)]
    return out


def mission_state(results, m):
    """('done' | 'open', failing results) for a mission."""
    rows = [r for spec in m["checks"] for r in matching(results, spec)]
    gate = [r for r in results if r[0].startswith("Workbook") and r[1] == "FAIL"]
    fails = gate + [r for r in rows if r[1] == "FAIL"]
    if m.get("boss"):
        fails = gate + [r for r in results if r[1] == "FAIL"]
    return ("done" if rows and not fails else "open"), fails


def habits_of(game, results):
    """Three habits read from the checker: assumption stated, answers linked, no judgement flags."""
    cfg = {**HABITS, **game.get("habits", {})}
    stated_rows = [r for r in results if re.search(cfg["stated"], r[2], re.I)
                   or re.search(cfg["stated_sections"], r[0], re.I)]
    warns = [r for r in results if r[1] == "WARN" and not re.search(cfg["ignore_warn"], r[2], re.I)]
    typed = [r for r in warns if re.search(cfg["typed"], r[2], re.I)]
    flags = [r for r in warns if r not in typed]
    typed_fail = [r for r in results if r[1] == "FAIL" and re.search(cfg["typed"], r[2], re.I)]
    return {
        "stated": all(r[1] == "PASS" for r in stated_rows),  # a problem with nothing to state passes
        "linked": not typed and not typed_fail,
        "clean": not flags,
    }, [r[2] for r in typed + typed_fail], [r[2] for r in flags]


# ------------------------------------------------------------------ decision cards
def _num(v):
    from checks.common import to_float
    return to_float(v)


def _date(v):
    from checks.common import as_date
    return as_date(v)


def read_named(rot, prob, name):
    from checks.common import Book
    b = Book(problem_folder(rot, prob) / "starter.xlsx")
    return b.get(name) if b.ok and b.has(name) else None


def option_ok(match, value, labels, others):
    kind, _, arg = match.partition(":")
    if kind == "label":
        return any(re.search(arg, lab, re.I) for lab in labels)
    if kind == "text":
        return str(value or "").strip().lower().startswith(arg)
    if arg == "other":
        return value is not None and not any(option_ok(o, value, labels, []) for o in others)
    if kind == "num":
        v = _num(value)
        if v is None:
            return False
        lo, hi = (float(x) for x in arg.split(":"))
        return lo - 1e-9 <= v <= hi + 1e-9
    if kind == "date":
        d = _date(value)
        return d is not None and d.isoformat() == arg
    return True


def card_mismatch(rot, prob, card, choice, results):
    if choice is None:
        return None
    opt = card["options"][choice]
    others = [o["match"] for i, o in enumerate(card["options"]) if i != choice]
    needs_cell = not opt["match"].startswith("label:")
    value = read_named(rot, prob, card["cell"]) if needs_cell and card.get("cell") else None
    if option_ok(opt["match"], value, [r[2] for r in results], others):
        return None
    where = f"{card['cell']} {shown(value)}" if needs_cell else "your files say otherwise"
    return f"You chose \"{opt['label']}\" on the card, but {where}."


def shown(value):
    """A cell value the way a person would say it."""
    if value is None or str(value).strip() == "":
        return "is still blank"
    if hasattr(value, "year"):
        return f"says {value.day} {value:%B %Y}"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return f"says {value}"


def tidy(text):
    """Checker labels print Python's None for an empty cell: say blank."""
    return re.sub(r"\bNone\b(?! of)", "blank", text)


# ------------------------------------------------------------------ comic strips
def add_strip(prog, key, title, panels):
    if any(s["key"] == key for s in prog["strips"]):
        return False
    prog["strips"].append({"key": key, "title": title, "panels": panels, "at": datetime.now().isoformat(timespec="minutes")})
    return True


def lines_to_panels(lines, scene, caption, mood="happy", prop=None, stamp=None):
    panels = []
    for i, line in enumerate(lines):
        k, _, text = line.partition(": ")
        p = {"who": k, "mood": mood, "with": "you", "with_mood": "happy" if mood == "happy" else "neutral",
             "scene": scene, "say": text}
        if i == 0:
            p["caption"] = caption
        if prop and i == len(lines) - 1:
            p["prop"], p["stamp"] = prop, stamp
        panels.append(p)
    return panels


def intro_strip(game, prog, prob):
    if prob.get("intro"):
        cap = f"{prob['id']} · {prob['title']}"
        add_strip(prog, f"intro-{prob['id']}-{pstate(prog, prob['id'])['attempt']}", f"{prob['id']} begins: {prob['title']}",
                  lines_to_panels(prob["intro"], "desk" if prob["n"] % 2 else "office", cap, mood="neutral", prop=None))


# ------------------------------------------------------------------ display
def bar(value, total, width=24):
    n = 0 if total <= 0 else round(width * min(value, total) / total)
    return "#" * n + "." * (width - n)


def header(rot, game, prog, career, v=None):
    v = v or active_variant(game, prog)
    probs = problems_of(game, v)
    n_m = sum(len(p["missions"]) for p in probs)
    n_d = sum(m["id"] in prog["done"] for p in probs for m in p["missions"])
    print("=" * 72)
    print(f" ACTUARIAL ROLE SWITCH  |  {career_title(career)}  |  career XP {career_xp()}  |  stamps {len(career['stamps'])}/4")
    print(f" {rot['name']} · {variant_label(game, v)}")
    print(f" {rank_name(game, prog)}  |  {prog['xp']} XP  |  missions {n_d}/{n_m} [{bar(n_d, n_m)}]")
    print("=" * 72)


def say(game, line):
    k, _, text = line.partition(": ")
    print(f"   {first_name(game, k)}: \"{text}\"")


def present_files(folder):
    return [f for f in WORK_FILES if (folder / f).exists()]


def show_mission(rot, game, prog, prob, m):
    folder = problem_folder(rot, prob)
    st = pstate(prog, prob["id"])
    if m is prob["missions"][0] and prob.get("intro"):
        print(f" PROBLEM {prob['id']}: {prob['title']}   ({rel(folder)})")
        for line in prob["intro"]:
            say(game, line)
        print(LINE)
    tag = "BOSS" if m.get("boss") else "MISSION"
    print(f" {tag} {m['id']}: {m['title'].replace('BOSS: ', '')}   [{m['xp']} XP]")
    print(f" From {who(game, m['from'])}:")
    print(f"   {m['ask']}" if '"' in m["ask"] else f"   \"{m['ask']}\"")  # some asks quote a letter themselves
    for h in m.get("how", []):
        print(f"   - {h}")
    if m.get("card"):
        c = m["card"]
        if st["card"] is None:
            print(f" DECISION CARD: {c['title']}  ->  python play.py card")
        else:
            print(f" Your call: {c['options'][st['card']]['label']}")
    print(f" Work in: {rel(folder)}/  ({', '.join(present_files(folder))})")
    print(f" Brief: {rel(folder / 'brief.md')}    Full checker: python check.py {rot['key']} {prob['letter']} {prob['n']}")


# ------------------------------------------------------------------ the main check
def play(rot, game, prog, career):
    prob, m = current(game, prog)
    if prob is None:
        header(rot, game, prog, career)
        v = active_variant(game, prog)
        if rot["key"] in career["stamps"]:
            print(" " + game["signed_off"][letters(game)[-1]])
        elif v in prog["variants_passed"]:
            print(" " + game["signed_off"][v])
            nxt = next_department(rot)
            if nxt and built(nxt):
                print(f" Next floor: python play.py switch {nxt['key']}")
        else:
            plan = [p for p in prog.get("redo_plan", []) if not pstate(prog, p)["redo"]]
            if plan:
                print(f" Development plan: python play.py redo {plan[0]}, then python play.py review")
            else:
                print(f" Every mission in {variant_label(game, v)} is done. Run: python play.py review")
        print("=" * 72)
        draw(rot, game, prog, career)
        return
    st = pstate(prog, prob["id"])
    intro_strip(game, prog, prob)
    try:
        results = run_checks(rot, prob)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        header(rot, game, prog, career)
        print(f" The checker stopped on {prob['id']}: {crash_reason(e)}.")
        print(f" Run python check.py {rot['key']} {prob['letter']} {prob['n']} to see the full output.")
        print("=" * 72)
        save_progress(rot, prog)
        return

    lines, todo, earned = [], [], 0
    xp_on = not st["redo"]
    first_open = None
    waiting = False  # the work is right and only the decision card is open: hints wouldn't help
    pre_done = set(prog["done"])
    for mm in prob["missions"]:
        if mm["id"] in prog["done"]:
            continue
        state, fails = mission_state(results, mm)
        if mm.get("boss"):
            others_done = all(x["id"] in prog["done"] for x in prob["missions"] if not x.get("boss"))
            seen_before = all(x["id"] in pre_done for x in prob["missions"] if not x.get("boss"))
            if not others_done:
                first_open = first_open or mm
                continue
            if state == "done" and mm.get("card") and st["card"] is None:
                lines.append(" Every check passes. Make your call on the decision card to clear the boss: python play.py card")
                waiting = True
                first_open = first_open or mm
                continue
            mismatch = card_mismatch(rot, prob, mm["card"], st["card"], results) if mm.get("card") else None
            if state == "done" and mismatch:
                lines.append(f" {first_name(game, game['reviewer'])}: {mismatch} Make your files and your call agree.")
                waiting = True
                if seen_before:  # a check that found something wrong is a try
                    st["boss_runs"] += 1
                first_open = first_open or mm
                continue
            if state != "done":
                if seen_before:  # the boss only counts as tried once you've been shown it
                    st["boss_runs"] += 1
                first_open = first_open or mm
                lines.append(f" Boss: {sum(r[1] != 'FAIL' for r in results)} of {len(results)} checks pass.")
                lines += [f"  [ ] {tidy(r[2])}" + (f"\n      hint: {tidy(r[3].splitlines()[0])}" if r[3] else "") for r in fails[:5]]
                if len(fails) > 5:
                    lines.append(f"  ... and {len(fails) - 5} more (python check.py {rot['key']} {prob['letter']} {prob['n']})")
                continue
            st["boss_passed"] = True
            st["first_try"] = st["boss_runs"] == 0
            parts = [(mm["xp"], "boss")]
            if st["first_try"]:
                parts.append((game["xp"]["first_try"], "first try"))
            if st["hints"] == 0:
                parts.append((game["xp"]["unaided"], "no hints"))
            if mm.get("card"):
                parts.append((game["xp"]["card"], "made the call"))
            gain = sum(x for x, _ in parts) if xp_on else 0
            earned += gain
            prog["done"].append(mm["id"])
            detail = " + ".join(f"{x} {lab}" for x, lab in parts) if xp_on else "redo: no XP"
            lines.append(f"  [x] {mm['id']} {mm['title']}  +{gain} XP  ({detail})")
            for s in mm.get("story", []):
                k, _, t = s.partition(": ")
                lines.append(f"   {first_name(game, k)}: \"{t}\"")
            if mm.get("story"):
                caption = f"{prob['id']} · {mm['title'].replace('BOSS: ', '')}"
                if add_strip(prog, f"boss-{prob['id']}-{st['attempt']}", f"{prob['id']} cleared: {mm['title'].replace('BOSS: ', '')}",
                             lines_to_panels(mm["story"], mm.get("scene", "office"), caption)):
                    lines.append("  [comic] a new strip is in your office: python play.py office")
        elif state == "done":
            prog["done"].append(mm["id"])
            gain = mm["xp"] if xp_on else 0
            earned += gain
            lines.append(f"  [x] {mm['id']} {mm['title']}  +{gain} XP")
        elif first_open is None:
            first_open = mm
            fails += [r for r in results if r[0] == STOPPED and r not in fails]
            todo += [f"  [ ] {tidy(r[2])}" + (f"\n      hint: {tidy(r[3].splitlines()[0])}" if r[3] else "") for r in fails[:5]]
            if len(fails) > 5:
                todo.append(f"  ... and {len(fails) - 5} more")

    # habits and promotion, once the boss is down
    h, typed, flags = habits_of(game, results)
    if st["boss_passed"] and not st["promoted"]:
        st["habits"] = h
        st["why"] = (["an assumption or rationale is missing or thin"] if not h["stated"] else []) + typed + flags
        if sum(h.values()) >= game["habit_gate"]:
            st["promoted"] = True
            if xp_on:
                prog["rank"] = min(prog["rank"] + 1, len(game["ranks"]) - 1)
                lines.append(f"  PROMOTED: you are now {rank_name(game, prog)}.")
            lines.append(f"  Next: say 'review {rot['folder']} {prob['letter']} {prob['n']}' to Claude for "
                         f"{first_name(game, game['reviewer'])}'s review, then python play.py rate {prob['id']} <ready|edits|notyet>.")
        else:
            lines.append(f"  Boss cleared, but promotion is ON HOLD: {first_name(game, game['reviewer'])} wants "
                         f"{game['habit_gate']} of 3 habits.")
            lines += habit_lines(h, typed, flags)
            lines.append("  Fix it, save, and run python play.py again.")

    st["stuck"] = 0 if earned or st["boss_passed"] or waiting else st["stuck"] + 1
    prog["xp"] += earned
    if earned:
        prog["log"].append({"at": datetime.now().isoformat(timespec="minutes"), "problem": prob["id"], "xp": earned})
    prog["last"] = {"problem": prob["id"], "habits": h, "typed": typed, "flags": flags}
    nxt_prob, nxt = current(game, prog)
    if nxt_prob is not None and nxt_prob["id"] != prob["id"]:
        intro_strip(game, prog, nxt_prob)
    save_progress(rot, prog)

    header(rot, game, prog, career)
    if earned:
        print(f" +{earned} XP")
    for ln in lines:
        print(ln)
    print(LINE)
    if nxt is not None:
        show_mission(rot, game, prog, nxt_prob, nxt)
        if todo and nxt_prob["id"] == prob["id"]:
            print(" Still to fix:")
            for ln in todo:
                print(ln)
        if st["stuck"] >= 3 and nxt_prob["id"] == prob["id"]:
            print(" Three checks without progress. A nudge: python play.py hint")
    else:
        print(f" Every mission in {variant_label(game, active_variant(game, prog))} is done. Run: python play.py review")
    print("=" * 72)
    draw(rot, game, prog, career)


def habit_lines(h, typed, flags):
    out = []
    if not h["stated"]:
        out.append("   - Stated it: an assumption or rationale is missing or too thin.")
    if not h["linked"]:
        out.append("   - Linked: " + "; ".join(typed))
    if not h["clean"]:
        out.append("   - No flags: " + "; ".join(flags))
    return out


# ------------------------------------------------------------------ commands
def cmd_status(rot, game, prog, career):
    header(rot, game, prog, career)
    open_v = unlocked(game, prog)
    for v in letters(game):
        mark = "signed off" if v in prog["variants_passed"] else ("open" if v in open_v else "being built" if being_built(game, v) else "locked")
        print(f" {variant_label(game, v)}  [{mark}]")
        for prob in problems_of(game, v):
            st = pstate(prog, prob["id"])
            marks = "".join("x" if m["id"] in prog["done"] else "." for m in prob["missions"])
            extra = []
            if st["promoted"]:
                extra.append("promoted")
            elif st["boss_passed"]:
                extra.append("promotion on hold")
            if st["status"]:
                extra.append(STATUS_TEXT[st["status"]])
            print(f"   {prob['id']}  {prob['title']:<26} [{marks:<6}]  " + ", ".join(extra))
    prob, m = current(game, prog)
    if m:
        print(LINE)
        show_mission(rot, game, prog, prob, m)
    print("=" * 72)


def hint_blocks(folder):
    p = folder / "hints.md"
    if not p.exists():
        return []
    t = p.read_text(encoding="utf-8")
    blocks = re.findall(r"<summary><b>(.*?)</b></summary>(.*?)</details>", t, re.S)
    if not blocks:  # "## Hint 1: ..." headings
        parts = re.split(r"^##\s+(Hint[^\n]*)$", t, flags=re.M)
        blocks = list(zip(parts[1::2], parts[2::2]))
    return blocks


def cmd_hint(rot, game, prog, career):
    prob, m = current(game, prog)
    if prob is None:
        print("Nothing left to hint at in this variant.")
        return
    st = pstate(prog, prob["id"])
    blocks = hint_blocks(problem_folder(rot, prob))
    if not blocks:
        print("No hints file for this problem.")
        return
    i = min(st["hints"], len(blocks) - 1)
    title, body = blocks[i]
    print("=" * 72)
    print(f" {prob['id']} {title.strip()}  ({i + 1} of {len(blocks)})")
    print(LINE)
    print(body.strip())
    print("=" * 72)
    if st["hints"] >= len(blocks):
        print(f" That was the last hint for {prob['id']}, shown again. Next: python check.py {rot['key']} {prob['letter']} "
              f"{prob['n']} lists every check, or ask Claude to explain the idea.")
    else:
        st["hints"] += 1
    if st["hints"] == 1:
        print(" (Hints used on this problem: the boss's 'no hints' bonus is gone, nothing else changes.)")
    save_progress(rot, prog)


def cmd_card(rot, game, prog, career, args=()):
    prob, m = current(game, prog)
    if prob is None:
        print("No card to play.")
        return
    card = boss_of(prob).get("card")
    st = pstate(prog, prob["id"])
    if not card:
        print("This boss has no decision card.")
        return
    print("=" * 72)
    print(f" DECISION CARD ({prob['id']}): {card['title']}")
    print(LINE)
    print(f" {card['text']}")
    print(" Every option here is defensible. The only wrong move is files that disagree with your call.")
    for i, o in enumerate(card["options"], 1):
        print(f"   {i}. {o['label']}")
    if st["card"] is not None:
        print(f" Current call: {st['card'] + 1}. Pick again to change it.")
    print("=" * 72)
    if args:
        ans = str(args[0])
    else:
        try:
            ans = input(" Your choice (number, Enter to leave it): ").strip()
        except EOFError:
            ans = ""
    if whole(ans) and 1 <= int(ans) <= len(card["options"]):
        st["card"] = int(ans) - 1
        save_progress(rot, prog)
        print(f" Noted: {card['options'][st['card']]['label']}.")
        print(" Make your files match, write your reason where the brief asks, save, and run python play.py.")
    elif ans:
        print(f" '{ans}' isn't an option: pick a number from 1 to {len(card['options'])}. Nothing was changed.")


def cmd_open(rot, game, prog, career):
    prob, _ = current(game, prog)
    if prob is None:
        print("Nothing to open.")
        return
    folder = problem_folder(rot, prob)
    f = next((folder / n for n in WORK_FILES if (folder / n).exists()), folder)
    print(f"Opening {rel(f)}")
    open_file(f)


def open_file(f):
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(f))  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.run(["open", str(f)], check=False)
        else:
            webbrowser.open(Path(f).resolve().as_uri())
    except Exception as e:  # noqa: BLE001
        print(f"Couldn't open it ({e}); open {rel(f)} yourself.")


def problem_points(st):
    h = st.get("habits") or {}
    pts, top = 2 * bool(st["first_try"]) + (st["hints"] == 0) + sum(h.values()), 6
    if st.get("status"):
        pts += STATUS_POINTS[st["status"]]
        top += 2
    return pts, top


def kpi(game, prog, v=None):
    v = v or active_variant(game, prog)
    probs = problems_of(game, v)
    sts = [pstate(prog, p["id"]) for p in probs]
    done = [s for s in sts if s["boss_passed"]]
    pts = [problem_points(s) for s in done]
    frac = sum(a for a, _ in pts) / sum(b for _, b in pts) if pts else 0.0
    habit_share = sum(sum((s["habits"] or {}).values()) for s in done) / (3 * len(done)) if done else 0.0
    rating = "Exceptional" if frac >= 0.85 else "Strong" if frac >= 0.65 else "Solid" if frac >= 0.43 else "Developing"
    return frac, habit_share, rating, len(done), len(probs)


def passes(game, frac_rating_habits):
    frac, habit_share, rating, n_done, n_all = frac_rating_habits
    bar_ = game["pass"]
    return n_done == n_all and RATINGS.index(rating) >= RATINGS.index(bar_["min_rating"]) and habit_share >= bar_["min_habits"]


def cmd_review(rot, game, prog, career):
    v = active_variant(game, prog)
    k = kpi(game, prog, v)
    frac, habit_share, rating, n_done, n_all = k
    passed = passes(game, k)
    newly = passed and v not in prog["variants_passed"]
    if newly:
        prog["variants_passed"].append(v)
        last = all(x in prog["variants_passed"] for x in letters(game))
        if last and rot["key"] not in career["stamps"]:
            career["stamps"].append(rot["key"])
            save_career(career)
        reviewer = game["reviewer"]
        info = game.get("variants", {}).get(v, {})
        add_strip(prog, f"signoff-{v}", f"{info.get('level', v)} signed off",
                  [{"who": reviewer, "mood": "happy", "with": "you", "with_mood": "happy", "scene": "office",
                    "caption": f"{rot['name']} · {info.get('level', v)} review",
                    "say": f"{rating}. Habits at {habit_share:.0%}. I'm signing it.", "prop": "stamp",
                    "stamp": "STAMPED" if last else "SIGNED"}])
    header(rot, game, prog, career, v)
    print(f" REVIEW: {variant_label(game, v)}, with {who(game, game['reviewer'])}")
    print(LINE)
    for p in problems_of(game, v):
        st = pstate(prog, p["id"])
        if not st["boss_passed"]:
            print(f"  {p['id']}  {p['title']:<26} not finished")
            continue
        a, b = problem_points(st)
        h = st["habits"] or {}
        tags = [t for t, ok in (("first try", st["first_try"]), ("no hints", st["hints"] == 0),
                                ("stated", h.get("stated")), ("linked", h.get("linked")), ("no flags", h.get("clean"))) if ok]
        s = f", {STATUS_TEXT[st['status']]}" if st["status"] else ", not yet rated"
        print(f"  {p['id']}  {p['title']:<26} {a:g}/{b}  ({', '.join(tags) or '-'}{s})")
        if st.get("why"):
            print(f"      lost a point: {tidy('; '.join(st['why'][:2]))}")
    print(LINE)
    print(f"  Score {frac:.0%} -> {rating}.  Habits {habit_share:.0%}.")
    unrated = [p["id"] for p in problems_of(game, v) if not pstate(prog, p["id"])["status"]]
    bar_ = game["pass"]
    if n_done < n_all:
        print(f"  Not yet: {n_all - n_done} boss(es) still to clear.")
    elif passed or v in prog["variants_passed"]:
        print(f"  PASSED. {game['signed_off'][v]}")
        if rot["key"] in career["stamps"]:
            print(f"  Career title: {career_title(career)}.")
        nxt = next_department(rot)
        if v == letters(game)[0] and nxt and built(nxt):
            print(f"  The {nxt['name']} floor is open: python play.py switch {nxt['key']} (finish Advanced here whenever you like).")
        if unrated and rating != RATINGS[-1]:
            print(f"  (Optional: a manager Status on {', '.join(unrated)} also counts and can lift the rating.)")
    else:
        probs = problems_of(game, v)
        weakest = sorted(probs, key=lambda p: problem_points(pstate(prog, p["id"]))[0] / problem_points(pstate(prog, p["id"]))[1])[:2]
        prog["redo_plan"] = [p["id"] for p in weakest]
        print(f"  Not signed off yet: the bar is {bar_['min_rating']} with habits at {bar_['min_habits']:.0%}+.")
        print("  Development plan: " + " and ".join(f"{p['id']} ({p['title']})" for p in weakest) + ".")
        print(f"  python play.py redo {weakest[0]['id']} keeps your old files and starts that problem fresh.")
        if unrated:
            print(f"  Getting a manager Status on {', '.join(unrated)} (python play.py rate N S) also counts.")
    print("=" * 72)
    save_progress(rot, prog)
    draw(rot, game, prog, career)


def ids_help(game, prog):
    v = active_variant(game, prog)
    ps = problems_of(game, v)
    return f"Use {ps[0]['n']} to {ps[-1]['n']} for {variant_label(game, v)}, or a full id such as {problems_of(game, letters(game)[0])[0]['id']}."


def cmd_rate(rot, game, prog, career, args):
    if len(args) != 2 or args[1].lower() not in STATUS_POINTS:
        print("Usage: python play.py rate N ready|edits|notyet   (the Status line from your manager's review)")
        return
    prob = find_problem(game, prog, args[0])
    if prob is None:
        print(f"No problem {args[0]} here. {ids_help(game, prog)}")
        return
    st = pstate(prog, prob["id"])
    if not st["boss_passed"]:
        print(f"Clear the {prob['id']} boss first; the review is of finished work.")
        return
    st["status"] = args[1].lower()
    save_progress(rot, prog)
    print(f"Recorded {prob['id']}: {STATUS_TEXT[st['status']]}.")
    draw(rot, game, prog, career)


def git_original(path):
    """Restore a file to the version it was first committed as. Returns True on success."""
    r_ = rel(path)
    try:
        r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H", "--", r_], cwd=ROOT, capture_output=True,
                           text=True, check=True)
        commits = r.stdout.split()
        if not commits:
            return None  # a file you created (e.g. issues_log.xlsx): no starter copy to restore
        subprocess.run(["git", "checkout", commits[-1], "--", r_], cwd=ROOT, check=True, capture_output=True)
        return True
    except Exception:  # noqa: BLE001
        return False


def cmd_redo(rot, game, prog, career, args):
    target = args[0] if args else (prog.get("redo_plan") or [None])[0]
    prob = find_problem(game, prog, target) if target else None
    if prob is None:
        print(f"Usage: python play.py redo N. {ids_help(game, prog)}")
        return
    folder = problem_folder(rot, prob)
    st = pstate(prog, prob["id"])
    if not st["boss_passed"]:  # a first clear must stay a first clear: redo clears pay no XP
        print(f"{prob['id']} isn't finished yet, so there is nothing to redo. Keep going: python play.py")
        return
    k = st["attempt"]
    print(f"Redo {prob['id']} {prob['title']}. Close the files in Excel first.")
    for name in WORK_FILES:
        f = folder / name
        if not f.exists():
            continue
        keep = folder / f"{f.stem}_attempt{k}{f.suffix}"
        shutil.copyfile(f, keep)
        ok = git_original(f)
        if ok is None:
            f.unlink()
            print(f"  {name}: kept as {keep.name}; you start this one from scratch.")
            continue
        print(f"  {name}: kept as {keep.name}; " + ("fresh copy restored." if ok else
              "couldn't restore it with git. Restore it yourself (git checkout -- <file>) or re-download it."))
    prog["done"] = [d for d in prog["done"] if not any(m["id"] == d for m in prob["missions"])]
    st.update({"boss_passed": False, "promoted": False, "boss_runs": 0, "hints": 0, "card": None, "first_try": False,
               "redo": True, "attempt": k + 1, "status": None, "habits": None, "stuck": 0})
    save_progress(rot, prog)
    print("  Redo clears earn no XP and no rank, but the next review counts them. Run python play.py.")


def cmd_switch(career, args):
    if not args:
        print("=" * 72)
        print(" DEPARTMENTS")
        print(LINE)
        for r in ROTATIONS:
            here = "  <- you are here" if r["key"] == career["current"] else ""
            if r["key"] in career["stamps"]:
                s = "stamped"
            elif built(r) and not department_open(r):
                s = f"locked until {previous_department(r)['name']} Core (A) is signed off"
            elif built(r):
                g, p = load_game(r), load_progress(r)
                s = f"open · {variant_label(g, active_variant(g, p))} · {p['xp']} XP"
            else:
                s = "not built yet"
            print(f"  {r['key']:<12} {r['name']:<18} {s}{here}")
        print(LINE)
        print(" Move with python play.py switch <key>. Progress in each department is kept.")
        print("=" * 72)
        return
    r = rotation(args[0].lower())
    if r is None:
        print(f"No department '{args[0]}'. Try: {', '.join(x['key'] for x in ROTATIONS)}")
    elif not built(r):
        print(f"The {r['name']} department isn't built yet: it has no {rel(game_path(r))}.")
    elif not department_open(r):
        print(f"The {r['name']} floor is locked. It opens when {previous_department(r)['name']} Core (A) is signed off.")
    else:
        career["current"] = r["key"]
        save_career(career)
        print(f"You're now in {r['name']}. Run python play.py.")


def cmd_reset(rot, game, prog, career):
    try:
        ans = input(f"Reset the {rot['name']} game (XP, missions, ranks, comics)? Your work files are not touched. Type yes: ")
    except EOFError:
        ans = ""
    if ans.strip().lower() == "yes":
        (ROOT / rot["folder"] / "progress.json").unlink(missing_ok=True)
        if rot["key"] in career["stamps"]:
            career["stamps"].remove(rot["key"])
            save_career(career)
        print("Reset. Run python play.py.")
    else:
        print("Nothing was reset.")


def draw(rot, game, prog, career):
    try:
        import office
        games = {r["key"]: (load_game(r), load_progress(r)) for r in ROTATIONS if built(r)}
        games[rot["key"]] = (game, prog)
        office.draw(ROOT, ROTATIONS, career, games, rot["key"])
    except Exception as e:  # noqa: BLE001
        print(f" (office.html wasn't redrawn: {type(e).__name__}: {e})")


def main(argv):
    career = load_career()
    rot = rotation(career["current"])
    if rot is None or not built(rot) or not department_open(rot):
        rot = next(r for r in ROTATIONS if built(r) and department_open(r))
        career["current"] = rot["key"]
    save_career(career)
    game, prog = load_game(rot), load_progress(rot)
    cmd, args = (argv[0].lower(), argv[1:]) if argv else ("play", [])
    if cmd == "play":
        play(rot, game, prog, career)
    elif cmd == "status":
        cmd_status(rot, game, prog, career)
    elif cmd == "hint":
        cmd_hint(rot, game, prog, career)
    elif cmd == "card":
        cmd_card(rot, game, prog, career, args)
    elif cmd == "open":
        cmd_open(rot, game, prog, career)
    elif cmd == "office":
        draw(rot, game, prog, career)
        print(f"Opening {rel(ROOT / 'office.html')}  (every comic: gallery.html)")
        open_file(ROOT / "office.html")
    elif cmd == "review":
        cmd_review(rot, game, prog, career)
    elif cmd == "rate":
        cmd_rate(rot, game, prog, career, args)
    elif cmd == "redo":
        cmd_redo(rot, game, prog, career, args)
    elif cmd == "switch":
        cmd_switch(career, args)
    elif cmd == "reset":
        cmd_reset(rot, game, prog, career)
    else:
        if cmd not in ("help", "-h", "--help"):
            near = difflib.get_close_matches(cmd, COMMANDS, 1)
            print(f"There is no command '{cmd}'." + (f" Did you mean: python play.py {near[0]}" if near else "") + "\n")
        print(__doc__.strip())


if __name__ == "__main__":
    main(sys.argv[1:])
