"""
Draws office.html: the picture side of play.py. Plain HTML with inline SVG, no internet needed.

play.py calls office.draw(...) after every run. Every colour has a symbol or a word next to it, and text
is 12px or larger.
"""
from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

INK, MUTED, LINE, PAPER, CARD = "#1f2937", "#6b7280", "#d1d5db", "#f6f4ef", "#ffffff"
ACCENT, GOOD, WAIT, HOLD = "#2563eb", "#15803d", "#9ca3af", "#b45309"

CSS = f"""
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: {PAPER}; color: {INK}; font: 14px/1.45 "Segoe UI", system-ui, sans-serif; }}
main {{ max-width: 1080px; margin: 0 auto; padding: 24px; display: grid; gap: 16px;
        grid-template-columns: repeat(12, 1fr); }}
section {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 10px; padding: 16px; }}
h1 {{ font-size: 20px; margin: 0; }} h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: .06em;
        color: {MUTED}; margin: 0 0 10px; }}
.s12 {{ grid-column: span 12; }} .s8 {{ grid-column: span 8; }} .s4 {{ grid-column: span 4; }}
.s6 {{ grid-column: span 6; }}
@media (max-width: 800px) {{ .s8, .s4, .s6 {{ grid-column: span 12; }} }}
.muted {{ color: {MUTED}; }} .big {{ font-size: 28px; font-weight: 700; }}
.row {{ display: flex; gap: 16px; align-items: baseline; flex-wrap: wrap; }}
.badge {{ display: inline-flex; gap: 6px; align-items: center; border: 1px solid {LINE}; border-radius: 999px;
          padding: 4px 10px; margin: 0 6px 6px 0; font-size: 13px; }}
.badge.off {{ color: {WAIT}; border-style: dashed; }}
.mail {{ border-left: 3px solid {ACCENT}; padding: 6px 12px; }}
.mail ul {{ margin: 6px 0 0; padding-left: 18px; }}
table {{ border-collapse: collapse; width: 100%; }} td {{ padding: 4px 6px; border-bottom: 1px solid {LINE}; }}
code {{ background: #eef2ff; padding: 1px 5px; border-radius: 4px; font-size: 13px; }}
"""


def esc(s):
    return html.escape(str(s))


def rotation_map(rotations, career, games, here):
    w, h, gap = 240, 120, 16
    out = [f'<svg viewBox="0 0 {4 * w + 3 * gap} {h}" width="100%" role="img" aria-label="Rotation map">']
    for i, r in enumerate(rotations):
        x = i * (w + gap)
        if r["key"] in career["stamps"]:
            sym, word, col = "✓", "signed off", GOOD
        elif r["key"] == here:
            sym, word, col = "▶", "you are here", ACCENT
        elif r["key"] in games:
            sym, word, col = "○", "open", INK
        else:
            sym, word, col = "🔒", "not built yet", WAIT
        dash = ' stroke-dasharray="6 4"' if r["key"] not in games else ""
        out.append(f'<rect x="{x + 1}" y="1" width="{w - 2}" height="{h - 2}" rx="10" fill="{CARD}" '
                   f'stroke="{col}" stroke-width="{3 if r["key"] == here else 1.5}"{dash}/>')
        out.append(f'<text x="{x + 16}" y="38" font-size="18" font-weight="700" fill="{col}">{sym} {esc(r["name"])}</text>')
        out.append(f'<text x="{x + 16}" y="64" font-size="13" fill="{MUTED}">{esc(word)}</text>')
        if r["key"] in games:
            g, p = games[r["key"]]
            n_m = sum(len(pp["missions"]) for pp in g["problems"])
            frac = len(p["done"]) / n_m if n_m else 0
            out.append(f'<rect x="{x + 16}" y="82" width="{w - 32}" height="10" rx="5" fill="{LINE}"/>')
            out.append(f'<rect x="{x + 16}" y="82" width="{(w - 32) * frac:.0f}" height="10" rx="5" fill="{col}"/>')
            out.append(f'<text x="{x + 16}" y="110" font-size="12" fill="{MUTED}">{len(p["done"])}/{n_m} missions · '
                       f'{p["xp"]} XP</text>')
    out.append("</svg>")
    return "".join(out)


