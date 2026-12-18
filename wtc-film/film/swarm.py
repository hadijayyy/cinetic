"""A swarm of lit points: every point stands for a person.
Targets are sampled from real shapes: the church mark, numerals, pillars, rings."""
import numpy as np
import cv2 as cv
import os
from PIL import Image, ImageDraw, ImageFont
from common import *

PALETTE = np.stack([GOLD, AMBER, EMBER, RED])


def pal(u):
    """u in [0,1] -> colour along gold-amber-ember-red"""
    u = np.clip(np.asarray(u, np.float32), 0, 1) * 3
    i = np.minimum(u.astype(int), 2)
    f = (u - i)[..., None]
    return PALETTE[i] * (1 - f) + PALETTE[i + 1] * f


# -------------------------------------------------------------- target sets
def sample_mask(mask, n, seed=0):
    """About n well-spaced points inside a boolean mask (hex lattice, trimmed exactly)."""
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(mask)
    area = len(xs)
    s = np.sqrt(area / n * 2 / np.sqrt(3))
    best = None
    for _ in range(14):
        ox, oy = rng.uniform(0, s, 2)
        gy = np.arange(oy, mask.shape[0], s * np.sqrt(3) / 2)
        pts = []
        for j, y in enumerate(gy):
            gx = np.arange(ox + (s / 2 if j % 2 else 0), mask.shape[1], s)
            pts.append(np.stack([gx, np.full_like(gx, y)], -1))
        p = np.concatenate(pts)
        ix = np.clip(p[:, 0].astype(int), 0, mask.shape[1] - 1)
        iy = np.clip(p[:, 1].astype(int), 0, mask.shape[0] - 1)
        p = p[mask[iy, ix]]
        best = p
        if len(p) >= n:
            break
        s *= .93
    p = best
    if len(p) > n:
        p = p[rng.permutation(len(p))[:n]]
    elif len(p) < n:
        k = rng.integers(0, area, n - len(p))
        p = np.concatenate([p, np.stack([xs[k], ys[k]], -1) + rng.uniform(-.5, .5, (n - len(p), 2))])
    p = p + rng.normal(0, s * .06, p.shape)
    return p.astype(np.float32)


def text_mask(txt, height, cx, cy, weight="b"):
    """Mask of centred numerals whose cap height is `height`."""
    size = int(height * 1.38)
    font = ImageFont.truetype(FONTS[weight], size)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    bb = d.textbbox((0, 0), txt, font=font)
    d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), txt, font=font, fill=255)
    return np.asarray(im) > 127


_logo = {}


def logo(name):
    if name not in _logo:
        _logo[name] = np.asarray(Image.open(os.path.join(ASSET, name + ".png")).convert("RGBA"), np.float32) / 255.0
    return _logo[name]


def logo_mask(name, width, cx, cy):
    """Mask and per-pixel colour of a logo scaled to `width`, centred at (cx, cy)."""
    im = logo(name)
    ys, xs = np.nonzero(im[..., 3] > .05)
    im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    s = width / im.shape[1]
    im = cv.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv.INTER_AREA)
    canvas = np.zeros((H, W, 4), np.float32)
    h, w = im.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    canvas[y0:y0 + h, x0:x0 + w] = im
    return canvas[..., 3] > .45, canvas[..., :3]


def colors_at(pts, colmap):
    ix = np.clip(pts[:, 0].astype(int), 0, W - 1)
    iy = np.clip(pts[:, 1].astype(int), 0, H - 1)
    return colmap[iy, ix].astype(np.float32)


def gradient_colors(pts, x0, x1):
    return pal((pts[:, 0] - x0) / (x1 - x0))


# -------------------------------------------------------------- the swarm
class Station:
    def __init__(self, t0, dur, pos, col, delay=None, bend=0.25, spin=None, center=(W / 2, H / 2)):
        self.t0, self.dur, self.pos, self.col = t0, dur, pos.astype(np.float32), col.astype(np.float32)
        self.delay = np.zeros(len(pos), np.float32) if delay is None else delay.astype(np.float32)
        self.bend, self.spin, self.center = bend, spin, np.asarray(center, np.float32)
        self.end = float(t0 + self.delay.max() + dur)


