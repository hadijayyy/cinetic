"""Original score + sound design for the 60 s film, synthesised with NumPy.
D major, 120 BPM (beat 0.5 s, bar 2 s). Every hit is timed to the picture's cut list."""
import numpy as np, wave, sys, os

SR = 48000
DUR = 60.0
N = int(SR * DUR)
rng = np.random.default_rng(2004)
BEAT, BAR = .5, 2.0


def hz(m):  # MIDI -> Hz
    return 440.0 * 2 ** ((m - 69) / 12)


def tt(d):
    return np.arange(int(d * SR)) / SR


class Bus:
    def __init__(self):
        self.l = np.zeros(N + SR * 4, np.float32)
        self.r = np.zeros(N + SR * 4, np.float32)

    def add(self, x, t, gain=1.0, pan=0.0):
        i = int(round(t * SR))
        if i < 0:
            x = x[-i:]; i = 0
        if i >= N or len(x) == 0:
            return
        x = x[:len(self.l) - i] * gain
        a = (pan + 1) * np.pi / 4
        self.l[i:i + len(x)] += x * np.cos(a)
        self.r[i:i + len(x)] += x * np.sin(a)

    def stereo(self, xl, xr, t, gain=1.0):
        i = int(round(t * SR))
        n = min(len(xl), len(self.l) - i)
        if n <= 0: return
        self.l[i:i + n] += xl[:n] * gain
        self.r[i:i + n] += xr[:n] * gain


# ------------------------------------------------------------------ instruments
def pluck(f, d=1.8, bright=1.0, vel=1.0):
    t = tt(d)
    out = np.zeros_like(t)
    for k, (a, dec) in enumerate([(1, 2.2), (.55, 3.2), (.32, 4.5), (.2, 6.0), (.12, 8.0), (.07, 10.0)], 1):
        det = 1 + .0006 * k * (k % 2 * 2 - 1)
        out += a * (bright if k > 1 else 1) * np.sin(2 * np.pi * f * k * det * t) * np.exp(-t * dec)
    out *= np.minimum(t / .004, 1) * vel
    # tiny hammer click
    out += .03 * vel * rng.standard_normal(len(t)) * np.exp(-t * 300)
    return out.astype(np.float32)


def bell(f, d=3.0, vel=1.0):
    t = tt(d)
    out = (np.sin(2 * np.pi * f * t) * np.exp(-t * 1.5)
           + .45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 3.2)
           + .25 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 6)
           + .6 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 2.2))
    return (out * np.minimum(t / .003, 1) * vel).astype(np.float32)


def pad(f, d, atk=.9, rel=1.2, cutoff=2200, vel=1.0):
    t = tt(d + rel)
    out = np.zeros_like(t)
    for det in (-.0045, 0, .0048):
        ff = f * (1 + det)
        k = 1
        while ff * k < cutoff and k < 24:
            out += np.sin(2 * np.pi * ff * k * t + det * 40 * k) / k * (1 / (1 + (ff * k / cutoff) ** 3))
            k += 1
    env = np.minimum(t / atk, 1) * np.where(t < d, 1, np.exp(-(t - d) * 4.0 / rel))
    return (out * env * vel * .16).astype(np.float32)


def sub(f, d=1.6, vel=1.0):
    t = tt(d)
    out = (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 4)) * np.exp(-t * 1.9)
    return (out * np.minimum(t / .006, 1) * vel).astype(np.float32)


def kick(vel=1.0):
    t = tt(.55)
    ph = 2 * np.pi * (48 * t + 70 * (1 - np.exp(-t * 28)) / 28)
    out = np.sin(ph) * np.exp(-t * 7.5) + .35 * np.sin(2 * np.pi * 120 * t) * np.exp(-t * 40)
    out += .25 * rng.standard_normal(len(t)) * np.exp(-t * 220)
    return (out * vel).astype(np.float32)


def noise_hp(n, order=2):
    x = rng.standard_normal(n).astype(np.float32)
    for _ in range(order):
        x = np.concatenate([[0], np.diff(x)])
    return x


def hat(vel=1.0, open_=False):
    d = .22 if open_ else .05
    t = tt(d)
    return (noise_hp(len(t), 2) * np.exp(-t * (14 if open_ else 90)) * vel * .35).astype(np.float32)


