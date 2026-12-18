"""Tonal · "Same invitation" — a 20 s feature film, 1920×1080 at 60 fps.

Concept product: Tonal is a placeholder name for the translator. Change BRAND below.
Everything on screen is drawn here with Skia vectors. Nothing is captured.

    python film.py still 594 work/still-594.png      # one frame
    python film.py proof 500 700 work/proof.mp4       # a section, absolute frames
    python film.py picture out/picture.mp4            # the whole silent picture
Then run mix.py for the scored master.
"""

import math
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1] / "skills" / "cinetic-studio" / "scripts"
sys.path.insert(0, str(STUDIO))
import kinetic as kt  # noqa: E402
import lettering as lt  # noqa: E402
import stage as st  # noqa: E402

W, H, FPS, SECONDS = 1920, 1080, 60, 20
BRAND = "Tonal"
REG = str(HERE / "fonts" / "Inter-Regular.otf")
MED = str(HERE / "fonts" / "Inter-Medium.otf")
SEMI = str(HERE / "fonts" / "Inter-SemiBold.otf")

GROUND = 0xFFF2EFE9
CARD = 0xFFFFFFFF
INK = 0xFF15171C
GRAY = 0xFF6E727B
SOFT = 0xFFA4A7AE
RULE = 0xFFE7E3DC
CHIP = 0xFFF4F2EE
NAVY = 0xFF2F4BA8   # formal
CORAL = 0xFFEC6A3F  # friendly, and the brand
MARK = 0xFFFFE7A0   # the plan: words that never change
REPLY = 0xFFE8E5DF

# ---------------------------------------------------------------- beat grid
# "Wonderful" runs at 70 BPM. Film beat j sits at 0.05 s + j beats; bars fall on j % 4 == 0.
def beat(j):
    return round((0.05 + j * 60 / 70) * FPS)


B = {j: beat(j) for j in range(0, 22)}          # 3, 54, 106, 157, 209 ... 1032
SWAP = beat(11.5)                                # 594: "Hast du" lands
CLICK_CHIP, CLICK_FRIEND = B[8], B[9]            # 414, 466
COMPARE = B[14]                                  # 723: cut to two cards
OUTRO = B[16]                                    # 826: music cut to the outro
SEND = B[17]                                     # 877
REPLY_AT = B[18]                                 # 929
LOCK = B[20]                                     # 1032: final chord, mark locks

# ---------------------------------------------------------------- words
SOURCE = ["Hi! Are you free on Friday?",
          "I'd love to buy you a coffee",
          "and show you the concept."]
FORMAL = ["Guten Tag, Frau Berger!",
          "Haben Sie am Freitag Zeit?",
          "Ich lade Sie gern auf einen",
          "Kaffee ein und zeige Ihnen",
          "das Konzept.",
          "",
          "Mit freundlichen Grüßen"]
FRIEND = ["Hey Jonas!",
          "Hast du am Freitag Zeit?",
          "Ich lad dich auf einen",
          "Kaffee ein und zeig dir",
          "das Konzept.",
          "",
          "Bis dann!"]
# Word indices that carry the register in each line (underlined).
FORMAL_TONE = {0: [0, 1, 2, 3], 1: [0, 1], 2: [1, 2, 3], 3: [3, 4], 6: [0, 1, 2]}
FRIEND_TONE = {0: [0, 1], 1: [0, 1], 2: [1, 2], 3: [3, 4], 6: [0, 1]}
# The plan: (line, word) in German and English. Highlighted, never retyped.
PLAN_DE = [(1, "Freitag"), (3, "Kaffee"), (4, "Konzept")]
PLAN_EN = [(0, "Friday"), (1, "coffee"), (2, "concept")]

CAPTIONS = [  # text, first frame, last frame
    ("One invitation.", 10, 150),
    ("Formal for a new client.", 158, 352),
    ("Now write to a friend.", 362, 476),
    ("The tone changes. The plan stays.", 688, 836),
    ("Sounds like you, in German.", 886, 986),
]

# ---------------------------------------------------------------- layout (card space)
CARD_BOX = (320, 250, 1600, 900)
OUT_X, SRC_X = 990, 370
TEXT_SIZE, SRC_SIZE = 34, 31
BASE0, LEAD = 476, 56
HEADER_Y = 312
SEND_BOX = (1440, 826, 1560, 874)
HERO_SIZE = 96
ZOOM_IN = (469, 495)
ZOOM_OUT = (640, 680)
RETYPE = {0: 652, 2: 659, 3: 666, 6: 673}       # other lines retype during the zoom out
FORMAL_MARKS = {0: B[3], 1: B[3] + 26, 2: B[4], 3: B[4] + 25, 6: B[5]}
PAIRS = [(0, 748), (1, 766), (2, 784), (3, 802), (6, 820)]   # compare: read down the pairs
PLAN_AT = [690, 697, 704]


