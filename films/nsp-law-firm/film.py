"""NSP Law Firm · 30 s vertical brand film, 1080×1920 at 60 fps, Bahasa Indonesia.

All copy comes from lawfirmnsp.com/id. The logo and portrait are the firm's own files (assets/).
One motif carries the film: the diagonal stroke of the N in the NSP mark.

    python film.py still 300 work/still.png
    python film.py proof 200 460 work/proof.mp4
    python film.py picture out/picture.mp4
"""

import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import skia as sk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cinetic-studio" / "scripts"))
import lettering as lt  # noqa: E402
import stage as st  # noqa: E402

W, H, FPS, SECONDS = 1080, 1920, 60, 30
F400 = str(HERE / "fonts" / "Montserrat-400.ttf")
F500 = str(HERE / "fonts" / "Montserrat-500.ttf")
F600 = str(HERE / "fonts" / "Montserrat-600.ttf")

GROUND = 0xFF0F0E10
PANEL = 0xFF17141A
RED = 0xFFE92A38
GOLD = 0xFFC9A05A
GOLD_DEEP = 0xFFB88A3C
WHITE = 0xFFF4EFE8
GRAY = 0xFFA8A29D
MAROON = 0xFF3A0A10
DIM = 0xFF6F6A68

K = 0.74          # the N's diagonal: x moves 0.74 px per px of y (about 36.5° from vertical)

# ---------------------------------------------------------------- beat grid
# "Time and Space" runs at 130.05 BPM. The drive begins on film beat 0 (frame 231).
# At beat 16 the music cuts to the last 8 bars, whose final downbeat is beat 48 (frame 1560).
BEAT = 60 / 130.05 * FPS


def J(j):
    return round(231 + BEAT * j)


DRIVE, MUSIC_CUT, LOCK = J(0), J(16), J(48)
SERVICE_AT = [J(16 + 4 * k) for k in range(5)]        # 674, 785, 895, 1006, 1117
FOUNDER, CTA = J(36), J(40)                            # 1228, 1338

# ---------------------------------------------------------------- copy (from lawfirmnsp.com/id)
OPEN_1 = ["Tantangan hukum?"]
OPEN_2 = ["Hadapi dengan", "percaya diri."]
FIRM = "NIKODEMUS SILABAN & PARTNERS"
TAGLINE = ["Solusi Hukum Terbaik", "untuk Masa Depan Anda"]
TRUST = ["Mitra hukum yang", "dapat diandalkan"]
FOR_WHOM = ["individu", "perusahaan", "organisasi"]
REACH = ["di seluruh Indonesia", "dan internasional"]
SERVICES = [
    (["Hukum Korporasi", "dan Bisnis"], ["Pembentukan perusahaan", "M&A (Merger dan Akuisisi)"]),
    (["Kepailitan dan", "Restrukturisasi"], ["Proses Kepailitan & PKPU", "Strategi restrukturisasi keuangan"]),
    (["Hukum Perdata"], ["Penyelesaian sengketa kontrak", "Mediasi & Arbitrase"]),
    (["Hukum Pidana"], ["Pembelaan dalam kasus pidana", "Investigasi & pendampingan hukum"]),
    (["Konsultasi Hukum"], ["Legal Due Diligence", "Legal Opini"]),
]
FOUNDER_NAME = "Nikodemus Silaban"
FOUNDER_ROLE = "Managing Partner & Founder"
MEMBERS = "PERADI  \u00b7  AKPI  \u00b7  INSOL International"
CTA_LINES = ["Konsultasi awal", "tanpa biaya."]
CTA_ASK = "Hubungi kami hari ini"
PHONE = "0811 9581 666"
EMAIL = "contact@lawfirmnsp.com"
ADDRESS = ["Ice Business Park BSD, A-10", "Pagedangan, Tangerang, Banten"]
WEB = "lawfirmnsp.com"
CREDIT = "Musik: \u201cTime and Space\u201d oleh Scott Buckley (CC BY 4.0)"


# ---------------------------------------------------------------- basic drawing


def argb(c, a=1.0):
    a = max(0.0, min(1.0, a))
    return (round(((c >> 24) & 255) * a) << 24) | (c & 0xFFFFFF)


def paint(c, a=1.0, blur=0.0):
    p = sk.Paint(AntiAlias=True, Color=argb(c, a))
    if blur > 0.25:
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, blur))
    return p


