"""
Draws office.html and gallery.html: the picture side of play.py. One self-contained file each: no internet,
no images to download. Everything is inline SVG. Colour is never the only signal: every state also has a
symbol or a word.

The drawing primitives (portraits, comic panels, desks, ID card, stickers) come from the actuarial-excel-trio
game, so the two look like one family. All characters are generic drawn figures, not real people.
"""
from __future__ import annotations

import html
import json
import time
from datetime import datetime
from pathlib import Path

E = html.escape
ALL_BADGES = [("First try", "1ST", "a boss cleared on the first check"),
              ("Unaided", "SOLO", "a boss cleared with no hints"),
              ("Stated it", "SAID", "every judgement call written down"),
              ("Linked", "LINK", "no typed numbers in answer cells"),
              ("No flags", "OK", "no judgement warnings from the checker"),
              ("Flawless", "★", "first try, no hints, and Stated it + Linked + No flags on one boss")]
CAST_LOOK = {  # skin, hair, top, hair style, extras – generic drawn figures, not real people
    "you": ("#d9b38c", "#3a2a20", "#5d6877", "crop", []),
}
# Each department adds its own characters in game.json: "looks": {"chief": ["#a46a45", "#cfcfcf", "#4b3b6b", "bald", ["glasses"]]}
# Hair styles: side, bob, crop, bun, long, curly, bald. Extras: glasses, beard.
RANK_COLOURS = ["#8a96a3", "#5f87ad", "#1f6fb2", "#1f4e79", "#127a5c", "#1b7a4a", "#b07d00"]


# ------------------------------------------------------------------ portraits
def portrait(who, mood="pleased", size=72, x=None, y=None, bg="#e7eef6"):
    skin, hair, top, style, extras = (list(CAST_LOOK.get(who, CAST_LOOK["you"])) + [[]])[:5]
    mood = {"happy": "pleased", "worried": "concerned"}.get(mood, mood)   # the names GAME_DESIGN.md uses
    mood = mood if mood in ("pleased", "neutral", "concerned", "cross") else "neutral"
    hair_back = {"bob": '<path d="M22 36 Q20 14 40 13 Q60 14 58 36 L58 50 L50 50 L50 32 L30 32 L30 50 L22 50 Z" fill="{h}"/>',
                 "long": '<path d="M23 34 Q21 12 40 12 Q59 12 57 34 L59 62 L49 62 L49 34 L31 34 L31 62 L21 62 Z" fill="{h}"/>',
                 "bun": '<circle cx="40" cy="11" r="7" fill="{h}"/>'}.get(style, "").format(h=hair)
    hair_front = {
        "side": '<path d="M25 30 Q26 15 41 15 Q56 15 56 28 Q46 21 33 24 Q29 26 25 30 Z" fill="{h}"/>',
        "bob": '<path d="M25 31 Q27 17 40 17 Q53 17 55 31 Q47 24 40 25 Q32 24 25 31 Z" fill="{h}"/>',
        "long": '<path d="M25 31 Q27 16 40 16 Q53 16 55 31 Q50 22 40 22 Q30 22 25 31 Z" fill="{h}"/>',
        "crop": '<path d="M26 28 Q27 15 40 15 Q53 15 54 28 Q47 21 40 21 Q33 21 26 28 Z" fill="{h}"/>',
        "bun": '<path d="M26 29 Q27 16 40 16 Q53 16 54 29 Q46 22 40 22 Q34 22 26 29 Z" fill="{h}"/>',
        "curly": "".join(f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="{{h}}"/>' for cx, cy in
                         ((28, 24), (34, 19), (40, 17), (46, 19), (52, 24), (27, 30), (53, 30))),
        "bald": '<path d="M27 26 Q40 14 53 26" stroke="{h}" stroke-width="2" fill="none" opacity=".5"/>',
    }[style].format(h=hair)
    brows = {"pleased": ("M31 29 Q34 27 37 29", "M43 29 Q46 27 49 29"),
             "neutral": ("M31 29 L37 29", "M43 29 L49 29"),
             "concerned": ("M31 30 L37 27.5", "M43 27.5 L49 30"),
             "cross": ("M31 27 L38 30.5", "M42 30.5 L49 27")}[mood]
    mouth = {"pleased": "M34 41 Q40 46 46 41", "neutral": "M35 42 L45 42", "concerned": "M35 44 Q40 40 45 44",
             "cross": "M35 44.5 Q40 41.5 45 44.5"}[mood]
    extra = ""
    if "glasses" in extras:
        extra += ('<g fill="none" stroke="#1c2430" stroke-width="1.4"><circle cx="34" cy="33" r="4"/><circle cx="46" cy="33" r="4"/>'
                  '<path d="M38 33 L42 33"/></g>')
    if "beard" in extras:
        extra += f'<path d="M29 38 Q31 50 40 51 Q49 50 51 38 Q48 46 40 46 Q32 46 29 38 Z" fill="{hair}" opacity=".55"/>'
    pos = f' x="{x}" y="{y}"' if x is not None else ""
    circle = f'<circle cx="40" cy="40" r="40" fill="{bg}"/>' if bg else ""
    return (f'<svg class="portrait"{pos} width="{size}" height="{size}" viewBox="0 0 80 80" role="img" aria-label="{E(who)}, {mood}">'
            f'{circle}{hair_back}'
            f'<path d="M14 80 Q16 58 40 57 Q64 58 66 80 Z" fill="{top}"/>'
            f'<rect x="35" y="48" width="10" height="10" rx="3" fill="{skin}"/>'
            f'<ellipse cx="40" cy="34" rx="14" ry="16" fill="{skin}"/>{hair_front}'
            f'<circle cx="34.5" cy="33.5" r="1.6" fill="#1c2430"/><circle cx="45.5" cy="33.5" r="1.6" fill="#1c2430"/>'
            f'<g fill="none" stroke="#1c2430" stroke-width="1.6" stroke-linecap="round"><path d="{brows[0]}"/><path d="{brows[1]}"/>'
            f'<path d="{mouth}"/></g>{extra}</svg>')


def add_looks(looks):
    for k, v in (looks or {}).items():
        CAST_LOOK[k] = tuple(v) if len(v) == 5 else tuple(list(v) + [[]])


# ------------------------------------------------------------------ comic strips
SCENES = {
    "desk": ('<rect width="320" height="240" fill="#eef3f8"/><rect y="150" width="320" height="90" fill="#d9c2a0"/>'
             '<rect x="190" y="98" width="84" height="54" rx="4" fill="#2f3a48"/><rect x="196" y="104" width="72" height="40" fill="#7fb8e6"/>'
             '<rect x="224" y="152" width="16" height="10" fill="#5d6877"/><rect x="20" y="30" width="70" height="46" fill="#dbe7f3" stroke="#9fb3c8"/>'),
    "office": ('<rect width="320" height="240" fill="#dceefb"/>' + "".join(
        f'<line x1="{x}" y1="0" x2="{x}" y2="240" stroke="#b9d3ea" stroke-width="3"/>' for x in (60, 140, 220, 300))
               + '<rect y="170" width="320" height="70" fill="#a9825a"/><circle cx="290" cy="140" r="16" fill="#3f8f5a"/>'
                 '<rect x="283" y="152" width="14" height="20" fill="#8a6d4a"/>'),
    "meeting": ('<rect width="320" height="240" fill="#f1f3f6"/><rect x="12" y="20" width="84" height="64" fill="#fff" stroke="#7d8793" stroke-width="2"/>'
                '<polyline points="20,74 38,62 54,66 70,48 88,38" fill="none" stroke="#1f6fb2" stroke-width="3"/>'
                '<ellipse cx="160" cy="210" rx="170" ry="40" fill="#c9a77c"/>'),
    "pantry": ('<rect width="320" height="240" fill="#f3efe6"/><rect y="150" width="320" height="90" fill="#c9b79a"/>'
               '<rect x="230" y="100" width="40" height="52" rx="4" fill="#5d6877"/><circle cx="250" cy="120" r="8" fill="#fff"/>'),
    "boardroom": ('<rect width="320" height="240" fill="#e6e9ef"/><rect x="30" y="20" width="260" height="70" fill="#1f4e79"/>'
                  '<text x="160" y="62" text-anchor="middle" fill="#fff" font-size="16" font-weight="700">COMMITTEE</text>'
                  '<ellipse cx="160" cy="215" rx="180" ry="45" fill="#6b4f35"/>'),
    "newsletter": ('<rect width="320" height="240" fill="#fbf8f0"/><rect x="0" y="28" width="320" height="20" fill="#1c2430"/>'
                   '<text x="12" y="43" fill="#fbf8f0" font-size="13" font-weight="700" '
                   'font-family="Georgia,serif" letter-spacing="2">STAFF NEWS · FRONT PAGE</text>'
                   '<rect x="6" y="104" width="136" height="132" fill="#e7e2d4" stroke="#1c2430" stroke-width="2"/>'
                   + "".join(f'<rect x="156" y="{y}" width="{150 if y % 3 else 120}" height="5" fill="#c9c2b0"/>'
                             for y in range(100, 232, 12))),
}


