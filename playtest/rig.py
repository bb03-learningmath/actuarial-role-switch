"""Play the game without doing the actuarial work: the real play.py in a sandbox, with the checker's answers replayed.

    python playtest/rig.py <base> build                       make the sandbox template from the working tree
    python playtest/rig.py <base> <name> new [seed]           start a game (folder <base>/games/<name>)
    python playtest/rig.py <base> <name> "<command>" ...      run commands

<base> is a scratch folder that also holds cache/ (from cache_results.py). Commands are everything play.py takes
(`play`, `status`, `hint`, `card 2`, `review`, ...) plus the ones listed in HELP. Only the checker is replaced: its
rows come from the cache, mixed according to how much `work` the player says is finished.
"""
import contextlib
import html
import importlib.util
import io
import json
import re
import shlex
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FOLDERS = ("pricing", "claims-analytics", "reinsurance", "capital")
HELP = """GAME COMMANDS (exactly what a real player types after `python play.py`):
  play | status | hint | card [n] | open | office | review | rate N ready|edits|notyet | redo N | undo | calls | mission | words [word] | switch [dept] | reset
  Answer a prompt with "<":  "reset < yes"   "redo 1 < yes"   "card < 2"
STAND-INS for the learner's own spreadsheet and Python work (not part of the game):
  work next         finish and save the work for the current mission
  work all          finish and save the whole current problem, boss included
  work undo         put the current problem's files back to blank
  work break        leave one mistake in the boss work        work fix     repair everything
  work typed        type a number over a formula              work flag    trigger a judgement warning
  work call N       redo the files so that they follow option N of the decision card
  skip N            shortcut: do N whole problems with the first card option, checking as you go
LOOKING:
  page              the office page as plain text (drawing, colour and position are lost)
  gallery           the comic gallery as text
  shot desktop|phone [gallery]    a screenshot of the page; open the file it names
  brief | readme    the problem brief / the project README"""


def build(base):
    t = base / "template"
    shutil.rmtree(t, ignore_errors=True)
    t.mkdir(parents=True)
    for f in ("play.py", "office.py", "sound.js", "README.md", "glossary.json"):
        if (REPO / f).exists():
            shutil.copy(REPO / f, t / f)
    for extra in REPO.glob("game_*.py"):
        shutil.copy(extra, t / extra.name)
    (t / "checks").mkdir()
    for f in ("__init__.py", "common.py"):
        shutil.copy(REPO / "checks" / f, t / "checks" / f)
    tracked = subprocess.run(["git", "ls-files", *FOLDERS], cwd=REPO, capture_output=True, text=True).stdout.splitlines()
    keep = {"starter.xlsx", "starter.py", "memo.md", "reply.md", "cfo_summary.md", "issues_log.xlsx", "director_brief.md",
            "board_note.md", "brief.md", "hints.md", "game.json", "README.md"}
    for f in tracked:
        p = Path(f)
        if p.name in keep and "solutions" not in p.parts:
            (t / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / p, t / p)
    g = ["git", "-c", "user.name=rig", "-c", "user.email=rig@example.invalid", "-c", "commit.gpgsign=false"]
    for a in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "starters"]):
        subprocess.run(g + a, cwd=t, check=True, capture_output=True)


def sample_label(rx):
    if "min_volume" in rx:
        return "min_volume = 30" if "[1-4]" in rx else "min_volume = 60"
    return re.sub(r"\[(\d)\d*\]", r"\1", rx).replace("\\(", "(").replace("\\.", ".").strip("^$")


def sample_value(match):
    kind, _, arg = match.partition(":")
    if arg == "other":
        import datetime
        return datetime.date(2026, 10, 1) if kind == "date" else 0.02
    if kind == "num":
        return float(arg.split(":")[0])
    if kind == "date":
        import datetime
        return datetime.date.fromisoformat(arg)
    return arg.title()


