"""Scene graph for the 60 s film. frame(f) -> uint8 RGB. Everything is a pure function of time."""
import sys
import numpy as np
import cv2 as cv
sys.path.insert(0, "/home/user/cinetic/skills/cinetic-studio/scripts")
from common import *
from swarm import *
import fx

# ---------------------------------------------------------------- timeline (seconds, 120 BPM: beat .5, bar 2)
T = dict(
    cut_dots=6.8,            # dot flame -> halftone cross
    seam=11.8,               # cross -> baptism
    bands=15.8,              # baptism -> hands
    panel=19.8,              # hands -> three columns
    crowd=26.6,              # columns -> crowd
    crowd_out=31.3,          # crowd -> dots
    pillars=32.0,
    rings=36.0,
    digits=45.6,
    n57=49.4,
    lockup=52.9,
    real_logo=55.0,
)
CY_TEXT = H * 0.80

_R = {}


def R():
    """Lazily built per-process resources."""
    if _R:
        return _R
    rng = np.random.default_rng(11)
    # --- text
    _R["L"] = dict(
        date=Line("22 Februari 2004", 74),
        jemaat=Line("jemaat berkumpul", 74),
        mezbah=Line("di satu mezbah baru", 74),
        lahir=Line("Lahir baru.", 76),
        baptis=Line("Baptis.", 76),
        care=Line("Carecell.", 76),
        grow=Line("Bertumbuh bersama.", 76),
        pribadi=Line("Pribadi dipulihkan.", 54),
        berkat=Line("Hidup diberkati.", 54),
        keluarga=Line("Keluarga bahagia.", 54),
        satu=Line("Satu per satu,", 74),
        ubah=Line("hidup diubahkan.", 74),
        tujuh=Line("Tujuh pilar kehidupan.", 74),
        komunitas=Line("Mengubah komunitas.", 74),
        kota=Line("Memengaruhi kota.", 74),
        bangsa=Line("Berdampak bagi bangsa.", 74),
        percaya=Line("orang percaya", 74),
        gereja=Line("gereja cabang", 74),
        tagline=Line("Hidup diubahkan.", 62),
        visit=Line("Ibadah setiap Minggu · BSD City, Tangerang Selatan", 28, "r", tracking=.01),
        url=Line("worldtransformationchurch.org", 26, "r", tracking=.02),
    )
    labels = [("Spiritual", "& Sosial"), ("Keluarga", ""), ("Bisnis", ""), ("Pendidikan", ""),
              ("Pemerintahan", "& Politik"), ("Seni &", "Hiburan"), ("Media", "")]
    _R["labels"] = [(Line(a, 31, "m"), Line(b, 31, "m") if b else None) for a, b in labels]
    # --- photos
    _R["P"] = dict(
        cross=Photo("cross", .62, .66, 1.12),
        baptism=Photo("baptism", .55, 1.05, 1.06),
        hands=Photo("hands", .55, 1.08, 1.05),
        leaf=Photo("leaf", .62, .98, 1.10),
        sculpture=Photo("sculpture", .55, .92, 1.08),
        arches=Photo("arches", .62, .72, 1.10),
        crowd=Photo("crowd", .55, 1.35, 1.05),
    )
    # --- swarm A: 300 people
    fm, fc = logo_mask("flame", 330, W / 2, H * .43)
    flame_p = sample_mask(fm, 300, 3)
    fcol = colors_at(flame_p, fc)
    dm = text_mask("300", 300, W / 2, H * .43)
    dig_p = sample_mask(dm, 300, 4)
    dcol = gradient_colors(dig_p, 560, 1360) * .0 + pal(np.clip((dig_p[:, 0] - 560) / 800, 0, 1) * .75)
    fm2, fc2 = logo_mask("flame", 430, W / 2, H * .42)
    flame2 = sample_mask(fm2, 300, 5)
    fcol2 = colors_at(flame2, fc2)

    def key_sort(p, seed):
        return np.argsort(p[:, 0] * .8 + p[:, 1] * .35 + np.random.default_rng(seed).normal(0, 18, len(p)))

    n = 300
    scat = np.stack([rng.uniform(-80, W + 80, n), rng.uniform(H * .08, H * 1.12, n)], -1).astype(np.float32)
    scol = np.stack([pal(rng.uniform(0, .8, n)) for _ in [0]])[0]
    # first gather target ordering: sorted by x both sides
    so = np.argsort(scat[:, 0])
    scat, scol = scat[so], scol[so]
    s1 = flame_p[key_sort(flame_p, 1)]; c1 = fcol[key_sort(flame_p, 1)]
    SA = Swarm(scat, scol, seed=5, appear=rng.uniform(-.45, .3, n))
    SA.add(Station(0.0, 1.25, s1, c1, delay=rng.uniform(0, .5, n), bend=.35))
    s2 = dig_p[key_sort(dig_p, 2)]; c2 = dcol[key_sort(dig_p, 2)]
    SA.add(Station(2.0, .85, s2, c2, delay=rng.uniform(0, .4, n), bend=.30))
    s3 = flame2[key_sort(flame2, 3)]; c3 = fcol2[key_sort(flame2, 3)]
    SA.add(Station(4.3, .95, s3, c3, delay=rng.uniform(0, .35, n), bend=.30))
    _R["SA"] = SA
    # --- swarm B: 15 000 people (pillars -> rings -> numerals -> the mark)
    _R["SB"] = build_swarm_b(rng, key_sort)
    return _R