def wrap(text, width=23, lines=6):
    words, out, cur = str(text).split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: width - 1] + "…"
    return out


def comic_panel(p, n):
    """One panel, 320x240: a scene, the speaker (left), an optional listener (right), a speech bubble, a caption."""
    who, mood = p.get("who", "you"), p.get("mood", "neutral")
    out = [f'<svg class="panel" viewBox="0 0 320 240" role="img" aria-label="Panel {n}: {E(who)} says {E(p.get("say", ""))}">',
           SCENES.get(p.get("scene", "desk"), SCENES["desk"])]
    if p.get("with"):
        out.append(portrait(p["with"], p.get("with_mood", "neutral"), 104, 206, 136, bg=None))
    out.append(portrait(who, mood, 128, 8, 112, bg=None))
    if p.get("prop") == "folder":
        out.append('<g transform="rotate(-8 150 200)"><rect x="128" y="186" width="44" height="32" fill="#e39b00" stroke="#8f5600"/>'
                   '<text x="150" y="206" text-anchor="middle" font-size="9" font-weight="700" fill="#fff">DATA</text></g>')
    if p.get("prop") == "stamp":
        out.append('<g transform="rotate(-12 160 196)"><rect x="108" y="178" width="104" height="36" rx="4" fill="#fff8f6" stroke="#b3261e" stroke-width="4"/>'
                   f'<text x="160" y="203" text-anchor="middle" class="stamp-s">{E(p.get("stamp", "QUERY"))}</text></g>')
    say = p.get("say")
    if say:
        lines = wrap(say)
        h = 16 * len(lines) + 16
        top = 40 if p.get("caption") else 12
        out.append(f'<path d="M110 {top} h196 a8 8 0 0 1 8 8 v{h - 16} a8 8 0 0 1 -8 8 h-150 l-30 22 l8 -22 h-24 '
                   f'a8 8 0 0 1 -8 -8 v-{h - 16} a8 8 0 0 1 8 -8 Z" fill="#fff" stroke="#1c2430" stroke-width="2"/>')
        for i, ln in enumerate(lines):
            out.append(f'<text x="122" y="{top + 21 + 16 * i}" class="say">{E(ln)}</text>')
    if p.get("caption"):
        out.append(f'<rect x="0" y="0" width="320" height="28" fill="#fff3c4" stroke="#1c2430" stroke-width="2"/>'
                   f'<text x="10" y="19" class="cap">{E(p["caption"][:48])}</text>')
    out.append('<rect x="1.5" y="1.5" width="317" height="237" fill="none" stroke="#1c2430" stroke-width="3"/></svg>')
    return "".join(out)


def strip_html(strip):
    panels = "".join(comic_panel(p, i) for i, p in enumerate(strip["panels"], 1))
    return f'<figure class="strip"><figcaption>{E(strip["title"])}</figcaption><div class="panels">{panels}</div></figure>'


# ------------------------------------------------------------------ the office floor plan
def desk(x, y, state, label, sub, n):
    """state: done | current | locked"""
    fill = {"done": "#e3f3ea", "current": "#e5f0fa", "locked": "#eceff3"}[state]
    edge = {"done": "#1b7a4a", "current": "#1f6fb2", "locked": "#a9b3bf"}[state]
    dash = ' stroke-dasharray="5 4"' if state == "locked" else ""
    out = [f'<g class="desk {state}"><title>{E(label)} – {state}</title>',
           f'<rect x="{x - 78}" y="{y - 42}" width="156" height="104" rx="10" fill="{fill}" stroke="{edge}" stroke-width="2"{dash}/>',
           f'<rect x="{x - 40}" y="{y - 28}" width="80" height="34" rx="3" fill="#c9a77c" stroke="#8a6d4a"/>',
           f'<rect x="{x - 14}" y="{y - 25}" width="28" height="17" rx="2" fill="{"#1c2430" if state != "locked" else "#7d8793"}"/>',
           f'<rect x="{x - 12}" y="{y - 23}" width="24" height="13" fill="{"#7fb8e6" if state == "current" else "#3a4656" if state == "done" else "#9aa4af"}"/>',
           f'<rect x="{x - 4}" y="{y - 8}" width="8" height="4" fill="#5d6877"/>',
           f'<circle cx="{x}" cy="{y + 16}" r="9" fill="#5d6877"/>']
    if state == "done":
        out.append(f'<circle cx="{x + 62}" cy="{y - 28}" r="11" fill="#1b7a4a"/>'
                   f'<path d="M{x + 57} {y - 28} l4 4 l7 -8" stroke="#fff" stroke-width="2.6" fill="none" stroke-linecap="round"/>')
    if state == "locked":
        out.append(f'<g transform="translate({x + 54},{y - 38})"><rect x="0" y="8" width="16" height="12" rx="2" fill="#7d8793"/>'
                   f'<path d="M3 8 V5 a5 5 0 0 1 10 0 V8" stroke="#7d8793" stroke-width="2.4" fill="none"/></g>')
    words, l1, l2 = label.split(), "", ""
    for w in words:
        if not l2 and len(l1 + " " + w) <= 17:
            l1 = (l1 + " " + w).strip()
        else:
            l2 = (l2 + " " + w).strip()
    l2 = l2 if len(l2) <= 22 else l2[:21] + "…"
    out.append(f'<text x="{x}" y="{y + 40}" text-anchor="middle" class="desk-label">{E(n)} {E(l1)}</text>')
    out.append(f'<text x="{x}" y="{y + 55}" text-anchor="middle" class="desk-label">{E(l2)}</text>')
    out.append(f'<text x="{x}" y="{y + 78}" text-anchor="middle" class="desk-sub">{E(sub)}</text></g>')
    return "".join(out)


def person_pin(x, y, text="You"):
    skin = CAST_LOOK["you"][0]
    w = max(38, 7 * len(text) + 12)  # fit the label ("You", "Offer!", "Promoted!")
    return (f'<g class="pin"><circle cx="{x}" cy="{y}" r="20" fill="#1f6fb2" opacity=".18"><animate attributeName="r" '
            f'values="16;24;16" dur="2.4s" repeatCount="indefinite"/></circle>'
            f'<path d="M{x - 9} {y + 14} Q{x - 9} {y - 2} {x} {y - 2} Q{x + 9} {y - 2} {x + 9} {y + 14} Z" fill="#1f4e79"/>'
            f'<circle cx="{x}" cy="{y - 9}" r="7" fill="{skin}" stroke="#1f4e79" stroke-width="1.5"/>'
            f'<rect x="{x - w // 2}" y="{y - 38}" width="{w}" height="18" rx="9" fill="#1f4e79"/>'
            f'<text x="{x}" y="{y - 25}" text-anchor="middle" class="pin-label">{E(text)}</text></g>')


def whiteboard(done_frac):
    """A little paid triangle on the meeting-room whiteboard that fills in as you go."""
    cells = []
    k = 0
    total = 15
    filled = round(done_frac * total)
    for i in range(5):
        for j in range(5 - i):
            on = k < filled
            cells.append(f'<rect x="{58 + j * 15}" y="{44 + i * 11}" width="13" height="9" '
                         f'fill="{"#1f6fb2" if on else "#ffffff"}" stroke="#9aa6b2" stroke-width=".8"/>')
            k += 1
    return ('<g><rect x="46" y="30" width="104" height="80" rx="3" fill="#fff" stroke="#7d8793" stroke-width="2"/>'
            + "".join(cells) + '<text x="98" y="122" text-anchor="middle" class="room">whiteboard</text></g>')