def baseline(i):
    return BASE0 + i * LEAD


@dataclass(frozen=True)
class Tok:
    text: str
    path: sk.Path
    left: float
    right: float
    top: float
    bottom: float
    base: float


@lru_cache(maxsize=None)
def words(face, text, size, x, y):
    if not text:
        return ()
    placed = lt.shape(face, text).place(size, x, y)
    seen, out = {}, []
    for w in text.split(" "):
        k = seen.get(w, 0)
        seen[w] = k + 1
        ink = placed.select(w, k)
        l, t, r, b = ink.ink
        out.append(Tok(w, ink.path, ink.left, ink.left + ink.advance, t, b, y))
    return tuple(out)


@lru_cache(maxsize=None)
def run(face, text, size, x, y, align=0.0):
    return lt.shape(face, text).place(size, x, y, align=align)


def message(lines, x, size=TEXT_SIZE):
    return [words(REG, s, size, x, baseline(i)) for i, s in enumerate(lines)]


FORMAL_TOK = message(FORMAL, OUT_X)
FRIEND_TOK = message(FRIEND, OUT_X)
SOURCE_TOK = [words(REG, s, SRC_SIZE, SRC_X, baseline(i)) for i, s in enumerate(SOURCE)]
LEFT_X = 346
FORMAL_LEFT = message(FORMAL, LEFT_X)

# Hero: Hast du arrives so that "am Freitag Zeit?" never moves.
ANCHOR_DX = FORMAL_TOK[1][2].left - FRIEND_TOK[1][2].left
L2_INK = (FORMAL_TOK[1][0].left, min(t.top for t in FORMAL_TOK[1]),
          FORMAL_TOK[1][-1].right, max(t.bottom for t in FORMAL_TOK[1]))
FOCUS = ((L2_INK[0] + L2_INK[2]) / 2, (L2_INK[1] + L2_INK[3]) / 2)
ZOOM = HERO_SIZE / TEXT_SIZE

# ---------------------------------------------------------------- helpers


def ph(f, a, b):
    return st.phase(f, a, b)


def ease_out(x):
    return 1 - (1 - x) ** 3


def argb(c, a=1.0):
    a = max(0.0, min(1.0, a))
    return (round(((c >> 24) & 255) * a) << 24) | (c & 0xFFFFFF)


def blend(c1, c2, p):
    p = max(0.0, min(1.0, p))
    out = 0
    for s in (24, 16, 8, 0):
        out |= round(((c1 >> s) & 255) * (1 - p) + ((c2 >> s) & 255) * p) << s
    return out


def paint(c, a=1.0, blur=0.0, stroke=0.0):
    p = sk.Paint(AntiAlias=True, Color=argb(c, a))
    if blur > 0.2:
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, blur))
    if stroke:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(sk.Paint.kRound_Cap)
    return p


def rrect(c, box, r, p):
    l, t, rr, b = box
    c.drawRRect(sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(l, t, rr, b), r, r), p)


def shadow(c, box, r, a=1.0):
    l, t, rr, b = box
    rrect(c, (l, t + 18, rr, b + 18), r, paint(0xFF1A1408, 0.10 * a, blur=34))
    rrect(c, (l, t + 2, rr, b + 2), r, paint(0xFF1A1408, 0.05 * a, blur=3))


def draw_path(c, path, color, a=1.0, dx=0.0, dy=0.0, blur=0.0):
    if a <= 0.003:
        return
    c.save()
    c.translate(dx, dy)
    c.drawPath(path, paint(color, a, blur))
    c.restore()


def draw_run(c, placed, color, a=1.0, dx=0.0, dy=0.0, blur=0.0):
    draw_path(c, placed.path, color, a, dx, dy, blur)


def span(toks, idx):
    return toks[idx[0]].left, toks[idx[-1]].right


def underline(c, l, r, base, color, grow=1.0, a=1.0, dx=0.0, dy=0.0, width=3.0):
    if grow <= 0 or a <= 0.003:
        return
    y = base + 9 + dy
    c.drawLine(l + dx, y, l + dx + (r - l) * grow, y, paint(color, a, stroke=width))


def highlight(c, l, r, base, size, grow=1.0, a=1.0, dx=0.0):
    if grow <= 0 or a <= 0.003:
        return
    pad = size * 0.16
    top, bottom = base - size * 0.80, base + size * 0.24
    rrect(c, (l - pad + dx, top, l - pad + dx + (r - l + 2 * pad) * grow, bottom), size * 0.18,
          paint(MARK, a))


def word_box(tk, word, size, face=REG):
    """Left/right of the letters of `word` at the start of token tk (drops trailing punctuation)."""
    return tk.left, tk.left + lt.shape(face, word).width(size)


# ---------------------------------------------------------------- brand mark