def mission_track(game, prog):
    from play import current, pstate  # local import: play imports office lazily too
    cur_prob, cur = current(game, prog)
    rows = []
    rw, step, r0 = 44, 74, 12
    n_cols = max(len(p["missions"]) for p in game["problems"])
    width = 230 + n_cols * step
    out = [f'<svg viewBox="0 0 {width} {len(game["problems"]) * rw + 8}" width="100%" role="img" '
           f'aria-label="Missions by problem">']
    for i, prob in enumerate(game["problems"]):
        y = 8 + i * rw + rw / 2
        st = pstate(prog, prob["id"])
        tag = " ★" if st["promoted"] else (" (on hold)" if st["boss_passed"] else "")
        out.append(f'<text x="0" y="{y + 5}" font-size="13" fill="{INK}">{esc(prob["id"])} {esc(prob["title"])}{tag}</text>')
        out.append(f'<line x1="230" y1="{y}" x2="{230 + (len(prob["missions"]) - 1) * step}" y2="{y}" stroke="{LINE}" stroke-width="2"/>')
        for j, m in enumerate(prob["missions"]):
            cx = 230 + j * step
            rr = r0 + (4 if m.get("boss") else 0)
            done = m["id"] in prog["done"]
            here = cur is not None and m["id"] == cur["id"]
            fill = GOOD if done else (CARD)
            stroke = GOOD if done else (ACCENT if here else WAIT)
            sym = "✓" if done else ("▶" if here else ("B" if m.get("boss") else ""))
            tcol = "#fff" if done else (ACCENT if here else WAIT)
            out.append(f'<circle cx="{cx}" cy="{y}" r="{rr}" fill="{fill}" stroke="{stroke}" stroke-width="{3 if here else 2}">'
                       f'<title>{esc(m["id"])} {esc(m["title"])} ({m["xp"]} XP)</title></circle>')
            out.append(f'<text x="{cx}" y="{y + 5}" font-size="13" text-anchor="middle" fill="{tcol}">{sym}</text>')
    out.append("</svg>")
    rows.append("".join(out))
    rows.append('<p class="muted">✓ done · ▶ current · B boss · ★ promoted. Hover a circle for its name.</p>')
    return "".join(rows)


def badges(game, prog, career, key):
    from play import pstate
    sts = [pstate(prog, p["id"]) for p in game["problems"]]
    done = [s for s in sts if s["boss_passed"]]
    hab = lambda k: sum(bool((s["habits"] or {}).get(k)) for s in done)  # noqa: E731
    items = [
        ("⚡", "First try", sum(s["first_try"] for s in done)),
        ("🧭", "Unaided", sum(s["hints"] == 0 for s in done)),
        ("✍", "Stated it", hab("stated")),
        ("🔗", "Linked", hab("linked")),
        ("🧹", "No flags", hab("clean")),
        ("💎", "Flawless", sum(s["first_try"] and s["hints"] == 0 and all((s["habits"] or {}).values()) for s in done)),
        ("📮", "Ready to send", sum(s["status"] == "ready" for s in sts)),
    ]
    out = []
    for sym, name, n in items:
        cls = "badge" if n else "badge off"
        out.append(f'<span class="{cls}">{sym} {esc(name)} ×{n}</span>')
    stamp = "✓ Rotation signed off" if key in career["stamps"] else "○ Rotation not signed off"
    out.append(f'<span class="badge{"" if key in career["stamps"] else " off"}">{stamp}</span>')
    return "".join(out)


