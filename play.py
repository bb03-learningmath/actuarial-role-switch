"""
The game layer for the role tracks: rotations, missions, XP, ranks, decision cards and sign-offs.

    python play.py             check your current mission, collect XP, see what's next
    python play.py status      show progress without checking anything
    python play.py hint        show the next hint for the current problem (costs the "no hints" bonus)
    python play.py card        answer the decision card for the current boss
    python play.py open        open the current problem's workbook in Excel
    python play.py office      redraw office.html and open it in your browser
    python play.py review      your end-of-rotation review: pass it for the sign-off stamp
    python play.py rate N S    record your manager's Status for problem N: ready, edits or notyet
    python play.py redo N      start problem N again from a fresh starter (keeps your old files)
    python play.py switch [R]  list rotations, or move to rotation R (e.g. pricing)
    python play.py reset       start the current rotation's game again (asks first; your files stay)

Save and close your workbook in Excel before running it: the checker reads the values Excel stored at
the last save. Game state lives in career.json (root) and progress.json (one per rotation).
"""
from __future__ import annotations

import importlib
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

LINE = "-" * 70
# The four rotations at Larkspur, in the order they appear on the office map.
ROTATIONS = [
    {"key": "pricing", "name": "Pricing", "folder": "pricing", "tracks": {"A": ("A_rate_indication", "checks.pricing_A")}},
    {"key": "claims", "name": "Claims analytics", "folder": "claims-analytics", "tracks": {}},
    {"key": "reinsurance", "name": "Reinsurance", "folder": "reinsurance", "tracks": {}},
    {"key": "capital", "name": "Capital", "folder": "capital", "tracks": {}},
]
CAREER_TITLES = ["New joiner", "Specialist", "Two-role analyst", "Three-role analyst", "Generalist actuary"]
RATINGS = ["Developing", "Solid", "Strong", "Exceptional"]
STATUS_POINTS = {"ready": 2, "edits": 1, "notyet": 0}
STATUS_TEXT = {"ready": "Ready to send", "edits": "Ready after small edits", "notyet": "Not yet"}
WORK_FILES = ("starter.xlsx", "starter.py", "memo.md")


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
    for k, v in {"xp": 0, "rank": 0, "done": [], "problems": {}, "log": []}.items():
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


def boss_of(prob):
    return next(m for m in prob["missions"] if m.get("boss"))


def current(game, prog):
    """(problem, mission) to work on: a boss that's cleared but not yet promoted first, else the first open mission."""
    for prob in game["problems"]:
        st = prog["problems"].get(prob["id"], {})
        if st.get("boss_passed") and not st.get("promoted"):
            return prob, boss_of(prob)
    for prob in game["problems"]:
        for m in prob["missions"]:
            if m["id"] not in prog["done"]:
                return prob, m
    return None, None


def problem_folder(rot, prob):
    sub, _ = rot["tracks"][prob["letter"]]
    return ROOT / rot["folder"] / sub / _folder_name(rot, prob)


def _folder_name(rot, prob):
    sub, _ = rot["tracks"][prob["letter"]]
    hits = sorted((ROOT / rot["folder"] / sub).glob(f"{prob['n']:02d}_*"))
    return hits[0].name if hits else f"{prob['n']:02d}"


def rel(p):
    try:
        return str(Path(p).relative_to(ROOT))
    except ValueError:
        return str(p)


def who(game, key):
    return game["cast"].get(key, key.title())


def first_name(game, key):
    return who(game, key).split()[0]


# ------------------------------------------------------------------ running the checker
def run_checks(rot, prob):
    """Run the track's checker quietly. Returns a list of (section, status, label, hint), or raises."""
    _, module = rot["tracks"][prob["letter"]]
    mod = importlib.import_module(module)
    rep = mod.collect(prob["n"])
    return rep.results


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