def bubble_path(box, r, tail=1.0):
    l, t, rr, b = box
    p = sk.Path()
    p.addRRect(sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(l, t, rr, b), r, r))
    if tail > 0:
        k = tail * min(1.05, min(rr - l, b - t) / 104)
        q = sk.Path()
        q.moveTo(rr - 34 * k, b - 2)
        q.quadTo(rr - 6 * k, b + 2 * k, rr + 10 * k, b + 16 * k)
        q.quadTo(rr - 1 * k, b - 6 * k, rr - 2, b - 30 * k)
        q.close()
        p = sk.Op(p, q, sk.PathOp.kUnion_PathOp) or p
    return p


def mark(c, box, knob=1.0, color=CORAL, a=1.0):
    l, t, r, b = box
    c.drawPath(bubble_path(box, (b - t) * 0.30), paint(color, a))
    if knob > 0:
        cx, cy, h = (l + r) / 2, (t + b) / 2, b - t
        c.drawCircle(cx + h * 0.20, cy, h * 0.21 * knob, paint(CARD, a))
        c.drawCircle(cx - h * 0.27, cy, h * 0.075 * knob, paint(CARD, 0.6 * a))


# ---------------------------------------------------------------- pointer

ARROW = [(0, 0), (0, 31), (8, 24), (13.5, 36), (18.5, 34), (13, 22.5), (23, 22.5)]


def pointer(c, x, y, press=0.0, a=1.0):
    if a <= 0.003:
        return
    s = 1 - 0.12 * press
    p = sk.Path()
    p.moveTo(*ARROW[0])
    for q in ARROW[1:]:
        p.lineTo(*q)
    p.close()
    c.save()
    c.translate(x, y)
    c.scale(s * 1.15, s * 1.15)
    c.drawPath(p, paint(0xFF000000, 0.18 * a, blur=3))
    c.drawPath(p, paint(CARD, a, stroke=3.2))
    c.drawPath(p, paint(INK, a))
    c.restore()


def pointer_path(f, keys):
    """keys: (frame, x, y). Travel between keys with an ease in and out."""
    if f <= keys[0][0]:
        return keys[0][1:]
    for (f0, x0, y0), (f1, x1, y1) in zip(keys, keys[1:]):
        if f <= f1:
            p = st.travel(f, f0, f1)
            # A slight arc reads as a hand, not a robot.
            bow = math.sin(math.pi * p) * 0.06
            return st.mix(x0, x1, p) - (y1 - y0) * bow, st.mix(y0, y1, p) + (x1 - x0) * bow
    return keys[-1][1:]


# ---------------------------------------------------------------- UI parts


def chip(c, x, y, who, a=1.0, compact=False):
    """Recipient chip. who = 'client' or 'friend'. Returns right edge."""
    if who == "client":
        initials, name, tag, color = "FB", "Frau Berger", "New client", NAVY
    else:
        initials, name, tag, color = "J", "Jonas", "Friend", CORAL
    nm = run(MED, name, 23, x + 46, y + 8)
    tg = run(REG, tag, 21, nm.left + nm.advance + 12, y + 8)
    right = tg.left + tg.advance + 40
    rrect(c, (x - 10, y - 25, right, y + 25), 25, paint(CHIP, a))
    c.drawCircle(x + 17, y, 17, paint(color, a))
    ini = run(SEMI, initials, 14, x + 17, y + 5, align=0.5)
    draw_run(c, ini, CARD, a)
    draw_run(c, nm, INK, a)
    draw_run(c, tg, GRAY, a)
    # chevron
    cx = right - 22
    pth = sk.Path()
    pth.moveTo(cx - 5, y - 3)
    pth.lineTo(cx, y + 3)
    pth.lineTo(cx + 5, y - 3)
    c.drawPath(pth, paint(GRAY, a, stroke=2))
    return right


def tone_pill(c, right, y, who, a=1.0, pop=1.0):
    label, color = ("Formal", NAVY) if who == "client" else ("Friendly", CORAL)
    txt = run(MED, label, 21, 0, 0)
    w = txt.advance + 52
    l = right - w
    c.save()
    cx = l + w / 2
    s = 0.86 + 0.14 * pop
    c.translate(cx, y)
    c.scale(s, s)
    c.translate(-cx, -y)
    rrect(c, (l, y - 21, right, y + 21), 21, paint(blend(CARD, color, 0.10), a * pop))
    c.drawCircle(l + 20, y, 5.5, paint(color, a * pop))
    draw_run(c, txt, color, a * pop, dx=l + 34, dy=y + 7.5)
    c.restore()


def send_button(c, box, a=1.0, press=0.0):
    l, t, r, b = box
    s = 1 - 0.06 * press
    cx, cy = (l + r) / 2, (t + b) / 2
    c.save()
    c.translate(cx, cy)
    c.scale(s, s)
    c.translate(-cx, -cy)
    rrect(c, box, (b - t) / 2, paint(CORAL, a))
    txt = run(MED, "Send", 21, cx, cy + 7.5, align=0.5)
    draw_run(c, txt, CARD, a)
    c.restore()