def floor_plan(problems, states, finished, label="Signed off!", boss_room="Manager's office"):
    W, H = 780, 470
    pos = [(160, 360), (350, 360), (540, 360), (330, 205), (520, 205), (700, 360)]
    parts = [f'<svg class="plan" viewBox="0 0 {W} {H}" role="img" aria-label="Office floor plan: one desk per problem">',
             '<defs><pattern id="tiles" width="30" height="30" patternUnits="userSpaceOnUse">'
             '<path d="M30 0 H0 V30" fill="none" stroke="#e1e6ec" stroke-width="1"/></pattern></defs>',
             f'<rect x="8" y="8" width="{W - 16}" height="{H - 16}" rx="6" fill="#f6f8fa"/>',
             f'<rect x="8" y="8" width="{W - 16}" height="{H - 16}" rx="6" fill="url(#tiles)" stroke="#8d99a6" stroke-width="6"/>']
    for x in (60, 200, 340, 480):  # windows
        parts.append(f'<rect x="{x}" y="5" width="110" height="7" fill="#b9dcf5" stroke="#8d99a6"/>')
    # meeting room + whiteboard (top left)
    done_frac = sum(s == "done" for s in states) / max(1, len(states))
    parts.append('<rect x="22" y="22" width="150" height="112" fill="#eef3f8" stroke="#8d99a6" stroke-width="3"/>'
                 + whiteboard(done_frac))
    # the manager's glass office (top right)
    parts.append('<rect x="600" y="22" width="158" height="128" fill="#dceefb" fill-opacity=".7" stroke="#5f87ad" stroke-width="3"/>'
                 '<line x1="600" y1="120" x2="600" y2="150" stroke="#dceefb" stroke-width="5"/>'
                 '<rect x="640" y="50" width="80" height="34" rx="3" fill="#a9825a" stroke="#7a5c3c"/>'
                 '<circle cx="680" cy="100" r="10" fill="#1f4e79"/>'
                 '<circle cx="738" cy="44" r="10" fill="#3f8f5a"/><rect x="733" y="52" width="10" height="10" fill="#8a6d4a"/>'
                 f'<text x="679" y="140" text-anchor="middle" class="room">{E(boss_room)}</text>')
    # pantry + copier
    parts.append('<rect x="200" y="22" width="120" height="70" fill="#f3efe6" stroke="#8d99a6" stroke-width="3"/>'
                 '<rect x="212" y="34" width="96" height="16" fill="#c9b79a"/><rect x="222" y="30" width="14" height="22" rx="2" fill="#5d6877"/>'
                 '<circle cx="258" cy="42" r="5" fill="#fff" stroke="#5d6877"/><text x="260" y="80" text-anchor="middle" class="room">pantry</text>'
                 '<rect x="360" y="30" width="58" height="40" rx="4" fill="#d5dbe2" stroke="#7d8793" stroke-width="2"/>'
                 '<rect x="368" y="26" width="42" height="8" fill="#fff" stroke="#7d8793"/>'
                 '<text x="389" y="86" text-anchor="middle" class="room">copier</text>')
    # lift lobby
    parts.append(f'<rect x="22" y="{H - 82}" width="56" height="60" fill="#e9edf2" stroke="#8d99a6" stroke-width="2"/>'
                 f'<line x1="50" y1="{H - 82}" x2="50" y2="{H - 22}" stroke="#8d99a6"/>'
                 f'<text x="50" y="{H - 88}" text-anchor="middle" class="room">lift</text>')
    # career path through the desks to the manager's door
    pts = [(78, H - 52)] + [pos[i] for i in range(len(problems))] + [(600, 135)]
    parts.append('<polyline points="' + " ".join(f"{x},{y + 40 if (x, y) in pos else y}" for x, y in pts) +
                 '" fill="none" stroke="#9fb3c8" stroke-width="3" stroke-dasharray="2 8" stroke-linecap="round"/>')
    pin = None
    for i, (p, st) in enumerate(zip(problems, states)):
        x, y = pos[i]
        sub = {"done": "✓ done", "current": "▶ you are here", "locked": "locked"}[st]
        parts.append(desk(x, y, st, p["title"], sub, f"{p['id']}"))
        if st == "current":
            pin = person_pin(x + 58, y - 66)
    if finished:
        pin = person_pin(640, 110, label)
    parts.append(pin or "")
    parts.append("</svg>")
    return "".join(parts)


# ------------------------------------------------------------------ audit desk
def audit_desk(risk, typed, edited, boss="Your manager"):
    parts = ['<svg viewBox="0 0 400 150" class="auditdesk" role="img" aria-label="Your desk: tidier means lower audit risk">',
             '<rect x="20" y="70" width="360" height="22" rx="3" fill="#c9a77c" stroke="#8a6d4a"/>',
             '<rect x="40" y="92" width="10" height="50" fill="#8a6d4a"/><rect x="350" y="92" width="10" height="50" fill="#8a6d4a"/>',
             '<path d="M150 70 L162 30 H238 L250 70 Z" fill="#2f3a48"/><rect x="166" y="35" width="68" height="30" fill="#7fb8e6"/>',
             '<rect x="140" y="66" width="120" height="6" rx="2" fill="#5d6877"/>']
    if risk == 0:
        parts.append('<circle cx="320" cy="52" r="12" fill="#3f8f5a"/><rect x="314" y="58" width="12" height="12" fill="#8a6d4a"/>')
    for k in range(min(len(typed), 3)):  # a sticky note per typed-in answer
        parts.append(f'<rect x="{168 + k * 22}" y="{28 + (k % 2) * 6}" width="20" height="20" fill="#ffd54a" stroke="#d8a800" '
                     f'transform="rotate({-8 + k * 9} {178 + k * 22} {38 + (k % 2) * 6})"/>')
    if risk >= 40:
        parts.append('<rect x="276" y="56" width="16" height="16" rx="2" fill="#fff" stroke="#5d6877"/>'
                     '<rect x="296" y="50" width="16" height="22" rx="2" fill="#fff" stroke="#5d6877"/>'
                     '<path d="M300 50 q2 -8 6 0" stroke="#9aa4af" fill="none"/>'
                     '<g transform="rotate(-6 330 60)"><rect x="316" y="40" width="44" height="30" fill="#fff" stroke="#9aa4af"/>'
                     '<rect x="320" y="36" width="44" height="30" fill="#fff" stroke="#9aa4af"/></g>')
    if edited:
        parts.append('<g transform="rotate(10 90 70)"><rect x="40" y="52" width="60" height="16" fill="#fff" stroke="#b3261e"/>'
                     '<text x="70" y="64" text-anchor="middle" class="tiny" fill="#b3261e">RAW EDITED</text></g>')
    if risk >= 80:
        parts.append('<g transform="rotate(-12 200 40)"><rect x="140" y="16" width="120" height="40" rx="4" fill="none" '
                     'stroke="#b3261e" stroke-width="4"/><text x="200" y="45" text-anchor="middle" class="stamp">QUERY</text></g>')
    parts.append("</svg>")
    level = ("Clean", "good") if risk < 15 else ("A few loose ends", "warn") if risk < 40 else \
        (f"{boss} will mention it", "warn") if risk < 80 else (f"{boss} will query this", "bad")
    gauge = (f'<div class="gauge" role="meter" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{risk}">'
             f'<i class="{level[1]}" style="width:{max(2, risk)}%"></i><b style="left:40%"></b><b style="left:80%"></b></div>'
             f'<div class="gauge-scale"><span>0</span><span style="left:40%">40</span><span style="left:80%">80</span><span style="left:100%">100</span></div>')
    return "".join(parts), gauge, level


