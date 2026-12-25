"""Regression tests for the game layer: one per bug the playtests confirmed.  python -m unittest playtest.test_game

The checker is replaced by made-up rows, so the tests need no workbooks and hold no solution numbers.
"""
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "playtest")]
import office  # noqa: E402
import play as P  # noqa: E402
from checks import common  # noqa: E402

FOLDERS = ("pricing", "claims-analytics", "reinsurance", "capital")


class Game(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.keep = (P.ROOT, P.run_checks, P.read_named, P.git_original)
        for f in FOLDERS:
            (self.dir / f).mkdir()
            g = json.loads((REPO / f / "game.json").read_text(encoding="utf-8"))
            for m in (m for q in g["problems"] for m in q["missions"] if not m.get("boss")):
                m["checks"] = [m["id"]]  # one made-up section for each mission
            (self.dir / f / "game.json").write_text(json.dumps(g), encoding="utf-8")
        shutil.copy(REPO / "glossary.json", self.dir)
        P.ROOT = self.dir
        self.level, self.extra, self.cell = 0, [], None
        P.run_checks = lambda rot, prob, solution=False: self.rows(prob)
        P.read_named = lambda *a: self.cell
        self.keep_open, P.open_file = P.open_file, lambda f: None
        P.git_original = lambda f: f.write_text("blank") and True

    def tearDown(self):
        P.ROOT, P.run_checks, P.read_named, P.git_original = self.keep
        P.open_file = self.keep_open
        shutil.rmtree(self.dir)

    def rows(self, prob):
        out = []
        for i, m in enumerate(prob["missions"]):
            for s in m["checks"]:
                if s != "*":
                    out.append((s, "PASS" if i < self.level else "FAIL", f"{m['id']} = None", ""))
        return out + self.extra

    def do(self, *args, say=""):
        out, stdin = io.StringIO(), sys.stdin
        sys.stdin = io.StringIO(say + "\n" if say else "")
        try:
            with contextlib.redirect_stdout(out):
                P.main(list(args))
        finally:
            sys.stdin = stdin
        return out.getvalue()

    def prog(self, f="pricing"):
        return json.loads((self.dir / f / "progress.json").read_text())

    def clear_a1(self):
        self.level, self.cell = 9, "Written"
        self.do("play")
        self.do("card", "1")
        return self.do("play")

    def page(self):
        return (self.dir / "office.html").read_text(encoding="utf-8")

    # ---- crashes
    def test_reset_without_an_answer(self):
        self.assertIn("Nothing was reset", self.do("reset"))

    def test_odd_digits_and_bad_options(self):
        self.assertIn("isn't an option", self.do("card", "²"))
        self.assertIn("isn't an option", self.do("card", "99"))
        self.assertIn("No problem", self.do("rate", "²", "ready"))

    def test_unknown_command_is_named(self):
        self.assertIn("Did you mean: python play.py status", self.do("statsu"))

    def test_learner_file_problems_fail_only_their_own_checks(self):
        f = self.dir / "starter.py"
        f.write_text("def there():\n    return 1\n")
        mod, err = common.import_learner(f, "t1")
        rep = common.Report("t", quiet=True)
        self.assertFalse(common.call(rep, "gone()", mod.gone)[0])
        self.assertIn("no function called gone()", rep.results[-1][3])
        self.assertTrue(common.call(rep, "there()", mod.there)[0])
        self.assertIsNone(getattr(mod, "TARGET_QUARTER", None))
        f.write_text("import sys\nsys.exit(0)\n")
        self.assertIn("exit()", common.import_learner(f, "t2")[1])

    def test_crash_half_way_keeps_the_rows_before_it(self):
        P.run_checks = self.keep[1]
        rot = {"key": "x", "folder": "x", "tracks": {"A": ("A", "half_way_checker")}}

        def collect(n, solution=False):
            rep = common.Report("t", quiet=True)
            rep.section("One")
            rep.check(True, "fine")
            rep.section("Two")
            rep.check(True, "half")
            raise KeyError("Worksheet Inputs does not exist.")
        sys.modules["half_way_checker"] = type("M", (), {"collect": staticmethod(collect)})
        rows = P.run_checks(rot, {"letter": "A", "n": 1})
        self.assertEqual([r[0] for r in rows], ["One", P.STOPPED])
        self.assertIn("sheet 'Inputs' is missing", rows[-1][2])

    # ---- rules
    def test_redo_needs_a_finished_problem(self):
        self.assertIn("isn't finished yet", self.do("redo", "A3", "yes"))
        self.assertIn("isn't finished yet", self.do("redo", "B1", "yes"))

    def test_mismatch_costs_the_first_try(self):
        self.level, self.cell = 9, "Earned"
        self.do("card", "1")
        self.do("play")
        self.do("play")
        self.cell = "Written"
        self.assertNotIn("first try", self.do("play"))

    def test_waiting_for_the_card_is_not_being_stuck(self):
        self.level = 9
        out = [self.do("play") for _ in range(5)][-1]
        self.assertNotIn("without progress", out)
        self.assertIn("> python play.py card", out)

    def test_no_mission_is_free(self):
        g = json.loads((REPO / "pricing/game.json").read_text(encoding="utf-8"))
        m = next(m for p in g["problems"] for m in p["missions"] if m["id"] == "B1.2")
        self.assertEqual(P.mission_state([("Python: starter.py", "PASS", "starter.py imports", "")], m)[0], "open")

    # ---- redo, reset, undo
    def test_undo_a_redo_brings_back_files_ticks_and_score(self):
        self.clear_a1()
        folder = self.dir / "pricing" / "A_rate_indication" / "01_x"
        folder.mkdir(parents=True)
        (folder / "starter.xlsx").write_text("my work")
        before = self.prog()
        self.do("redo", "A1", say="no")
        self.assertEqual(before["done"], self.prog()["done"])
        self.do("redo", "A1", say="yes")
        self.assertEqual((folder / "starter.xlsx").read_text(), "blank")
        self.assertEqual(self.prog()["done"], [])
        (folder / "starter.xlsx").write_text("second go")
        self.do("undo")
        self.assertEqual((folder / "starter.xlsx").read_text(), "my work")
        self.assertIn("second go", [f.read_text() for f in folder.iterdir()])
        after = self.prog()
        self.assertEqual((sorted(before["done"]), before["xp"], before["rank"]), (sorted(after["done"]), after["xp"], after["rank"]))
        self.assertTrue(after["problems"]["A1"]["promoted"])
        self.do("redo", "A1", say="yes")  # and a later redo must not overwrite the kept files
        self.assertIn("second go", [f.read_text() for f in folder.iterdir()])

    def test_undo_a_reset_and_undo_again(self):
        self.clear_a1()
        xp = self.prog()["xp"]
        self.do("reset", say="yes")
        self.do("undo")
        self.assertEqual(self.prog()["xp"], xp)
        self.do("undo")
        self.assertEqual(P.load_progress(P.ROTATIONS[0])["xp"], 0)

    # ---- what the screens say
    def test_letters_are_not_quoted_twice(self):
        self.level = 9
        self.assertNotIn('""', self.do("play"))

    def test_blank_cells_are_called_blank(self):
        out = self.do("play")
        self.assertIn("A1.1 = blank", out)
        self.assertNotIn("None", out)

    def test_the_brief_is_shown_once(self):
        first, again = self.do("play"), self.do("play")
        self.assertIn("from Tom Achebe", first)
        self.assertNotIn("from Tom Achebe", again)
        self.assertIn("from Tom Achebe", self.do("mission"))
        self.assertLess(len(again.split()), len(first.split()) * .6)

    def test_every_screen_ends_with_one_next_step(self):
        for args in (("play",), ("status",), ("mission",), ("switch", "pricing")):
            self.assertEqual(self.do(*args).count(" NEXT  "), 1, args)
        self.assertIn('id="cmd">python play.py<', self.page())

    def test_kpi_card_is_fair_before_the_end(self):
        self.clear_a1()
        self.assertIn("On track, 4 to go", self.page())
        self.assertNotIn("Below the bar", self.page())

    def finish_core(self):
        for prob in [p for p in P.load_game(P.ROTATIONS[0])["problems"] if p["letter"] == "A"]:
            self.level = 9
            self.do("play")
            card = P.boss_of(prob)["card"]
            kind, _, arg = card["options"][0]["match"].partition(":")
            self.cell = {"text": arg, "num": arg.split(":")[0], "date": arg}[kind]
            self.do("card", "1")
            self.do("play")

    def test_signed_off_only_after_the_review(self):
        self.finish_core()
        self.assertIn("Ready for review", self.page())
        self.assertNotIn("Signed off!", self.page())
        out = self.do("review")
        self.assertIn("PASSED", out)
        self.assertIn("missions 25/25", out)
        self.assertNotIn("can lift the rating", out)
        self.assertIn("signed off: 100%", self.page())
        self.level = 0
        self.assertIn("switch claims", self.do("play"))

    def test_failed_review_leads_to_redo_then_review(self):
        self.finish_core()
        p = self.prog()
        for q in p["problems"].values():
            q.update(first_try=False, hints=3, habits={"stated": False, "linked": False, "clean": False})
        P.save_progress(P.ROTATIONS[0], p)
        self.assertRegex(self.do("review"), r"> python play\.py redo A\d")
        first = self.prog()["redo_plan"][0]
        self.do("redo", first, say="yes")
        self.assertNotIn("> python play.py redo", self.do("status"))

    def test_welcome_back(self):
        self.clear_a1()
        self.assertIsNone(P.last_time(self.prog()))
        self.assertIn("you worked on A1", P.last_time(self.prog(), datetime.now() + timedelta(days=14)))

    def test_calls_are_kept(self):
        self.clear_a1()
        self.assertIn("You said: Written", self.do("calls"))
        self.assertIn("Your last call", self.page())

    def test_glossary_is_sound(self):
        words = json.loads((REPO / "glossary.json").read_text(encoding="utf-8"))
        names = [w[0] for w in words.values()]
        self.assertEqual(len(names), len(set(names)))
        self.assertIn("claims growth", self.do("words", "tail"))

    def test_long_names_fit_the_building(self):
        self.do("play")
        self.assertNotIn("…", office.building(P.ROTATIONS, P.load_career(), {r["key"]: (P.load_game(r), P.load_progress(r)) for r in P.ROTATIONS}, "pricing"))

    def test_a_warning_is_not_read_as_an_unstated_assumption(self):
        """A warning whose words match the "stated" pattern would cost two habits and hold the promotion."""
        src = (REPO / "checks" / "pricing_B.py").read_text(encoding="utf-8")
        label = next(ln for ln in src.splitlines() if "with p > 0.3" in ln).split('"')[1]
        habits, _, flags = P.habits_of(json.loads((REPO / "pricing" / "game.json").read_text(encoding="utf-8")),
                                       [("Models", "WARN", label, "")])
        self.assertTrue(flags)
        self.assertTrue(habits["stated"])

    # ---- sound: the terminal names a sound, the open office page plays it
    def live(self):
        t = (self.dir / "office_live.js").read_text(encoding="utf-8").strip()
        return json.loads(t[len("officeLive("):-2])

    def test_every_sound_and_scene_exists_in_the_player(self):
        js = (REPO / "sound.js").read_text(encoding="utf-8")
        fx, tunes = js.split("const FX = {")[1].split("\n}")[0], js.split("const TRACKS = {")[1].split("\n}")[0]
        src = (REPO / "play.py").read_text(encoding="utf-8")
        used = {n for call in re.findall(r"^\s+cue\((.*)\)$", src, re.M) for n in re.findall(r'"([a-z]+)"', call) if n != "card" or "waiting" not in call}
        self.assertGreater(len(used), 12)
        for name in used:
            self.assertRegex(fx, rf"(?m)^  {name}: \[")
        for name in [r["key"] for r in P.ROTATIONS] + ["boss", "signoff", "gallery"]:
            self.assertRegex(tunes, rf"(?m)^  {name}: \{{")

    def test_sounds_and_scene_follow_the_game(self):
        self.do("play")
        self.assertIsNone(self.live()["cue"])  # nothing to say on the first look
        self.assertEqual(self.live()["scene"], "pricing")
        self.do("play")
        self.assertEqual(self.live()["cue"]["names"], ["again"])
        self.level, self.extra = 4, [("Memo", "FAIL", "one boss check is still open", "")]
        self.do("play")
        self.assertEqual((self.live()["cue"]["names"], self.live()["scene"]), (["tick"] * 4 + ["enter"], "boss"))
        first = self.live()["cue"]
        self.do("office")  # opening the page keeps what has not been heard yet
        self.assertEqual(self.live()["cue"], first)
        self.level, self.extra, self.cell = 9, [], "Written"
        self.do("play")
        self.assertEqual(self.live()["cue"]["names"], ["ask"])
        self.do("card", "1")
        self.do("play")
        self.assertEqual((self.live()["cue"]["names"], self.live()["scene"]), (["boss", "levelup"], "pricing"))

    def test_live_page_is_the_same_page(self):
        self.do("play")
        self.assertIn(self.live()["page"], self.page())
        self.assertNotIn("<script", self.live()["page"])

    # ---- the decision card locks once the boss's checks pass
    def test_card_is_open_until_the_checks_pass(self):
        self.do("play")
        self.do("card", "1")
        self.do("play")
        self.do("card", "2")
        self.assertEqual(self.prog()["problems"]["A1"]["card"], 1)

    def test_card_locks_and_the_files_must_follow_it(self):
        self.level, self.cell = 9, "Earned"
        self.do("play")
        self.do("card", "1")
        out = self.do("play")
        self.assertIn("Your call is locked", out)
        self.assertNotIn("Change the card", out)
        self.assertIn("can't be changed", self.do("card", "2"))
        self.level = 1  # breaking the files again doesn't open it
        self.do("play")
        self.assertIn("can't be changed", self.do("card", "2"))
        self.assertEqual(self.prog()["problems"]["A1"]["card"], 0)
        self.level, self.cell = 9, "Written"
        self.do("play")
        self.assertTrue(self.prog()["problems"]["A1"]["boss_passed"])

    def test_card_can_still_be_answered_after_the_checks_pass(self):
        self.level, self.cell = 9, "Earned"
        self.do("play")
        self.do("card", "1")
        self.do("card", "2")  # a slip can be put right until the next check
        self.do("play")
        self.assertTrue(self.prog()["problems"]["A1"]["boss_passed"])

    def test_redo_opens_the_card_and_undo_locks_it_again(self):
        self.clear_a1()
        self.do("redo", "A1", say="yes")
        self.level = 0
        self.assertIn("Noted", self.do("card", "2"))
        self.do("undo")
        self.assertTrue(P.card_locked(self.prog(), "A1"))

    # ---- found by the second round of reviewers
    def test_hint_is_not_spent_while_only_the_card_is_open(self):
        self.level = 9
        self.do("play")
        self.assertIn("none counted", self.do("hint"))
        self.cell = "Earned"
        self.do("card", "1")
        self.do("play")
        self.assertIn("none counted", self.do("hint"))
        self.assertEqual(self.prog()["problems"]["A1"]["hints"], 0)

    def test_review_names_every_lost_point(self):
        f = self.dir / "pricing" / "A_rate_indication" / "01_earned_premium"
        f.mkdir(parents=True)
        (f / "hints.md").write_text("## Hint 1: look\nLook again.\n")
        self.do("play")
        self.do("hint")
        self.clear_a1()
        self.assertIn("lost points: used a hint", self.do("review").replace("not first try; ", ""))

    def test_a_redo_does_not_repeat_the_comics(self):
        self.clear_a1()
        n = [s["title"] for s in self.prog()["strips"] if s["title"].startswith("A1")]
        self.do("redo", "1", say="yes")
        self.do("play")
        self.assertEqual(n, [s["title"] for s in self.prog()["strips"] if s["title"].startswith("A1")])

    def test_page_says_which_scorecard_and_how_stamps_are_earned(self):
        self.do("play")
        page = self.page()
        self.assertIn("KPI scorecard · Core (A)", page)
        self.assertIn("Passing both Core and Advanced earns", page)

    def test_words_reviewers_asked_for(self):
        for w in ("uplift", "trend", "incurred", "treaty"):
            self.assertNotIn("isn't in", self.do("words", w))
            self.assertIn(w, self.do("words", w))


if __name__ == "__main__":
    unittest.main()