def build_swarm_b(rng, key_sort):
    N = 15000
    # starting positions: inside the seven pillars
    pillar_cx = [W / 2 + (i - 3) * 235 for i in range(7)]
    pts, cols = [], []
    per = N // 7
    for i, cx in enumerate(pillar_cx):
        cnt = per + (N - per * 7 if i == 6 else 0)
        x = rng.uniform(cx - 75, cx + 75, cnt)
        y = rng.uniform(330, 880, cnt)
        pts.append(np.stack([x, y], -1)); cols.append(np.tile(pal(i / 6), (cnt, 1)))
    p0 = np.concatenate(pts).astype(np.float32)
    c0 = np.concatenate(cols).astype(np.float32)
    order = np.argsort(p0[:, 0] + rng.normal(0, 40, N))
    p0, c0 = p0[order], c0[order]
    # ring targets
    cx0, cy0 = W / 2, H * .46
    fm, fc = logo_mask("flame", 215, cx0, cy0)
    flame_p = sample_mask(fm, 1000, 7)
    flame_c = colors_at(flame_p, fc)
    radii = [170, 360, 560, 780, 1010]
    counts = [int(14000 * r / sum(radii)) for r in radii]
    counts[-1] += 14000 - sum(counts)
    tp, tc, tdel, tspin = [flame_p], [flame_c], [np.zeros(1000)], [np.zeros(1000)]
    ring_delay = [0.0, 2.25, 4.55, 6.1, 7.2]
    for k, (r, c) in enumerate(zip(radii, counts)):
        a = rng.uniform(0, 2 * np.pi, c)
        rr = r + rng.uniform(-15, 15, c)
        tp.append(np.stack([cx0 + rr * np.cos(a), cy0 + rr * np.sin(a)], -1))
        tc.append(pal(np.full(c, .08 + .28 * k)) * rng.uniform(.8, 1.0, (c, 1)))
        tdel.append(ring_delay[k] + rng.uniform(0, .45, c))
        tspin.append(np.full(c, (.16 if k % 2 == 0 else -.12) / (1 + .25 * k)))
    tp = np.concatenate(tp).astype(np.float32); tc = np.concatenate(tc).astype(np.float32)
    tdel = np.concatenate(tdel).astype(np.float32); tspin = np.concatenate(tspin).astype(np.float32)
    # match sources to targets by x so columns drain sideways
    idx = np.argsort(tp[:, 0] + rng.normal(0, 30, N))
    tp, tc, tdel, tspin = tp[idx], tc[idx], tdel[idx], tspin[idx]
    appear = rng.uniform(0, .25, N)
    SB = Swarm(p0, c0, seed=9, appear=appear)
    SB.add(Station(T["rings"] - .1, 1.15, tp, tc, delay=tdel, bend=.28, spin=tspin, center=(cx0, cy0)))
    # numerals
    dm = text_mask("15.000+", 270, W / 2, H * .45)
    dp = sample_mask(dm, N, 21)
    dcol = pal(np.clip((dp[:, 0] - 330) / 1260, 0, 1) * .85)
    o = np.argsort(dp[:, 0] + rng.normal(0, 25, N))
    SB.add(Station(T["digits"], 1.05, dp[o], dcol[o], delay=rng.uniform(0, .75, N), bend=.22))
    m57 = text_mask("57", 380, W / 2, H * .45)
    p57 = sample_mask(m57, N, 22)
    c57 = pal(np.clip((p57[:, 0] - 700) / 520, 0, 1) * .8)
    o = np.argsort(p57[:, 0] + rng.normal(0, 25, N))
    SB.add(Station(T["n57"], .95, p57[o], c57[o], delay=rng.uniform(0, .6, N), bend=.22))
    lm, lc = logo_mask("lockup", 1150, W / 2, H * .42)
    lp = sample_mask(lm, N, 23)
    lcol = colors_at(lp, lc)
    o = np.argsort(lp[:, 0] + rng.normal(0, 25, N))
    SB.add(Station(T["lockup"], 1.2, lp[o], lcol[o], delay=rng.uniform(0, .8, N), bend=.3))
    return SB