def habits_of(results):
    """Three habits, read from the checker: assumption stated, answers linked, no judgement flags."""
    stated_rows = [r for r in results if re.search(r"assumption|rationale", r[2], re.I)]
    warns = [r for r in results if r[1] == "WARN"]
    typed = [r for r in warns if "typed numbers" in r[2]]
    flags = [r for r in warns if r not in typed]
    return {
        "stated": bool(stated_rows) and all(r[1] == "PASS" for r in stated_rows),
        "linked": not typed,
        "clean": not flags,
    }, [r[2] for r in typed], [r[2] for r in flags]


# ------------------------------------------------------------------ decision cards
def card_choice_ok(book_value, match, other_matches):
    """Does the workbook agree with the card option the learner picked?"""
    kind, _, arg = match.partition(":")
    if kind == "text":
        return str(book_value or "").strip().lower().startswith(arg)
    if kind == "num":
        v = _num(book_value)
        if v is None:
            return False
        if arg == "other":
            return not any(card_choice_ok(book_value, o, []) for o in other_matches)
        lo, hi = (float(x) for x in arg.split(":"))
        return lo - 1e-9 <= v <= hi + 1e-9
    if kind == "date":
        d = _date(book_value)
        if d is None:
            return False
        if arg == "other":
            return not any(card_choice_ok(book_value, o, []) for o in other_matches)
        return d.isoformat() == arg
    return True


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


def card_mismatch(rot, prob, card, choice):
    if choice is None:
        return None
    opt = card["options"][choice]
    others = [o["match"] for i, o in enumerate(card["options"]) if i != choice]
    v = read_named(rot, prob, card["cell"])
    if card_choice_ok(v, opt["match"], others):
        return None
    return f"You chose \"{opt['label']}\" on the card, but {card['cell']} in the workbook says {v!r}."


# ------------------------------------------------------------------ display
def bar(value, total, width=24):
    n = 0 if total <= 0 else round(width * min(value, total) / total)
    return "#" * n + "." * (width - n)


def rank_name(game, prog):
    return game["ranks"][min(prog["rank"], len(game["ranks"]) - 1)]


def header(rot, game, prog, career):
    n_m = sum(len(p["missions"]) for p in game["problems"])
    print("=" * 70)
    print(f" LARKSPUR ROTATIONS  |  {career_title(career)}  |  career XP {career_xp()}")
    print(f" {rot['name']} rotation: {rank_name(game, prog)}  |  {prog['xp']} XP  |  "
          f"missions {len(prog['done'])}/{n_m} [{bar(len(prog['done']), n_m)}]")
    print("=" * 70)


def say(game, line):
    k, _, text = line.partition(": ")
    print(f"   {first_name(game, k)}: \"{text}\"")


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
    print(f"   \"{m['ask']}\"")
    for h in m.get("how", []):
        print(f"   - {h}")
    if m.get("card"):
        c = m["card"]
        if st["card"] is None:
            print(f" DECISION CARD: {c['title']}  ->  python play.py card")
        else:
            print(f" Your call: {c['options'][st['card']]['label']}")
    print(f" Work in: {rel(folder)}/  (starter.xlsx" + (", starter.py" if (folder / 'starter.py').exists() else "")
          + (", memo.md" if (folder / 'memo.md').exists() else "") + ")")
    print(f" Brief: {rel(folder / 'brief.md')}    Full checker: python check.py {rot['folder']} {prob['letter']} {prob['n']}")