def gold_paint(a=1.0, box=(0, 0, W, H)):
    l, t, r, b = box
    p = sk.Paint(AntiAlias=True)
    p.setShader(sk.GradientShader.MakeLinear(
        [sk.Point(l, t), sk.Point(r, b)], [argb(GOLD_DEEP, a), argb(0xFFE0BC74, a), argb(GOLD, a)],
        [0.0, 0.55, 1.0]))
    return p


def ph(f, a, b):
    return st.phase(f, a, b)


def ease_out(x):
    return 1 - (1 - x) ** 3


@lru_cache(maxsize=None)
def line(face, text, size, cx, base, tracking=0.0):
    return lt.shape(face, text, tracking=tracking).place(size, cx, base, align=0.5)


def text(c, face, s, size, cx, base, color, a=1.0, dy=0.0, blur=0.0, tracking=0.0, shader=None):
    if a <= 0.003:
        return None
    run = line(face, s, size, cx, base, tracking)
    c.save()
    c.translate(0, dy)
    p = paint(color, a, blur)
    if shader is not None:
        p = shader
        if blur > 0.25:
            p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, blur))
    c.drawPath(run.path, p)
    c.restore()
    return run


def enter(f, at, dur=13, rise=26):
    """Arrival: alpha, a short rise and a focus pull."""
    u = st.arrive(f, at, at + dur)
    return u, rise * (1 - u), 6 * (1 - u)


def leave(f, at, dur=9):
    u = ph(f, at, at + dur)
    return 1 - u, -18 * ease_out(u)


def slash(c, x_top, y_top, y_bot, width, p):
    """The N's stroke: horizontal ends, sides at the logo's slope."""
    path = sk.Path()
    path.moveTo(x_top - width / 2, y_top)
    path.lineTo(x_top + width / 2, y_top)
    path.lineTo(x_top + width / 2 + K * (y_bot - y_top), y_bot)
    path.lineTo(x_top - width / 2 + K * (y_bot - y_top), y_bot)
    path.close()
    c.drawPath(path, p)
    return path


def slash_through(c, cx, cy, width, p, y0=-60, y1=H + 60):
    """A slash whose centre line passes through (cx, cy), spanning y0..y1."""
    return slash(c, cx - K * (cy - y0), y0, y1, width, p)


# ---------------------------------------------------------------- images


def load_rgba(path):
    im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
    return sk.Image.fromarray(np.ascontiguousarray(im), colorType=sk.ColorType.kRGBA_8888_ColorType,
                              alphaType=sk.AlphaType.kUnpremul_AlphaType)


LOGO = load_rgba(HERE / "assets" / "LOGO.png")
NIKO = load_rgba(HERE / "assets" / "NIKO-HEADER.webp")
SAMPLING = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear)
# The N's diagonal in logo pixels: centre x = 204 + 0.74 (y - 240), about 140 px wide, y 0..630.
N_TOP_X, N_WIDTH, N_Y0, N_Y1 = 204 - K * 240, 140, 0, 630


def logo_rect(cx, cy, width):
    s = width / LOGO.width()
    h = LOGO.height() * s
    return cx - width / 2, cy - h / 2, s


def draw_logo(c, cx, cy, width, a=1.0, scale=1.0):
    l, t, s = logo_rect(cx, cy, width)
    c.save()
    c.translate(cx, cy)
    c.scale(scale, scale)
    c.translate(-cx, -cy)
    p = sk.Paint(AntiAlias=True)
    p.setAlphaf(max(0.0, min(1.0, a)))
    c.drawImageRect(LOGO, sk.Rect.MakeXYWH(l, t, LOGO.width() * s, LOGO.height() * s), SAMPLING, p)
    c.restore()


def n_stroke(cx, cy, width):
    """Screen geometry of the logo's diagonal at this placement: x_top, y_top, y_bot, width."""
    l, t, s = logo_rect(cx, cy, width)
    return l + N_TOP_X * s, t + N_Y0 * s, t + N_Y1 * s, N_WIDTH * s


def collapse_into_mark(c, f, start, cx, cy, width, color=RED, wide=3400, clip=None):
    """A frame-filling slash narrows onto the N's diagonal, then retracts to its length.
    clip (left, top, right, bottom) keeps it out of copy that is already on screen."""
    xt, yt, yb, wn = n_stroke(cx, cy, width)
    u = st.travel(f, start, start + 17)
    v = st.travel(f, start + 3, start + 19)
    if v >= 1:
        return
    if clip is not None:
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(*clip), doAntiAlias=True)
    width_now = st.mix(wide, wn, u)
    # keep the centre line on the N's centre line throughout
    top = st.mix(-80, yt, v)
    bot = st.mix(H + 80, yb, v)
    x_top = xt + K * (top - yt)
    slash(c, x_top, top, bot, width_now, paint(color))
    if clip is not None:
        c.restore()


