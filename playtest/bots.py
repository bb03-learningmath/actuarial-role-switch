"""Scripted players with habits, over the rig.  python playtest/bots.py <base> <first seed> <games> [seconds]"""
import collections
import json
import random
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import rig  # noqa: E402

# habit -> weights of what the player does next
KINDS = {
    "steady": {"next": 8, "play": 8, "card": 2, "review": 1, "rate": 1, "status": 1, "advance": 1},
    "sloppy": {"next": 5, "all": 1, "break": 2, "typed": 3, "flag": 3, "fix": 1, "play": 8, "hint": 2, "card": 2, "call": 1, "review": 2, "redo": 1, "undo": 1, "advance": 1},
    "rusher": {"all": 6, "play": 6, "card": 3, "call": 2, "review": 2, "advance": 2},
    "wanderer": {"switch": 5, "next": 3, "all": 2, "play": 5, "status": 3, "card": 2, "review": 2, "hint": 1, "rate": 2, "redo": 1, "undo": 1, "reset": .3, "junk": 2},
    "chaos": {k: 1 for k in ("next", "all", "blank", "break", "typed", "flag", "fix", "play", "hint", "card", "call", "review", "rate", "redo", "undo", "calls", "mission", "words", "switch", "reset", "junk", "status", "advance")},
}
JUNK = ["paly", "card 99", "card x", "rate", "rate 9 ready", "rate a1 READY", "redo", "redo Z9", "redo 0", "switch nowhere", "switch capital", "switch PRICING",
        "card 0", "card -1", "rate 1", "status extra", "reset < no", "reset", "hint 3", "--help", "help me", "card 1.5", "redo B5", "play now", "switch claims-analytics", "card ²"]


def turn(g, rnd, kind):
    acts = KINDS[kind]
    a = rnd.choices(list(acts), list(acts.values()))[0]
    rot, game, prog, prob, m = g.where()
    if a == "next":
        g.do("work next")
        return g.do("play")
    if a == "all":
        g.do("work all")
        return g.do("play")
    if a in ("blank", "break", "typed", "flag", "fix"):
        return g.do("work " + ("undo" if a == "blank" else a))
    if a == "call":
        return g.do(f"work call {rnd.randint(1, 3)}")
    if a == "card":
        n = rnd.randint(1, 2)
        g.do(f"card {n}")
        if rnd.random() < .7:
            g.do(f"work call {n}")
        return None
    if a == "rate":
        return g.do(f"rate {rnd.choice(game['problems'])['id']} {rnd.choice(['ready', 'edits', 'notyet'])}")
    if a == "redo":
        return g.do(f"redo {rnd.choice(game['problems'])['id']} < yes")
    if a == "switch":
        return g.do("switch " + rnd.choice([r["key"] for r in g.P.ROTATIONS]))
    if a == "reset":
        return g.do("reset < yes")
    if a == "junk":
        return g.do(rnd.choice(JUNK))
    if a == "advance":  # finished here? move up
        if prob is None:
            g.do("review")
            nxt = g.P.next_department(rot)
            if nxt:
                g.do("switch " + nxt["key"])
        return g.do("play")
    return g.do(a)


def main():
    base, first, n = Path(sys.argv[1]).resolve(), int(sys.argv[2]), int(sys.argv[3])
    end = time.time() + (float(sys.argv[4]) if len(sys.argv) > 4 else 55)
    seen, ran, turns, stamps = collections.OrderedDict(), collections.Counter(), 0, collections.Counter()
    for seed in range(first, first + n):
        if time.time() > end:
            break
        rnd = random.Random(seed)
        kind = list(KINDS)[seed % len(KINDS)]
        g = rig.Game(base, f"bot{seed}", True, seed)
        for _ in range({"steady": 260, "rusher": 160}.get(kind, 140)):
            turn(g, rnd, kind)
            turns += 1
            if time.time() > end + 5:
                break
        for line, what, detail in g.problems:
            key = (what, detail.strip().splitlines()[-1][:110] if detail else "")
            seen.setdefault(key, []).append((seed, kind, line))
        ran[kind] += 1
        stamps[len(g.P.load_career()["stamps"])] += 1
        shutil.rmtree(g.root)
    print(json.dumps({"games": dict(ran), "turns": turns, "games by stamps": dict(stamps)}))
    for (what, d), where in seen.items():
        print(f"{len(where):4} x {what}: {d}\n       first: seed {where[0][0]} ({where[0][1]}) at `{where[0][2]}`")


if __name__ == "__main__":
    main()