# ------------------------------------------------------------------ the main check
def play(rot, game, prog, career):
    prob, m = current(game, prog)
    if prob is None:
        header(rot, game, prog, career)
        if rot["key"] in career["stamps"]:
            print(" " + game["signed_off"])
        else:
            plan = [p for p in prog.get("redo_plan", []) if not pstate(prog, p)["redo"]]
            if plan:
                print(f" Development plan: python play.py redo {plan[0][1:]}, then python play.py review")
            else:
                print(" Every mission is done. Run: python play.py review  (pass it for the sign-off stamp)")
        print("=" * 70)
        return
    st = pstate(prog, prob["id"])
    try:
        results = run_checks(rot, prob)
    except Exception as e:  # noqa: BLE001
        header(rot, game, prog, career)
        print(f" The checker stopped on {prob['id']}: {type(e).__name__}: {e}")
        print(f" Run python check.py {rot['folder']} {prob['letter']} {prob['n']} to see the full output.")
        print("=" * 70)
        return

    lines, todo, earned = [], [], 0
    xp_on = not st["redo"]
    first_open = None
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
                first_open = first_open or mm
                continue
            mismatch = card_mismatch(rot, prob, mm["card"], st["card"]) if mm.get("card") else None
            if state == "done" and mismatch:
                lines.append(f" {first_name(game, game['reviewer'])}: {mismatch} Make the workbook and your call agree.")
                first_open = first_open or mm
                continue
            if state != "done":
                if seen_before:  # the boss only counts as tried once you've been shown it
                    st["boss_runs"] += 1
                first_open = first_open or mm
                lines.append(f" Boss: {sum(r[1] != 'FAIL' for r in results)} of {len(results)} checks pass.")
                lines += [f"  [ ] {r[2]}" + (f"\n      hint: {r[3].splitlines()[0]}" if r[3] else "") for r in fails[:5]]
                if len(fails) > 5:
                    lines.append(f"  ... and {len(fails) - 5} more (python check.py {rot['folder']} {prob['letter']} {prob['n']})")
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
        elif state == "done":
            prog["done"].append(mm["id"])
            gain = mm["xp"] if xp_on else 0
            earned += gain
            lines.append(f"  [x] {mm['id']} {mm['title']}  +{gain} XP")
        else:
            if first_open is None:
                first_open = mm
                todo += [f"  [ ] {r[2]}" + (f"\n      hint: {r[3].splitlines()[0]}" if r[3] else "") for r in fails[:5]]
                if len(fails) > 5:
                    todo.append(f"  ... and {len(fails) - 5} more")

    # habits and promotion, once the boss is down
    h, typed, flags = habits_of(results)
    if st["boss_passed"] and not st["promoted"]:
        st["habits"] = h
        if sum(h.values()) >= game["habit_gate"]:
            st["promoted"] = True
            if xp_on:
                prog["rank"] = min(prog["rank"] + 1, len(game["ranks"]) - 1)
                lines.append(f"  PROMOTED: you are now {rank_name(game, prog)}.")
            lines.append(f"  Next: say 'review {rot['folder']} {prob['letter']} {prob['n']}' to Claude for "
                         f"{first_name(game, game['reviewer'])}'s review, then python play.py rate {prob['n']} <ready|edits|notyet>.")
        else:
            lines.append(f"  Boss cleared, but promotion is ON HOLD: {first_name(game, game['reviewer'])} wants "
                         f"{game['habit_gate']} of 3 habits.")
            lines += habit_lines(h, typed, flags)
            lines.append("  Fix it, save, and run python play.py again.")

    st["stuck"] = 0 if earned or st["promoted"] else st["stuck"] + 1
    prog["xp"] += earned
    if earned:
        prog["log"].append({"at": datetime.now().isoformat(timespec="minutes"), "problem": prob["id"], "xp": earned})
    prog["last"] = {"problem": prob["id"], "habits": h, "typed": typed, "flags": flags}
    save_progress(rot, prog)

    header(rot, game, prog, career)
    if earned:
        print(f" +{earned} XP")
    for ln in lines:
        print(ln)
    nxt_prob, nxt = current(game, prog)
    if nxt is not None:
        print(LINE)
        show_mission(rot, game, prog, nxt_prob, nxt)
        if todo and nxt_prob["id"] == prob["id"]:
            print(" Still to fix:")
            for ln in todo:
                print(ln)
        if st["stuck"] >= 3 and nxt_prob["id"] == prob["id"]:
            print(" Three checks without progress. A nudge: python play.py hint")
    else:
        print(LINE)
        print(" Every mission in this rotation is done. Run: python play.py review")
    print("=" * 70)
    draw(rot, game, prog, career)