# ---------------------------------------------------------------- helpers
def radial(cx, cy, sigma, color, amount):
    ys = (np.arange(H, dtype=np.float32) - cy)[:, None]
    xs = (np.arange(W, dtype=np.float32) - cx)[None, :]
    g = np.exp(-(xs * xs + ys * ys) / (2 * sigma * sigma))
    return g[..., None] * (np.asarray(color, np.float32) * amount)


def zoom_k(t):
    """Slow push on the numerals; resets while the dots are in flight."""
    a = .035 * float(sstep(46.9, 49.3, t)) * (1 - float(sstep(49.3, 50.0, t)))
    b = .035 * float(sstep(50.8, 52.9, t)) * (1 - float(sstep(52.9, 53.5, t)))
    return 1 + a + b


# light sweeps that pass through the numerals: (start, end, direction)
SWEEPS = [(47.2, 48.5, 1), (48.55, 49.3, -1), (50.8, 51.9, -1), (51.95, 52.8, 1)]


def swarm_plate(sw, t, radius, glow, bright=1.0, shutter=3, tw=.12, vis_from=None, sweep=False):
    pos, col, e = sw.state(t)
    if sweep:
        z = zoom_k(t)
        if z != 1:
            c = np.array([W / 2, H * .45], np.float32)
            pos = c + (pos - c) * z
    vis = np.clip((t - sw.appear) / .2, 0, 1) if vis_from is None else np.clip((t - vis_from - sw.appear) / .2, 0, 1)
    b = bright * vis * (1 - tw + tw * np.sin(sw.ph + t * sw.om * 3))
    if sweep:
        for t0, t1, d in SWEEPS:
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0)
                xc = (180 + 1560 * u) if d > 0 else (1740 - 1560 * u)
                b = b * (1 + 2.6 * np.exp(-((pos[:, 0] - xc) / 95.0) ** 2))
    samples = None
    if shutter > 1:
        p_prev, _, _ = sw.state(t - 1 / FPS * .5)
        if sweep and zoom_k(t) != 1:
            p_prev = c + (p_prev - c) * zoom_k(t - 1 / FPS * .5)
        samples = [(pos * (1 - a) + p_prev * a, 1.0 / shutter) for a in np.linspace(0, 1, shutter)]
    return splat(pos, col, b.astype(np.float32), radius, glow=glow, samples=samples)


def pulse(t, t0, decay=.25):
    return float(np.exp(-max(t - t0, 0) / decay)) if t >= t0 else 0.0