# ------------------------------------------------------------------ ID card + stickers
def id_card(ranks, rank, xp, course, company="ROLE SWITCH"):
    col = RANK_COLOURS[min(rank, len(RANK_COLOURS) - 1)] if rank < len(ranks) - 1 else RANK_COLOURS[-1]
    title = ranks[rank]
    name, sub = title.split(" (")[0], ("(" + title.split(" (")[1]) if " (" in title else course.split(" –")[0]
    line1, line2 = name[:13], ""
    if len(name) > 13 and " " in name:  # a long rank ("Senior Analyst") goes on two lines
        words = name.split()
        k = max(i for i in range(1, len(words)) if len(" ".join(words[:i])) <= 13) if len(words[0]) <= 13 else 1
        line1, line2 = " ".join(words[:k])[:13], " ".join(words[k:])[:13]
    def fit(s):  # 86 units of room beside the photo
        return f' style="font-size:{86 / len(s) / .62:.1f}px"' if len(s) > 9 else ""
    return (f'<svg viewBox="0 0 220 250" class="idcard" role="img" aria-label="Staff ID: {E(title)}">'
            '<path d="M90 0 L100 60 M130 0 L120 60" stroke="#1f4e79" stroke-width="7"/>'
            '<rect x="98" y="52" width="24" height="16" rx="3" fill="#9aa4af"/>'
            '<rect x="20" y="64" width="180" height="180" rx="12" fill="#fff" stroke="#c4ccd6" stroke-width="2"/>'
            f'<rect x="20" y="64" width="180" height="40" rx="12" fill="{col}"/><rect x="20" y="92" width="180" height="12" fill="{col}"/>'
            f'<text x="110" y="89" text-anchor="middle" class="id-co">{E(company)}</text>'
            f'<g transform="translate(36,116) scale(.8)">{portrait("you", "pleased", 80)}</g>'
            '<text x="110" y="132" class="id-small">STAFF ID</text>'
            f'<text x="110" y="152" class="id-title"{fit(line1)}>{E(line1)}</text>'
            f'<text x="110" y="168" class="{"id-title" if line2 else "id-small"}"{fit(line2)}>{E(line2 or sub)}</text>'
            f'<rect x="36" y="196" width="148" height="10" rx="5" fill="#e7eef6"/>'
            f'<rect x="36" y="196" width="{148 * rank / max(1, len(ranks) - 1):.0f}" height="10" rx="5" fill="{col}"/>'
            f'<text x="36" y="226" class="id-small">rank {rank + 1} of {len(ranks)}</text>'
            f'<text x="184" y="226" text-anchor="end" class="id-xp">{xp} XP</text></svg>')


def stickers(earned, pool):
    out = ['<div class="laptop"><svg viewBox="0 0 230 150" role="img" aria-label="Laptop lid with your badge stickers">'
           '<rect x="5" y="5" width="220" height="140" rx="10" fill="#2f3a48"/><circle cx="115" cy="75" r="8" fill="#3d4a5a"/>']
    spots = [(45, 40), (115, 32), (185, 42), (50, 108), (118, 115), (185, 106)]
    cols = ["#1f6fb2", "#009e73", "#e39b00", "#d55e00", "#6b4fb3", "#b07d00"]
    badges = [b for b in ALL_BADGES if b[0] in pool]
    for (x, y), (name, code, why), c in zip(spots, badges, cols):
        if name in earned:
            out.append(f'<g><title>{E(name)}: {E(why)}</title><circle cx="{x}" cy="{y}" r="24" fill="{c}" stroke="#fff" stroke-width="3" '
                       f'transform="rotate(-8 {x} {y})"/><text x="{x}" y="{y + 5}" text-anchor="middle" class="sticker">{E(code)}</text></g>')
        else:
            out.append(f'<g><title>{E(name)}: not yet – {E(why)}</title><circle cx="{x}" cy="{y}" r="22" fill="none" stroke="#6c7a8a" '
                       f'stroke-dasharray="4 4" stroke-width="2"/><text x="{x}" y="{y + 4}" text-anchor="middle" class="sticker off">?</text></g>')
    n = sum(b[0] in earned for b in badges)
    out.append(f'</svg><details class="words"><summary>{n} of {len(badges)} stickers</summary><ul class="badges">')
    for name, code, why in badges:
        got = name in earned
        out.append(f'<li class="{"got" if got else "off"}">{"✓" if got else "○"} {E(name)} <span class="muted">– {E(why)}</span></li>')
    out.append("</ul></details></div>")
    return "".join(out)


# ------------------------------------------------------------------ mission track
def track(problems, done, current_id):
    out = ['<div class="track">']
    for p in problems:
        out.append(f'<div class="tgroup"><div class="tname">{E(p["id"])} {E(p["title"])}</div><div class="tcells">')
        for m in p["missions"]:
            st = "done" if m["id"] in done else "now" if m["id"] == current_id else "todo"
            sym = "✓" if st == "done" else "▶" if st == "now" else ""
            big = " boss" if m.get("boss") else ""
            lab = "★" if m.get("boss") and st == "todo" else sym
            out.append(f'<span class="cell {st}{big}" title="{E(m["id"])} {E(m["title"])} – {st}">{lab}</span>')
        out.append("</div></div>")
    out.append("</div>")
    return "".join(out)


# ------------------------------------------------------------------ career timeline and KPI
def timeline(tl, career_xp):
    out = ['<div class="timeline" aria-label="Your career across the courses">']
    for t in tl:
        if t["skipped"]:
            state, sym, note = "skipped", "↷", "skipped (optional)"
        elif t["passed"]:
            state, sym, note = "passed", "✓", f"passed · {t['ranks'][t['rank']]}"
        elif t["here"]:
            state, sym, note = "here", "▶", t["ranks"][t["rank"]] if t["ranks"] else ""
        elif not t["built"]:
            state, sym, note = "locked", "🔒", "levels coming"
        else:
            state, sym, note = "locked", "🔒", "locked – pass the course before"
        out.append(f'<div class="tl {state}"><b>{sym} {E(t["course"])}</b><span>{E(note)}</span></div>')
    out.append(f'<div class="tl xp"><b>{career_xp} XP</b><span>career total</span></div></div>')
    return "".join(out)


def kpi_card(k, passed, signed="", variant=""):
    if not k:
        return ""
    gate = k["gate"]
    bar_s = min(100, k["frac"] * 100)
    bar_h = min(100, k["habit_share"] * 100)
    need = {"Developing": 0, "Solid": 43, "Strong": 65, "Exceptional": 85}[gate["min_rating"]]
    on_track = bar_s >= need and k["habit_share"] >= gate["min_habits"]  # k["passes"] also wants every boss down
    left = k["n_all"] - k["n_done"]
    status = ("✓ Passed" if passed else "! Below the bar so far" if not on_track else
              f"✓ On track, {left} to go" if left else "✓ Ready for review") if k["n_done"] else "No bosses cleared yet"
    cls = "good" if (passed or on_track) and k["n_done"] else "warn"
    return (f'<section class="card"><div class="risk-head"><h2>KPI scorecard · {E(variant)}</h2><b class="{cls}">{status}</b></div>{signed}'
            f'<p class="muted small">Pass mark: {E(gate["min_rating"])} or better, habits {gate["min_habits"]:.0%}+.</p>'
            f'<div class="kpi-row"><span>Score{" · " + E(k["rating"]) if k["n_done"] else ""}</span><div class="gauge"><i class="{cls}" style="width:{bar_s:.0f}%"></i>'
            f'<b style="left:{need}%"></b></div><span>{k["frac"]:.0%}</span></div>'
            f'<div class="kpi-row"><span>Habits</span><div class="gauge"><i class="{cls}" style="width:{bar_h:.0f}%"></i>'
            f'<b style="left:{gate["min_habits"] * 100:.0f}%"></b></div><span>{k["habit_share"]:.0%}</span></div>'
            f'<details class="words"><summary>How it is scored</summary><p class="muted small">Score = first tries (x2) + no-hint clears + habits + any manager Status you record. '
            f'The three habits are Stated it, Linked and No flags. The black mark is the bar.</p></details></section>')