class Swarm:
    def __init__(self, pos0, col0, seed=1, appear=None):
        n = len(pos0)
        rng = np.random.default_rng(seed)
        self.n = n
        self.pos0, self.col0 = pos0.astype(np.float32), col0.astype(np.float32)
        self.k = rng.uniform(-1, 1, n).astype(np.float32)
        self.ph = rng.uniform(0, 6.28, n).astype(np.float32)
        self.om = rng.uniform(.8, 2.4, n).astype(np.float32)
        self.appear = np.zeros(n, np.float32) if appear is None else appear.astype(np.float32)
        self.stations = []

    def add(self, st):
        self.stations.append(st)
        return st

    def _hold(self, st, t_ref, pos):
        """Position of a completed station at time t_ref (applies idle spin)."""
        if st.spin is None:
            return pos
        arrive = st.t0 + st.delay + st.dur
        ang = st.spin * np.maximum(t_ref - arrive, 0)
        c, s = np.cos(ang), np.sin(ang)
        d = pos - st.center
        return np.stack([st.center[0] + d[:, 0] * c - d[:, 1] * s, st.center[1] + d[:, 0] * s + d[:, 1] * c], -1)

    def state(self, t):
        """Positions, colours and progress (0..1) of every point at time t."""
        pos, col = self.pos0, self.col0
        prev = None
        for st in self.stations:
            if t <= st.t0:
                break
            start = pos if prev is None else self._hold(prev, st.t0 + st.delay, pos)
            e = np.clip((t - st.t0 - st.delay) / st.dur, 0, 1)
            if t >= st.end:
                pos, col, prev = st.pos, st.col, st
                continue
            ee = (e * e * (3 - 2 * e) * .55 + (1 - (1 - e) ** 3) * .45)[:, None]
            d = st.pos - start
            dist = np.linalg.norm(d, axis=1, keepdims=True) + 1e-3
            perp = np.concatenate([-d[:, 1:2], d[:, 0:1]], 1) / dist
            off = perp * np.sin(np.pi * e)[:, None] * (st.bend * dist * (self.k[:, None] * .6 + .25))
            return start + d * ee + off, col * (1 - ee) + st.col * ee, e
        if prev is not None:
            return self._hold(prev, t, pos), col, np.ones(self.n, np.float32)
        return pos, col, np.ones(self.n, np.float32)


def pos_col(col, st, ee):
    return col * (1 - ee) + st.col * ee


# -------------------------------------------------------------- rendering
def splat(pos, col, bright, radius, glow=0.0, glow_sigma=None, samples=None):
    """Additive soft discs. pos (n,2), col (n,3), bright (n,). Returns float RGB plate."""
    seq = samples if samples is not None else [(pos, 1.0)]
    idxs, wts, cols = [], [], []
    for p, wgt in seq:
        x, y = p[:, 0], p[:, 1]
        ok = (x > 1) & (x < W - 2) & (y > 1) & (y < H - 2) & (bright > .002)
        if not ok.any():
            continue
        x, y, c, b = x[ok], y[ok], col[ok], bright[ok] * wgt
        x0, y0 = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        fx, fy = x - x0, y - y0
        for dx, dy, w_ in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)),
                           (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            idxs.append((y0 + dy) * W + (x0 + dx))
            wts.append(w_ * b)
            cols.append(c)
    acc = np.zeros((H * W, 3), np.float32)
    if idxs:
        idx, ww, cc = np.concatenate(idxs), np.concatenate(wts), np.concatenate(cols)
        for ch in range(3):
            acc[:, ch] = np.bincount(idx, weights=cc[:, ch] * ww, minlength=H * W)
    acc = acc.reshape(H, W, 3)
    norm = 2 * np.pi * radius ** 2
    core = blur(acc, radius) * norm
    out = 1 - np.exp(-1.35 * core)
    if glow > 0:
        gs = glow_sigma or radius * 7
        out += big_blur(acc, gs) * norm * glow
    return out