def habit_lines(h, typed, flags):
    out = []
    if not h["stated"]:
        out.append("   - Stated it: an assumption or rationale cell is missing or too thin.")
    if not h["linked"]:
        out.append("   - Linked: " + "; ".join(typed))
    if not h["clean"]:
        out.append("   - No flags: " + "; ".join(flags))
    return out


# ------------------------------------------------------------------ commands
def cmd_status(rot, game, prog, career):
    header(rot, game, prog, career)
    for prob in game["problems"]:
        st = pstate(prog, prob["id"])
        marks = "".join("x" if m["id"] in prog["done"] else "." for m in prob["missions"])
        extra = []
        if st["promoted"]:
            extra.append("promoted")
        elif st["boss_passed"]:
            extra.append("promotion on hold")
        if st["status"]:
            extra.append(STATUS_TEXT[st["status"]])
        print(f"  {prob['id']}  {prob['title']:<22} [{marks}]  " + ", ".join(extra))
    prob, m = current(game, prog)
    if m:
        print(LINE)
        show_mission(rot, game, prog, prob, m)
    print("=" * 70)


def hint_blocks(folder):
    p = folder / "hints.md"
    if not p.exists():
        return []
    t = p.read_text(encoding="utf-8")
    return re.findall(r"<summary><b>(.*?)</b></summary>(.*?)</details>", t, re.S)


def cmd_hint(rot, game, prog, career):
    prob, m = current(game, prog)
    if prob is None:
        print("Nothing left to hint at in this rotation.")
        return
    st = pstate(prog, prob["id"])
    blocks = hint_blocks(problem_folder(rot, prob))
    if not blocks:
        print("No hints file for this problem.")
        return
    i = min(st["hints"], len(blocks) - 1)
    title, body = blocks[i]
    print("=" * 70)
    print(f" {prob['id']} {title}  ({i + 1} of {len(blocks)})")
    print(LINE)
    print(body.strip())
    print("=" * 70)
    if st["hints"] < len(blocks):
        st["hints"] += 1
    if st["hints"] == 1:
        print(" (Hints used on this problem: the boss's 'no hints' bonus is gone, nothing else changes.)")
    save_progress(rot, prog)


def cmd_card(rot, game, prog, career):
    prob, m = current(game, prog)
    if prob is None:
        print("No card to play.")
        return
    boss = boss_of(prob)
    card = boss.get("card")
    st = pstate(prog, prob["id"])
    if not card:
        print("This boss has no decision card.")
        return
    print("=" * 70)
    print(f" DECISION CARD ({prob['id']}): {card['title']}")
    print(LINE)
    print(f" {card['text']}")
    print(" Every option here is defensible. The only wrong move is a workbook that disagrees with your call.")
    for i, o in enumerate(card["options"], 1):
        print(f"   {i}. {o['label']}")
    if st["card"] is not None:
        print(f" Current call: {st['card'] + 1}. Pick again to change it.")
    print("=" * 70)
    try:
        ans = input(" Your choice (number, Enter to leave it): ").strip()
    except EOFError:
        ans = ""
    if ans.isdigit() and 1 <= int(ans) <= len(card["options"]):
        st["card"] = int(ans) - 1
        save_progress(rot, prog)
        print(f" Noted. Set {card['cell']} to match, write your reason in the assumption cell, save, and run python play.py.")


def cmd_open(rot, game, prog, career):
    prob, _ = current(game, prog)
    if prob is None:
        print("Nothing to open.")
        return
    f = problem_folder(rot, prob) / "starter.xlsx"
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


def kpi(game, prog):
    sts = [pstate(prog, p["id"]) for p in game["problems"]]
    done = [s for s in sts if s["boss_passed"]]
    pts = [problem_points(s) for s in done]
    frac = sum(a for a, _ in pts) / sum(b for _, b in pts) if pts else 0.0
    habit_share = sum(sum((s["habits"] or {}).values()) for s in done) / (3 * len(done)) if done else 0.0
    rating = "Exceptional" if frac >= 0.85 else "Strong" if frac >= 0.65 else "Solid" if frac >= 0.43 else "Developing"
    return frac, habit_share, rating, len(done)