def clap(vel=1.0):
    t = tt(.28)
    x = noise_hp(len(t), 1)
    env = sum(np.exp(-np.maximum(t - o, 0) * 80) * (t >= o) for o in (0, .011, .022)) * .6 + np.exp(-t * 22) * .8 * (t >= .03)
    return (x * env * vel * .5).astype(np.float32)


def tom(f=110, vel=1.0, d=.6):
    t = tt(d)
    ph = 2 * np.pi * (f * t + 25 * (1 - np.exp(-t * 20)) / 20)
    return (np.sin(ph) * np.exp(-t * 6.5) * vel).astype(np.float32)


def swept_noise(dur, f0, f1, bw=1.1, seed=0):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    Nf, hop = 2048, 512
    x = np.concatenate([np.zeros(Nf), r.standard_normal(n), np.zeros(Nf)]).astype(np.float32)
    win = np.hanning(Nf).astype(np.float32)
    freqs = np.fft.rfftfreq(Nf, 1 / SR)
    out = np.zeros_like(x)
    nfr = (len(x) - Nf) // hop
    for k in range(nfr):
        u = max(0, min(1, (k * hop - Nf) / max(n, 1)))
        fc = f0 * (f1 / f0) ** u
        mask = np.exp(-.5 * (np.log2(np.maximum(freqs, 20) / fc) / bw) ** 2)
        seg = x[k * hop:k * hop + Nf] * win
        out[k * hop:k * hop + Nf] += np.fft.irfft(np.fft.rfft(seg) * mask, Nf) * win
    return (out[Nf:Nf + n] / 1.5).astype(np.float32)


def riser(dur, f0=300, f1=9000, seed=0):
    n = swept_noise(dur, f0, f1, 1.0, seed)
    t = tt(dur)
    env = (t / dur) ** 2.2
    tone = np.sin(2 * np.pi * np.cumsum(f0 * .5 * (f1 / f0 * 2) ** (t / dur)) / SR) * .15
    return ((n * 2.2 + tone) * env).astype(np.float32)


def down(dur, f0=9000, f1=250, seed=0):
    n = swept_noise(dur, f0, f1, 1.0, seed)
    t = tt(dur)
    return (n * 2.0 * (1 - t / dur) ** 1.5 * np.minimum(t / .02, 1)).astype(np.float32)


def whoosh(dur=.45, f0=400, f1=4500, seed=0):
    n = swept_noise(dur, f0, f1, .9, seed)
    t = tt(dur)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return (n * env * 2.4).astype(np.float32)


def impact(d=3.2, vel=1.0, tone=36):
    t = tt(d)
    s = np.sin(2 * np.pi * (tone + 22 * np.exp(-t * 6)) * t) * np.exp(-t * 1.25)
    n = swept_noise(d, 5000, 400, 1.6, 9) * 3.0 * np.exp(-t * 3.0)
    thump = np.sin(2 * np.pi * 70 * t) * np.exp(-t * 14)
    return ((s * 1.1 + n * .55 + thump * .7) * vel * np.minimum(t / .002, 1)).astype(np.float32)


def tick(f, vel=1.0):
    t = tt(.012)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 520) * vel).astype(np.float32)