# ------------------------------------------------------------------ page
CSS = """
:root{--brand:#1f4e79;--brand-ink:#163a5a;--brand-soft:#e7eef6;--bg:#f3f5f8;--surface:#fff;--ink:#1c2430;--muted:#5d6877;
--line:#dfe4ea;--good:#1b7a4a;--good-soft:#e3f3ea;--warn:#8f5600;--warn-soft:#fff3dc;--bad:#b3261e;--bad-soft:#fbe7e5;
--info:#1f6fb2;--font:-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;--mono:ui-monospace,Consolas,Menlo,monospace}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 var(--font);color:var(--ink);background:var(--bg)}
.top{display:flex;align-items:center;gap:28px;padding:10px 20px;background:var(--brand-ink);color:#fff;min-height:64px}
.brand{display:flex;gap:10px;align-items:center}.brand b{display:block}.top .muted{color:#b9c7d6}
.lvl{min-width:170px}.lvl .bar{height:6px;background:rgba(255,255,255,.2);border-radius:3px;margin:4px 0;overflow:hidden}
.lvl .bar i{display:block;height:100%;background:#6cc3a0}.kp{display:flex;flex-direction:column}.kp b{font-size:15px}
.next{margin-left:auto;background:#2b6cb0;border-radius:6px;padding:7px 12px;font-family:var(--mono);font-size:13px}
main{display:grid;grid-template-columns:minmax(0,1fr) 420px;gap:16px;padding:16px 20px;max-width:1320px;margin:0 auto}
.card{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:14px 16px;box-shadow:0 1px 2px rgba(16,24,40,.06)}
.card h2{font-size:15px;margin:0 0 8px}.muted{color:var(--muted)}.col{display:flex;flex-direction:column;gap:16px}
.plan{width:100%;height:auto;display:block}.desk-label{font:600 12px var(--font);fill:#1c2430}.desk-sub{font:12px var(--font);fill:#5d6877}
.room{font:italic 12px var(--font);fill:#5d6877}.pin-label{font:700 11px var(--font);fill:#fff}
.mail{display:flex;gap:12px}.mail .who b{display:block}.mood{display:inline-block;font-size:12px;padding:1px 8px;border-radius:10px;margin-top:2px}
.mood.pleased{background:var(--good-soft);color:var(--good)}.mood.neutral{background:var(--brand-soft);color:var(--brand-ink)}
.mood.concerned{background:var(--warn-soft);color:var(--warn)}
.subject{font-weight:600;margin:10px 0 4px}.ask{background:var(--bg);border-left:3px solid var(--info);padding:8px 10px;border-radius:4px;margin:0 0 8px}
ol{margin:0 0 8px;padding-left:20px}ol li{margin:2px 0}.path{font-family:var(--mono);font-size:12px;color:var(--muted);overflow-wrap:anywhere}
.auditdesk{width:100%;height:auto}.tiny{font:700 9px var(--font)}.stamp{font:800 24px var(--font);fill:#b3261e;letter-spacing:2px}
.gauge{position:relative;height:12px;background:#e7ebf0;border-radius:6px;margin-top:6px}.gauge i{position:absolute;left:0;top:0;bottom:0;border-radius:6px}
.gauge i.good{background:var(--good)}.gauge i.warn{background:#e39b00}.gauge i.bad{background:var(--bad)}
.gauge b{position:absolute;top:-3px;width:2px;height:18px;background:#1c2430}.gauge-scale{position:relative;height:16px;font-size:12px;color:var(--muted)}
.gauge-scale span{position:absolute;transform:translateX(-50%)}.gauge-scale span:first-child{transform:none}
.risk-head{display:flex;justify-content:space-between;align-items:baseline}.risk-head b.good{color:var(--good)}.risk-head b.warn{color:var(--warn)}
.risk-head b.bad{color:var(--bad)}.notes{margin:6px 0 0;padding-left:18px;font-size:13px}
.idrow{display:grid;grid-template-columns:190px minmax(220px,300px) minmax(0,420px);gap:28px;justify-content:space-between;align-items:start}.idcard{width:100%;height:auto}
.id-co{font:700 11px var(--font);fill:#fff;letter-spacing:1px}.id-small{font:12px var(--font);fill:#5d6877}
.id-title{font:700 15px var(--font);fill:#1c2430}.id-xp{font:700 13px var(--font);fill:#1f4e79}
.laptop svg{width:100%;height:auto}.sticker{font:800 12px var(--font);fill:#fff}.sticker.off{fill:#8d99a6}
.badges{list-style:none;padding:0;margin:6px 0 0;font-size:12px}.badges li.got{color:var(--good);font-weight:600}.badges li.off{color:var(--muted)}
.track{display:flex;flex-wrap:wrap;gap:14px 22px}.tname{font-size:12px;color:var(--muted);margin-bottom:4px}.tcells{display:flex;gap:5px;align-items:center}
.cell{display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:5px;border:2px solid #c4ccd6;
font-size:12px;font-weight:700;color:#8d99a6;background:#fff}.cell.boss{width:32px;height:32px;border-radius:8px}
.cell.done{background:var(--good);border-color:var(--good);color:#fff}.cell.now{border-color:var(--info);color:var(--info);background:#e5f0fa}
.foot{grid-column:1/-1;font-size:12px;color:var(--muted);text-align:center}
.banner{grid-column:1/-1;background:var(--good-soft);border-left:4px solid var(--good);border-radius:6px;padding:10px 14px}
.timeline{grid-column:1/-1;display:flex;gap:8px;flex-wrap:wrap}.tl{flex:1;min-width:150px;background:#fff;border:1px solid var(--line);
border-radius:8px;padding:8px 12px;display:flex;flex-direction:column}.tl span{font-size:12px;color:var(--muted)}
.tl.passed{border-left:4px solid var(--good)}.tl.here{border-left:4px solid var(--info);background:#e5f0fa}.tl.locked{opacity:.75}
.tl.skipped{border-left:4px dashed #9aa4af}.tl.xp{flex:0 0 140px;background:var(--brand-ink);color:#fff}.tl.xp span{color:#b9c7d6}
.small{font-size:12px}.kpi-row{display:grid;grid-template-columns:130px 1fr 44px;gap:10px;align-items:center;margin:8px 0}
.kpi-row .gauge{margin:0}.strip{margin:0}.strip figcaption{font-weight:600;margin-bottom:6px}
.panels{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px}.panel{width:100%;height:auto;display:block;background:#fff}
.say{font:600 14px "Comic Sans MS","Comic Neue","Segoe Print","Chalkboard SE",var(--font);fill:#1c2430}
.cap{font:700 12px var(--font);fill:#1c2430}.stamp-s{font:800 18px var(--font);fill:#b3261e;letter-spacing:2px}
.chip{display:inline-block;font-size:12px;font-weight:700;padding:1px 8px;border-radius:10px;background:#fff3dc;color:#8f5600;margin-left:6px}
.gallery-link{font-size:12px}
@media (max-width:1180px){.idrow{grid-template-columns:200px 1fr}.idrow>div:last-child{grid-column:1/-1;max-width:420px}}
@media (max-width:1000px){main{grid-template-columns:1fr}.top{flex-wrap:wrap}}
"""


HEADER_LOGO = ('<svg width="30" height="34" viewBox="0 0 30 34" aria-hidden="true"><path d="M15 1 L28 6 V16 C28 25 22 30 15 33 '
               'C8 30 2 25 2 16 V6 Z" fill="#3d8ad0"/><path d="M7 17 q4 -4 8 0 t8 0 M7 22 q4 -4 8 0 t8 0" stroke="#fff" '
               'stroke-width="2" fill="none"/></svg>')




# ------------------------------------------------------------------ the building: one floor per department
FLOOR_ORDER = ["capital", "reinsurance", "claims", "pricing"]  # top floor first: you start on the ground floor and work up