# ---------------------------------------------------------------- scene A: the open (0-231)


def scene_open(c, f):
    c.drawRect(sk.Rect.MakeWH(W, H), paint(GROUND))
    # two strokes are being drawn as the film begins
    # after they are drawn they keep travelling along their own direction, at different speeds
    g = st.arrive(f, -6, 46)
    m = 0.9 * f
    y0, y1 = 1150 + m, 1150 + m + 900 * g
    slash(c, 640 + K * m, y0, y1, 150, paint(RED))
    g2 = st.arrive(f, 6, 58)
    m2 = -0.8 * f
    slash(c, -60 + K * m2, -40 + m2, -40 + m2 + 760 * g2, 34, gold_paint())
    g3 = st.arrive(f, 16, 66)
    m3 = 1.5 * f
    slash(c, 720 + K * m3, 1340 + m3, 1340 + m3 + 640 * g3, 18, gold_paint())
    # words
    a, dy, b = enter(f, 22)
    o, ody = leave(f, 118)
    text(c, F500, OPEN_1[0], 74, W / 2, 935, WHITE, a * o, dy + ody, b)
    for k, s in enumerate(OPEN_2):
        a, dy, b = enter(f, 124 + 12 * k)
        o, ody = leave(f, 204)
        text(c, F500, s, 74, W / 2, 900 + 96 * k, WHITE, a * o, dy + ody, b)
    # the red stroke floods the frame on the riser
    flood = st.travel(f, 196, DRIVE)
    if flood > 0:
        width = st.mix(150, 3400, flood)
        m = 0.9 * f
        cx, cy = 640 + K * (250 + m) * (1 - flood), (1400 + m) * (1 - flood) + 960 * flood
        slash_through(c, cx + (W / 2 - cx) * flood, cy, width, paint(RED))


# ---------------------------------------------------------------- scene B: the mark (231-452)

LOGO_B = (W / 2, 800, 820)


def scene_mark(c, f):
    c.drawRect(sk.Rect.MakeWH(W, H), paint(GROUND))
    settle = st.settle(f, DRIVE, DRIVE + 30)
    draw_logo(c, *LOGO_B, scale=1.05 - 0.05 * settle)
    collapse_into_mark(c, f, DRIVE, *LOGO_B)
    a, dy, b = enter(f, DRIVE + 30, 16, 18)
    text(c, F500, FIRM, 30, W / 2, 1170, GOLD, a, dy, b, tracking=0.16,
         shader=gold_paint(a, (180, 1140, 900, 1180)))
    # gold rule
    r = st.arrive(f, DRIVE + 40, DRIVE + 62)
    if r > 0:
        c.drawRect(sk.Rect.MakeLTRB(W / 2 - 70 * r, 1222, W / 2 + 70 * r, 1225), gold_paint())
    for k, s in enumerate(TAGLINE):
        a, dy, b = enter(f, J(4) + round(BEAT / 2) * k)
        text(c, F500, s, 60, W / 2, 1330 + 82 * k, WHITE, a, dy, b)


# ---------------------------------------------------------------- scene C: who for (452-674)

SLOT_Y = 1035