def halftone_c(t, t0, t1, c0=64):
    """Cell size for a resolution cut from c0 down to 1 over [t0, t1]."""
    u = float(np.clip((t - t0) / (t1 - t0), 0, 1))
    u = 1 - (1 - u) ** 2.2
    return max(1, int(round(c0 ** (1 - u))))


# ---------------------------------------------------------------- scene A: the first 300
def scene_a(t):
    r = R()
    img = blank()
    heat = .55 * float(sstep(1.2, 1.9, t)) + .35 * pulse(t, 2.0, .5) + .45 * float(sstep(4.2, 5.2, t)) + .4 * pulse(t, 4.35, .6)
    if t > 1.0:
        img += radial(W / 2, H * .43, 330 + 160 * float(sstep(4.2, 5.4, t)), (.55, .17, .06), heat * .55)
    rad = 3.5 + .5 * float(sstep(4.3, 5.2, t))
    img += swarm_plate(r["SA"], t, rad, 1.4 + 1.8 * pulse(t, 1.55, .3) + 2.0 * pulse(t, 2.05, .25) + 2.4 * pulse(t, 4.4, .45))
    img *= vignette(.5)
    img = flash(img, .30 * pulse(t, 1.62, .09))
    L = r["L"]
    L["date"].draw(img, t, .35, 1.85, cy=CY_TEXT)
    L["jemaat"].draw(img, t, 2.55, 4.15, cy=CY_TEXT)
    L["mezbah"].draw(img, t, 4.45, None, cy=CY_TEXT)
    return img


# ---------------------------------------------------------------- photo scenes
def cross_view(t):
    P = R()["P"]["cross"]
    u = float(ease_io((t - 6.8) / 3.3)) if t < 10.1 else 1
    if t < 10.0:
        v = P.view(.50 + .05 * u, .56, 1.10 + .10 * u)
    else:   # tight punch on the ribbon
        w = float(ease_out((t - 10.0) / 2.2))
        v = P.view(.60 - .02 * w, .70, 1.95 + .12 * w)
    return v


def photo_finish(img, text_scrim=True):
    img *= vignette(.5)
    if text_scrim:
        scrim(img, .55, .62)
    return img


def scene_cross(t):
    img = cross_view(t)
    photo_finish(img)
    c = halftone_c(t, T["cut_dots"], 7.9, 64)
    if c > 1:
        img = dotify(np.clip(img, 0, 1), c)
    img = flash(img, .35 * pulse(t, T["cut_dots"], .08))
    R()["L"]["lahir"].draw(img, t, 8.0, 11.7, cx=W * .70, cy=H * .62)
    return img


def scene_baptism(t):
    P = R()["P"]["baptism"]
    if t < 14.0:
        u = float(ease_io((t - 11.8) / 2.4))
        v = P.view(.42 + .1 * u, .52, 1.0 + .12 * u)
    else:
        w = float(ease_out((t - 14.0) / 2.0))
        v = P.view(.55 + .04 * w, .50, 1.75 + .12 * w)
    photo_finish(v)
    R()["L"]["baptis"].draw(v, t, 12.35, 15.65, cy=CY_TEXT)
    return v


def scene_hands(t):
    P = R()["P"]["hands"]
    if t < 18.0:
        u = float(ease_io((t - 15.8) / 2.2))
        v = P.view(.40 + .12 * u, .55, 1.0 + .1 * u)
    else:
        w = float(ease_out((t - 18.0) / 2.0))
        v = P.view(.45 + .05 * w, .52, 1.7 + .1 * w)
    photo_finish(v)
    L = R()["L"]
    L["care"].draw(v, t, 16.35, 17.95, cy=CY_TEXT)
    L["grow"].draw(v, t, 18.15, 19.65, cy=CY_TEXT)
    return v


# ---------------------------------------------------------------- scene C: three lives, one crowd
COLS = [("leaf", (.5, .78), 1.6, GOLD), ("sculpture", (.66, .52), 1.7, EMBER), ("arches", (.58, .55), 1.8, RED)]