def crackle(dur, density, seed=1):
    """Ember crackle: random micro-bursts. density(t) -> events per second."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR), np.float32)
    t = 0.0
    while t < dur:
        d = max(density(t), .1)
        t += r.exponential(1 / d)
        i = int(t * SR)
        if i >= len(out) - 600: break
        n = int(r.uniform(.001, .006) * SR)
        out[i:i + n] += (r.standard_normal(n) * np.exp(-np.arange(n) / (n * .25)) * r.uniform(.1, .5)).astype(np.float32)
    return out


# ------------------------------------------------------------------ reverb + master
def reverb_ir(rt=2.6, seed=0):
    r = np.random.default_rng(seed)
    n = int(rt * SR)
    t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t * 6.9 / rt)
    F = np.fft.rfft(ir)
    f = np.fft.rfftfreq(n, 1 / SR)
    ir = np.fft.irfft(F / (1 + (f / 4200) ** 2), n)
    ir = np.concatenate([np.zeros(int(.018 * SR)), ir])
    return (ir / np.sqrt((ir ** 2).sum())).astype(np.float32)


def fftconv(x, ir):
    n = len(x) + len(ir)
    m = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)].astype(np.float32)


# ------------------------------------------------------------------ the score
CH = [  # per bar: pad notes, bass root, arpeggio (D major: D | A | Bm | G)
    dict(pad=[50, 57, 62, 66], bass=38, arp=[74, 78, 81, 86]),
    dict(pad=[45, 52, 57, 61], bass=33, arp=[73, 76, 81, 85]),
    dict(pad=[47, 54, 59, 62], bass=35, arp=[74, 78, 83, 86]),
    dict(pad=[43, 50, 55, 59], bass=31, arp=[74, 79, 83, 86]),
]


def env_fn(points):
    xs, ys = zip(*points)
    return lambda t: np.interp(t, xs, ys)


def build():
    dry = Bus()      # drums, bass, effects
    wet = Bus()      # reverb send
    ticks = Bus()

    # ---- gain envelopes per layer (time, level)
    g_pad = env_fn([(0, .0), (1.5, .32), (4.3, .42), (6.8, .6), (8, .55), (20, .6), (26.6, .85), (31.5, .6), (32, .45), (36, .6),
                    (45, .7), (46, .85), (52.9, .85), (55, 1.0), (60, 1.0)])
    g_arp = env_fn([(0, 0), (4.3, 0), (4.5, .5), (8, .85), (20, 1), (32, .9), (36, .8), (45.6, .9), (46, 1), (52.9, 1), (55, .8), (60, .8)])

    nb = int(DUR / BAR)
    # ---- pads: one chord per bar, overlapping
    for b in range(nb):
        t0 = b * BAR
        ch = CH[b % 4]
        for m in ch["pad"]:
            x = pad(hz(m), BAR + .3, atk=.7 if b else 1.4, rel=1.4)
            wet.add(x, t0, g_pad(t0 + 1) * .75, pan=rng.uniform(-.5, .5))
            dry.add(x, t0, g_pad(t0 + 1) * .55, pan=rng.uniform(-.4, .4))
    # ---- final chord: bright D major, long
    for m in (38, 50, 57, 62, 66, 69, 74):
        wet.add(pad(hz(m), 4.6, atk=.05, rel=1.8, cutoff=3600), 55.0, 1.0, pan=rng.uniform(-.6, .6))
        dry.add(pad(hz(m), 4.6, atk=.05, rel=1.8, cutoff=3600), 55.0, .6, pan=rng.uniform(-.4, .4))

    # ---- intro piano/bell line (sparse) 0.35 .. 8
    intro = [(.35, 74), (1.5, 81), (2.5, 85), (3.5, 81), (4.5, 78), (5.5, 83), (6.0, 86)]
    for t, m in intro:
        x = bell(hz(m), 3.2, .5)
        wet.add(x, t, .8, pan=rng.uniform(-.5, .5)); dry.add(x, t, .35, pan=rng.uniform(-.3, .3))

    # ---- arpeggio 8ths
    pat = [0, 1, 2, 3, 2, 1, 2, 3]
    for b in range(nb):
        t0 = b * BAR
        if t0 < 4.4 or (52.9 <= t0 < 55) or t0 >= 56.9:
            continue
        ch = CH[b % 4]
        thin = 32 <= t0 < 36
        for k in range(8):
            t = t0 + k * BEAT / 2
            if thin and k % 2:
                continue
            vel = (.62 if k % 4 == 0 else .38) * (.8 + .2 * rng.random())
            m = ch["arp"][pat[k]] + (12 if (t0 >= 46 and k % 4 == 3) else 0)
            x = pluck(hz(m), 1.4, 1.0, vel)
            p = np.sin(k * .9 + b) * .5
            dry.add(x, t, g_arp(t) * .55, pan=p); wet.add(x, t, g_arp(t) * .6, pan=-p)

    # ---- bass
    def bass_on(t0, t1):
        for b in range(int(t0 / BAR), int(t1 / BAR)):
            ch = CH[b % 4]
            for off, len_ in ((0, 1.4), (1.5, .45), (2.0, 1.4), (3.5, .45)):
                if off in (1.5, 3.5) and b % 2:
                    continue
                dry.add(sub(hz(ch["bass"]), len_ + .3, .9 if off == 0 else .6), b * BAR + off * BEAT, .62)
    bass_on(8.0, 20.0); bass_on(20.0, 32.0); bass_on(36.0, 44.9); bass_on(46.0, 52.9)
    # bass for slow sections: root notes only
    for b in range(0, 4):
        dry.add(sub(hz(CH[b % 4]["bass"] + 12), 1.8, .45), b * BAR, .5 * (.4 + b * .2))
    for b in range(16, 18):
        dry.add(sub(hz(CH[b % 4]["bass"]), 2.2, .8), b * BAR, .55)
    dry.add(sub(hz(38), 4.5, 1.0), 55.0, .8)

    # ---- drums
    def kicks(t0, t1, every=BEAT, vel=.9):
        t = t0
        while t < t1 - 1e-6:
            dry.add(kick(vel), t, .95)
            t += every
    kicks(8.0, 12.0, BEAT * 2, .75)
    kicks(12.0, 20.0, BEAT * 2, .85)
    kicks(20.0, 32.0, BEAT, .85)
    kicks(36.0, 40.0, BEAT * 2, .75)
    kicks(40.0, 44.9, BEAT, .85)
    kicks(46.0, 52.9, BEAT, .95)
    for t in (1.55, 6.8, 11.9):
        dry.add(kick(1.0), t, .9)
    for t0, t1 in ((16.0, 32.0), (40.0, 45.0), (46.0, 52.9)):
        t = t0 + BEAT
        while t < t1:
            c = clap(.9)
            dry.add(c, t, .7); wet.add(c, t, .5)
            t += BEAT * 2
    for t0, t1, step in ((12.0, 31.3, BEAT / 2), (40.0, 45.0, BEAT / 2), (46.0, 52.9, BEAT / 2)):
        t = t0
        while t < t1:
            k = int(round((t - t0) / step))
            dry.add(hat(.55 if k % 2 else .8, open_=(k % 4 == 3) and t0 >= 20), t, .6, pan=.35 if k % 2 else -.25)
            t += step

    # ---- ember crackle bed + convergence (0..1.7) + A section tick cascades
    cr = crackle(8.0, lambda t: 8 + 90 * np.clip(t / 1.6, 0, 1) ** 2 - 70 * np.clip((t - 2) / 6, 0, 1), 3)
    ticks.add(cr * .5, 0.0, 1.0)
    cr2 = crackle(2.4, lambda t: 140 * np.exp(-t * 1.2), 4)
    ticks.add(cr2 * .35, 4.3, 1.0)
    for k, tm in enumerate(np.sort(rng.uniform(0, 1.55, 90) ** .6 * 1.55 + .05)):
        ticks.add(tick(rng.uniform(2600, 5200), .35), tm, 1.0, pan=rng.uniform(-.8, .8))
    for tm in np.sort(rng.uniform(2.0, 3.0, 70)):
        ticks.add(tick(rng.uniform(1800, 4200), .3), tm, 1.0, pan=rng.uniform(-.7, .7))
    for tm in np.sort(rng.uniform(4.3, 5.4, 60)):
        ticks.add(tick(rng.uniform(2200, 5600), .3), tm, 1.0, pan=rng.uniform(-.7, .7))

    # ---- named events (all times from the picture)
    def fx(x, t, g=1.0, p=0.0, send=.4):
        dry.add(x, t, g, p); wet.add(x, t, g * send, -p)

    fx(riser(1.55, 300, 7000, 1), 0.0, .38, 0, .3)               # embers gather
    fx(impact(2.2, .45, 49), 1.55, .8, 0, .7)                      # flame forms
    fx(bell(hz(86), 3, .6), 1.55, .5, .2, .9)
    fx(tom(95, .8), 2.0, .7, 0, .5); fx(whoosh(.8, 300, 3500, 3), 2.0, .45, -.3, .5)
    fx(riser(1.2, 400, 6000, 5), 3.1, .30, .2, .4)                 # building to ignite
    fx(impact(3.0, .65, 43), 4.3, .85, 0, .8)                      # ignite
    fx(riser(.8, 600, 9000, 6), 6.0, .55, 0, .5)                   # into the cut
    fx(impact(3.4, 1.0, 38), 6.8, 1.0, 0, .8)                      # cut to halftone
    fx(down(.9, 9000, 400, 7), 6.8, .35, 0, .5)
    # resolution cut: ticks as the grid halves (64 -> 1)
    sizes, last = [], None
    for f in range(int(6.8 * 60), int(7.9 * 60) + 1):
        t = f / 60; u = min(max((t - 6.8) / 1.1, 0), 1); u = 1 - (1 - u) ** 2.2
        c = max(1, int(round(64 ** (1 - u))))
        if c != last:
            sizes.append((t, c)); last = c
    for t, c in sizes:
        ticks.add(tick(700 + 5200 / c ** .55, .8), t, 1.0, pan=rng.uniform(-.5, .5))
    fx(bell(hz(81), 3, .55), 8.0, .5, -.2, .9)                     # "Lahir baru."
    fx(impact(1.8, .5, 45), 8.0, .6, 0, .6)
    fx(clap(1.0), 10.0, .9, 0, .5); fx(impact(1.5, .55, 47), 10.0, .6, 0, .5)    # punch-in
    fx(whoosh(.55, 300, 5000, 11), 11.75, .9, -.7, .5)              # seam opens
    fx(impact(1.8, .55, 41), 12.0, .6, 0, .6)
    fx(clap(1.0), 14.0, .9, 0, .5); fx(impact(1.5, .5, 47), 14.0, .55, 0, .5)
    for i, tm in enumerate((15.8, 15.9, 16.0, 16.1)):               # bands slide
        fx(whoosh(.28, 500, 6500, 20 + i), tm, .75, -.6 + i * .4, .35)
    fx(impact(1.8, .55, 43), 16.0, .6, 0, .6)
    fx(clap(1.0), 18.0, .9, 0, .5); fx(impact(1.5, .5, 45), 18.0, .55, 0, .5)
    fx(riser(.7, 400, 6000, 30), 19.2, .4, 0, .4)
    for i, tm in enumerate((19.8, 19.95, 20.1)):
        fx(whoosh(.3, 400, 5500, 40 + i), tm, .7, -.6 + i * .6, .35)
    fx(impact(2.2, .8, 38), 20.0, .8, 0, .7)
    for tm, m in ((20.4, 86), (22.0, 90), (23.6, 93)):              # columns light up
        fx(bell(hz(m), 3.0, .75), tm, .6, rng.uniform(-.4, .4), .9)
        fx(tom(120, .9), tm, .6, 0, .4)
    fx(pad(hz(74), 1.4, .3, .8, 3000), 25.2, 1.2, 0, .9)
    fx(riser(1.0, 300, 9000, 51), 25.6, .55, 0, .5)
    fx(impact(3.6, 1.0, 38), 26.6, 1.0, 0, .85)                    # crowd
    fx(down(.8, 9000, 300, 52), 26.6, .3, 0, .5)
    for tm, m in ((26.95, 81), (28.7, 86)):
        fx(bell(hz(m), 3.0, .5), tm, .5, rng.uniform(-.4, .4), .9)
    fx(down(.9, 3000, 200, 53), 31.1, .45, 0, .4)
    fx(riser(.8, 300, 7000, 54), 31.2, .5, 0, .5)
    fx(impact(3.0, .9, 36), 32.0, .95, 0, .8)                       # pillars
    for i in range(7):                                              # pillars rise, then light
        fx(whoosh(.45, 150 + 40 * i, 900 + 150 * i, 60 + i), 32.0 + .07 * i, .45, -.7 + i * .23, .3)
    scale = [74, 76, 78, 79, 81, 83, 85]
    for i, m in enumerate(scale):
        fx(bell(hz(m + 12), 2.6, .7 + i * .04), 33.0 + .25 * i, .6, -.6 + i * .2, .9)
    fx(riser(.7, 400, 8000, 70), 35.3, .55, 0, .5)
    fx(whoosh(1.0, 500, 8000, 71), 35.35, .8, 0, .6)                # glass empties
    fx(impact(3.4, .95, 38), 36.0, .95, 0, .8)
    for tm, lvl in ((36.95, .8), (39.5, .9), (41.9, 1.05)):         # rings
        fx(impact(3.2, lvl, 40 - (tm - 36.9) / 2.5), tm, .9, 0, .85)
        fx(bell(hz(86 + int((tm - 36.9) / 2.5) * 2), 3.2, .6), tm + .02, .5, rng.uniform(-.5, .5), .9)
        fx(down(1.2, 8000, 600, int(tm)), tm, .3, 0, .5)
    for tm in (43.5, 44.5):
        fx(whoosh(.9, 800, 9000, int(tm * 3)), tm, .4, 0, .5)
    fx(riser(1.9, 300, 9500, 80), 43.7, .65, 0, .5)
    cr3 = crackle(3.0, lambda t: 40 + 700 * np.clip(t / 2.8, 0, 1) ** 2, 12)
    ticks.add(cr3 * .45, 44.0, 1.0)
    fx(impact(3.6, 1.1, 38), 46.0, 1.0, 0, .85)                      # drop under the numerals
    for tm in np.sort(rng.uniform(45.6, 47.0, 120)):
        ticks.add(tick(rng.uniform(2000, 6500), .3), tm, 1.0, pan=rng.uniform(-.9, .9))
    fx(bell(hz(93), 3.5, .7), 47.0, .5, 0, .9)
    fx(whoosh(.9, 400, 6000, 81), 49.2, .6, 0, .4)
    fx(impact(2.8, .9, 40), 49.4, .85, 0, .7)
    fx(bell(hz(90), 3.0, .7), 49.4, .5, 0, .9)
    for tm in np.sort(rng.uniform(49.4, 50.8, 80)):
        ticks.add(tick(rng.uniform(2000, 6500), .3), tm, 1.0, pan=rng.uniform(-.9, .9))
    fx(riser(2.9, 200, 10000, 90), 52.0, .8, 0, .6)                   # toward the mark
    fx(whoosh(1.2, 300, 7000, 91), 52.9, .6, 0, .5)
    fx(impact(5.0, 1.15, 36), 55.0, 1.0, 0, .9)                      # the mark
    fx(down(1.4, 10000, 500, 92), 55.0, .35, 0, .5)
    for tm, m in ((55.0, 74), (55.5, 81), (56.0, 86), (56.5, 90), (57.0, 93)):
        fx(bell(hz(m), 3.5, .65), tm, .55, rng.uniform(-.5, .5), 1.0)
    for tm, m in ((56.5, 98), (57.4, 93), (58.2, 90)):
        fx(bell(hz(m), 3.0, .4), tm, .3, rng.uniform(-.4, .4), 1.0)

    # ---- sidechain-ish duck of pad/arp isn't needed; mix down
    ir_l, ir_r = reverb_ir(2.7, 1), reverb_ir(2.7, 2)
    wl, wr = fftconv(wet.l, ir_l), fftconv(wet.r, ir_r)
    L = dry.l + ticks.l * .9 + wl * .55
    Rr = dry.r + ticks.r * .9 + wr * .55
    return L[:N], Rr[:N]


def master(L, R):
    # high-pass 28 Hz
    def hp(x, f0=28):
        F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
        return np.fft.irfft(F * (f / (f + f0)), len(x)).astype(np.float32)
    L, R = hp(L), hp(R)
    # gentle bus saturation then fade of the tail
    for ch in (L, R):
        a = np.abs(ch)
        ch[:] = np.where(a < .6, ch, np.sign(ch) * (.6 + .22 * np.tanh((a - .6) / .22)))
    t = np.arange(len(L)) / SR
    tail = np.where(t > 57.8, np.cos(np.clip((t - 57.8) / 2.2, 0, 1) * np.pi / 2) ** 2, 1.0)
    head = np.clip(t / .02, 0, 1)
    return L * tail * head, R * tail * head


def write(L, R, path):
    s = np.stack([L, R], 1)
    s = np.clip(s, -1, 1)
    pcm = (s * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    out = sys.argv[1]
    gain = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    L, R = build()
    L, R = master(L * gain, R * gain)
    write(L, R, out)
    print("peak", max(abs(L).max(), abs(R).max()))