def _clip(t, n):
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def building(rotations, career, games, here):
    """A cross-section of the office building: one floor per department, a Core and an Advanced room on each."""
    from play import active_variant, being_built, department_open, letters, previous_department, unlocked
    W, fh, top = 860, 74, 64
    rots = sorted(rotations, key=lambda r: FLOOR_ORDER.index(r["key"]) if r["key"] in FLOOR_ORDER else 9)
    H = top + fh * len(rots) + 46
    out = [f'<svg class="building" viewBox="0 0 {W} {H}" role="img" aria-label="Office building: one floor per department">',
           '<defs><pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           '<rect width="10" height="10" fill="#f3efe6"/><line x1="0" y1="0" x2="0" y2="10" stroke="#e0c98f" stroke-width="4"/></pattern></defs>',
           f'<rect x="0" y="0" width="{W}" height="{H}" fill="#dceefb"/>',
           f'<rect x="0" y="{H - 30}" width="{W}" height="30" fill="#9cc58b"/>',
           f'<path d="M30 {top} L{W // 2} 14 L{W - 30} {top} Z" fill="#5d6877"/>',
           f'<rect x="{W // 2 - 120}" y="30" width="240" height="26" rx="4" fill="#163a5a"/>',
           f'<text x="{W // 2}" y="48" text-anchor="middle" class="sign" textLength="212">ACTUARIAL ROLE SWITCH</text>',
           f'<rect x="40" y="{top}" width="{W - 80}" height="{fh * len(rots)}" fill="#f6f8fa" stroke="#5d6877" stroke-width="4"/>']
    lift_x = W - 120
    out.append(f'<rect x="{lift_x}" y="{top}" width="70" height="{fh * len(rots)}" fill="#e9edf2" stroke="#8d99a6" stroke-width="2"/>'
               f'<text x="{lift_x + 35}" y="{top + fh * len(rots) + 16}" text-anchor="middle" class="room">lift</text>')
    pin_y = None
    for i, r in enumerate(rots):
        y = top + i * fh
        floor_no = len(rots) - i
        if i:
            out.append(f'<line x1="40" y1="{y}" x2="{W - 40}" y2="{y}" stroke="#5d6877" stroke-width="3"/>')
        built_ = r["key"] in games
        stamped = r["key"] in career["stamps"]
        name_col = ("#1b7a4a" if stamped else "#1f4e79" if r["key"] == here
                    else "#1c2430" if built_ and department_open(r) else "#8d99a6")
        mark = "✓ " if stamped else "▶ " if r["key"] == here else "" if not built_ or department_open(r) else "🔒 "
        out.append(f'<text x="56" y="{y + 30}" class="floor-name" fill="{name_col}">{mark}{E(r["name"])}</text>'
                   f'<text x="56" y="{y + 50}" class="room">floor {floor_no}</text>')
        if not built_:
            out.append(f'<rect x="230" y="{y + 10}" width="{lift_x - 250}" height="{fh - 20}" rx="6" fill="url(#hatch)" '
                       f'stroke="#c9a64a" stroke-dasharray="6 4" stroke-width="2"/>'
                       f'<text x="{(230 + lift_x - 20) // 2}" y="{y + fh // 2 + 5}" text-anchor="middle" class="room-name" '
                       f'fill="#8f5600">🚧 being built: tracks coming soon</text>')
            continue
        g, p = games[r["key"]]
        open_v, active = unlocked(g, p), active_variant(g, p)
        dept_open = department_open(r)
        room_w = (lift_x - 250 - 16) // 2
        for j, v in enumerate(letters(g)):
            x = 230 + j * (room_w + 16)
            info = g.get("variants", {}).get(v, {})
            probs = [pp for pp in g["problems"] if pp["letter"] == v]
            n_all = sum(len(pp["missions"]) for pp in probs)
            n_d = sum(m["id"] in p["done"] for pp in probs for m in pp["missions"])
            if v in p["variants_passed"]:
                st, sym, fill, edge = "signed off", "✓", "#e3f3ea", "#1b7a4a"
            elif r["key"] == here and v == active:
                st, sym, fill, edge = "you are here", "▶", "#e5f0fa", "#1f6fb2"
            elif being_built(g, v):
                st, sym, fill, edge = "being built", "🚧", "url(#hatch)", "#c9a64a"
            elif not dept_open:
                st, sym, fill, edge = f"opens when {previous_department(r)['name']} Core (A) is signed off", "🔒", "#eceff3", "#a9b3bf"
            elif v in open_v:
                st, sym, fill, edge = "open", "○", "#ffffff", "#5d6877"
            else:
                st, sym, fill, edge = f"locked until {letters(g)[j - 1]} is signed off", "🔒", "#eceff3", "#a9b3bf"
            dash = ' stroke-dasharray="5 4"' if sym in ("🔒", "🚧") else ""
            sub = (f"opens after {previous_department(r)['name']} Core" if not dept_open and j == 0
                   else info.get("title", ""))
            out.append(f'<g><title>{E(r["name"])} {E(info.get("level", v))}: {E(st)}</title>'
                       f'<rect x="{x}" y="{y + 8}" width="{room_w}" height="{fh - 16}" rx="6" fill="{fill}" stroke="{edge}" stroke-width="2"{dash}/>'
                       f'<text x="{x + 12}" y="{y + 28}" class="room-name" fill="{edge}">{sym} {E(info.get("level", v))} ({v})</text>'
                       f'<text x="{x + 12}" y="{y + 45}" class="room" style="font-size:{min(12, 400 / max(1, len(sub))):.1f}px">{E(_clip(sub, 40))}</text>'
                       f'<rect x="{x + 12}" y="{y + 52}" width="{room_w - 24}" height="7" rx="3.5" fill="#e1e6ec"/>'
                       f'<rect x="{x + 12}" y="{y + 52}" width="{(room_w - 24) * n_d / max(1, n_all):.0f}" height="7" rx="3.5" fill="{edge}"/>'
                       f'<text x="{x + room_w - 12}" y="{y + 28}" text-anchor="end" class="room">{n_d}/{n_all}</text></g>')
        if r["key"] == here:
            pin_y = y
    if pin_y is not None:
        out.append(f'<rect x="{lift_x + 8}" y="{pin_y + 6}" width="54" height="{fh - 12}" rx="4" fill="#fff" stroke="#1f6fb2" stroke-width="2"/>')
        out.append(person_pin(lift_x + 35, pin_y + fh - 22))
    out.append("</svg>")
    return "".join(out)


def passport(rotations, career):
    W = 400
    out = [f'<svg class="passport" viewBox="0 0 {W} 190" role="img" aria-label="Rotation passport: one stamp per department">',
           f'<rect x="4" y="4" width="{W - 8}" height="182" rx="10" fill="#fbf8f0" stroke="#8a6d4a" stroke-width="2"/>',
           f'<line x1="{W // 2}" y1="10" x2="{W // 2}" y2="180" stroke="#d9c9a8" stroke-dasharray="3 4"/>',
           '<text x="16" y="26" class="pp-title">ROTATION PASSPORT</text>']
    spots = [(70, 70), (270, 70), (70, 145), (270, 145)]
    inks = ["#b3261e", "#1f4e79", "#1b7a4a", "#6b4fb3"]
    for (x, y), r, ink in zip(spots, rotations, inks):
        if r["key"] in career["stamps"]:
            out.append(f'<g transform="rotate(-10 {x} {y})"><circle cx="{x}" cy="{y}" r="30" fill="none" stroke="{ink}" stroke-width="3"/>'
                       f'<circle cx="{x}" cy="{y}" r="33.5" fill="none" stroke="{ink}" stroke-width="1"/>'
                       f'<text x="{x}" y="{y - 3}" text-anchor="middle" class="pp-stamp" fill="{ink}" style="font-size:{min(11, 72 / max(1, len(r["name"].split()[0]))):.1f}px">{E(r["name"].split()[0].upper())}</text>'
                       f'<text x="{x}" y="{y + 12}" text-anchor="middle" class="pp-small" fill="{ink}" style="font-size:9px">SIGNED ✓</text></g>'
                       f'<text x="{x + 44}" y="{y + 4}" class="pp-small" fill="{ink}">{E(r["name"].split()[0])}</text>')
        else:
            out.append(f'<circle cx="{x}" cy="{y}" r="28" fill="none" stroke="#c4b79a" stroke-width="2" stroke-dasharray="4 4"/>'
                       f'<text x="{x}" y="{y + 4}" text-anchor="middle" class="pp-small" fill="#b0a283">?</text>'
                       f'<text x="{x + 40}" y="{y + 4}" class="pp-small" fill="#8a7a5a">{E(r["name"].split()[0])}</text>')
    out.append("</svg>")
    return "".join(out)


def desk_list(problems, states):
    """The floor plan as rows: shown on a phone, where the drawing's labels are too small to read."""
    mark = {"done": "✓ done", "current": "▶ you are here", "locked": "🔒 later"}
    return '<ul class="rows">' + "".join(f'<li class="{st}"><b>{E(p["id"])} {E(p["title"])}</b><span>{mark[st]}</span></li>'
                                         for p, st in zip(problems, states)) + "</ul>"


def floor_list(rotations, career, games, here):
    """The building as rows, for a phone."""
    from play import department_open, letters
    out = []
    for r in reversed([r for r in rotations if r["key"] in games]):
        g, p = games[r["key"]]
        st = "done" if r["key"] in career["stamps"] else "current" if r["key"] == here else "open" if department_open(r) else "locked"
        rooms = []
        for v in letters(g):
            ids = [m["id"] for q in g["problems"] if q["letter"] == v for m in q["missions"]]
            level = g["variants"].get(v, {}).get("level", v)
            rooms.append(f"{level} ✓" if v in p["variants_passed"] else f"{level} {sum(i in p['done'] for i in ids)}/{len(ids)}")
        mark = {"done": "✓ ", "current": "▶ ", "open": "", "locked": "🔒 "}[st]
        out.append(f'<li class="{st}"><b>{mark}{E(r["name"])}</b><span>{" ".join(f"<i>{E(x)}</i>" for x in rooms)}</span></li>')
    return '<ul class="rows">' + "".join(out) + "</ul>"