def scene_trust(c, f):
    c.drawRect(sk.Rect.MakeWH(W, H), paint(GROUND))
    slash_through(c, 820 - (f - J(8)) * 0.35, 1100, 380, paint(MAROON))
    small = 0.38
    draw_logo(c, W / 2, 430, 820 * small, 0.9)
    for k, s in enumerate(TRUST):
        a, dy, b = enter(f, J(8) + 4 + 14 * k)
        text(c, F500, s, 68, W / 2, 780 + 92 * k, WHITE, a, dy, b)
    # "bagi" + a word in the N's slash. The slash changes width with each word.
    a, dy, b = enter(f, J(9) - 4)
    idx = 0 if f < J(10) else 1 if f < J(11) else 2
    widths = [line(F600, w, 62, 0, 0).advance for w in FOR_WHOM]
    prev = widths[max(0, idx - 1)]
    change = [J(9), J(10), J(11)][idx]
    grow = st.arrive(f, change, change + 9) if idx else st.arrive(f, J(9), J(9) + 12)
    wid = (st.mix(prev, widths[idx], grow) if idx else widths[0] * grow) + 64
    bagi = line(F500, "bagi", 62, 0, 0).advance
    gap = 26
    total = bagi + gap + wid + K * 82
    left = W / 2 - total / 2
    text(c, F500, "bagi", 62, left + bagi / 2, SLOT_Y, GRAY, a, dy, b)
    sx = left + bagi + gap + K * 82 / 2 + wid / 2
    top, bot = SLOT_Y - 60, SLOT_Y + 22
    if wid > 64 * 0.5:
        slash(c, sx - K * (SLOT_Y - 19 - top), top, bot, wid, paint(RED, a))
    # the word itself: previous word lifts out, the new one comes up from below the band
    c.save()
    clip = sk.Path()
    clip.addRect(sk.Rect.MakeLTRB(0, top, W, bot))
    c.clipPath(clip, doAntiAlias=True)
    for k, w in enumerate(FOR_WHOM):
        at = [J(9) + 4, J(10), J(11)][k]
        end = [J(10), J(11), 10 ** 6][k]
        u = st.arrive(f, at, at + 10)
        out = st.travel(f, end, end + 8)
        if u <= 0 or out >= 1:
            continue
        text(c, F600, w, 62, sx, SLOT_Y, WHITE, a, 60 * (1 - u) - 70 * out)
    c.restore()
    for k, s in enumerate(REACH):
        a, dy, b = enter(f, J(13) + 10 * k + 4)
        text(c, F400, s, 46, W / 2, 1200 + 66 * k, GRAY, a, dy, b)


# ---------------------------------------------------------------- scene D: services (674-1228)


def service_index(frame):
    k = 0
    for i, at in enumerate(SERVICE_AT):
        if frame >= at:
            k = i
    return k


def scene_service(c, f, k):
    c.drawRect(sk.Rect.MakeWH(W, H), paint(GROUND))
    at = SERVICE_AT[k]
    # kicker and counter
    # a deep maroon slash behind each service, shifting from card to card
    drift = (f - at) * 0.35
    slash_through(c, (300, 780, 360, 760, 420)[k] + drift, 1100, 420, paint(MAROON))
    text(c, F600, "LAYANAN KAMI", 30, W / 2, 640, GOLD, 1, tracking=0.22,
         shader=gold_paint(1, (360, 610, 720, 650)))
    count = line(F500, f"0{k + 1} / 05", 30, W / 2, 700, 0.08)
    c.drawPath(count.path, paint(GRAY))
    title, items = SERVICES[k]
    first = f >= at  # the first service enters on the wipe; later ones arrive behind it
    n = len(title)
    base0 = 900 if n == 2 else 950
    for i, s in enumerate(title):
        a, dy, b = enter(f, at - 6 + 6 * i, 14, 30) if first else (1, 0, 0)
        text(c, F500, s, 80, W / 2, base0 + 100 * i, WHITE, a, dy, b)
    # a short red slash under the title, drawn on arrival
    g = st.arrive(f, at + 4, at + 18)
    ybar = base0 + 100 * (n - 1) + 66
    slash(c, W / 2 - 40 - K * 0, ybar, ybar + 14, 80 * g + 0.01, paint(RED, g))
    for i, s in enumerate(items):
        a, dy, b = enter(f, at + 14 + round(BEAT / 2) * i, 12, 20)
        y = ybar + 130 + 82 * i
        run = text(c, F400, s, 44, W / 2 + 22, y, WHITE, a, dy, b)
        if run is not None:
            l = run.ink[0]
            slash(c, l - 38, y - 30 + dy, y - 2 + dy, 10, paint(RED, a))


# ---------------------------------------------------------------- scene E: founder (1228-1338)

PHOTO_W = 760