def brand_small(c, x, y, a=1.0):
    mark(c, (x, y - 15, x + 36, y + 15), a=a)
    draw_run(c, run(SEMI, BRAND, 23, x + 48, y + 8), INK, a)


# ---------------------------------------------------------------- the message


def draw_static(c, toks, color, a=1.0, dx=0.0, dy=0.0, skip_line=None):
    for i, line in enumerate(toks):
        if i == skip_line:
            continue
        for tk in line:
            draw_path(c, tk.path, color, a, dx, dy)


def draw_marks(c, toks, tone, color, a=1.0, grow=lambda i: 1.0, dx=0.0, dy=0.0, lines=None):
    for i, idx in tone.items():
        if lines is not None and i not in lines:
            continue
        l, r = span(toks[i], idx)
        underline(c, l, r, baseline(i), color, grow(i), a, dx, dy)


def draw_plan(c, toks, plan, size, f, a=1.0, dx=0.0, face=REG):
    for k, (i, w) in enumerate(plan):
        tk = next(t for t in toks[i] if t.text.rstrip(".?!,") == w)
        l, r = word_box(tk, w, size, face)
        grow = st.arrive(f, PLAN_AT[k], PLAN_AT[k] + 11)
        highlight(c, l, r, tk.base, size, grow, a, dx)


def retype_line(c, old, new, start, f, color, old_tone, new_tone, a=1.0, i=0):
    """Shared words slide, register words leave downwards, new ones arrive from above."""
    used = set()
    pairs = []
    for tk in new:
        match = next((j for j, o in enumerate(old) if j not in used and o.text == tk.text), None)
        if match is not None:
            used.add(match)
        pairs.append((tk, match))
    slide = st.travel(f, start + 1, start + 15)
    leave = ph(f, start, start + 9)
    for j, o in enumerate(old):
        if j in used:
            continue
        draw_path(c, o.path, color, a * (1 - leave), dy=18 * ease_out(leave), blur=3.5 * leave)
    for tk, match in pairs:
        if match is not None:
            draw_path(c, tk.path, color, a, dx=(old[match].left - tk.left) * (1 - slide))
        else:
            arrive = st.arrive(f, start + 7, start + 19)
            draw_path(c, tk.path, color, a * arrive, dy=-18 * (1 - arrive), blur=3.5 * (1 - arrive))
    # underlines: old ones leave with their words, new ones draw in after arrival
    if i in old_tone:
        l, r = span(old, old_tone[i])
        underline(c, l, r, baseline(i), NAVY, 1, a * (1 - leave), dy=18 * ease_out(leave))
    if i in new_tone:
        l, r = span(new, new_tone[i])
        underline(c, l, r, baseline(i), CORAL, st.arrive(f, start + 12, start + 24), a)


# ---------------------------------------------------------------- shot 1: the translator


def camera(f):
    if f < ZOOM_IN[0]:
        return st.Pose()
    if f < ZOOM_IN[1]:
        p = st.travel(f, *ZOOM_IN)
        return st.Pose.focus(FOCUS, (st.mix(FOCUS[0], 960, p), st.mix(FOCUS[1], 540, p)),
                             st.zoom(1, ZOOM, p))
    if f < ZOOM_OUT[0]:
        return st.Pose.focus(FOCUS, (960, 540), ZOOM)
    p = st.travel(f, *ZOOM_OUT)
    return st.Pose.focus(FOCUS, (st.mix(960, FOCUS[0], p), st.mix(540, FOCUS[1], p)),
                         st.zoom(ZOOM, 1, p))


def surround(f):
    """Opacity of everything except the hero line."""
    if f < ZOOM_IN[0]:
        return 1.0
    if f < ZOOM_OUT[0]:
        return 1 - st.travel(f, ZOOM_IN[0], ZOOM_IN[0] + 18)
    return st.travel(f, ZOOM_OUT[0], ZOOM_OUT[0] + 22)


def stream_alpha(n, f):
    s = 4 + n * 3.6
    return st.arrive(f, s, s + 8)


