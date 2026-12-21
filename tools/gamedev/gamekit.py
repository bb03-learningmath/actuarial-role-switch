"""Helpers for writing a rotation's game.json in Python (more readable than hand-written JSON).

    from gamekit import M, BOSS, card, P
    problems = [P("A1", "Title", [intro lines], [M(...), ..., BOSS(...)]), ...]
    game = {"rotation": ..., "variants": ..., "problems": problems, ...}   # copy the other keys from pricing/game.json
    Path("<track>/game.json").write_text(json.dumps(game, indent=1, ensure_ascii=False) + "\n")

Story and intro lines are "castkey: text". Never put numbers from solutions/ in any text.
"""
def M(id_, title, frm, xp, checks, ask, how):
    return {"id": id_, "title": title, "from": frm, "xp": xp, "checks": checks, "ask": ask, "how": how}
def BOSS(pid, title, frm, xp, ask, how, story, scene="desk", card=None):
    b = {"id": f"BOSS-{pid}", "title": f"BOSS: {title}", "from": frm, "xp": xp, "boss": True, "scene": scene,
         "checks": ["*"], "ask": ask, "how": how, "story": story}
    if card: b["card"] = card
    return b
def card(title, text, *opts):
    return {"title": title, "text": text, "options": [{"label": l, "match": m} for l, m in opts]}
def P(pid, title, intro, missions):
    return {"id": pid, "letter": pid[0], "n": int(pid[1]), "title": title, "intro": intro, "missions": missions}