def scene_founder(c, f):
    c.drawRect(sk.Rect.MakeWH(W, H), paint(GROUND))
    s = PHOTO_W / NIKO.width()
    h = NIKO.height() * s
    rise = st.arrive(f, FOUNDER - 4, FOUNDER + 22)
    top = 1640 - h + 120 * (1 - rise)
    p = sk.Paint(AntiAlias=True)
    p.setAlphaf(min(1.0, rise * 1.4))
    c.drawImageRect(NIKO, sk.Rect.MakeXYWH(W / 2 - PHOTO_W / 2, top, PHOTO_W, h), SAMPLING, p)
    # fade the cut-off bottom edge into the ground
    shade = sk.Paint()
    shade.setShader(sk.GradientShader.MakeLinear(
        [sk.Point(0, 1500), sk.Point(0, 1650)], [argb(GROUND, 0), argb(GROUND, 1)]))
    c.drawRect(sk.Rect.MakeLTRB(0, 1500, W, H), shade)
    a, dy, b = enter(f, FOUNDER + 2, 12, 18)
    text(c, F600, "DIPIMPIN OLEH", 26, W / 2, 470, GOLD, a, dy, b, tracking=0.22,
         shader=gold_paint(a, (380, 440, 700, 480)))
    a, dy, b = enter(f, FOUNDER + 10)
    text(c, F500, FOUNDER_NAME, 64, W / 2, 560, WHITE, a, dy, b)
    a, dy, b = enter(f, FOUNDER + 20)
    text(c, F400, FOUNDER_ROLE, 36, W / 2, 620, GRAY, a, dy, b)
    a, dy, b = enter(f, FOUNDER + 34)
    text(c, F500, MEMBERS, 30, W / 2, 1712, GRAY, a, dy, b, tracking=0.04)


# ---------------------------------------------------------------- scene F: contact and lock (1338-1800)

FINAL_LOGO = (W / 2, 470, 560)


def scene_cta(c, f):
    c.drawRect(sk.Rect.MakeWH(W, H), paint(GROUND))
    slash_through(c, 260 + (f - CTA) * 0.35, 1200, 400, paint(MAROON))
    for k, s in enumerate(CTA_LINES):
        a, dy, b = enter(f, CTA - 4 + 10 * k)
        if k == 1:
            text(c, F600, s, 78, W / 2, 820 + 94 * k, GOLD, a, dy, b,
                 shader=gold_paint(a, (300, 840, 780, 930)))
        else:
            text(c, F500, s, 78, W / 2, 820 + 94 * k, WHITE, a, dy, b)
    a, dy, b = enter(f, J(41))
    text(c, F400, CTA_ASK, 38, W / 2, 1030, GRAY, a, dy, b)
    rows = [(PHONE, F600, 50, WHITE, 1170, J(42)), (EMAIL, F500, 40, WHITE, 1252, J(43)),
            (ADDRESS[0], F400, 32, GRAY, 1336, J(44)), (ADDRESS[1], F400, 32, GRAY, 1384, J(44) + 6)]
    for k, (s, face, size, col, y, at) in enumerate(rows):
        a, dy, b = enter(f, at, 12, 20)
        run = text(c, face, s, size, W / 2, y, col, a, dy, b)
        if run is not None and k < 3:   # a small red slash marks each contact route
            l = run.ink[0]
            slash(c, l - 40, y - 0.62 * size + dy, y - 2 + dy, 10, paint(RED, a))
    a, dy, b = enter(f, J(45), 12, 16)
    text(c, F600, WEB, 36, W / 2, 1490, GOLD, a, dy, b, tracking=0.06,
         shader=gold_paint(a, (380, 1460, 700, 1500)))
    # the mark returns on the last downbeat, out of a slash that fills the frame
    if f >= LOCK - 2:
        settle = st.settle(f, LOCK, LOCK + 30)
        draw_logo(c, *FINAL_LOGO, scale=1.06 - 0.06 * settle)
        collapse_into_mark(c, f, LOCK, *FINAL_LOGO, wide=1700, clip=(0, 0, W, 720))
    cr = st.arrive(f, LOCK + 34, LOCK + 52)
    text(c, F400, CREDIT, 20, W / 2, 1838, DIM, cr)


# ---------------------------------------------------------------- the edit

SCENES = [  # first frame, painter
    (0, scene_open),
    (DRIVE, scene_mark),
    (J(8), scene_trust),
    (MUSIC_CUT, lambda c, f: scene_service(c, f, service_index(round(f)))),
    (FOUNDER, scene_founder),
    (CTA, scene_cta),
]
# Wipes: (frame the slash finishes its pass, frames, direction, colour, width).
WIPES = [(J(8), 20, 1, RED, 300), (MUSIC_CUT, 20, -1, GOLD, 260)]
WIPES += [(at, 18, (-1, 1)[k % 2], RED, 220) for k, at in enumerate(SERVICE_AT[1:])]
WIPES += [(FOUNDER, 20, 1, RED, 300), (CTA, 20, -1, GOLD, 280)]


def painter_at(frame):
    p = SCENES[0][1]
    for at, fn in SCENES:
        if frame >= at:
            p = fn
    return p


