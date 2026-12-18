"""Original sound effects for the film, synthesized from noise and sine partials.

Run once: python sfx.py  ->  audio/sfx/*.wav (48 kHz stereo, 32-bit float).
Every effect is deterministic. The comment above each one gives the sample of its main contact,
which mix.py uses as the hit in milliseconds.
"""

from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

RATE = 48000
OUT = Path(__file__).resolve().parent / "audio" / "sfx"


def t_axis(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def band(x, lo, hi, order=4):
    sos = butter(order, [lo, hi], btype="band", fs=RATE, output="sos")
    return sosfilt(sos, x)


def high(x, f, order=4):
    return sosfilt(butter(order, f, btype="high", fs=RATE, output="sos"), x)


def low(x, f, order=4):
    return sosfilt(butter(order, f, btype="low", fs=RATE, output="sos"), x)


def noise(seconds, seed):
    return np.random.default_rng(seed).standard_normal(round(seconds * RATE))


def sweep(f0, f1, seconds, curve="exp"):
    t = t_axis(seconds)
    if curve == "exp":
        f = f0 * (f1 / f0) ** (t / seconds)
    else:
        f = f0 + (f1 - f0) * t / seconds
    return np.sin(2 * np.pi * np.cumsum(f) / RATE)


def env(seconds, attack, decay):
    t = t_axis(seconds)
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-np.maximum(t - attack, 0) / decay)


def swell(seconds, peak, width_in, width_out):
    t = t_axis(seconds)
    w = np.where(t < peak, width_in, width_out)
    return np.exp(-0.5 * ((t - peak) / w) ** 2)


def stereo(x, width=0.0):
    """Mono source, optionally widened with a few samples of opposite delay."""
    if width <= 0:
        return np.stack([x, x], 1)
    return np.stack([x * (1 - width) + np.roll(x, 7) * width,
                     x * (1 - width) + np.roll(x, -7) * width], 1)


def save(name, x, width=0.0, seed=0):
    y = stereo(np.asarray(x, "f8"), width)
    y /= max(1e-9, np.abs(y).max())
    y *= 0.89
    OUT.mkdir(parents=True, exist_ok=True)
    wavfile.write(OUT / f"{name}.wav", RATE, y.astype("f4"))


def main():
    # tick: a soft key/word tick. Contact ~0.6 ms.
    n = high(noise(0.03, 1), 1800) * env(0.03, 0.0006, 0.004)
    n += 0.4 * np.sin(2 * np.pi * 3100 * t_axis(0.03)) * env(0.03, 0.0005, 0.006)
    save("tick", n)

    # click: pointer press. Contact ~1 ms.
    c = high(noise(0.06, 2), 1200) * env(0.06, 0.0008, 0.003)
    c += 0.8 * np.sin(2 * np.pi * 2350 * t_axis(0.06)) * env(0.06, 0.0009, 0.012)
    c += 0.5 * np.sin(2 * np.pi * 620 * t_axis(0.06)) * env(0.06, 0.001, 0.018)
    save("click", c)

    # pop: a pill or bubble appearing. Contact ~3 ms.
    p = sweep(980, 520, 0.12) * env(0.12, 0.003, 0.03)
    p += 0.25 * high(noise(0.12, 3), 2500) * env(0.12, 0.001, 0.004)
    save("pop", p)

    # bubble: the reply landing, a rounder pop. Contact ~4 ms.
    b = sweep(640, 360, 0.2) * env(0.2, 0.004, 0.05)
    b += 0.5 * sweep(1280, 900, 0.2) * env(0.2, 0.004, 0.03)
    save("bubble", b)

    # swipe: a felt tip drawing an underline. Starts at once, body peaks ~40 ms.
    s = band(noise(0.16, 4), 2600, 7000) * swell(0.16, 0.04, 0.012, 0.05)
    s += 0.5 * band(noise(0.16, 5), 900, 2200) * swell(0.16, 0.035, 0.01, 0.04)
    save("swipe", s)

    # whoosh_in: zoom into the line. Body peak at 0.42 s.
    d = 0.6
    w = noise(d, 6)
    t = t_axis(d)
    centre = 400 * (3200 / 400) ** (t / d)
    out = np.zeros_like(w)
    for k in range(12):
        a, z = int(k * len(w) / 12), int((k + 1) * len(w) / 12)
        seg = band(w, max(80, centre[(a + z) // 2] * 0.6), centre[(a + z) // 2] * 1.6, 2)
        out[a:z] = seg[a:z]
    out = low(out, 6000, 2) * swell(d, 0.42, 0.17, 0.06)
    save("whoosh_in", out, width=0.35, seed=6)

    # whoosh_out: zoom back out. Body peak at 0.10 s.
    d = 0.7
    w = band(noise(d, 7), 250, 2600, 2)
    save("whoosh_out", w * swell(d, 0.10, 0.04, 0.22), width=0.35, seed=7)

    # drop: the formal words falling away. Body peak 45 ms.
    d = 0.22
    dr = band(noise(d, 8), 500, 2400, 2) * swell(d, 0.045, 0.02, 0.06)
    dr += 0.5 * sweep(700, 260, d) * env(d, 0.01, 0.05)
    save("drop", dr)

    # flip: Sie becomes du. Wooden tok + bright pluck. Contact ~1.5 ms.
    d = 0.9
    tt = t_axis(d)
    f = 0.9 * np.sin(2 * np.pi * 190 * tt) * env(d, 0.0015, 0.07)
    f += 0.5 * high(noise(d, 9), 1500) * env(d, 0.0008, 0.005)
    for mult, amp, dec in ((1, 0.55, 0.32), (2, 0.25, 0.2), (3, 0.12, 0.12), (4.2, 0.05, 0.08)):
        f += amp * np.sin(2 * np.pi * 784 * mult * tt) * env(d, 0.0015, dec)
    save("flip", f, width=0.2, seed=9)

    # slide: a card sliding in. Body peak at 0.16 s.
    d = 0.45
    sl = band(noise(d, 10), 180, 1800, 2) * swell(d, 0.16, 0.08, 0.12)
    save("slide", sl, width=0.3, seed=10)

    # send: rising swoop. Peak near the end at 0.21 s.
    d = 0.32
    se = sweep(380, 1500, d) * swell(d, 0.21, 0.09, 0.04)
    se += 0.4 * band(noise(d, 11), 1500, 6000, 2) * swell(d, 0.2, 0.08, 0.05)
    save("send", se, width=0.25, seed=11)

    # bloom: the mark locks. Low thump + shimmer. Contact ~4 ms.
    d = 1.6
    tt = t_axis(d)
    bl = 0.9 * np.sin(2 * np.pi * 68 * tt) * env(d, 0.004, 0.12)
    bl += 0.3 * band(noise(d, 12), 5000, 12000, 2) * env(d, 0.004, 0.5)
    for fr, amp in ((1046.5, 0.12), (1568, 0.08), (2093, 0.05)):
        bl += amp * np.sin(2 * np.pi * fr * tt) * env(d, 0.006, 0.6)
    save("bloom", bl, width=0.4, seed=12)


if __name__ == "__main__":
    main()
    print("\n".join(sorted(p.name for p in OUT.glob("*.wav"))))