def scene_panel(t):
    r = R()
    img = np.zeros((H, W, 3), np.float32)
    lit_t = [20.4, 22.0, 23.6]
    for i, (name, (cx, cy), z, accent) in enumerate(COLS):
        push = float(ease_out((t - lit_t[i]) / 1.7)) if t >= lit_t[i] else 0.0
        drift = (t - 20) * (.006 if i % 2 else -.006)
        v = r["P"][name].view(cx + drift, cy - (t - 20) * .004 - .05 * push, z * (1 + .22 * push) + (t - 20) * .012)
        col = v[:, 640:1280]
        active = float(sstep(lit_t[i] - .05, lit_t[i] + .2, t)) * (1 - float(sstep(lit_t[i] + 1.5, lit_t[i] + 1.8, t)) * (i < 2))
        lit = max(active, float(sstep(25.2, 25.5, t)))
        dim = .22 + .78 * lit
        # a wash of the column's own colour rises from the foot as it is named
        rise = float(ease_out((t - lit_t[i]) / .9)) if t >= lit_t[i] else 0.0
        ramp = np.clip((np.arange(H, dtype=np.float32) / H - (1 - .55 * rise)) / (.55 * rise + 1e-3), 0, 1)[:, None, None] ** 1.4
        wash = np.asarray(accent, np.float32) * .32 * ramp * lit
        img[:, 640 * i:640 * (i + 1)] = col * dim + wash
        grow = float(sstep(lit_t[i], lit_t[i] + .5, t))
        wcol = int(560 * grow)
        x0 = 640 * i + (640 - wcol) // 2
        img[H - 52:H - 44, x0:x0 + wcol] = np.asarray(accent, np.float32) * (.5 + .5 * dim)
    img[:, 638:642] = BG
    img[:, 1278:1282] = BG
    img *= vignette(.4)
    scrim(img, .5, .62)
    L = r["L"]
    L["pribadi"].draw(img, t, 20.55, 21.95, cx=320, cy=H * .83)
    L["berkat"].draw(img, t, 22.15, 23.55, cx=960, cy=H * .83)
    L["keluarga"].draw(img, t, 23.75, 25.15, cx=1600, cy=H * .83)
    return img


def scene_crowd(t):
    P = R()["P"]["crowd"]
    if t < 29.4:
        u = float(ease_io((t - 26.6) / 2.8))
        v = P.view(.35 + .12 * u, .5, 1.0 + .06 * u)
    else:
        w = float(ease_out((t - 29.4) / 2.0))
        v = P.view(.62 + .03 * w, .38, 1.9 + .1 * w)
    photo_finish(v)
    c = halftone_c(t, T["crowd"], 27.7, 80)
    if c > 1:
        v = dotify(np.clip(v, 0, 1), c)
    v = flash(v, .35 * pulse(t, T["crowd"], .08))
    L = R()["L"]
    L["satu"].draw(v, t, 26.95, 28.55, cy=CY_TEXT)
    L["ubah"].draw(v, t, 28.7, None, cy=CY_TEXT)
    return v


def crowd_to_dots(t):
    """The picture turns back into lit points and drains away."""
    v = scene_crowd(min(t, T["crowd_out"]))
    u = float(np.clip((t - T["crowd_out"]) / .7, 0, 1))
    c = int(round(1 + 70 * u ** .8))
    out = dotify(np.clip(v, 0, 1), c) if c > 1 else v
    out *= 1 - .75 * float(sstep(T["crowd_out"] + .2, 32.0, t))
    return out


# ---------------------------------------------------------------- scene D: seven pillars, then rings
PCX = [W / 2 + (i - 3) * 235 for i in range(7)]
PW, PBASE, PTOP = 150, 880, 250