def kpi_block(game, prog):
    from play import kpi
    frac, habit_share, rating, n_done = kpi(game, prog)
    bar_ = game["pass"]
    return (f'<div class="row"><span class="big">{esc(rating)}</span><span class="muted">score {frac:.0%} · '
            f'habits {habit_share:.0%} · {n_done}/{len(game["problems"])} bosses</span></div>'
            f'<p class="muted">Sign-off bar: {esc(bar_["min_rating"])} or better, habits {bar_["min_habits"]:.0%}+. '
            f'Run <code>python play.py review</code> when every boss is down.</p>')


def inbox(game, prog):
    from play import current, who
    prob, m = current(game, prog)
    if m is None:
        return '<p>Inbox zero. Run <code>python play.py review</code>.</p>'
    how = "".join(f"<li>{esc(h)}</li>" for h in m.get("how", []))
    card = ""
    if m.get("card"):
        card = f'<p><b>Decision card:</b> {esc(m["card"]["title"])}. <code>python play.py card</code></p>'
    return (f'<div class="mail"><div class="muted">From {esc(who(game, m["from"]))} · '
            f'{esc(m["id"])} · {m["xp"]} XP</div><p><b>{esc(m["title"])}</b></p><p>“{esc(m["ask"])}”</p>'
            f'<ul>{how}</ul>{card}</div>')


def desk(prog):
    last = prog.get("last") or {}
    h = last.get("habits")
    if not h:
        return '<p class="muted">Nothing on your desk yet.</p>'
    rows = [("✍ Stated it", h["stated"], "assumption and rationale cells written" if h["stated"]
             else "an assumption or rationale cell is blank or too short"),
            ("🔗 Linked", h["linked"], "; ".join(last.get("typed") or []) or "answer cells are formulas"),
            ("🧹 No flags", h["clean"], "; ".join(last.get("flags") or []) or "no judgement warnings from the checker")]
    body = "".join(f'<tr><td>{esc(a)}</td><td>{"✓ yes" if ok else "✗ not yet"}</td><td class="muted">{esc(n)}</td></tr>'
                   for a, ok, n in rows)
    return f'<p class="muted">From your last check ({esc(last.get("problem", ""))}):</p><table>{body}</table>'


def log(prog):
    items = list(reversed(prog.get("log", [])))[:6]
    if not items:
        return '<p class="muted">No XP yet. Run <code>python play.py</code>.</p>'
    return "<table>" + "".join(f'<tr><td>{esc(e["at"].replace("T", " "))}</td><td>{esc(e["problem"])}</td>'
                               f'<td>+{e["xp"]} XP</td></tr>' for e in items) + "</table>"


def draw(root: Path, rotations, career, games, here):
    from play import career_title, career_xp, rank_name
    g, p = games[here]
    rot = next(r for r in rotations if r["key"] == here)
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Larkspur rotations: your office</title><style>{CSS}</style></head><body><main>
<section class="s12"><div class="row"><h1>Larkspur rotations</h1>
<span class="muted">{esc(career_title(career))} · career XP <b>{career_xp()}</b> ·
{esc(rot["name"])}: <b>{esc(rank_name(g, p))}</b> ({p["xp"]} XP) · stamps {len(career["stamps"])}/{len(rotations)}</span></div></section>
<section class="s12"><h2>Rotation map</h2>{rotation_map(rotations, career, games, here)}</section>
<section class="s8"><h2>{esc(rot["name"])} missions</h2>{mission_track(g, p)}</section>
<section class="s4"><h2>Rotation review</h2>{kpi_block(g, p)}</section>
<section class="s8"><h2>Inbox</h2>{inbox(g, p)}</section>
<section class="s4"><h2>Badges</h2>{badges(g, p, career, here)}</section>
<section class="s6"><h2>Your desk</h2>{desk(p)}</section>
<section class="s6"><h2>Recent XP</h2>{log(p)}</section>
<section class="s12 muted">Redrawn {datetime.now():%d %b %Y %H:%M} by play.py. Larkspur Motor Insurance and everyone
in it are fictional.</section>
</main></body></html>"""
    (root / "office.html").write_text(doc, encoding="utf-8")