def cmd_review(rot, game, prog, career):
    frac, habit_share, rating, n_done = kpi(game, prog)
    boss_total = len(game["problems"])
    bar_ = game["pass"]
    passed = (n_done == boss_total and RATINGS.index(rating) >= RATINGS.index(bar_["min_rating"])
              and habit_share >= bar_["min_habits"])
    if passed and rot["key"] not in career["stamps"]:
        career["stamps"].append(rot["key"])
        save_career(career)
    header(rot, game, prog, career)
    print(f" ROTATION REVIEW with {who(game, game['reviewer'])}")
    print(LINE)
    for p in game["problems"]:
        st = pstate(prog, p["id"])
        if not st["boss_passed"]:
            print(f"  {p['id']}  {p['title']:<22} not finished")
            continue
        a, b = problem_points(st)
        h = st["habits"] or {}
        tags = [t for t, ok in (("first try", st["first_try"]), ("no hints", st["hints"] == 0),
                                ("stated", h.get("stated")), ("linked", h.get("linked")), ("no flags", h.get("clean"))) if ok]
        s = f", {STATUS_TEXT[st['status']]}" if st["status"] else ", not yet rated"
        print(f"  {p['id']}  {p['title']:<22} {a:g}/{b}  ({', '.join(tags) or '-'}{s})")
    print(LINE)
    print(f"  Score {frac:.0%} -> {rating}.  Habits {habit_share:.0%}.")
    unrated = [p["id"] for p in game["problems"] if not pstate(prog, p["id"])["status"]]
    if n_done < boss_total:
        print(f"  Not yet: {boss_total - n_done} boss(es) still to clear.")
    elif passed:
        prog["passed"] = True
        print(f"  PASSED. {game['signed_off']}")
        print(f"  Career title: {career_title(career)}.")
        if unrated:
            print(f"  (Problems {', '.join(unrated)} have no manager Status recorded; adding them can lift the rating.)")
    else:
        weakest = sorted((p for p in game["problems"]), key=lambda p: problem_points(pstate(prog, p["id"]))[0]
                         / problem_points(pstate(prog, p["id"]))[1])[:2]
        prog["redo_plan"] = [p["id"] for p in weakest]
        print(f"  Not signed off yet: the bar is {bar_['min_rating']} with habits at {bar_['min_habits']:.0%}+.")
        print("  Development plan: " + " and ".join(f"{p['id']} ({p['title']})" for p in weakest) + ".")
        print(f"  python play.py redo {weakest[0]['n']} keeps your old files and starts that problem fresh.")
        if unrated:
            print(f"  Getting a manager Status on {', '.join(unrated)} (python play.py rate N S) also counts.")
    print("=" * 70)
    save_progress(rot, prog)
    draw(rot, game, prog, career)


def cmd_rate(rot, game, prog, career, args):
    if len(args) != 2 or args[1].lower() not in STATUS_POINTS:
        print("Usage: python play.py rate N ready|edits|notyet   (the Status line from your manager's review)")
        return
    prob = next((p for p in game["problems"] if str(p["n"]) == args[0] or p["id"] == args[0].upper()), None)
    if prob is None:
        print(f"No problem {args[0]}.")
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
    try:
        r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H", "--", rel(path).replace("\\", "/")],
                           cwd=ROOT, capture_output=True, text=True, check=True)
        commits = r.stdout.split()
        if not commits:
            return False
        subprocess.run(["git", "checkout", commits[-1], "--", rel(path).replace("\\", "/")], cwd=ROOT, check=True,
                       capture_output=True)
        return True
    except Exception:  # noqa: BLE001
        return False