def pillar_plate(t):
    r = R()
    img = blank()
    img += radial(W / 2, H * .55, 760, (.30, .11, .05), .42)
    fade = 1 - float(sstep(35.35, 35.9, t))
    for i, cx in enumerate(PCX):
        t0 = T["pillars"] + .07 * i
        e = float(ease_expo((t - t0) / .75))
        if e <= 0:
            continue
        top = PBASE - (PBASE - PTOP) * e
        x0, x1 = int(cx - PW / 2) - 40, int(cx + PW / 2) + 40
        y0, y1 = max(int(top) - 40, 0), PBASE + 40
        ys = np.arange(y0, y1, dtype=np.float32)[:, None]
        xs = np.arange(x0, x1, dtype=np.float32)[None, :]
        rad = PW / 2
        dx = xs - cx
        arch = rad - np.sqrt(np.maximum(rad * rad - dx * dx, 0))
        inside = (np.abs(dx) <= rad) & (ys >= top + arch) & (ys <= PBASE)
        m = np.clip(((rad - np.abs(dx)) + .5), 0, 1) * np.clip(ys - (top + arch) + .5, 0, 1) * np.clip(PBASE - ys + .5, 0, 1)
        m = m * inside
        lit_t = 33.0 + .25 * i
        lit = float(ease_out((t - lit_t) / .6))
        height = PBASE - top
        frac = np.clip((PBASE - ys) / max(height, 1), 0, 1)          # 0 base .. 1 top
        base_col = np.asarray(pal(i / 6), np.float32)
        glass = np.asarray([.085, .06, .055], np.float32) + .05 * frac[..., None]
        filled = np.clip((lit * 1.15 - (1 - frac) * .0 - frac * .15) , 0, 1)
        fire = base_col * (.55 + .45 * (1 - frac))[..., None] * (1 - .25 * frac[..., None])
        edge = np.clip(1 - np.abs(np.abs(dx) - rad + 3) / 3, 0, 1)
        body = glass * (1 - filled[..., None]) + fire * filled[..., None]
        body = body + edge[..., None] * (.10 + .55 * lit) * base_col
        reg = img[y0:y1, x0:x1]
        mm = (m * fade)[..., None]
        reg[:] = reg * (1 - mm) + body * mm
        # bloom from lit pillars
        if lit > .02:
            glow = (m * lit * fade)[..., None] * base_col
            reg += big_blur(glow.astype(np.float32), 28) * .75
        # label
        a, b = r["labels"][i]
        ly = 948
        la = float(sstep(lit_t, lit_t + .3, t)) * fade
        if la > .02:
            col = (.55 + .45 * lit) * CREAM
            a.draw(img, t, lit_t + .02, None, cx=cx, cy=ly - (14 if b else 0), color=col * la + (1 - la) * BG, shadow=0)
            if b:
                b.draw(img, t, lit_t + .08, None, cx=cx, cy=ly + 20, color=col * la + (1 - la) * BG, shadow=0)
    img *= vignette(.45)
    r["L"]["tujuh"].draw(img, t, 32.35, 35.35, cy=128, shadow=0)
    return img


def scene_dots(t):
    """From 35.9 s to the end: one swarm of 15 000 points, rings -> numerals -> the mark."""
    r = R()
    img = blank()
    img += radial(W / 2, H * .46, 780, (.30, .11, .05), .40 * float(sstep(35.4, 36.6, t)))
    bloom = (1.6 * pulse(t, 36.95, .5) + .8 * pulse(t, 39.55, .5) + .8 * pulse(t, 41.95, .5)
             + 1.0 * pulse(t, T["digits"] + .9, .4) + .8 * pulse(t, T["n57"] + .8, .4))
    plate = swarm_plate(r["SB"], t, 1.15, .55 + .5 * bloom, bright=.92, shutter=3, tw=.18, sweep=True)
    k = float(sstep(T["real_logo"] - .35, T["real_logo"] + .35, t))
    img += plate * (1 - k)
    if k > 0:
        lg = lockup_plate()
        img = img * (1 - lg[..., 3:4] * k) + lg[..., :3] * lg[..., 3:4] * k
        img = flash(img, .22 * pulse(t, T["real_logo"], .12))
    img *= vignette(.5)
    if t < T["digits"] + 1.5:
        scrim(img, .72, .45)
    L = r["L"]
    L["komunitas"].draw(img, t, 36.95, 39.35, cy=H * .9)
    L["kota"].draw(img, t, 39.55, 41.95, cy=H * .9)
    L["bangsa"].draw(img, t, 42.15, 45.35, cy=H * .9)
    L["percaya"].draw(img, t, T["digits"] + 1.65, T["n57"] - .05, cy=H * .8)
    L["gereja"].draw(img, t, T["n57"] + 1.35, T["lockup"] - .1, cy=H * .8)
    L["tagline"].draw(img, t, 56.0, None, cy=H * .67, shadow=0)
    L["visit"].draw(img, t, 57.1, None, cy=H * .845, color=CREAM * .82, shadow=0, stag=.04)
    L["url"].draw(img, t, 57.45, None, cy=H * .895, color=CREAM * .55, shadow=0, stag=.04)
    return img


