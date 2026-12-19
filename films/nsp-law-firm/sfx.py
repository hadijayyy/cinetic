"""Original sound effects for the NSP film, synthesized from noise and sine partials.

    python sfx.py  ->  audio/sfx/*.wav (48 kHz stereo, 32-bit float)

The comment above each effect gives its contact time, which mix.py uses as the hit.
"""

from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

RATE = 48000
OUT = Path(__file__).resolve().parent / "audio" / "sfx"


def t_axis(s):
    return np.arange(round(s * RATE)) / RATE


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=RATE, output="sos"), x)


def high(x, f, order=4):
    return sosfilt(butter(order, f, btype="high", fs=RATE, output="sos"), x)


def low(x, f, order=4):
    return sosfilt(butter(order, f, btype="low", fs=RATE, output="sos"), x)


def noise(s, seed):
    return np.random.default_rng(seed).standard_normal(round(s * RATE))


def env(s, attack, decay):
    t = t_axis(s)
    return np.clip(t / max(attack, 1e-4), 0, 1) * np.exp(-np.maximum(t - attack, 0) / decay)


def swell(s, peak, w_in, w_out):
    t = t_axis(s)
    return np.exp(-0.5 * ((t - peak) / np.where(t < peak, w_in, w_out)) ** 2)


def sweep_band(x, f0, f1, parts=16):
    """Band-pass that glides from f0 to f1 across the clip."""
    out = np.zeros_like(x)
    n = len(x)
    for k in range(parts):
        a, b = k * n // parts, (k + 1) * n // parts
        c = f0 * (f1 / f0) ** ((k + 0.5) / parts)
        seg = band(x, max(60, c * 0.55), min(20000, c * 1.7))
        fade = np.ones(b - a)
        out[a:b] = seg[a:b] * fade
    return out


def save(name, x, width=0.0):
    x = np.asarray(x, "f8")
    if width > 0:
        y = np.stack([x * (1 - width) + np.roll(x, 9) * width,
                      x * (1 - width) + np.roll(x, -9) * width], 1)
    else:
        y = np.stack([x, x], 1)
    y /= max(1e-9, np.abs(y).max())
    OUT.mkdir(parents=True, exist_ok=True)
    wavfile.write(OUT / f"{name}.wav", RATE, (0.89 * y).astype("f4"))


def main():
    # stroke: a broad marker drawn across paper. Body peak at 0.20 s.
    d = 0.55
    s = sweep_band(noise(d, 1), 700, 3600) * swell(d, 0.20, 0.08, 0.16)
    s += 0.35 * band(noise(d, 2), 3000, 9000) * swell(d, 0.18, 0.06, 0.12)
    save("stroke", s, width=0.3)

    # flood: the frame fills with red. Rising air, peak at 0.55 s.
    d = 0.8
    f = sweep_band(noise(d, 3), 200, 2600) * swell(d, 0.55, 0.25, 0.08)
    save("flood", f, width=0.4)

    # impact: the mark appears. Low thump, felt body, gold ring. Contact ~3 ms.
    d = 2.4
    t = t_axis(d)
    pitch = 52 * (1 + 0.6 * np.exp(-t / 0.05))
    hit = np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * env(d, 0.003, 0.32)
    hit += 0.5 * low(noise(d, 4), 900) * env(d, 0.002, 0.06)
    for fr, amp, dec in ((587.3, 0.10, 0.9), (880, 0.07, 0.8), (1174.7, 0.05, 0.7), (1760, 0.03, 0.5)):
        hit += amp * np.sin(2 * np.pi * fr * t) * env(d, 0.004, dec)
    save("impact", hit, width=0.35)

    # wipe: a band sweeping across the frame. Body peak at 0.16 s.
    d = 0.4
    w = sweep_band(noise(d, 5), 400, 4200) * swell(d, 0.16, 0.07, 0.09)
    save("wipe", w, width=0.45)

    # tick: a detail line lands. Dry wooden tick, contact ~1 ms.
    d = 0.12
    t = t_axis(d)
    tk = np.sin(2 * np.pi * 1450 * t) * env(d, 0.001, 0.012)
    tk += 0.6 * np.sin(2 * np.pi * 420 * t) * env(d, 0.001, 0.02)
    tk += 0.3 * high(noise(d, 6), 2500) * env(d, 0.0006, 0.003)
    save("tick", tk)

    # slot: the highlighted word changes. Short paper flick, contact ~2 ms.
    d = 0.15
    sl = band(noise(d, 7), 1500, 6500) * env(d, 0.002, 0.018)
    sl += 0.4 * np.sin(2 * np.pi * 980 * t_axis(d)) * env(d, 0.002, 0.03)
    save("slot", sl)

    # shimmer: gold detail, soft bell cluster. Contact ~6 ms.
    d = 1.5
    t = t_axis(d)
    sh = sum(a * np.sin(2 * np.pi * fr * t) * env(d, 0.006, dc)
             for fr, a, dc in ((1318.5, .5, .6), (1975.5, .35, .45), (2637, .2, .35), (3951, .1, .25)))
    sh += 0.15 * band(noise(d, 8), 6000, 14000) * env(d, 0.004, 0.3)
    save("shimmer", sh, width=0.5)

    # rise: photo lifts in. Soft air, peak at 0.25 s.
    d = 0.6
    r = band(noise(d, 9), 300, 2200) * swell(d, 0.25, 0.12, 0.15)
    save("rise", r, width=0.3)


if __name__ == "__main__":
    main()
    print("\n".join(sorted(p.name for p in OUT.glob("*.wav"))))