def hero_line(c, f, frame):
    """Line 2: formal, then the swap that keeps 'am Freitag Zeit?' still, then the reflow."""
    old, new = FORMAL_TOK[1], FRIEND_TOK[1]
    tone_l, tone_r = span(old, FORMAL_TONE[1])
    base = baseline(1)
    if frame < SWAP - 12:
        offset = sum(len(l) for l in FORMAL_TOK[:1])
        tint = ph(f, SWAP - 40, SWAP - 26)
        for k, tk in enumerate(old):
            u = stream_alpha(offset + k, f)
            col = blend(INK, NAVY, tint) if k < 2 else INK
            draw_path(c, tk.path, col, u, dy=8 * (1 - u), blur=3 * (1 - u))
        g = st.arrive(f, FORMAL_MARKS[1], FORMAL_MARKS[1] + 11)
        underline(c, tone_l, tone_r, base, NAVY, g)
        return
    # The formal prefix leaves, the familiar one arrives on the same right edge.
    leave = ph(f, SWAP - 12, SWAP - 2)
    arrive = st.arrive(f, SWAP - 9, SWAP)
    tint = blend(INK, NAVY, ph(f, SWAP - 40, SWAP - 26))
    for tk in old[:2]:
        draw_path(c, tk.path, tint, 1 - leave, dy=20 * ease_out(leave), blur=4 * leave)
    underline(c, tone_l, tone_r, base, NAVY, 1, 1 - leave, dy=20 * ease_out(leave))
    reflow = st.travel(f, ZOOM_OUT[0] + 4, ZOOM_OUT[1] - 2)
    dx = ANCHOR_DX * (1 - reflow)
    for k, tk in enumerate(new):
        if k < 2:
            draw_path(c, tk.path, INK, arrive, dx=dx, dy=-20 * (1 - arrive), blur=4 * (1 - arrive))
        else:
            draw_path(c, tk.path, INK, 1.0, dx=dx)
    l, r = span(new, FRIEND_TONE[1])
    underline(c, l, r, base, CORAL, st.arrive(f, SWAP + 4, SWAP + 16), 1.0, dx=dx)


def shot_main(c, f, frame):
    c.clear(GROUND)
    cam = camera(f)
    other = surround(f)
    c.save()
    c.translate(cam.x, cam.y)
    c.scale(cam.scale, cam.scale)

    shadow(c, CARD_BOX, 30, other)
    rrect(c, CARD_BOX, 30, paint(CARD))
    # header
    brand_small(c, 362, HEADER_Y, other)
    draw_run(c, run(REG, "To", 21, 640, HEADER_Y + 7), GRAY, other)
    who = "friend" if frame >= CLICK_FRIEND else "client"
    chip(c, 684, HEADER_Y, who, other)
    if frame >= CLICK_FRIEND:
        pop = st.settle(f, CLICK_FRIEND + 3, CLICK_FRIEND + 17)
    else:
        pop = st.settle(f, B[2] - 2, B[2] + 12)
    tone_pill(c, 1560, HEADER_Y, who, other, pop)
    c.drawLine(360, 362, 1560, 362, paint(RULE, other, stroke=1.5))
    c.drawLine(940, 392, 940, 812, paint(RULE, other, stroke=1.5))
    draw_run(c, run(MED, "English", 19, SRC_X, 414), SOFT, other)
    draw_run(c, run(MED, "Deutsch", 19, OUT_X, 414), SOFT, other)
    send_button(c, SEND_BOX, other)

    # plan highlights sit under the words
    if frame >= PLAN_AT[0]:
        draw_plan(c, SOURCE_TOK, PLAN_EN, SRC_SIZE, f, other)
        draw_plan(c, FRIEND_TOK, PLAN_DE, TEXT_SIZE, f, other)

    draw_static(c, SOURCE_TOK, GRAY, other)

    # German output
    n = 0
    for i, line in enumerate(FORMAL_TOK):
        if i == 1:
            n += len(line)
            continue
        start = RETYPE.get(i)
        if start is not None and f >= start:
            retype_line(c, line, FRIEND_TOK[i], start, f, INK, FORMAL_TONE, FRIEND_TONE, other, i)
        elif i == 4 or start is None:
            # unchanged line
            for tk in line:
                u = stream_alpha(n, f)
                draw_path(c, tk.path, INK, u * other, dy=8 * (1 - u), blur=3 * (1 - u))
                n += 1
            continue
        else:
            for tk in line:
                u = stream_alpha(n, f)
                draw_path(c, tk.path, INK, u * other, dy=8 * (1 - u), blur=3 * (1 - u))
                n += 1
            if i in FORMAL_TONE:
                l, r = span(line, FORMAL_TONE[i])
                g = st.arrive(f, FORMAL_MARKS[i], FORMAL_MARKS[i] + 11)
                underline(c, l, r, baseline(i), NAVY, g, other)
            continue
        n += len(line)
    hero_line(c, f, frame)
    c.restore()

    # dropdown and pointer live in screen space (camera is identity while they are visible)
    if CLICK_CHIP <= frame < CLICK_FRIEND + 10:
        dropdown(c, f, frame)
    pointer_shot1(c, f, frame)