def scene_d(t):
    if t < 35.4:
        return pillar_plate(t)
    if t < 35.9:   # pillars and dots overlap while the glass empties
        base = pillar_plate(t)
        dots = swarm_plate(R()["SB"], t, 1.15, .5, bright=.9, vis_from=35.3)
        return np.clip(base + dots * float(sstep(35.35, 35.9, t)), 0, 2)
    return scene_dots(t)


_lock = {}


def lockup_plate():
    if "lg" not in _lock:
        im = logo("lockup")
        ys, xs = np.nonzero(im[..., 3] > .05)
        im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        s = 1150 / im.shape[1]
        im = cv.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv.INTER_AREA)
        # un-premultiply-safe straight alpha placement
        canvas = np.zeros((H, W, 4), np.float32)
        h, w = im.shape[:2]
        x0, y0 = int(W / 2 - w / 2), int(H * .42 - h / 2)
        canvas[y0:y0 + h, x0:x0 + w] = im
        _lock["lg"] = canvas
    return _lock["lg"]


# ---------------------------------------------------------------- the whole film
def compose(t):
    if t < T["cut_dots"]:
        return scene_a(t)
    if t < T["seam"]:
        return scene_cross(t)
    if t < 12.3:   # seam opens: cross -> baptism
        a = to_u8(scene_cross(min(t, 11.99)))
        b = to_u8(scene_baptism(t))
        k = (t - T["seam"]) / .5
        return fx.split(a, b, float(np.clip(k, 0, 1)), axis="x", pivot=.5, bend=.2, roll=.3).astype(np.float32) / 255
    if t < T["bands"]:
        return scene_baptism(t)
    if t < 16.3:   # columns slide: baptism -> hands
        a = to_u8(scene_baptism(min(t, 15.99)))
        b = to_u8(scene_hands(t))
        k = (t - T["bands"]) / .5
        return fx.bands(a, b, float(np.clip(k, 0, 1)), cuts=[480, 960, 1440], order=[.3, 0, .6, .15], lag=.45,
                        blur=22, direction=1, axis="y").astype(np.float32) / 255
    if t < T["panel"]:
        return scene_hands(t)
    if t < 20.4:
        a = to_u8(scene_hands(min(t, 19.99)))
        b = to_u8(scene_panel(t))
        k = (t - T["panel"]) / .6
        return fx.bands(a, b, float(np.clip(k, 0, 1)), cuts=[640, 1280], order=[.2, 0, .45], lag=.5,
                        blur=26, direction=-1, axis="y").astype(np.float32) / 255
    if t < T["crowd"]:
        return scene_panel(t)
    if t < T["crowd_out"]:
        return scene_crowd(t)
    if t < T["pillars"]:
        return crowd_to_dots(t)
    return scene_d(t)


def frame(f):
    t = f / FPS
    img = compose(t).copy()
    img = grain(img, f if t < 58.5 else 3500, .008)
    # fade in from black over the first 6 frames
    if t < 0.1:
        img *= float(sstep(0, .1, t)) * .15 + .85
    return to_u8(img)