def to_text(page):
    page = re.sub(r"(?s)<style.*?</style>|<script.*?</script>", "", page)
    page = re.sub(r"(?s)<svg class=\"portrait\".*?</svg>", "", page)
    page = re.sub(r"<title>(.*?)</title>", r"[\1] ", page)
    page = re.sub(r"</(p|div|section|li|h1|h2|h3|text|figure|figcaption|header|summary|button|ol|ul|tr)>|<br>", "\n", page)
    page = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return "\n".join(x for x in (re.sub(r"\s+", " ", ln).strip() for ln in page.splitlines()) if x)


class Game:
    def __init__(self, base, name, new=False, seed=1):
        self.base, self.root = base, base / "games" / name
        if new:
            shutil.rmtree(self.root, ignore_errors=True)
            shutil.copytree(base / "template", self.root)
            self.rig = {"seed": seed, "work": {}, "log": []}
            self.save()
        self.rig = json.loads((self.root / "rig.json").read_text())
        for m in [m for m in sys.modules if m in ("office", "play") or m == "checks" or m.startswith(("checks.", "game_"))]:
            del sys.modules[m]
        sys.path[:] = [p for p in sys.path if "/games/" not in p]
        spec = importlib.util.spec_from_file_location("play", self.root / "play.py")
        self.P = importlib.util.module_from_spec(spec)
        sys.modules["play"] = self.P
        with contextlib.redirect_stdout(io.StringIO()):
            spec.loader.exec_module(self.P)
        self.P.run_checks = self.results
        self.P.read_named = self.named
        self.P.open_file = lambda f: print(f"(the rig does not open windows; this would open {Path(f).name})")
        self.problems = []

    def save(self):
        (self.root / "rig.json").write_text(json.dumps(self.rig))

    # ---- the learner's work
    def where(self):
        P = self.P
        c = P.load_career()
        rot = P.rotation(c["current"])
        game, prog = P.load_game(rot), P.load_progress(rot)
        prob, m = P.current(game, prog)
        return rot, game, prog, prob, m

    def w(self, rot, prob):
        return self.rig["work"].setdefault(f"{rot['key']}_{prob['id']}", {"level": 0, "break": 0, "typed": 0, "flag": 0, "call": None})

    def results(self, rot, prob, solution=False):
        P, w = self.P, self.w(rot, prob)
        load = lambda k: [tuple(r) for r in json.loads((self.base / "cache" / f"{rot['key']}_{prob['id']}_{k}.json").read_text())]  # noqa: E731
        sol, sta = load("solution"), load("starter")
        prob = next(p for p in P.load_game(rot)["problems"] if p["id"] == prob["id"])
        ms = [m for m in prob["missions"] if not m.get("boss")]
        n = w["level"]
        if n > len(ms):
            rows = list(sol)
        else:
            mine = [r for m in ms[:n] for s in m["checks"] for r in P.matching(sol, s)]
            theirs = [r for m in ms[:n] for s in m["checks"] for r in P.matching(sta, s)]
            rows = [r for r in sta if r not in theirs and not (n and r[0].startswith("Workbook"))] + mine
        c = P.boss_of(prob).get("card")
        if c and w["call"] is not None and n > len(ms):
            opts = [o["match"] for o in c["options"]]
            if opts[0].startswith("label:"):
                rx = [o[6:] for o in opts]
                sec = next((r[0] for r in rows if any(re.search(x, r[2], re.I) for x in rx)), "Answers")
                rows = [r for r in rows if not any(re.search(x, r[2], re.I) for x in rx)]
                rows.append((sec, "PASS", sample_label(rx[w["call"]]), ""))
        if w["break"] and n > len(ms):
            rows.append(("Answers", "FAIL", "one of the boss answers is off", "check the last cell you changed."))
        if w["typed"] and n:
            rows.append(("Answers", "WARN", "1 answer cell(s) hold typed numbers, not formulas", ""))
        if w["flag"] and n:
            rows.append(("Answers", "WARN", "a selection sits outside the usual range", ""))
        return rows

    def named(self, rot, prob, name):
        w, c = self.w(rot, prob), self.P.boss_of(prob).get("card")
        if w["level"] <= len(prob["missions"]) - 1:
            return None
        return sample_value(c["options"][w["call"] or 0]["match"])

    def work(self, args):
        rot, game, prog, prob, m = self.where()
        if prob is None:
            return "No problem is open: nothing to work on."
        w, ids = self.w(rot, prob), [x["id"] for x in prob["missions"]]
        st = self.P.pstate(prog, prob["id"])
        a = args[0] if args else "next"
        if a == "next":
            w["level"] = max(w["level"], ids.index(m["id"]) + 1)
        elif a == "all":
            w["level"] = len(ids)
        elif a == "undo":
            w.update({"level": 0, "break": 0, "typed": 0, "flag": 0, "call": None})
        elif a in ("break", "typed", "flag"):
            w[a] = 1
        elif a == "fix":
            w.update({"break": 0, "typed": 0, "flag": 0})
        elif a == "call" and len(args) > 1 and args[1].isdigit():
            c = self.P.boss_of(prob).get("card")
            if not c or not 1 <= int(args[1]) <= len(c["options"]):
                return "There is no such option on this problem's card."
            w["call"] = int(args[1]) - 1
        else:
            return "Unknown work command. " + HELP
        if w["level"] == len(ids) and w["call"] is None:
            w["call"] = st["card"] or 0
        self.save()
        f = self.P.problem_folder(rot, prob) / "starter.xlsx"
        if f.exists():
            f.write_bytes(f.read_bytes())
        return f"(saved your files for {prob['id']}: {w['level']} of {len(ids)} steps of the work are done)"

    # ---- commands
    def do(self, line, quiet=False):
        cmd, _, answer = line.partition("<")
        a = shlex.split(cmd)
        a = a[2:] if a[:2] == ["python", "play.py"] else a
        head = a[0].lower() if a else "play"
        if head == "help":
            return HELP
        if head == "work":
            return self.work(a[1:])
        if head == "skip":
            out = ""
            for _ in range(int(a[1]) if len(a) > 1 else 1):
                if self.where()[3] is None:
                    break
                self.do("work all")
                self.do("play")
                if self.where()[3] and self.P.boss_of(self.where()[3]).get("card"):
                    self.do("card 1")
                    self.do("work call 1")
                out = self.do("play")
            return out
        if head in ("page", "gallery"):
            f = self.root / ("office.html" if head == "page" else "gallery.html")
            return to_text(f.read_text(encoding="utf-8")) if f.exists() else "(no page yet: run play first)"
        if head == "shot":
            f = self.root / ("gallery.html" if "gallery" in a else "office.html")
            size = "phone" if "phone" in a else "desktop"
            out = self.root / f"shot_{size}_{len(self.rig['log'])}.png"
            r = subprocess.run(["node", str(REPO / "playtest" / "shot.js"), str(f), str(out), size], capture_output=True, text=True)
            return (r.stdout + r.stderr).strip() + f"\nsaved {out}"
        if head == "readme":
            return (self.root / "README.md").read_text(encoding="utf-8")
        if head == "brief":
            rot, _, _, prob, _ = self.where()
            return (self.P.problem_folder(rot, prob) / "brief.md").read_text(encoding="utf-8") if prob else "No problem is open."
        self.rig["log"].append(line)
        self.save()
        before = self.snapshot()
        attempts = {f"{r['key']}_{q}": s.get("attempt", 1) for r in self.P.ROTATIONS for q, s in self.P.load_progress(r)["problems"].items()}
        buf, stdin = io.StringIO(), sys.stdin
        sys.stdin = io.StringIO(answer.strip() + "\n") if answer else io.StringIO("")
        try:
            with contextlib.redirect_stdout(buf):
                self.P.main([] if head == "play" else a)
        except SystemExit:
            pass
        except BaseException:  # noqa: BLE001
            buf.write("\n" + traceback.format_exc(limit=-3))
            self.problems.append((line, "exception", traceback.format_exc(limit=-3)))
        finally:
            sys.stdin = stdin
        out = buf.getvalue()
        if head in ("redo", "undo"):  # the learner's files change with the game: follow them
            rot, game, prog, *_ = self.where()
            for p in game["problems"]:
                k, n = f"{rot['key']}_{p['id']}", prog["problems"].get(p["id"], {}).get("attempt", 1)
                if n != attempts.get(k, 1):
                    shelf = self.rig.setdefault("shelf", {})
                    if head == "redo":
                        shelf[k] = self.rig["work"].pop(k, None)
                    elif shelf.get(k):
                        self.rig["work"][k] = shelf.pop(k)
            self.save()
        self.check(line, head, a, out, before)
        return out

    def snapshot(self):
        return {f.name + f.parent.name: f.read_text() for f in [*self.root.glob("*/progress.json"), self.root / "career.json"] if f.exists()}

    def check(self, line, head, args, out, before):
        bad = lambda what, d="": self.problems.append((line, what, d))  # noqa: E731
        P = self.P
        if re.search(r"\bnan\b|\bNone\b(?! of| yet)|\bundefined\b|\{[a-z_]+\}", out):
            bad("odd text on screen", re.search(r".*(?:\bnan\b|\bNone\b(?! of| yet)|\bundefined\b|\{[a-z_]+\}).*", out).group(0))
        for ln in out.splitlines():
            if "office.html wasn't redrawn" in ln:
                bad("office page failed", ln)
        if head == "status" and before and {k: json.loads(v).get("xp") for k, v in self.snapshot().items()} != {k: json.loads(v).get("xp") for k, v in before.items()}:
            bad("status changed the XP")
        career = P.load_career()
        for rot in P.ROTATIONS:
            g, p = P.load_game(rot), P.load_progress(rot)
            ids = [m["id"] for q in g["problems"] for m in q["missions"]]
            if len(p["done"]) != len(set(p["done"])) or set(p["done"]) - set(ids):
                bad("done list is wrong", str(p["done"]))
            top = sum(m["xp"] + (sum(g["xp"].values()) if m.get("boss") else 0) for q in g["problems"] for m in q["missions"])
            if not 0 <= p["xp"] <= top:
                bad("XP out of range", f"{rot['key']} {p['xp']} of {top}")
            if sum(x["xp"] for x in p["log"]) != p["xp"]:
                bad("XP log does not add up", f"{rot['key']} {sum(x['xp'] for x in p['log'])} vs {p['xp']}")
            if not 0 <= p["rank"] < len(g["ranks"]):
                bad("rank out of range", str(p["rank"]))
            for q in g["problems"]:
                s = p["problems"].get(q["id"], {})
                if s.get("boss_passed") != (q["missions"][-1]["id"] in p["done"]) and s:
                    bad("boss flag and done list disagree", q["id"])
                if s.get("promoted") and not s.get("boss_passed"):
                    bad("promoted without a boss", q["id"])
            if rot["key"] in career["stamps"] and set(P.letters(g)) - set(p["variants_passed"]):
                bad("stamp without both variants", rot["key"])
        if not P.department_open(P.rotation(career["current"])):
            bad("standing on a locked floor", career["current"])
        f = self.root / "office.html"
        if head == "play" and f.exists():
            t = to_text(f.read_text(encoding="utf-8"))
            if re.search(r"\bnan\b|\bNone\b(?! of| yet)|\bundefined\b", t):
                bad("odd text on the page", re.search(r".*(?:\bnan\b|\bNone\b(?! of| yet)|\bundefined\b).*", t).group(0))
            shown = re.search(r"XP \(career\)\s+(\d+)", t)
            if shown and int(shown.group(1)) != P.career_xp():
                bad("page and state show different XP", shown.group(1))


def main():
    base = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "build":
        return build(base)
    name, cmds = sys.argv[2], sys.argv[3:]
    dl = base / "deadline_check" if name.startswith("check") else base / "deadline_play"
    if dl.exists() and time.time() > float(dl.read_text()):
        print("TIME IS UP. Report now with what you have seen.")
        return None
    if cmds and cmds[0] == "new":
        g = Game(base, name, True, int(cmds[1]) if len(cmds) > 1 else 1)
        print("New game ready.\n" + HELP)
        cmds = cmds[2:]
    else:
        g = Game(base, name)
    for c in cmds:
        print(f"\n>>> {c}")
        print(g.do(c))
    return None


if __name__ == "__main__":
    main()