EXTRA_CSS = """
.donext{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;padding:12px 24px;background:#fff3c4;border-bottom:2px solid #d8a800}
.donext p{margin:0;font-size:16px;font-weight:600;flex:1 1 320px}.donext .tag{background:var(--brand-ink);color:#fff;border-radius:4px;padding:2px 9px}
.donext .cmd{display:inline-flex;background:#1c2430;border-radius:6px;overflow:hidden}.donext code{color:#fff;font:14px var(--mono);padding:9px 12px}
.donext button{border:0;background:#1f6fb2;color:#fff;font:600 14px var(--font);padding:0 14px;min-height:40px;cursor:pointer}
.donext button:focus-visible{outline:3px solid #1c2430;outline-offset:-4px}.donext .alt{flex:1 0 100%;font-size:13px;font-weight:400}
.wide{grid-column:1/-1}.key{margin:10px 0 0}
.rows{display:none;list-style:none;margin:0;padding:0}.rows li{display:flex;justify-content:space-between;gap:10px;padding:9px 10px;border-left:4px solid #c4ccd6;margin-bottom:6px;background:var(--bg);border-radius:4px}
.rows li.done{border-color:var(--good)}.rows li.current{border-color:var(--info);background:#e5f0fa}.rows span{color:var(--muted);text-align:right}.rows i{font-style:normal;white-space:nowrap;display:inline-block;margin-left:8px}
.calls{list-style:none;margin:0;padding:0}.calls li{border-left:3px solid #6b4fb3;padding:2px 10px;margin:8px 0}.calls b{display:block}.calls span{font-size:13px}
.signed{margin:2px 0;color:var(--good);font-weight:600}main .banner{margin:0}
.words summary{cursor:pointer;font-weight:600;color:var(--info);padding:6px 0}.words dl{margin:4px 0;font-size:13px}.words dt{font-weight:600}.words dd{margin:0 0 6px}
@media (max-width:700px){.plan,main .building{display:none}.rows{display:block}.top{gap:8px 18px;padding:10px 14px}.top .kp:nth-of-type(n+4){display:none}
main{padding:12px}.donext{padding:10px 14px}.donext p{font-size:15px;flex-basis:100%}.idrow{grid-template-columns:1fr 1fr!important;gap:12px}.auditdesk{display:none}}
.building{width:100%;height:auto;display:block}.sign{font:800 14px var(--font);fill:#fff;letter-spacing:3px}
.floor-name{font:700 15px var(--font)}.room-name{font:700 13px var(--font)}
.passport{width:100%;height:auto}.pp-title{font:700 12px var(--font);fill:#8a6d4a;letter-spacing:2px}
.pp-stamp{font:800 12px var(--font)}.pp-small{font:700 12px var(--font)}
.variant{display:inline-block;font-size:12px;font-weight:700;padding:1px 8px;border-radius:10px;background:#e5f0fa;color:#1f4e79}
"""


def _state(rot, g, p, career):
    """Everything the page needs for the department you're in."""
    from play import (active_variant, current, kpi, passes, problem_folder, pstate, rank_name,
                      variant_label)
    v = active_variant(g, p)
    probs = [pp for pp in g["problems"] if pp["letter"] == v]
    prob, m = current(g, p)
    last = p.get("last") or {}
    h = last.get("habits") or {}
    typed, flags = last.get("typed") or [], last.get("flags") or []
    boss_time = bool(m and m.get("boss")) or (prob is not None and pstate(p, prob["id"])["boss_passed"])
    unstated = boss_time and bool(h) and not h.get("stated")  # nobody has asked for the assumption before the boss
    risk = min(45, 15 * len(typed)) + min(40, 20 * len(flags)) + (15 if unstated else 0)
    sts = [pstate(p, pp["id"]) for pp in g["problems"]]
    done = [s for s in sts if s["boss_passed"]]
    earned = set()
    for s in done:
        hb = s.get("habits") or {}
        if s["first_try"]:
            earned.add("First try")
        if s["hints"] == 0:
            earned.add("Unaided")
        if hb.get("stated"):
            earned.add("Stated it")
        if hb.get("linked"):
            earned.add("Linked")
        if hb.get("clean"):
            earned.add("No flags")
        if s["first_try"] and s["hints"] == 0 and all(hb.values()):
            earned.add("Flawless")
    frac, habit_share, rating, n_done, n_all = kpi(g, p, v)
    k = {"frac": frac, "habit_share": habit_share, "rating": rating, "n_done": n_done, "n_all": n_all,
         "gate": g["pass"], "passes": passes(g, (frac, habit_share, rating, n_done, n_all))}
    notes = []
    if typed:
        notes.append("Typed or hard-coded: " + "; ".join(typed[:3]))
    notes += ["Flag: " + f for f in flags[:3]]
    if unstated:
        notes.append("A judgement call isn't written down yet.")
    return {"key": rot["key"], "v": v, "variant": variant_label(g, v), "probs": probs, "prob": prob, "m": m, "risk": risk, "typed": typed,
            "notes": notes, "badges": earned, "kpi": k, "passed": v in p["variants_passed"], "rank": rank_name(g, p),
            "folder": problem_folder(rot, prob) if prob else None, "stuck": pstate(p, prob["id"])["stuck"] if prob else 0}


def render_page(rotations, career, games, here, cue=None, v=0):
    from play import calls_made, career_title, career_xp, info_level, last_time, next_step, pstate, rel, who, words_in
    rot = next(r for r in rotations if r["key"] == here)
    g, p = games[here]
    add_looks(g.get("looks"))
    s = _state(rot, g, p, career)
    reviewer = g["reviewer"]
    boss_room = f"{who(g, reviewer).split(',')[0].split()[0]}'s office"
    states = []
    for pp in s["probs"]:
        st = pstate(p, pp["id"])
        if all(m["id"] in p["done"] for m in pp["missions"]) and st["promoted"]:
            states.append("done")
        elif s["prob"] and s["prob"]["id"] == pp["id"]:
            states.append("current")
        else:
            states.append("locked")
    finished = s["prob"] is None
    n_all = sum(len(pp["missions"]) for pp in s["probs"])
    n_done = sum(m["id"] in p["done"] for pp in s["probs"] for m in pp["missions"])
    desk_svg, gauge, level = audit_desk(s["risk"], s["typed"], [], first_name_of(g, reviewer))
    m = s["m"]
    if m:
        sender = m["from"]
        mood = "concerned" if (sender == reviewer and s["risk"] >= 80) or s["stuck"] >= 3 else \
            "neutral" if s["risk"] >= 40 or m.get("boss") else "pleased"
        steps = "".join(f"<li>{E(x)}</li>" for x in m.get("how", []))
        chips = ('<span class="chip">BOSS</span>' if m.get("boss") else "") + \
                ('<span class="chip">DECISION CARD</span>' if m.get("card") else "")
        card = ""
        if m.get("card"):
            st = pstate(p, s["prob"]["id"])
            card = (f'<p><b>Decision card: {E(m["card"]["title"])}.</b> ' +
                    (f'Your call: {E(m["card"]["options"][st["card"]]["label"])}.' if st["card"] is not None
                     else 'Make your call with <code>python play.py card</code>.') + '</p>')
        words = words_in(s["prob"], m)
        gloss = (f'<details class="words"><summary>Words in this mission ({len(words)})</summary><dl>'
                 + "".join(f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a, b in words) + "</dl></details>") if words else ""
        inbox = (f'<div class="mail">{portrait(sender, mood)}<div class="who"><b>{E(who(g, sender))}</b>'
                 f'<span class="mood {mood}">{ {"pleased": "☺ pleased", "neutral": "– neutral", "concerned": "! concerned"}[mood]}</span></div></div>'
                 f'<div class="subject">{E(s["prob"]["id"] if m.get("boss") else m["id"])} · {E(m["title"].replace("BOSS: ", ""))}{chips}</div><p class="ask">{E(m["ask"])}</p><ol>{steps}</ol>{card}{gloss}'
                 + ('<p><b>Stuck?</b> Run <code>python play.py hint</code>.</p>' if s["stuck"] >= 3 else "")
                 + f'<div class="path">Folder: {E(rel(s["folder"])).replace("/", "/<wbr>")}/</div>')
    else:
        msg = g["signed_off"][s["v"]] if s["passed"] else "Every mission is done. Run python play.py review."
        inbox = (f'<div class="mail">{portrait(reviewer, "pleased")}<div class="who"><b>{E(who(g, reviewer))}</b>'
                 f'<span class="mood pleased">☺ pleased</span></div></div><p class="ask">{E(msg)}</p>')
    strips = p.get("strips") or []
    comic = (f'<section class="card"><div class="risk-head"><h2>Latest comic</h2><a class="gallery-link" href="gallery.html">'
             f'all {len(strips)} in the gallery →</a></div>{strip_html(strips[-1])}</section>') if strips else ""
    notes = "".join(f"<li>{E(x)}</li>" for x in s["notes"]) or "<li>Nothing to flag. Keep it that way.</li>"
    step = next_step(rot, g, p, career)
    back = last_time(p)
    calls = [f'<li><b>{E(q["id"])} {E(t)}</b><span>You said: {E(o)}</span></li>' for q, t, o in calls_made(g, p)]
    older = (f'<details class="words"><summary>{len(calls) - 1} earlier</summary><ul class="calls">{"".join(calls[-2::-1])}</ul></details>'
             if len(calls) > 1 else "")
    calls = (f'<section class="card"><h2>Your last call: could you defend it?</h2><ul class="calls">{calls[-1]}</ul>{older}</section>'
             if calls else "")
    signed = "".join(f'<p class="small signed">✓ {E(g["variants"][k]["level"])} ({E(k)}) signed off: {x["score"]:.0%}, {E(x["rating"])}</p>'
                     for k, x in (p.get("results") or {}).items() if k in p["variants_passed"])
    kpi_box = kpi_card(s["kpi"], s["passed"], signed, info_level(g, s["v"]))  # goes under the shorter column
    client = g.get("variants", {}).get(s["v"], {}).get("client", g.get("client", ""))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{E(rot["name"])}: the office</title>