def dropdown(c, f, frame):
    if frame < CLICK_FRIEND:
        a = st.arrive(f, CLICK_CHIP + 1, CLICK_CHIP + 9)
    else:
        a = 1 - ph(f, CLICK_FRIEND + 2, CLICK_FRIEND + 10)
    if a <= 0:
        return
    box = (674, 346, 1074, 482)
    c.save()
    s = 0.97 + 0.03 * a
    c.translate(874, 346)
    c.scale(s, s)
    c.translate(-874, -346)
    shadow(c, box, 18, a)
    rrect(c, box, 18, paint(CARD, a))
    hover = st.arrive(f, CLICK_FRIEND - 20, CLICK_FRIEND - 14)
    if frame >= CLICK_FRIEND:
        hover = 1.0
    rrect(c, (682, 420, 1066, 474), 12, paint(blend(CARD, CORAL, 0.10 + 0.06 * (frame >= CLICK_FRIEND)), a * hover))
    for k, (ini, name, tag, color) in enumerate((("FB", "Frau Berger", "New client", NAVY),
                                                 ("J", "Jonas Weber", "Friend", CORAL))):
        y = 381 + k * 66
        c.drawCircle(712, y, 16, paint(color, a))
        draw_run(c, run(SEMI, ini, 13, 712, y + 4.5, align=0.5), CARD, a)
        nm = run(MED, name, 22, 740, y + 8)
        draw_run(c, nm, INK, a)
        draw_run(c, run(REG, tag, 20, nm.left + nm.advance + 12, y + 8), GRAY, a)
    # current recipient check
    chk = sk.Path()
    chk.moveTo(1028, 381)
    chk.lineTo(1036, 389)
    chk.lineTo(1050, 373)
    c.drawPath(chk, paint(NAVY, a * (1 - hover * 0.6), stroke=2.6))
    c.restore()


def pointer_shot1(c, f, frame):
    if not 312 <= frame < ZOOM_IN[0] + 12:
        return
    keys = [(318, 1540, 1120), (CLICK_CHIP - 6, 770, 318), (CLICK_CHIP + 10, 770, 318),
            (CLICK_FRIEND - 12, 838, 452), (CLICK_FRIEND + 40, 838, 452)]
    x, y = pointer_path(f, keys)
    press = max(math.exp(-((f - CLICK_CHIP) / 3.5) ** 2), math.exp(-((f - CLICK_FRIEND) / 3.5) ** 2))
    a = 1 - ph(f, ZOOM_IN[0] + 1, ZOOM_IN[0] + 9)
    pointer(c, x, y, press, a)


# ---------------------------------------------------------------- shot 2: compare, send, sign-off

RIGHT_BOX = (940, 250, 1600, 900)
LEFT_BOX = (300, 250, 900, 900)
BUB_SCALE = 0.74
F_INK = (min(t.left for l in FRIEND_TOK for t in l), min(t.top for l in FRIEND_TOK for t in l),
         max(t.right for l in FRIEND_TOK for t in l), max(t.bottom for l in FRIEND_TOK for t in l))
BUB_PAD = (34, 30)
BUB_RIGHT, BUB_TOP = 1372, 292
BUB_BOX = (BUB_RIGHT - (F_INK[2] - F_INK[0]) * BUB_SCALE - 2 * BUB_PAD[0], BUB_TOP,
           BUB_RIGHT, BUB_TOP + (F_INK[3] - F_INK[1]) * BUB_SCALE + 2 * BUB_PAD[1])
REPLY_TEXT = "Klar! Um 10?"
REPLY_RUN = run(MED, REPLY_TEXT, 36, 0, 0)
REPLY_BOX = (548, BUB_BOX[3] + 54, 548 + REPLY_RUN.advance + 64, BUB_BOX[3] + 54 + 84)
GLOSS = run(REG, "\u201cSure! At 10?\u201d  \u00b7  translated", 22, 554, REPLY_BOX[3] + 40)

# Sign-off lockup
WORD = run(SEMI, BRAND, 118, 0, 0)
MARK_W, MARK_H, GAP = 132, 110, 34
LOCK_W = MARK_W + GAP + WORD.advance
LOCK_L = 960 - LOCK_W / 2
MARK_BOX = (LOCK_L, 470 - MARK_H / 2, LOCK_L + MARK_W, 470 + MARK_H / 2)
WORD_X = LOCK_L + MARK_W + GAP
TAGLINE = kt.title(REG, "Translate for the person.", size=44, center=(0.5, 612 / 1080))
CREDIT = run(REG, "Music: \u201cWonderful\u201d by Scott Buckley (CC BY 4.0)  \u00b7  "
             "Sound design original  \u00b7  Concept film", 22, 960, 1010, align=0.5)


def card_header(c, box, x, who, a=1.0):
    l, t, r, b = box
    chip(c, x + 8, HEADER_Y, who, a)
    tone_pill(c, r - 40, HEADER_Y, who, a)
    c.drawLine(l + 40, 362, r - 40, 362, paint(RULE, a, stroke=1.5))