def service_painter(k):
    return lambda c, f: scene_service(c, f, k)


def wipe(c, f, frame, end, dur, direction, color, width, old, new):
    """The slash crosses the frame. Ahead of it the old shot, behind it the new one."""
    u = st.travel(f, end - dur, end)
    span = K * H + width
    x = st.mix(-span, W + width, u) if direction > 0 else st.mix(W + width, -span, u)
    # x is the slash's top centre. Boundary half-planes follow its sides.
    new(c, f)
    edge = x - direction * width / 2       # trailing side: behind it the new shot shows
    poly = sk.Path()
    if direction > 0:
        poly.moveTo(edge, 0)
        poly.lineTo(W + 4000, 0)
        poly.lineTo(W + 4000, H)
        poly.lineTo(edge + K * H, H)
    else:
        poly.moveTo(edge, 0)
        poly.lineTo(-4000, 0)
        poly.lineTo(-4000, H)
        poly.lineTo(edge + K * H, H)
    poly.close()
    c.save()
    c.clipPath(poly, doAntiAlias=True)
    old(c, f)
    c.restore()
    p = gold_paint() if color == GOLD else paint(color)
    slash(c, x, -10, H + 10, width, p)


_surface = sk.Surface(W, H)


def draw(f, frame):
    c = _surface.getCanvas()
    for end, dur, direction, color, width in WIPES:
        if end - dur <= frame < end:
            if MUSIC_CUT < end <= SERVICE_AT[-1]:
                k = SERVICE_AT.index(end)
                old, new = service_painter(k - 1), service_painter(k)
            else:
                old, new = painter_at(end - dur - 1), painter_at(end)
            wipe(c, f, frame, end, dur, direction, color, width, old, new)
            return _surface
    painter_at(frame)(c, f)
    return _surface


def scene(t, frame):
    img = draw(t * FPS, frame).makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
    return np.ascontiguousarray(img[:, :, :3])


FAST = [(186, DRIVE + 30)] + [(e - d, e) for e, d, *_ in WIPES] + [(LOCK - 2, LOCK + 28)]


def samples(t):
    f = t * FPS
    return 4 if any(a <= f < b for a, b in FAST) else 1


def check_layout():
    safe = (W * 0.08, H * 0.05, W * 0.92, H * 0.97)
    lines = [(F500, s, 74) for s in OPEN_1 + OPEN_2] + [(F500, s, 60) for s in TAGLINE]
    lines += [(F500, s, 68) for s in TRUST] + [(F400, s, 46) for s in REACH]
    for title, items in SERVICES:
        lines += [(F500, s, 80) for s in title] + [(F400, s, 44) for s in items]
    lines += [(F500, FOUNDER_NAME, 64), (F400, FOUNDER_ROLE, 36), (F500, MEMBERS, 30),
              (F500, CTA_LINES[0], 78), (F600, CTA_LINES[1], 78), (F600, PHONE, 50),
              (F500, EMAIL, 40), (F400, ADDRESS[0], 32), (F400, ADDRESS[1], 32)]
    widest = 0
    for face, s, size in lines:
        run = line(face, s, size, W / 2, 1000)
        l, _, r, _ = run.ink
        widest = max(widest, r - l)
        assert safe[0] <= l and r <= safe[2], (s, l, r)
    return {"widest": round(widest), "beats": {j: J(j) for j in (0, 4, 8, 16, 36, 40, 44, 48)},
            "services": SERVICE_AT}


if __name__ == "__main__":
    print(check_layout())
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "still":
        i, out = int(sys.argv[2]), Path(sys.argv[3])
        out.parent.mkdir(parents=True, exist_ok=True)
        img = st.expose(scene, i, FPS, samples)
        cv2.imwrite(str(out), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    elif cmd == "proof":
        st.render(scene, sys.argv[4], SECONDS, W, H, start=int(sys.argv[2]), stop=int(sys.argv[3]),
                  samples=samples, crf=18)
    elif cmd == "picture":
        st.render(scene, sys.argv[2], SECONDS, W, H, fps=FPS, samples=samples, threads=4, crf=16,
                  cache=str(HERE / "work" / "parts"), chunk=240,
                  inputs=[__file__, F400, F500, F600, str(HERE / "assets" / "LOGO.png"),
                          str(HERE / "assets" / "NIKO-HEADER.webp")], revision="take 1")
    else:
        print(__doc__)