<style>{CSS}{EXTRA_CSS}</style></head><body><div id="page">
<header class="top"><div class="brand">{HEADER_LOGO}
<div><b>Actuarial Role Switch</b><span class="muted">{E(rot["name"])} · client: {E(client)}</span></div></div>
<div class="kp"><span class="muted">Variant</span><b>{E(s["variant"])}</b></div>
<div class="lvl"><span class="muted">Missions</span> <b>{n_done} of {n_all}</b><div class="bar"><i style="width:{100 * n_done / max(1, n_all):.0f}%"></i></div></div>
<div class="kp"><span class="muted">Rank</span><b>{E(s["rank"])}</b></div>
<div class="kp"><span class="muted">XP (career)</span><b>{career_xp()}</b></div>
<div class="kp"><span class="muted">Title</span><b>{E(career_title(career))}</b></div>
</header>
<section class="donext" aria-label="What to do next"><b class="tag">Next</b><p>{E(step["do"])}</p>
<span class="cmd"><code id="cmd">{E(step["cmd"])}</code><button type="button" id="copy">Copy</button></span>
{f'<p class="alt">{E(step["or"])}</p>' if step["or"] else ""}</section>
<main>{f'<p class="banner">{E(back)}</p>' if back else ""}
<div class="col"><section class="card"><h2>Inbox</h2>{inbox}</section>
<section class="card"><h2>{E(rot["name"])} floor · <span class="variant">{E(s["variant"])}</span></h2>
{desk_list(s["probs"], states)}{floor_plan(s["probs"], states, finished, "Signed off!" if s["passed"] else "Ready for review", boss_room)}</section>
<section class="card"><h2>Missions</h2>{track(s["probs"], p["done"], m["id"] if m else None)}
<p class="muted small key">✓ done · ▶ now · empty: to do · ★ boss</p></section>{kpi_box if calls else ""}</div>
<div class="col">{comic}{calls}{"" if calls else kpi_box}
<section class="card"><div class="risk-head"><h2>Your desk</h2><b class="{level[1]}">{s["risk"]} / 100 · {E(level[0])}</b></div>
<p class="muted small">Audit risk: lower is better.</p>
{desk_svg}{gauge}<ul class="notes">{notes}</ul></section></div>
<section class="card wide"><h2>The building</h2>
<p class="muted" style="margin:0 0 6px">Core (A) signed off opens Advanced (B) and the next floor. Passing both Core and Advanced earns the floor's passport stamp.</p>
{floor_list(rotations, career, games, here)}{building(rotations, career, games, here)}</section>
<section class="card wide"><h2>Staff ID, stickers and passport</h2><div class="idrow">{id_card(g["ranks"], p["rank"], career_xp(), rot["name"], rot["name"].upper())}
{stickers(s["badges"], [b[0] for b in ALL_BADGES])}
<div>{passport(rotations, career)}</div></div></section>
<p class="foot">Updated {datetime.now():%d %b %Y, %H:%M}. This tab updates itself after each command. All companies and people are fictional.</p>
</main></div><script>
document.addEventListener("click", async (e) => {{  // on the document: the page's contents are swapped while it is open
  if (e.target.id !== "copy") return
  const t = document.getElementById("cmd").textContent
  try {{ await navigator.clipboard.writeText(t) }} catch {{
    const s = getSelection(); s.removeAllRanges(); const r = document.createRange()
    r.selectNodeContents(document.getElementById("cmd")); s.addRange(r); document.execCommand("copy") }}
  e.target.textContent = "Copied"; setTimeout(() => {{ e.target.textContent = "Copy" }}, 1500)
}})
</script>{sound(scene(s), cue, v, live=True)}</body></html>"""


def first_name_of(g, key):
    return g["cast"].get(key, key.title()).split(",")[0].split()[0]


def render_gallery(rotations, games):
    strips = []
    for r in rotations:
        if r["key"] in games:
            g, p = games[r["key"]]
            add_looks(g.get("looks"))
            strips += [dict(st, title=f'{r["name"]} · {st["title"]}') for st in p.get("strips", [])]
    strips.sort(key=lambda st: st.get("at", ""))
    body = "".join(f'<section class="card">{strip_html(st)}<p class="muted small">{E(st.get("at", "").replace("T", " "))}</p></section>'
                   for st in strips) or '<section class="card"><p>No comics yet: run python play.py to start.</p></section>'
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Comic gallery</title><style>{CSS}
.gal{{max-width:1100px;margin:0 auto;padding:16px 20px;display:flex;flex-direction:column;gap:16px}}
.gal .panels{{grid-template-columns:repeat(3,1fr)}}
@media (max-width:700px){{.gal .panels{{grid-template-columns:1fr}}}}</style></head><body>
<header class="top"><div class="brand">{HEADER_LOGO}<div><b>Actuarial Role Switch</b><span class="muted">Comic gallery</span></div></div>
<div class="kp"><span class="muted">Strips unlocked</span><b>{len(strips)}</b></div>
<a class="next" href="office.html" style="color:#fff;text-decoration:none">← back to the office</a></header>
<div class="gal">{body}</div>{sound("gallery")}</body></html>"""


def scene(s):
    """Which music fits: a finished level, a boss, or the floor you're on."""
    if s["m"] is None:
        return "signoff"
    return "boss" if s["m"].get("boss") else s["key"]


def in_script(data):
    return json.dumps(data).replace("</", "<\\/")


def sound(where, cue=None, v=0, live=False):
    """The sound button and player. Without sound.js the page simply stays silent."""
    js = Path(__file__).with_name("sound.js")
    if not js.exists():
        return ""
    return f"<script>window.SOUND = {in_script({'scene': where, 'cue': cue, 'v': v, 'live': live})}</script><script>{js.read_text(encoding='utf-8')}</script>"


def last_cue(path):
    """The sounds of an earlier command, kept so that opening the page straight after it still plays them."""
    try:
        return json.loads(path.read_text(encoding="utf-8").strip()[len("officeLive("):-2])["cue"]
    except (OSError, ValueError, KeyError):
        return None


def draw(root, rotations, career, games, here, cues=()):
    """cues: names from FX in sound.js for what this command did. An open office page reads office_live.js and updates itself."""
    now, live = int(time.time() * 1000), root / "office_live.js"
    cue = {"id": str(now), "at": now, "names": list(cues)} if cues else last_cue(live)
    page = render_page(rotations, career, games, here, cue, now)
    (root / "office.html").write_text(page, encoding="utf-8")
    (root / "gallery.html").write_text(render_gallery(rotations, games), encoding="utf-8")
    inner = page.split('<div id="page">', 1)[1].split("</main></div>", 1)[0] + "</main>"
    g, p = games[here]
    where = scene(_state(next(r for r in rotations if r["key"] == here), g, p, career))
    tmp = root / "office_live.js.tmp"  # swapped in whole, so an open page never reads half a file
    tmp.write_text(f"officeLive({in_script({'v': now, 'cue': cue, 'scene': where, 'page': inner})});\n", encoding="utf-8")
    tmp.replace(live)