def pair_glow(c, toks, tone, color, f, a=1.0):
    for i, at in PAIRS:
        g = st.arrive(f, at, at + 6) * (1 - ph(f, at + 16, at + 30))
        if g <= 0:
            continue
        l, r = span(toks[i], tone[i])
        base = baseline(i)
        rrect(c, (l - 7, base - TEXT_SIZE * 0.84, r + 7, base + TEXT_SIZE * 0.42), 8,
              paint(blend(CARD, color, 0.16), a * g))


def card(c, box, toks, tone, color, x, who, f, dx=0.0, a=1.0, send=False, press=0.0, marks_a=1.0):
    c.save()
    c.translate(dx, 0)
    shadow(c, box, 30, a)
    rrect(c, box, 30, paint(CARD, a))
    card_header(c, box, x, who, a)
    pair_glow(c, toks, tone, color, f, a)
    draw_plan(c, toks, PLAN_DE, TEXT_SIZE, max(f, PLAN_AT[-1] + 12), a * marks_a)
    draw_static(c, toks, INK, a)
    draw_marks(c, toks, tone, color, a * marks_a)
    if send:
        send_button(c, SEND_BOX, a, press)
    c.restore()


def lerp_box(a, b, p):
    return tuple(st.mix(x, y, p) for x, y in zip(a, b))


def shot_cards(c, f, frame):
    c.clear(GROUND)
    # --- the formal card slides in beside the friendly one, then leaves
    if frame < OUTRO + 24:
        come = st.arrive(f, COMPARE, COMPARE + 22)
        go = st.travel(f, OUTRO, OUTRO + 20)
        dx = -940 * (1 - come) - 980 * go
        card(c, LEFT_BOX, FORMAL_LEFT, FORMAL_TONE, NAVY, LEFT_X, "client", f, dx=dx)

    morph = st.travel(f, SEND + 2, SEND + 28)
    end = st.travel(f, 990, LOCK)
    press = math.exp(-((f - SEND) / 3.5) ** 2)

    if frame < SEND + 2:
        card(c, RIGHT_BOX, FRIEND_TOK, FRIEND_TONE, CORAL, OUT_X, "friend", f, send=True, press=press)
    else:
        # card -> sent bubble -> mark
        box = lerp_box(RIGHT_BOX, BUB_BOX, morph)
        radius = st.mix(30, 34, morph)
        fill = blend(CARD, CORAL, ph(f, SEND + 4, SEND + 22))
        if frame >= 990:
            box = lerp_box(BUB_BOX, MARK_BOX, end)
            radius = st.mix(34, MARK_H * 0.30, end)
            fill = CORAL
        sh = (1 - ph(f, 990, 1016))
        if sh > 0:
            shadow(c, box, radius, sh * (1 - 0.5 * morph))
        tail = ph(f, SEND + 10, SEND + 26)
        c.drawPath(bubble_path(box, radius, tail), paint(fill))
        knob = st.settle(f, LOCK - 6, LOCK + 10)
        if knob > 0:
            l, t, r, b = MARK_BOX
            cx, cy, hh = (l + r) / 2, (t + b) / 2, b - t
            c.drawCircle(cx + hh * 0.20, cy, hh * 0.21 * knob, paint(CARD))
            c.drawCircle(cx - hh * 0.27, cy, hh * 0.075 * knob, paint(CARD, 0.6))
        # header, button and marks fade as the card becomes a message
        ui = 1 - ph(f, SEND + 2, SEND + 12)
        if ui > 0:
            card_header(c, RIGHT_BOX, OUT_X, "friend", ui)
            send_button(c, SEND_BOX, ui, press)
            draw_plan(c, FRIEND_TOK, PLAN_DE, TEXT_SIZE, PLAN_AT[-1] + 20, ui)
            draw_marks(c, FRIEND_TOK, FRIEND_TONE, CORAL, ui)
        # the text rides inside
        txt_a = 1 - ph(f, 986, 998)
        if txt_a > 0:
            s = st.mix(1, BUB_SCALE, morph)
            tx = st.mix(F_INK[0], BUB_BOX[0] + BUB_PAD[0], morph)
            ty = st.mix(F_INK[1], BUB_BOX[1] + BUB_PAD[1], morph)
            col = blend(INK, CARD, ph(f, SEND + 6, SEND + 22))
            c.save()
            c.translate(tx, ty)
            c.scale(s, s)
            c.translate(-F_INK[0], -F_INK[1])
            draw_static(c, FRIEND_TOK, col, txt_a)
            c.restore()

    # --- reply
    if REPLY_AT <= frame < 1004:
        pop = st.settle(f, REPLY_AT, REPLY_AT + 16)
        leave = st.travel(f, 984, 1002)
        a = min(1.0, ph(f, REPLY_AT, REPLY_AT + 5)) * (1 - leave)
        l, t, r, b = REPLY_BOX
        c.save()
        c.translate(l, b)
        s = 0.7 + 0.3 * pop
        c.scale(s, s)
        c.translate(-l, -b + 30 * leave)
        draw_run(c, run(MED, "Jonas", 19, l + 6, t - 14), GRAY, a)
        rrect(c, REPLY_BOX, 34, paint(REPLY, a))
        draw_run(c, REPLY_RUN, INK, a, dx=l + 32, dy=(t + b) / 2 + 13)
        c.restore()
        g = st.arrive(f, REPLY_AT + 24, REPLY_AT + 36) * (1 - leave)
        draw_run(c, GLOSS, GRAY, g, dy=6 * (1 - g))

    # --- sign-off
    if frame >= LOCK:
        w = st.arrive(f, LOCK + 2, LOCK + 22)
        draw_run(c, WORD, INK, w, dx=WORD_X - 26 * (1 - w), dy=470 + 42, blur=5 * (1 - w))
        tg = st.arrive(f, LOCK + 16, LOCK + 34)
        draw_run(c, TAGLINE, GRAY, tg, dy=12 * (1 - tg))
        cr = st.arrive(f, LOCK + 28, LOCK + 46)
        draw_run(c, CREDIT, GRAY, cr)

    # --- pointer for Send
    if OUTRO <= frame < SEND + 14:
        keys = [(OUTRO, 1640, 1130), (SEND - 7, 1503, 856), (SEND + 20, 1503, 856)]
        x, y = pointer_path(f, keys)
        pointer(c, x, y, press, 1 - ph(f, SEND + 4, SEND + 12))