def cmd_redo(rot, game, prog, career, args):
    target = args[0] if args else (prog.get("redo_plan") or [None])[0]
    prob = next((p for p in game["problems"] if target and (str(p["n"]) == str(target).lstrip("A") or p["id"] == str(target).upper())), None)
    if prob is None:
        print("Usage: python play.py redo N   (N is the problem number, e.g. 3)")
        return
    folder = problem_folder(rot, prob)
    st = pstate(prog, prob["id"])
    k = st["attempt"]
    print(f"Redo {prob['id']} {prob['title']}. Close the files in Excel first.")
    for name in WORK_FILES:
        f = folder / name
        if not f.exists():
            continue
        keep = folder / f"{f.stem}_attempt{k}{f.suffix}"
        shutil.copyfile(f, keep)
        ok = git_original(f)
        print(f"  {name}: kept as {keep.name}; " + ("fresh copy restored." if ok else
              "couldn't restore it with git. Restore it yourself (git checkout -- <file>) or re-download it."))
    prog["done"] = [d for d in prog["done"] if not any(m["id"] == d for m in prob["missions"])]
    st.update({"boss_passed": False, "promoted": False, "boss_runs": 0, "hints": 0, "card": None, "first_try": False,
               "redo": True, "attempt": k + 1, "status": None, "habits": None, "stuck": 0})
    save_progress(rot, prog)
    print("  Redo clears earn no XP and no rank, but the next review counts them. Run python play.py.")


def cmd_switch(game_unused, career, args):
    if not args:
        print("=" * 70)
        print(" ROTATIONS AT LARKSPUR")
        print(LINE)
        for r in ROTATIONS:
            here = "  <- you are here" if r["key"] == career["current"] else ""
            if r["key"] in career["stamps"]:
                s = "signed off"
            elif built(r):
                s = f"open, {load_progress(r)['xp']} XP"
            else:
                s = "not built yet"
            print(f"  {r['key']:<12} {r['name']:<18} {s}{here}")
        print(LINE)
        print(" Move with python play.py switch <key>. Your progress in each rotation is kept.")
        print("=" * 70)
        return
    r = rotation(args[0].lower())
    if r is None:
        print(f"No rotation '{args[0]}'. Try: {', '.join(x['key'] for x in ROTATIONS)}")
    elif not built(r):
        print(f"The {r['name']} rotation isn't built yet: it has no {rel(game_path(r))}.")
    else:
        career["current"] = r["key"]
        save_career(career)
        print(f"You're now on the {r['name']} rotation. Run python play.py.")


def cmd_reset(rot, game, prog, career):
    ans = input(f"Reset the {rot['name']} game (XP, missions, ranks)? Your work files are not touched. Type yes: ")
    if ans.strip().lower() == "yes":
        (ROOT / rot["folder"] / "progress.json").unlink(missing_ok=True)
        if rot["key"] in career["stamps"]:
            career["stamps"].remove(rot["key"])
            save_career(career)
        print("Reset. Run python play.py.")


def draw(rot, game, prog, career):
    try:
        import office
        office.draw(ROOT, ROTATIONS, career, {r["key"]: (load_game(r), load_progress(r)) for r in ROTATIONS if built(r)},
                    rot["key"])
    except Exception as e:  # noqa: BLE001
        print(f" (office.html wasn't redrawn: {e})")


def main(argv):
    career = load_career()
    rot = rotation(career["current"])
    if rot is None or not built(rot):
        rot = next(r for r in ROTATIONS if built(r))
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
        cmd_card(rot, game, prog, career)
    elif cmd == "open":
        cmd_open(rot, game, prog, career)
    elif cmd == "office":
        draw(rot, game, prog, career)
        print(f"Opening {rel(ROOT / 'office.html')}")
        open_file(ROOT / "office.html")
    elif cmd == "review":
        cmd_review(rot, game, prog, career)
    elif cmd == "rate":
        cmd_rate(rot, game, prog, career, args)
    elif cmd == "redo":
        cmd_redo(rot, game, prog, career, args)
    elif cmd == "switch":
        cmd_switch(game, career, args)
    elif cmd == "reset":
        cmd_reset(rot, game, prog, career)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
