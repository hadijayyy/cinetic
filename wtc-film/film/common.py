"""Shared helpers for the World Transformation Church vision film.
All plates are float32 RGB in [0,1], shape (H, W, 3)."""
import math, os
import numpy as np
import cv2 as cv
from PIL import Image, ImageDraw, ImageFont

cv.setNumThreads(1)
W, H, FPS = 1920, 1080, 60
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET = os.path.join(ROOT, "assets")
FONTS = {
    "r": "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
    "m": "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
    "s": "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
    "b": "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
}
# brand palette sampled from the church mark
GOLD = np.array([1.00, 0.80, 0.26], np.float32)
AMBER = np.array([0.98, 0.58, 0.12], np.float32)
EMBER = np.array([0.96, 0.36, 0.14], np.float32)
RED = np.array([0.85, 0.20, 0.17], np.float32)
CREAM = np.array([1.00, 0.965, 0.92], np.float32)
BG = np.array([0.035, 0.024, 0.021], np.float32)


def sstep(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ease_out(x):
    x = np.clip(x, 0, 1)
    return 1 - (1 - x) ** 3


def ease_expo(x):
    x = np.clip(x, 0, 1)
    return np.where(x >= 1, 1.0, 1 - 2 ** (-10 * x))


def ease_io(x):
    x = np.clip(x, 0, 1)
    return np.where(x < .5, 4 * x ** 3, 1 - (-2 * x + 2) ** 3 / 2)


def lerp(a, b, t):
    return a + (b - a) * t


def blank(color=BG):
    out = np.empty((H, W, 3), np.float32)
    out[:] = color
    return out


def blur(img, sigma):
    if sigma <= 0.05:
        return img
    return cv.GaussianBlur(img, (0, 0), sigma, borderType=cv.BORDER_REFLECT)


def big_blur(img, sigma):
    """Cheap wide blur: shrink, blur, grow."""
    f = max(1, int(sigma // 6))
    if f == 1:
        return blur(img, sigma)
    h, w = img.shape[:2]
    small = cv.resize(img, (w // f, h // f), interpolation=cv.INTER_AREA)
    small = cv.GaussianBlur(small, (0, 0), sigma / f, borderType=cv.BORDER_REFLECT)
    return cv.resize(small, (w, h), interpolation=cv.INTER_LINEAR)


# ---------------------------------------------------------------- text
class Line:
    """One optically centred line of sans serif set once, animated word by word."""

    def __init__(self, text, size=72, weight="m", tracking=0.0):
        self.text = text
        font = ImageFont.truetype(FONTS[weight], size)
        pad = 36
        words = text.split(" ")
        space = font.getlength(" ") + tracking * size
        xs, x = [], 0.0
        for w_ in words:
            xs.append(x)
            x += font.getlength(w_) + tracking * size * len(w_) + space
        total = x - space
        asc, desc = font.getmetrics()
        self.w, self.h = int(total) + 2 * pad, asc + desc + 2 * pad
        self.pad = pad
        self.words = []
        for w_, x0 in zip(words, xs):
            im = Image.new("L", (self.w, self.h), 0)
            d = ImageDraw.Draw(im)
            if tracking:
                cx = x0
                for ch in w_:
                    d.text((pad + cx, pad), ch, font=font, fill=255)
                    cx += font.getlength(ch) + tracking * size
            else:
                d.text((pad + x0, pad), w_, font=font, fill=255)
            a = np.asarray(im, np.float32) / 255.0
            ys, xs_ = np.nonzero(a > 0.002)
            x_lo, x_hi = max(xs_.min() - 26, 0), min(xs_.max() + 27, self.w)
            self.words.append((a[:, x_lo:x_hi].copy(), x_lo))
        # optical centre: centre the visible ink
        ink = np.max([w_[0].max(axis=0) for w_ in self.words], axis=0) if False else None
        lo = min(x0 + np.nonzero(m.max(axis=0) > .1)[0].min() for m, x0 in self.words)
        hi = max(x0 + np.nonzero(m.max(axis=0) > .1)[0].max() for m, x0 in self.words)
        self.ink_cx = (lo + hi) / 2
        rows = np.nonzero(np.max([m.max(axis=1) for m, _ in self.words], axis=0) > .1)[0]
        self.ink_cy = (rows.min() + rows.max()) / 2

    def draw(self, img, t, t_in, t_out=None, cx=W / 2, cy=H * 0.8, color=CREAM,
             shadow=0.55, stag=0.075, rise=0.0, scale_out=0.0, ink_cy=True):
        """t absolute; t_in first word arrival; t_out start of 0.2 s exit."""
        if t < t_in:
            return img
        out_a = 1.0
        if t_out is not None:
            if t >= t_out + 0.22:
                return img
            out_a = 1 - float(sstep(t_out, t_out + 0.22, t))
        canvas = np.zeros((self.h, self.w), np.float32)
        for k, (m, x0) in enumerate(self.words):
            a = float(sstep(t_in + k * stag, t_in + k * stag + 0.26, t))
            if a <= 0:
                continue
            sig = 7.5 * (1 - a) ** 1.6
            dx = int(round(20 * (1 - float(ease_out(a))) ))
            mm = blur(m, sig) * a if sig > .2 else m * a
            x1 = x0 + dx
            lo, hi = max(x1, 0), min(x1 + mm.shape[1], self.w)
            if hi > lo:
                canvas[:, lo:hi] += mm[:, lo - x1:hi - x1]
        canvas = np.clip(canvas, 0, 1) * out_a
        if t_out is not None and t > t_out:
            canvas = blur(canvas, 3.5 * float(sstep(t_out, t_out + .22, t)))
        ox = int(round(cx - (self.ink_cx if ink_cy else self.w / 2)))
        oy = int(round(cy - (self.ink_cy if ink_cy else self.h / 2)))
        x0, y0 = max(ox, 0), max(oy, 0)
        x1, y1 = min(ox + self.w, W), min(oy + self.h, H)
        if x1 <= x0 or y1 <= y0:
            return img
        a = canvas[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        reg = img[y0:y1, x0:x1]
        if shadow > 0:
            sh = blur(a, 16) * shadow
            sh = np.clip(sh * 1.8, 0, shadow)[..., None]
            reg *= (1 - sh)
        a3 = a[..., None]
        reg[:] = reg * (1 - a3) + np.asarray(color, np.float32) * a3
        return img


# ---------------------------------------------------------------- photos
def gradient_map(lum):
    xs = [0.0, 0.30, 0.58, 0.82, 1.0]
    cs = np.array([[0.022, 0.012, 0.012], [0.30, 0.06, 0.04], [0.90, 0.36, 0.10],
                   [1.0, 0.72, 0.30], [1.0, 0.95, 0.80]], np.float32)
    return np.stack([np.interp(lum, xs, cs[:, i]) for i in range(3)], -1).astype(np.float32)


def fire_grade(rgb, amount=0.6, exposure=1.0, contrast=1.08):
    rgb = np.clip(rgb * exposure, 0, 1)
    lum = rgb @ np.array([.2126, .7152, .0722], np.float32)
    gm = gradient_map(lum)
    warm = rgb * np.array([1.06, 0.93, 0.80], np.float32)
    out = amount * gm + (1 - amount) * warm
    out = np.clip((out - .5) * contrast + .5, 0, 1)
    return out.astype(np.float32)


class Photo:
    """Pre-graded asset with a smooth pan/zoom view at output resolution."""

    def __init__(self, name, amount=0.6, exposure=1.0, contrast=1.08, crop_w=2700):
        im = np.asarray(Image.open(os.path.join(ASSET, name + ".jpg")).convert("RGB"), np.float32) / 255.0
        ih, iw = im.shape[:2]
        cw = min(iw, ih * 16 / 9)
        s = crop_w / cw
        im = cv.resize(im, (int(iw * s), int(ih * s)), interpolation=cv.INTER_AREA)
        self.img = fire_grade(im, amount, exposure, contrast)
        self.ih, self.iw = self.img.shape[:2]
        self.base_w = min(self.iw, self.ih * 16 / 9)

    def view(self, cx=.5, cy=.5, zoom=1.0, rot=0.0):
        cw = self.base_w / zoom
        ch = cw * 9 / 16
        x0 = np.clip(cx * self.iw - cw / 2, 0, self.iw - cw)
        y0 = np.clip(cy * self.ih - ch / 2, 0, self.ih - ch)
        sc = cw / W
        M = np.array([[sc, 0, x0], [0, sc, y0]], np.float32)
        if rot:
            R = cv.getRotationMatrix2D((W / 2, H / 2), rot, 1.0)
            R3 = np.vstack([R, [0, 0, 1]]); M3 = np.vstack([M, [0, 0, 1]])
            M = (M3 @ R3)[:2]
        return cv.warpAffine(self.img, M, (W, H), flags=cv.WARP_INVERSE_MAP | cv.INTER_LINEAR,
                             borderMode=cv.BORDER_REFLECT)


_vig = None


def vignette(strength=.55):
    global _vig
    if _vig is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
        _vig = np.clip(r / 1.45, 0, 1) ** 2.2
    return 1 - strength * _vig[..., None]


def scrim(img, y0=.55, strength=.55):
    ramp = np.clip((np.arange(H, dtype=np.float32) / H - y0) / (1 - y0), 0, 1) ** 1.5
    img *= (1 - strength * ramp)[:, None, None]
    return img


# ---------------------------------------------------------------- dot-grid transitions
_cell = {}


def cell_tile(c):
    if c not in _cell:
        v = (np.arange(c, dtype=np.float32) + .5 - c / 2)
        d = np.sqrt(v[:, None] ** 2 + v[None, :] ** 2)
        _cell[c] = d
    return _cell[c]


def dotify(img, c, fill=0.92, bg=BG):
    """Halftone the picture into a grid of round dots, one dot per c x c cell.
    Each dot carries the colour of the real picture underneath."""
    c = int(c)
    if c <= 1:
        return img
    gh, gw = -(-H // c), -(-W // c)
    small = cv.resize(img, (gw, gh), interpolation=cv.INTER_AREA)
    lum = small @ np.array([.2126, .7152, .0722], np.float32)
    up = np.repeat(np.repeat(small, c, 0), c, 1)[:H, :W]
    lup = np.repeat(np.repeat(lum, c, 0), c, 1)[:H, :W]
    d = np.tile(cell_tile(c), (gh, gw))[:H, :W]
    r = c * 0.5 * fill * (0.55 + 0.75 * np.sqrt(np.clip(lup, 0, 1)))
    m = np.clip((r - d) + .5, 0, 1)[..., None]
    boost = 1.0 / np.maximum(lup[..., None] * .55 + .45, .45)
    return (bg * (1 - m) + np.clip(up * boost, 0, 1) * m).astype(np.float32)


def flash(img, amount, color=(1.0, .86, .6)):
    if amount > 0.003:
        img += np.asarray(color, np.float32) * amount
    return img


def grain(img, f, amp=0.012):
    rng = np.random.default_rng(f * 7919 + 13)
    n = rng.standard_normal((H // 2, W // 2), dtype=np.float32) * amp
    n = cv.resize(n, (W, H), interpolation=cv.INTER_LINEAR)
    img += n[..., None]
    return img


def to_u8(img):
    return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)