# ---------------------------------------------------------------- captions


CAP = [(kt.title(MED, s, size=58, center=(0.5, 146 / 1080)), a, b) for s, a, b in CAPTIONS]


def captions(c, f, frame):
    for placed, a, b in CAP:
        if not a <= frame <= b + 1:
            continue
        u = st.arrive(f, a, a + 11)
        out = ph(f, b - 8, b)
        draw_run(c, placed, INK, u * (1 - out), dy=14 * (1 - u))


# ---------------------------------------------------------------- scene

_surface = sk.Surface(W, H)


def draw(f, frame):
    c = _surface.getCanvas()
    if frame < COMPARE:
        shot_main(c, f, frame)
    else:
        shot_cards(c, f, frame)
    captions(c, f, frame)
    return _surface


def scene(t, frame):
    s = draw(t * FPS, frame)
    img = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
    return np.ascontiguousarray(img[:, :, :3])


FAST = [(ZOOM_IN[0], ZOOM_IN[1] + 1), (SWAP - 13, SWAP + 2), (ZOOM_OUT[0], ZOOM_OUT[1]),
        (COMPARE, COMPARE + 20), (OUTRO, OUTRO + 22), (SEND, SEND + 28), (990, LOCK + 1)]


def samples(t):
    f = t * FPS
    return 4 if any(a <= f < b for a, b in FAST) else 1


def check_layout():
    safe = (W * 0.08, H * 0.08, W * 0.92, H * 0.92)
    for toks, box in ((FORMAL_TOK, CARD_BOX), (FRIEND_TOK, CARD_BOX), (FORMAL_LEFT, LEFT_BOX)):
        right = max(t.right for l in toks for t in l)
        assert right < box[2] - 36, (right, box)
    assert max(t.right for l in SOURCE_TOK for t in l) < 920
    hero_w = (L2_INK[2] - L2_INK[0]) * ZOOM
    assert hero_w < safe[2] - safe[0], hero_w
    assert BUB_BOX[0] > 520 and REPLY_BOX[3] < 960, (BUB_BOX, REPLY_BOX)
    return {"hero_width": round(hero_w), "zoom": round(ZOOM, 3), "bubble": [round(v) for v in BUB_BOX],
            "lock_left": round(LOCK_L), "beats": B, "swap": SWAP}


if __name__ == "__main__":
    print(check_layout())
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "still":
        i = int(sys.argv[2])
        out = Path(sys.argv[3])
        out.parent.mkdir(parents=True, exist_ok=True)
        img = st.expose(scene, i, FPS, samples, cut=i in (COMPARE,))
        s = sk.Image.fromarray(np.dstack([img, np.full(img.shape[:2], 255, np.uint8)]),
                               colorType=sk.ColorType.kRGBA_8888_ColorType)
        s.save(str(out), sk.kPNG)
    elif cmd == "proof":
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        st.render(scene, out, SECONDS, start=a, stop=b, samples=samples, cuts=[COMPARE], crf=18)
    elif cmd == "picture":
        st.render(scene, sys.argv[2], SECONDS, fps=FPS, samples=samples, cuts=[COMPARE], threads=4,
                  crf=16, cache=str(HERE / "work" / "parts"), chunk=240,
                  inputs=[__file__, REG, MED, SEMI], revision="take 1")
    else:
        print(__doc__)
