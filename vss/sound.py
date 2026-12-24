"""Sound effects, music and the final mix. Every sound is made here in code, so nothing needs a licence.

sounds.json in a video folder:
{"music": [{"from": 0, "to": 6, "tune": "bouncy", "db": -26}],
 "beds":  [{"from": 0, "to": 6, "sound": "lava", "db": -30}],
 "cues":  [{"at": 1.2, "sound": "thud", "db": -13, "pitch": 1.0, "take": 1}]}
One sound for one action, exactly on the frame where it lands. "db" is the peak level: loud -9, normal -14, quiet -20.
"skip": 1.3 in a music row starts the tune 1.3 s in, so a film that loops can end on the last note of a line."""
import zlib

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, resample_poly, sosfilt

from .env import ffmpeg

SR = 48000
PI2 = 2 * np.pi
clock = lambda d: np.arange(int(d * SR)) / SR


def load(path):
    sr, x = wavfile.read(path)
    x = x.astype(float) / (np.iinfo(x.dtype).max if x.dtype.kind == "i" else 1)
    return resample(x.mean(1) if x.ndim > 1 else x, sr)


def save(path, x):
    wavfile.write(path, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))


def resample(x, sr):
    if sr == SR:
        return x
    g = np.gcd(sr, SR)
    return resample_poly(x, SR // g, sr // g)


def filt(x, kind, freq, order=2):
    return sosfilt(butter(order, freq, kind, fs=SR, output="sos"), x)


def fade(x, a=.002, b=.02):
    x = x.copy()
    i, j = min(int(a * SR), len(x)), min(int(b * SR), len(x))
    x[:i] *= np.linspace(0, 1, i)
    x[len(x) - j:] *= np.linspace(1, 0, j)
    return x


def pitched(x, r):
    return x if r == 1 else np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x)


def layer(*parts):
    """[(sound, level in dB, delay in s)] added together."""
    n = max(int(d * SR) + len(x) for x, _, d in parts)
    y = np.zeros(n)
    for x, db, d in parts:
        i = int(d * SR)
        y[i:i + len(x)] += x / (np.abs(x).max() + 1e-9) * 10 ** (db / 20)
    return y


# ---------------------------------------------------------------- building blocks
def struck(r, f0, partials, ring, dur, bright=.7):
    """Something solid being hit: a handful of partials that die away."""
    t, y = clock(dur), 0
    for i, p in enumerate(partials):
        f = f0 * p * r.uniform(.985, 1.015)
        y = y + r.uniform(.6, 1) * bright ** i * np.sin(PI2 * f * t + r.uniform(0, .6)) * np.exp(-t / (ring / p ** .8))
    return y * np.minimum(t / .0007, 1)


def burst(r, dur, ring, lo, hi):
    t = clock(dur)
    return filt(filt(r.normal(size=len(t)), "high", lo), "low", hi) * np.exp(-t / ring) * np.minimum(t / .0008, 1)


def air(r, dur, lo, mid, peak=.5, shape=1.8, flutter=0.):
    """Something moving past: noise that opens up to the peak and closes again."""
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    u = np.where(t < peak, t / peak, (1 - t) / (1 - peak))
    x = filt(np.cumsum(r.normal(size=n)) * .02 + r.normal(size=n), "high", 60)
    bands = np.array([200, 400, 800, 1600, 3200, 6400, 12800.])
    ys = np.stack([filt(x, "low", c) for c in bands])
    p = np.clip(np.interp(np.log2(lo * (mid / lo) ** u), np.log2(bands), np.arange(7)), 0, 5.999)
    i, k = p.astype(int), np.arange(n)
    y = (ys[i, k] * (1 - p + i) + ys[i + 1, k] * (p - i)) * u ** shape
    if flutter:
        m = max(4, int(dur * 26))
        y *= 1 + flutter * np.interp(k, np.linspace(0, n, m), r.uniform(-1, 1, m))
    return filt(y, "high", 90)


WOOD, HARD, METAL = (1, 1.58, 2.24, 2.92, 3.61, 4.4), (1, 1.47, 2.09, 2.56, 3.39, 4.08), (1, 2.76, 5.4, 8.93)


def _boing(r, f0, up, dur=.62):
    t = clock(dur)
    f = f0 * (1 + up * (1 - np.exp(-t * 5))) * (1 + .10 * np.sin(PI2 * (13 + 7 * t / dur) * t))
    ph = PI2 * np.cumsum(f) / SR
    y = sum(np.sin(k * ph + .3 * k) / k ** .55 for k in range(1, 14))
    return filt(y + .9 * filt(y, "high", 900), "high", 130) * np.exp(-t / .16) * np.minimum(t / .003, 1)


def _pop(r, lo, hi, ring):
    t = clock(.16)
    f = lo + (hi - lo) * (1 - np.exp(-t / (ring * .8)))
    return np.sin(PI2 * np.cumsum(f) / SR) * np.exp(-t / ring) * np.minimum(t / .0012, 1)


def _buzz(r):
    t = clock(.52)
    f = r.uniform(108, 126)
    y = sum(g * np.sign(np.sin(PI2 * f * k * t)) for g, k in ((1, 1), (1, 1.012), (.5, 2.01)))
    y = filt(y, "low", 5200)
    return y + 1.4 * filt(y, "high", 800)


def _confetti(r):
    parts = [(_pop(r, 190, 560, .034), 0, 0), (burst(r, .12, .018, 700, 9000), -3, 0)]
    return layer(*parts, *[(burst(r, .03, .004, 3000, 12000), r.uniform(-26, -15) - 9 * d, d) for d in np.sort(r.uniform(.05, .75, 46))])


def _crash(r):
    parts = [(struck(r, 110, WOOD, .07, .34), 0, 0), (burst(r, .25, .035, 500, 6500), -5, 0)]
    return layer(*parts, *[(struck(r, np.exp(r.uniform(6, 7.4)), WOOD, .016, .1, .8), r.uniform(-15, -6) - d * 30, d) for d in r.uniform(0, 1, 11) ** 1.6 * .16])


def _crowd(r, dur):
    """Voices far away: many wandering tones through a mouth-shaped filter, plus breath."""
    t, o = clock(dur), 0
    for _ in range(40):
        f = r.uniform(190, 560) * (1 + .1 * np.sin(PI2 * r.uniform(.6, 2) * t + r.uniform(0, 6)))
        o = o + (2 * (np.cumsum(f) / SR % 1) - 1) * np.clip(np.sin(PI2 * r.uniform(.5, 1.6) * t + r.uniform(0, 6)) + .5, 0, 1)
    o = filt(o, "band", [650, 1500]) + .6 * filt(o, "band", [2300, 3300])
    b = filt(r.normal(size=len(t)), "band", [900, 4200])
    return o / o.std() + b / b.std() * .8


def _bubbles(r, dur, lo, hi, per_s, rumble):
    n = int(dur * SR)
    y = filt(r.normal(size=n), "low", 170, 4)
    y = y / y.std() * rumble
    for _ in range(int(per_s * dur)):
        f, m, i = r.uniform(lo, hi), int(r.uniform(.03, .07) * SR), r.integers(0, max(1, n - 4000))
        b = np.sin(PI2 * np.cumsum(np.linspace(f, f * 2.1, m)) / SR) * np.hanning(m) * r.uniform(.2, .8)
        y[i:i + m] += b[:n - i]
    return y


def _motor(r, dur, f0):
    t = clock(dur)
    ph = np.cumsum(f0 * (1 + .02 * np.sin(PI2 * 1.7 * t))) / SR
    y = filt(2 * (ph % 1) - 1, "low", 1500) + .3 * filt(r.normal(size=len(t)), "band", [500, 4200])
    return y * (1 + .3 * np.sin(PI2 * ph / 4))


def _cluck(r, f0=520):
    t = clock(.11)
    f = f0 * (1 + .9 * np.exp(-((t - .03) / .022) ** 2))
    ph = PI2 * np.cumsum(f) / SR
    y = sum(np.sin(k * ph) / k for k in range(1, 9)) * np.exp(-((t - .035) / .03) ** 2)
    return filt(y + .15 * filt(r.normal(size=len(t)), "band", [1200, 4000]) * np.exp(-t / .03), "band", [380, 5200])


def _wet(r, dur, drops, lo, hi, f0, tone, p=1.2):
    """Something soft and liquid being pushed about: noise and a wandering tone, broken up by bubbles."""
    t = clock(dur)
    k = np.linspace(0, dur, max(4, int(dur * drops)))
    x, g = filt(r.normal(size=len(t)), "band", [lo, hi]), np.interp(t, k, r.uniform(0, 1, len(k)) ** p)
    f = np.interp(t, k, r.uniform(f0, f0 * 2.2, len(k)))
    return (x / x.std() + tone * np.sin(PI2 * np.cumsum(f) / SR)) * g * np.minimum(t / .015, 1) * np.minimum((dur - t) / .05, 1)


def _squirt(r):
    """A sauce bottle being squeezed."""
    return layer((burst(r, .2, .0143, 130, 1900), 0, 0), (_wet(r, r.uniform(.27, .31), 82, 595, 7600, 345, 1.23), -.8, .012), (_bubbles(r, .3, 140, 1900, 107, 0.), -8.4, .03))


def _gulp(r):
    """Down, a click in the throat, and up."""
    t = clock(.21)
    f = np.interp(t, [0, .05, .075, .12, .21], [r.uniform(250, 290), 165, 200, r.uniform(430, 510), 340])
    ph = PI2 * np.cumsum(f) / SR
    y = (np.sin(ph) + .4 * np.sin(2 * ph) + .16 * np.sin(3 * ph)) * np.interp(t, [0, .008, .045, .062, .09, .21], [0, .9, .35, .12, 1, 0])
    return y + filt(r.normal(size=len(t)), "band", [500, 2200]) * np.exp(-((t - .06) / .007) ** 2) * .9


def _chomp(r):
    parts = [(struck(r, r.uniform(150, 190), WOOD, .03, .16, .6), -3, 0), (burst(r, .07, .011, 900, 7500), 0, 0), (burst(r, .06, .009, 700, 6000), -5, .045)]
    return layer(*parts, *[(burst(r, .025, .004, 1500, 9000), r.uniform(-20, -9), d) for d in np.sort(r.uniform(.05, .2, 14))])


def _slurp(r):
    d = .42
    t = clock(d)
    f = 420 * (1450 / 420) ** (t / d)
    wet = .45 + .55 * np.abs(np.sin(np.pi * np.cumsum(np.interp(t, [0, d], [30, 58])) / SR))
    x = air(r, d, 500, 5600, .86, 1.0, .5)[:len(t)]
    return x / np.abs(x).max() * wet + .16 * np.sin(PI2 * np.cumsum(f) / SR) * (t / d) * np.minimum((d - t) / .03, 1)


def _cork(r):
    t = clock(.7)
    fizz = filt(r.normal(size=len(t)), "high", 4800) * np.exp(-t / .19) * np.minimum(t / .02, 1)
    return layer((_pop(r, r.uniform(400, 460), r.uniform(1350, 1600), .015), 0, 0), (burst(r, .06, .009, 700, 8000), -4, 0), (fizz, -15, .02))


def _splat(r):
    parts = [(struck(r, 72, WOOD, .07, .4, .5), -5, 0), (burst(r, .32, .061, 130, 3500), 0, 0), (_wet(r, .32, 211, 820, 6700, 600, .92, 1.75), -5.3, .02), (_bubbles(r, .5, 140, 684, 124, 0.), -4.7, .03)]
    return layer(*parts, *[(_pop(r, r.uniform(260, 420), r.uniform(600, 1100), .012), r.uniform(-22, -13), d) for d in np.sort(r.uniform(.16, .62, 9))])


def _stretch(r):
    """A balloon, or a belly, that is about to give."""
    d = .62
    t = clock(d)
    u, k = t / d, np.linspace(0, d, 47)
    ph = np.cumsum(420 * 2 ** (u ** 1.2) * (1 + .072 * np.interp(t, k, r.normal(size=47)))) / SR
    x = sum(np.sin(PI2 * i * ph) / i ** .42 for i in range(1, 14))
    y = filt(x, "band", [810, 1370]) + .8 * filt(x, "band", [1760, 2970])
    k = np.linspace(0, d, 9)
    return (y / y.std() + .3 * filt(r.normal(size=len(t)), "band", [800, 5000])) * np.interp(t, k, r.uniform(.15, 1, 9)) * (.3 + .7 * u) * np.minimum(t / .02, 1) * np.minimum((d - t) / .015, 1)


def _coin_spin(r):
    """Something round and metal that spins until it lies still."""
    out, a, gap, f = [], 0., .098, r.uniform(3700, 4000)
    while gap > .0065:
        out += [(struck(r, f * (1 + .2 * a) * r.uniform(.97, 1.03), (1, 1.402, 3.137, 5.707), .133, .42, .98), -1 - 13.9 * a, a), (burst(r, .01, .0012, 3000, 14000), -13.8 - 9 * a, a)]
        a, gap = a + gap, gap * .828
    return layer(*out)


def _gut(r, f, d):
    """A thick string pulled with a finger: noise running round and round in a loop as long as the note."""
    n = SR / f
    N = int(round(n - .5))
    x, a, q = np.zeros(int(d * SR)), np.zeros(N + 2), r.uniform(-1, 1, N)
    x[:N] = (q - np.roll(q, int(N * .093)))[:len(x)]
    a[0], a[N], a[N + 1] = 1, -.9926 * (1 - (n - N)), -.9926 * (n - N)
    y = filt(lfilter([1.], a, filt(x, "low", 500)), "low", 500)
    t = clock(d)[:len(y)]
    y = y / (np.abs(y).max() + 1e-9) + 1.2 * np.sin(PI2 * f * t) * np.exp(-t * 5) + .16 * np.sin(PI2 * 2 * f * t) * np.exp(-t * 8)
    y = y + .16 * np.pad(burst(r, .03, .004, 500, 3200), (0, max(0, len(y) - int(.03 * SR))))[:len(y)]
    y = np.tanh(1.9 * y * np.exp(-t * 1.04))                                   # driven a little, so a phone lets you hear the bass too
    return fade(y, .001, .03)


def _pink(r, n, slope):
    f = np.fft.rfftfreq(n, 1 / SR)
    y = np.fft.irfft(np.fft.rfft(r.normal(size=n)) / np.maximum(f, 40) ** slope, n)
    return y / y.std()


def _ring(x, f, width):
    """Lets x sound through a hollow of pitch f."""
    k = np.exp(-np.pi * width / SR)
    y = lfilter([1 - k], [1, -2 * k * np.cos(PI2 * f / SR), k * k], x)
    return y / (y.std() + 1e-9)


# the numbers in the next sounds were searched for until a sound recogniser heard the right thing
def _snap(r):
    """Two fingers, in a small room."""
    room = filt(r.normal(size=int(.32 * SR)), "band", [700, 4500]) * np.exp(-clock(.32) / .069)
    return layer((burst(r, .05, .0084, 1108, 4403), 0, .004), (struck(r, 1707, (1, 2.108, 2.7), .0104, .08), -5.7, .004), (burst(r, .02, .0015, 2500, 9000), -16, 0), (room, -17.5, .010))


def _brass(r, notes, d=.5, fall=0.):
    """A row of trumpets: one short chord."""
    t, y = clock(d), 0
    bend = (1 - .05 * np.exp(-t / .02)) * (1 - fall * np.clip((t - d * .5) / (d * .5), 0, 1) ** 2)
    for m in notes:
        f = 440 * 2 ** ((m - 69) / 12)
        for c in (.99722, 1.00278):
            ph = np.cumsum(f * c * bend * (1 + .004 * np.sin(PI2 * 5.4 * t + f) * np.clip(t / .15, 0, 1))) / SR + r.uniform()
            wide = np.interp(t, [0, .03, .11, d], [1.5, 5, 3.5, 2])
            y = y + sum(np.sin(PI2 * k * ph) / k ** .889 * np.clip(wide - k + 1, 0, 1) for k in range(1, 7) if f * k < 15000)
    y = y * np.interp(t, [0, .03, .08, d * .75, d], [0, 1, .85, .6, 0])
    y /= np.abs(y).max()
    return y + .135 * filt(y, "band", [1776, 3552])


def _rattle(r):
    """A locked door that will not open."""
    out, a = [], 0.
    while a < .5:
        out += [(struck(r, 90 * r.uniform(.94, 1.06), WOOD, .048, .16, .69), -5 * r.uniform(), a), (burst(r, .04, .0068, 200, 1388), 2 - 3 * r.uniform(), a), (struck(r, 2023 * r.uniform(.95, 1.05), METAL, .0268, .07, .7), -14.6 - 4 * r.uniform(), a + .012)]
        a += .102 * r.uniform(.85, 1.15)
    return layer(*out)


def _ratchet(r):
    """A wrench at work."""
    return layer(*[(layer((struck(r, 3934 * r.uniform(.97, 1.03), METAL, .0035, .05, .7), 0, 0), (burst(r, .02, .004, 4073, 11000), 5.2, 0)), -3 * r.uniform(), .0182 * i) for i in range(13)])


def _rasp(r):
    """One stroke of a file on metal: a rough hiss that climbs, with a little of the metal ringing in it."""
    d = r.uniform(.20, .23)
    n = int(d * SR)
    rough = np.interp(np.arange(n), np.linspace(0, n, 19), r.uniform(.65, 1.35, 19))
    x = air(r, d, 1500, r.uniform(3900, 4500), .65, .6)
    m = sum(filt(r.normal(size=n), "band", [f * .985, f * 1.015]) * g for f, g in ((2350, 1.), (3900, .8), (5600, .5)))
    return (x / x.std() + .25 * m / m.std() * np.sin(np.pi * np.linspace(0, 1, n))) * rough


def _creak(r, d=.65):
    """An old hinge."""
    t = clock(d)
    f = np.interp(t, np.linspace(0, d, 7), 397 * r.uniform(.98, 1.02, 7)) * np.interp(t, [0, d * .5, d], [1, 1.684, 1.6])
    ph = np.cumsum(f) / SR
    x = np.exp(-(ph % 1) * 8.27)
    x = (x - x.mean()) * r.uniform(.4, 1, int(ph[-1]) + 2)[ph.astype(int)]
    y = 0
    for c, g in ((789, 1), (1287, .9), (2139, .7), (3079, .5)):
        q = filt(x, "band", [c * .84, c * 1.16])
        y = y + g * q / (q.std() + 1e-9)
    return y * np.interp(t, [0, .04, d * .8, d], [0, 1, .8, 0])


def _wings(r, d=1.1):
    """Pigeons going up."""
    n, y = int(d * SR), 0
    t = np.arange(n) / SR
    for a, rate, g in ((0, 7.2, 1.), (.37, 8.6, .22)):
        ph = np.cumsum(rate * (1 + .05 * np.interp(t, np.linspace(0, d, 9), r.normal(size=9)))) / SR + a
        beat = np.clip(np.sin(PI2 * ph), 0, 1) ** 2.775 + .42 * np.clip(-np.sin(PI2 * ph + .4), 0, 1) ** 2.775
        y = y + g * filt(filt(_pink(r, n, 1.2), "high", 375), "low", 900) * beat * np.exp(-t * .84)
    return y


def _hoot(r):
    """An owl: it is night."""
    out = []
    for a, d, f in ((0, .113, 309), (.162, .365, 300)):
        t = clock(d)
        ph = PI2 * np.cumsum(f * (1 + .09 * np.sin(np.pi * t / d) + .004 * np.sin(PI2 * 6 * t))) / SR
        n = filt(r.normal(size=len(t)), "band", [240, 720])
        out.append(((np.sin(ph) + .236 * np.sin(2 * ph) + .077 * n / n.std()) * np.sin(np.pi * t / d) ** 1.06, 0, a))
    return layer(*out)


def _chirp(r):
    """Birds: it is morning."""
    out = []
    for a in (0, .11, .19, .33, .41):
        t = clock(r.uniform(.05, .08))
        d = t[-1]
        out.append((np.sin(PI2 * np.cumsum(r.uniform(3300, 4300) * (1 + .22 * np.sin(np.pi * t / d * r.uniform(1, 2.4)))) / SR) * np.sin(np.pi * t / d), r.uniform(-6, 0), a))
    return layer(*out)


def _snore(r, d=.996):
    """One breath in, through a big nose."""
    t = clock(d)
    ph = np.cumsum(np.interp(t, np.linspace(0, d, 9), 53.9 * np.exp(r.normal(size=9) * .0247)) * np.interp(t, [0, d], [1.054, 1])) / SR
    flap = np.exp(-(ph % 1) * 5.858) * r.uniform(.845, 1, int(ph[-1]) + 2)[ph.astype(int)]
    x = flap * _pink(r, len(t), 0.) + .167 * (flap - flap.mean())
    y = _ring(x, 283, 99) + .96 * _ring(x, 1348, 337) + .7 * _ring(x, 3130, 626)
    return y * np.interp(t, [0, d * .23, d * .85, d], [0, 1, .9, 0]) ** 1.3


def _footstep(r):
    """A leather heel on stone."""
    return layer((struck(r, r.uniform(116, 128), HARD, .03, .1, .7), 0, 0), (burst(r, .05, .0063, 691, 3609), -7, 0), (burst(r, .12, .0191, 300, 2587), -12, .048), (struck(r, 60, WOOD, .03, .12, .5), -2, 0))


def _mandolin(r, notes=(57, 62, 65, 69, 74, 77)):
    """Four pairs of steel strings and a pick: once over all of them, then a quick tremble on the highest two."""
    n = int(1.5 * SR)
    y = np.zeros(n)

    def put(m, d, at, g):
        t, x = clock(d), 0
        for c in (1., 1 + .00294 * r.uniform(.6, 1.4)):                        # every string has a twin that is never quite in tune
            f = 440 * 2 ** ((m - 69) / 12) * c
            x = x + sum(np.sin(np.pi * k * .1536) / k ** .521 * np.sin(PI2 * f * k * t * (1 + 2.9e-5 * k * k) + r.uniform(0, 6)) * np.exp(-t * (3.63 + .412 * k)) for k in range(1, 34) if f * k < 16000)
            x = x + .716 * burst(r, d, .0014, 1800, 9000)
        x = x * g * np.minimum(t / .0006, 1)
        i = int(at * SR)
        y[i:i + len(x)] += x[:n - i]
    for i, m in enumerate(notes):
        put(m, 1., .010 * i, 1.)
    a = .16
    while a < 1.35:
        put(notes[-1], .3, a, .616 * r.uniform(.8, 1))
        put(notes[-2], .3, a + .004, .37)
        a += 1 / 9.15
    return filt(y + 1.49 * (filt(y, "band", [323, 517]) + .6 * filt(y, "band", [985, 1478])), "high", 150)      # and a small wooden body


def _nib(r, d=.6):
    """A steel pen writes a word."""
    t, y = clock(d), 0
    w = np.clip(np.interp(t, np.linspace(0, d, 12), r.uniform(-.37, 1., 12)), 0, 1)
    for lo, hi, g in ((1948, 3507, 1.), (5735, 9175, 5.91), (748, 1196, .84)):
        x = filt(r.normal(size=len(t)), "band", [lo, hi])
        y = y + g * x / x.std()
    y = y * w ** 1.56 * np.interp(t, [0, .02, d - .06, d], [0, 1, 1, 0])
    k, j = burst(r, .02, .0018, 716, 7000) * 39, int(r.uniform(0, d - .03) * SR)   # it lifts and comes down again
    y[j:j + len(k)] += k[:len(y) - j]
    return y


def _cannon(r):
    """A big gun: the crack, the thump in the chest, and the roll over the water."""
    t = clock(1.5)
    thump = np.sin(PI2 * np.cumsum(38 + 74 * np.exp(-t / .045)) / SR) * np.exp(-t / .24)
    roar = filt(filt(r.normal(size=len(t)), "low", 1500), "high", 45) * (np.exp(-t / .13) + .16 * np.exp(-t / .55))
    return layer((np.tanh(2.2 * thump), 0, 0), (np.tanh(1.6 * roar / roar.std()) * np.exp(-t / .30), -3, 0), (burst(r, .1, .014, 600, 7500), -5, 0), (filt(roar, "low", 320), -12, .22))


def _incoming(r, d=.80):
    """Something round and heavy comes closer: a whistle that falls."""
    t = clock(d)
    f = 2350 * (880 / 2350) ** (t / d) * (1 + .006 * np.sin(PI2 * 9 * t))
    x = filt(r.normal(size=len(t)), "band", [900, 4200])
    return (np.sin(PI2 * np.cumsum(f) / SR) + .14 * x / x.std()) * (.12 + .88 * (t / d) ** 1.7) * np.minimum((d - t) / .015, 1)


def _gull(r, calls=3):
    """A sea gull that has an opinion."""
    out, a = [], 0.
    for i in range(calls):
        d = .416 * r.uniform(.9, 1.1)
        t = clock(d)
        f = np.interp(t / d, [0, .082, .306, 1], np.array([1199, 1805, 1696, 1541]) * r.uniform(.96, 1.05))
        ph = np.cumsum(f * (1 + .0855 * np.sin(PI2 * 36.2 * t) + .01 * np.interp(t, np.linspace(0, d, 12), r.normal(size=12)))) / SR
        x = sum(np.sin(PI2 * k * ph) / k ** .311 for k in range(1, 9))
        n = filt(r.normal(size=len(t)), "band", [1500, 6200])
        y = _ring(x, 1153, 500) + 1.214 * _ring(x, 3786, 700) + .183 * n / n.std()
        out.append((y * np.minimum(t / .018, 1) * np.minimum((d - t) / .07, 1), -2.5 * (i % 2), a))
        a += d + r.uniform(.04, .08)
    return layer(*out)


def _drip(r):
    """One drop falls into a puddle."""
    t = clock(.2)
    b = np.sin(PI2 * np.cumsum(252 + 657 * np.clip(t / .0895, 0, 1) ** 2.08) / SR) * np.exp(-t / .0441) * np.minimum(t / .001, 1)
    return layer((burst(r, .05, .0022, 1200, 9000), -10.3, 0), (b, 0, .0215), (b[:int(.1 * SR)], -12.8, .0755), (_bubbles(r, .3, 600, 1800, 30, 0.), -14.9, .03))


def _clap(r, f=None):
    """One pair of hands: they never land quite flat, so it is four little hits in a row."""
    t, e = clock(.12), 0
    f = f or np.exp(r.uniform(np.log(870), np.log(2567)))
    for d in (0, *np.sort(r.uniform(0, .0031, 3))):
        e = e + (t >= d) * np.exp(-np.clip(t - d, 0, None) / .0108) * r.uniform(.5, 1)
    c = (_ring(r.normal(size=len(t)), f, f / 5.8) + .35 * _ring(r.normal(size=len(t)), 2.1 * f, f / 2.9)) * e * np.minimum(t / .0006, 1)
    return c / np.abs(c).max()


def _hall(r, y, level=.83, ring=.32):
    """The big room around a sound."""
    n = len(y)
    k = filt(r.normal(size=int(ring * 3 * SR)), "band", [350, 5700]) * np.exp(-clock(ring * 3)[:int(ring * 3 * SR)] / ring)
    w = np.fft.irfft(np.fft.rfft(y, 2 * n) * np.fft.rfft(k, 2 * n), 2 * n)[:n]
    return y / y.std() + level * w / w.std()


def _applause(r, dur):
    """Fifteen people clapping in a hall, more or less together."""
    y = np.zeros(int((dur + 1) * SR))
    for j in range(15):
        a, step, g, f = r.uniform(0, .35) * .63 + .02 * j, .347 * (1 + r.uniform(-.12, .18) * .63), r.uniform(.4, 1), np.exp(r.uniform(np.log(870), np.log(2567)))
        while a < dur:
            c, i = _clap(r, f) * g * r.uniform(.7, 1), int(a * SR)
            y[i:i + len(c)] += c[:len(y) - i]
            a += step * r.uniform(.95, 1.05)
    return _hall(r, y[:int(dur * SR)])


def _trumpeting(r, d=1.3):
    """An elephant."""
    t = clock(d)
    f = np.interp(t, [0, .10, .30, .80, d], [226, 530, 583, 541, 502]) * (1 + .053 * np.sin(PI2 * 32.4 * t + 2 * _slow(r, len(t), 5)) + .025 * _slow(r, len(t), 17))
    ph = np.cumsum(f) / SR
    y = sum(np.sin(PI2 * k * ph + .116 * k * _slow(r, len(t), 60)) / k ** .5 for k in range(1, 20)) + .79 * sum(np.sin(PI2 * (k + .5) * ph) / k ** .5 for k in range(1, 14))
    n = filt(r.normal(size=len(t)), "band", [900, 7000])
    y = np.tanh(2.26 * y / y.std() * (1 + .74 * np.sin(PI2 * 68 * t))) + .1 * n / n.std()
    y = _ring(y, 1387, 350) + .9 * _ring(y, 1770, 500) + .6 * _ring(y, 4358, 900)
    return y * np.interp(t, [0, .03, .12, .85, d], [0, .7, 1, .9, 0])


def _slow(r, n, hz):
    """A line that wanders slowly between -1 and 1."""
    k = int(n / SR * hz) + 3
    return np.interp(np.arange(n), np.linspace(0, n, k), r.uniform(-1, 1, k))


HITS = {
    "cannon": _cannon,
    "incoming": _incoming,
    "gull": _gull,
    "drip": _drip,
    "whoosh": lambda r: air(r, r.uniform(.6, .8), 420, r.uniform(1700, 2600), .5, 1.8, .15),
    "whoosh_big": lambda r: air(r, r.uniform(.95, 1.15), 170, r.uniform(900, 1250), .52, 2., .12),
    "swish": lambda r: air(r, r.uniform(.23, .31), 900, r.uniform(3800, 5200), .48, 1.6, .1),
    "paper": lambda r: layer((air(r, .13, 1500, 6500, .62, 1.1, .85), 0, 0), (struck(r, 300, HARD, .014, .08), -7, .07)),
    "thud": lambda r: layer((struck(r, r.uniform(105, 135), WOOD, .058, .34), 0, 0), (burst(r, .12, .011, 160, 2300), -5, 0)),
    "land": lambda r: layer((struck(r, r.uniform(78, 92), WOOD, .05, .26, .55), 0, 0), (struck(r, r.uniform(92, 106), WOOD, .045, .2, .55), -4, .025), (burst(r, .14, .024, 250, 2300), -8, 0)),
    "slam": lambda r: layer((struck(r, r.uniform(66, 82), WOOD, .095, .55, .76), 0, 0), (burst(r, .2, .02, 90, 3400), -3, 0), (struck(r, 210, WOOD, .05, .3), -8, .012)),
    "crash": _crash,
    "bonk": lambda r: layer((struck(r, r.uniform(520, 760), (1, 2.02, 3.9, 5.2), .06, .3), 0, 0), (burst(r, .05, .006, 900, 6000), -5, 0)),
    "boing": lambda r: _boing(r, r.uniform(104, 160), r.uniform(.4, 1.3)),
    "pop": lambda r: _pop(r, r.uniform(320, 400), r.uniform(950, 1150), .02),
    "pop_deep": lambda r: _pop(r, r.uniform(150, 190), r.uniform(430, 510), .036),
    "click": lambda r: layer((struck(r, r.uniform(850, 1100), HARD, .014, .12, .78), 0, 0), (burst(r, .03, .003, 1200, 8000), -8, 0)),
    "button": lambda r: layer((struck(r, r.uniform(330, 470), HARD, .024, .12, .78), 0, 0), (struck(r, 600, HARD, .014, .08), -9, .08)),
    "clank": lambda r: layer((struck(r, r.uniform(780, 980), METAL, .11, .6, .75), 0, 0), (burst(r, .03, .003, 2000, 9000), -5, 0)),
    "ding": lambda r: struck(r, r.uniform(1250, 1500), (1, 2.0, 3.01, 4.2), .5, 1.2, .5),
    "sparkle": lambda r: layer(*[(struck(r, f, (1, 2.7), .12, .4, .5), -3 * i % 5, .05 * i) for i, f in enumerate((1568, 2093, 2637, 3136, 4186))]),
    "slap": lambda r: layer((burst(r, .1, .013, 520, 4200), 0, 0), (struck(r, 210, HARD, .024, .14, .6), -3, 0)),
    "buzzer": _buzz,
    "confetti": _confetti,
    "tick": lambda r: struck(r, r.uniform(1700, 2100), HARD, .008, .05, .8),
    "cluck": lambda r: layer((_cluck(r, r.uniform(470, 560)), -2, 0), (_cluck(r, r.uniform(560, 700)), 0, r.uniform(.13, .17))),
    "splash": lambda r: layer((burst(r, .5, .09, 700, 9000), 0, 0), (_bubbles(r, .5, 200, 700, 60, 0.), -6, .04)),
    "screech": lambda r: (lambda t: filt(sum(np.sign(np.sin(PI2 * np.cumsum(f * (1 + .03 * np.sin(PI2 * 31 * t))) / SR)) for f in (1180, 1510, 1960)) + 2 * r.normal(size=len(t)), "band", [900, 5200]) * np.minimum(t / .03, 1) * np.exp(-t / .4))(clock(.7)),
    "squirt": _squirt,
    "gulp": _gulp,
    "chomp": _chomp,
    "slurp": _slurp,
    "cork": _cork,
    "splat": _splat,
    "stretch": _stretch,
    "coin_spin": _coin_spin,
    "snap": _snap,
    "brass": lambda r: _brass(r, (62, 65, 69, 73)),
    "brass_shock": lambda r: layer((_brass(r, (50, 56, 62, 65, 68, 71, 74), .62, .04), 0, 0), (burst(r, .6, .16, 2500, 12000), -16, 0), (struck(r, 62, WOOD, .16, .7, .5), -5, 0)),
    "rattle": _rattle,
    "ratchet": _ratchet,
    "rasp": _rasp,
    "creak": _creak,
    "wings": _wings,
    "hoot": _hoot,
    "chirp": _chirp,
    "snore": _snore,
    "footstep": _footstep,
    "mandolin": _mandolin,
    "nib": _nib,
    "clap": _clap,
    "elephant": _trumpeting,
}
BEDS = {
    "sea": lambda r, d: (lambda n: filt(_pink(r, n, .8), "band", [140, 5200]) * (.35 + .65 * np.clip(np.interp(np.arange(n), np.linspace(0, n, int(d * 1.6) + 4), r.uniform(0, 1, int(d * 1.6) + 4)), 0, 1) ** 1.4))(int(d * SR)),
    "lava": lambda r, d: _bubbles(r, d, 90, 260, 16, .4),
    "crowd": _crowd,
    "applause": _applause,
    "wind": lambda r, d: filt(r.normal(size=int(d * SR)), "band", [180, 900]) * (1 + .5 * np.interp(np.arange(int(d * SR)), np.linspace(0, d * SR, int(d * 2) + 3), r.uniform(-1, 1, int(d * 2) + 3))),
    "rain": lambda r, d: filt(r.normal(size=int(d * SR)), "band", [1200, 9000]),
    "propeller": lambda r, d: _motor(r, d, 62),
    "motor": lambda r, d: _motor(r, d, 138),
    "hens": lambda r, d: layer((np.zeros(int(d * SR)) + 1e-6, -80, 0), *[(_cluck(r, r.uniform(440, 720)), r.uniform(-14, 0), a) for a in np.sort(r.uniform(0, max(.2, d - .3), int(d * 5) + 1))])[:int(d * SR)],
}


def sound(name, take=1, pitch=1.):
    if name not in HITS:
        raise SystemExit(f'There is no sound called "{name}". You have: {", ".join(HITS)}')
    x = HITS[name](np.random.default_rng(zlib.crc32(f"{name}{take}".encode())))
    x = fade(pitched(x, pitch))
    return x / np.abs(x).max()


# ---------------------------------------------------------------- music
def _note(f, d, wave, ring):
    t = clock(d)
    p = f * t
    w = {"square": np.sign(np.sin(PI2 * p)) * .5 + .3 * np.sin(PI2 * p), "tri": 2 * np.abs(2 * (p % 1) - 1) - 1, "saw": 2 * (p % 1) - 1, "pluck": np.sin(PI2 * p) + .4 * np.sin(2 * PI2 * p)}[wave]
    return fade(w * np.exp(-t * ring) * np.minimum(1, t / .004), .001, .012)


def _reed(notes, d):
    """An accordion: rows of reeds that are never quite in tune."""
    t, y = clock(d), 0
    for m in notes:
        f = 440 * 2 ** ((m - 69) / 12)
        for c, g in ((1.0056, 1.), (.9944, .9), (.5, .61), (2., .53)):
            y = y + g * sum(np.sin(PI2 * k * f * c * t + k * 1.3) / k ** .78 for k in range(1, 16) if f * c * k < 13000)
    return y * np.interp(t, [0, min(.04, d * .3), d * .85, d], [0, 1, .8, 0]) / max(1, len(notes)) ** .6


def _whistle(r, keys, dur):
    """Somebody with a clear conscience whistles. keys: (when, how long, note)."""
    n = int(dur * SR)
    t, f, g = clock(dur), np.zeros(n), np.zeros(n)
    for a, d, m in keys:
        i, j = int(a * SR), min(n, int((a + d) * SR))
        if i < n:
            f[i:j] = 440 * 2 ** ((m - 69) / 12)
            u = np.arange(j - i) / SR
            g[i:j] = np.minimum(1, u / .018) * np.minimum(1, (d - u) / .03).clip(0)
    f = np.where(f > 0, f, np.nan)
    ok = np.flatnonzero(~np.isnan(f))
    f = np.interp(np.arange(n), ok, f[ok])
    f = np.exp(filt(np.pad(np.log(f), (2000, 0), "edge"), "low", 8, 1)[2000:])                     # it slides from note to note
    ph = PI2 * np.cumsum(f * (1 + .018 * np.sin(PI2 * 5.7 * t))) / SR
    x = filt(r.normal(size=n), "band", [1783, 4636])
    return (np.sin(ph) + .044 * x / x.std()) * g


def _jazz(name, dur):
    """A small band in a cellar, 156 beats a minute, all in the same key and time so the tunes can follow one another:
    heist = walking bass, brushes and snapping fingers; paris = an accordion; stroll = the bass and somebody who whistles; hush = nobody dares to breathe."""
    r, n, B = np.random.default_rng(11), int(dur * SR), .385
    y, hz = np.zeros(n), lambda m: 440 * 2 ** ((m - 69) / 12)

    def put(x, beat, g):
        i = int(beat * B * SR)
        if i < n:
            y[i:i + len(x)] += x[:n - i] * g
    norm = lambda x: x / np.abs(x).max()
    beats = int(np.ceil(dur / B))
    ride = lambda a: norm(layer((filt(r.normal(size=int(.09 * SR)), "high", 5200) * np.exp(-clock(.09) / .022) * np.minimum(clock(.09) / .003, 1), 0, 0)))
    brush = lambda: norm(air(r, .17, 1400, 5200, .45, 1.1, .3))
    vibe = lambda m: (lambda t: (np.sin(PI2 * hz(m) * t) + .22 * np.sin(PI2 * hz(m) * 3.99 * t) * np.exp(-t * 9)) * (1 + .35 * np.sin(PI2 * 6.2 * t)) * np.exp(-t * 2.6) * np.minimum(t / .002, 1))(clock(.95))
    minor = [38, 41, 43, 44, 45, 48, 45, 44, 43, 46, 45, 43, 41, 40, 38, 37]
    major = [38, 42, 45, 47, 50, 47, 45, 42, 43, 47, 50, 49, 45, 43, 42, 40]
    if name in ("heist", "stroll"):
        walk = minor if name == "heist" else major
        for i in range(beats):
            put(norm(_gut(r, hz(walk[i % 16]), .42)), i, .95)
            if i % 8 in (3, 6):
                put(norm(_gut(r, hz(walk[(i + 1) % 16] + (1 if i % 8 == 3 else -1)), .15)), i + 2 / 3, .5)
            put(ride(i), i, .16)
            if i % 2:
                put(ride(i), i + 2 / 3, .11)
                put(norm(_snap(r)), i, .42)
                put(brush(), i - .06, .15)
        if name == "heist":
            for i in range(0, beats, 8):
                for m in (65, 69, 73, 76):
                    put(vibe(m), i + 5 + 2 / 3, .085)
                for m in (64, 67, 70, 74):
                    put(vibe(m), i + 7 + 2 / 3, .07)
        else:
            line = [(0, .6, 81), (2 / 3, .3, 78), (1, .62, 74), (5 / 3, .3, 76), (2, .3, 78), (2.33, .3, 79), (2.67, .3, 81), (3, 1., 83), (4.33, .3, 81), (4.67, .3, 79), (5, .62, 78), (5.67, .3, 76), (6, 1.3, 74), (7.5, .4, 69)]
            put(_whistle(r, [((8 * q + a) * B, d * B, m) for q in range(beats // 8 + 1) for a, d, m in line], dur), 0, .20)
    elif name == "paris":
        run = [69, 74, 78, 81, 78, 74, 76, 79, 78, 76, 74, 73, 71, 74, 79, 83, 79, 74, 73, 76, 81, 79, 76, 73]
        for i in range(beats):
            root, chord = ((38, (57, 62, 66)), (45, (57, 61, 67)), (43, (55, 59, 62)), (45, (57, 61, 64)))[i // 2 % 4]
            put(norm(_gut(r, hz(root if i % 2 == 0 else root + 7 - 12 * (root > 41)), .36)), i, .9)
            for k in (1, 2):
                put(_reed(chord, .10), i + k / 3, .055)
            for k in range(3):
                put(_reed((run[(i * 3 + k) % 24],), B / 3 * (1.05 if k < 2 else .9)), i + k / 3, .085 if k else .11)
    else:                                                                                        # hush
        for i in range(beats):
            if i % 2 == 0:
                put(norm(_gut(r, hz(38 if i % 4 == 0 else 37), .5)), i, .7)
            if i % 4 == 1:
                for m in (62, 65, 71):
                    put(vibe(m), i + 2 / 3, .05)
    return y


def _mourning(dur, beat=.5):
    """Somebody important has died: a slow march for a harmonium and one drum."""
    n = int(dur * SR)
    y = np.zeros(n)
    top = [(58, 1), (58, .75), (58, .25), (58, 1), (61, .75), (60, .25), (60, .75), (58, .25), (58, .75), (57, .25), (58, 2)]
    a, r = 0., np.random.default_rng(5)
    for m, d in top * (int(dur / (8 * beat)) + 1):
        i = int(a * SR)
        if i >= n:
            break
        x = _reed((m, m - 12), max(d * beat * .96, .1)) + .8 * _reed((m - 24,), max(d * beat * .96, .1))
        y[i:i + len(x)] += x[:n - i] * .2
        if d >= .75:
            k = layer((struck(r, 58, WOOD, .11, .5, .5), 0, 0), (burst(r, .1, .02, 90, 700), -8, 0))
            y[i:i + len(k)] += k[:n - i] * .5
        a += d * beat
    return y


def _march(dur, beat=.36):
    """Soldiers: a deep drum on every step, a field drum that never stops rolling, and a small wooden flute."""
    r, n = np.random.default_rng(9), int(dur * SR)
    y = np.zeros(n)

    def put(x, t, g):
        i = int(t * SR)
        if i < n:
            y[i:i + len(x)] += x[:n - i] * g
    t = clock(.30)
    deep = np.sin(PI2 * (54 * t + 1.6 * (1 - np.exp(-t * 40)))) * np.exp(-t * 11)
    t = clock(.15)
    tap = lambda: (filt(r.normal(size=len(t)), "band", [1100, 7600]) * np.exp(-t * 34) + .55 * np.sin(PI2 * 205 * t) * np.exp(-t * 42)) * .8
    roll = [(0, 1.), (.5, .5), (.75, .42), (1, .86), (1.25, .34), (1.5, .58), (1.75, .40), (2, 1.), (2.5, .5), (2.75, .42), (3, .9), (3.125, .3), (3.25, .36), (3.375, .42), (3.5, .5), (3.625, .58), (3.75, .66), (3.875, .74)]
    tune_ = [(0, .75, 86), (.75, .25, 88), (1, .5, 90), (1.5, .5, 93), (2, .75, 91), (2.75, .25, 90), (3, 1., 88), (4, .75, 90), (4.75, .25, 91), (5, .5, 93), (5.5, .5, 98), (6, .5, 95), (6.5, .5, 93), (7, 1., 90),
             (8, .75, 91), (8.75, .25, 90), (9, .5, 88), (9.5, .5, 91), (10, .75, 90), (10.75, .25, 88), (11, 1., 86), (12, .5, 85), (12.5, .5, 88), (13, .5, 93), (13.5, .5, 91), (14, 1., 86), (15, .5, 81), (15.5, .5, 85)]
    for b in range(0, int(dur / beat) + 1, 4):
        put(deep, b * beat, .9), put(deep, (b + 2) * beat, .75)
        for a, g in roll:
            put(tap(), (b + a) * beat + r.uniform(-.003, .003), .34 * g)
    for b in range(0, int(dur / beat) + 1, 16):
        for a, d, m in tune_:
            q = clock(max(d * beat * .88, .05))
            f = 440 * 2 ** ((m - 69) / 12)
            ph = PI2 * np.cumsum(f * (1 + .006 * np.sin(PI2 * 5.5 * q) * np.minimum(q / .15, 1))) / SR
            x = (np.sin(ph) + .30 * np.sin(2 * ph) + .10 * np.sin(3 * ph) + .05 * filt(r.normal(size=len(q)), "band", [f * .8, min(f * 1.3, 20000)])) * np.minimum(q / .012, 1) * np.minimum((q[-1] - q) / .02, 1).clip(0)
            put(x, (b + a) * beat, .17)
    return y


def tune(name, dur):
    """Little loops. bouncy = a game, chase = trouble, sneaky = a plan, royal = kings and other important people.
    mourning = a funeral, march = soldiers. And a small jazz band (see _jazz): heist, paris, stroll, hush."""
    if name in ("heist", "paris", "stroll", "hush"):
        return _jazz(name, dur)
    if name == "mourning":
        return _mourning(dur)
    if name == "march":
        return _march(dur)
    r, n = np.random.default_rng(4), int(dur * SR)
    y, hz = np.zeros(n), lambda m: 440 * 2 ** ((m - 69) / 12)

    def put(x, t, g):
        i = int(t * SR)
        if i < n:
            y[i:i + len(x)] += x[:n - i] * g
    t = clock(.16)
    kick = np.sin(PI2 * (48 * t + 26 * (1 - np.exp(-t * 34)))) * np.exp(-t * 22)
    t = clock(.13)
    snare = (filt(r.normal(size=len(t)), "high", 1500) * .5 + .4 * np.sin(PI2 * 190 * t)) * np.exp(-t * 30)
    t = clock(.04)
    hat = filt(r.normal(size=len(t)), "high", 7000) * np.exp(-t * 90) * .5
    beat = dict(bouncy=.3947, chase=.345, sneaky=.52, royal=.30)[name]
    if name == "bouncy":
        chords, tops = [60, 57, 65, 67], [72, 76, 79, 76, 84, 79, 76, 74, 72, 76, 81, 79, 76, 72, 74, 76]
        for i in range(int(dur / (beat / 2)) + 1):
            root, a = chords[i // 8 % 4], i * beat / 2
            put(_note(hz(tops[i % 16] + (root - 60 if root != 67 else 2)), .16, "square", 11), a, .16)
            put(_note(hz(root - 24), .18, "tri", 6), a, .3 if i % 2 else .5)
            put(hat, a + beat / 4, .3)
            if i % 2 == 0:
                put(snare if i % 4 else kick, a, .5 if i % 4 else .8)
    elif name == "chase":
        chords = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 56, 59)]
        for i in range(int(dur / (beat / 4)) + 1):
            c, a = chords[i // 8 % 4], i * beat / 4
            put(_note(hz(c[0] - 24), .085, "saw", 8), a, .42)
            if i % 4 == 0: put(kick, a, 1.)
            if i % 8 == 4: put(snare, a, .8)
            if i % 2: put(hat, a, .45)
            else: put(_note(hz((c[0], c[1], c[2], c[1] + 12)[i // 2 % 4] + 12), .15, "square", 9), a, .17)
    elif name == "sneaky":
        walk = [45, 48, 52, 51, 50, 53, 57, 56]
        for i in range(int(dur / (beat / 2)) + 1):
            a = i * beat / 2 + (beat * .08 if i % 2 else 0)
            if i % 2 == 0: put(_note(hz(walk[i // 2 % 8]), .3, "pluck", 7), a, .7)
            else: put(_note(hz(walk[i // 2 % 8] + 24), .12, "pluck", 16), a, .22)
            put(hat, a, .25)
            if i % 4 == 2: put(snare, a, .22)
    elif name == "royal":                                                                       # a minuet on a harpsichord
        top = [(74, 0, 79, 0, 83, 81), (79, 0, 78, 79, 74, 0), (76, 0, 79, 0, 84, 83), (81, 83, 79, 0, 74, 0), (72, 0, 76, 0, 81, 79), (78, 79, 81, 0, 74, 0), (83, 81, 79, 78, 79, 81), (78, 0, 74, 76, 78, 0)]
        low = [(43, 59, 62), (47, 62, 67), (48, 64, 67), (43, 59, 62), (45, 60, 64), (50, 60, 66), (50, 62, 67), (50, 60, 66)]

        def pluck(m, d):
            t, v = clock(d), .072 * burst(r, d, .002, 1500, 9000)
            for stop, g in ((1, 1), (1.0015, .8), (2.001, .066)):                                # two strings for every key, and a little of the octave
                f = hz(m) * stop
                v = v + g * sum(np.sin(np.pi * k * .236) * np.sin(PI2 * f * k * t * (1 + 3e-5 * k * k)) / k ** .361 * np.exp(-t * (2.1 + .12 * k)) for k in range(1, 28) if f * k < 17000)
            return fade(v, .0004, .03)
        for i in range(int(dur / beat) + 1):
            bar, n3, a = i // 3 % 8, i % 3, i * beat
            put(pluck(low[bar][n3], .34 if n3 else .7), a, .20 if n3 else .42)
            for h in (0, 1):
                m = top[bar][n3 * 2 + h]
                if m:
                    put(pluck(m, .42), a + h * beat / 2, .34 if h == 0 else .26)
    return y


# ---------------------------------------------------------------- the mix
def _duck(v, n):
    """How loud the voice is, as a slow 0..1 curve. Music and effects step back by it."""
    k = int(.01 * SR)
    z = np.array([np.abs(v[i:i + k]).max(initial=0) for i in range(0, n, k)])
    o, q = np.zeros(len(z)), 0.
    for i, s in enumerate(z):
        w = min(1, s / .12)
        q += (w - q) * (.5 if w > q else .07)
        o[i] = q
    return np.interp(np.arange(n), np.arange(len(z)) * k, o)


def rms(x):
    loud = x[np.abs(x) > .01]
    return np.sqrt((loud ** 2).mean()) if len(loud) else 1.


def even(v, words, low=4.5, most=8.):
    """Lifts the words the narrator swallows. A word may be `low` dB quieter than the usual word, not more, and nothing is lifted by more than `most` dB.
    Voices drop at the end of a sentence, and that is often the word that matters."""
    if len(words) < 4:
        return v
    band, step = filt(filt(v, "high", 250), "low", 6000), int(.02 * SR)
    loud = []
    for w in words:
        x = band[int(w["s"] * SR):max(int(w["e"] * SR), int(w["s"] * SR) + 2 * step)]
        e = np.sort([np.mean(x[i:i + step] ** 2) for i in range(0, len(x) - step + 1, step)])[::-1]
        loud.append(10 * np.log10(np.mean(e[:max(round(len(e) * .6), 1)]) + 1e-9) if len(e) else np.nan)        # the loud part of the word: a stop in the middle doesn't count
    up = np.nan_to_num(np.clip(np.nanmedian(loud) - low - np.array(loud), 0, most))
    t, g = [0.], [up[0]]
    for w, u in zip(words, up):
        t += [max(w["s"] - .01, t[-1] + .001), max(w["e"] - .02, w["s"] + .02)]
        g += [u, u]
    return v * 10 ** (np.interp(np.arange(len(v)) / SR, np.maximum.accumulate(t), g) / 20)


def spoken(project, n):
    """The voice the way it goes into the mix."""
    voice = np.zeros(n)
    if (project.dir / "voice.wav").exists():
        v = even(load(project.dir / "voice.wav"), project.words)[:n]
        i = int(project.cfg.get("voice_at", 0) * SR)
        v = v[:n - i]
        voice[i:i + len(v)] = v / rms(v) * 10 ** (-17.5 / 20)
    return voice


def drowned(project):
    """Which effects are louder than the words they fall on? `db` is only the highest peak: a deep pop is far louder than a thud with the same number.
    -> [(second, sound, by how many dB)]"""
    n, k, out = int(project.seconds * SR), int(.05 * SR), []
    voice = spoken(project, n)

    def ear(x):                                                                # 50 ms at a time, without the deep and the very high part that a phone doesn't play
        x = filt(filt(x, "high", 250), "low", 6000)
        return np.array([10 * np.log10(np.mean(x[i:i + k] ** 2) + 1e-10) for i in range(0, max(len(x) - k, 1), k // 2)])
    said, back = ear(voice), _duck(voice, n)
    if said.max() < -60:
        return out
    usual = np.percentile(said[said > -60], 75)
    for c in project.read("sounds.json", {}).get("cues", []):
        i = int(c["at"] * SR)
        x = sound(c["sound"], c.get("take", 1), c.get("pitch", 1.))[:max(0, n - i)] * 10 ** (c.get("db", -14) / 20)
        if i < 0 or len(x) < k:
            continue
        loud, j = ear(x * (1 - .32 * back[i:i + len(x)])).max(), 2 * i // k
        words = said[j:j + 2 * min(len(x), int(.6 * SR)) // k + 1].max(initial=-99.)
        if usual - 12 < words < loud:
            out.append((c["at"], c["sound"], loud - words))
    return out


def mix(project, target=-14.):
    """voice.wav + sounds.json -> out/mix.wav at the loudness YouTube, TikTok and Instagram expect."""
    n = round(project.total / project.fps * SR)                                # as long as the pictures: a sample too few, and the last picture would be cut off
    plan = project.read("sounds.json", {})
    voice, music, fx = spoken(project, n), np.zeros(n), np.zeros(n)

    def put(bus, x, at, g):
        i = int(at * SR)
        x = x[:max(0, n - i)]
        bus[i:i + len(x)] += x * g
    for m in plan.get("music", []):
        skip = m.get("skip", 0)                                               # start that many seconds into the tune (a loop that ends where it began)
        x = tune(m["tune"], min(m["to"], project.seconds) - m["from"] + skip)[int(skip * SR):]
        put(music, fade(x / rms(x), .01, .12), m["from"], 10 ** (m.get("db", -26) / 20))
    for b in plan.get("beds", []):
        d = min(b["to"], project.seconds) - b["from"]
        x = BEDS[b["sound"]](np.random.default_rng(7), d)
        put(fx, fade(x / rms(x), min(.25, d / 4), min(.25, d / 4)), b["from"], 10 ** (b.get("db", -30) / 20))
    for c in plan.get("cues", []):
        x = sound(c["sound"], c.get("take", 1), c.get("pitch", 1.))
        if c.get("long"):                                                      # it stops earlier, so that the next word stays free
            x = fade(x[:int(c["long"] * SR)], .001, .4 * c["long"])
        put(fx, x, c["at"], 10 ** (c.get("db", -14) / 20))
    d = _duck(voice, n)
    left = voice + music * (1 - .3 * d) + fx * (1 - .32 * d)
    side = np.zeros(n)
    side[528:] = (music * .25)[:-528]
    y = np.stack([left, left * .98 + side], 1)
    y = np.tanh(y * 1.05)
    f = int((.006 if plan.get("loop") else .15) * SR)                          # "loop": true in sounds.json: the last word runs into the first one, so nothing fades out
    y[-f:] *= np.linspace(1, 0, f)[:, None]
    raw = project.out / "raw.wav"
    save(raw, y)
    lufs, _ = loudness(raw)
    out = project.out / "mix.wav"
    from subprocess import run
    run([ffmpeg(), "-y", "-v", "error", "-i", str(raw), "-af", f"volume={target - lufs:.2f}dB,alimiter=limit=0.84:level=false", "-ar", str(SR), "-c:a", "pcm_s16le", str(out)], check=True)
    return out


def loudness(path):
    """(LUFS, true peak in dB)"""
    import re
    from subprocess import run
    e = run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    e = e[e.rfind("Summary"):]
    lufs, peak = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", e), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", e)
    return float(lufs[1]) if lufs else -99., float(peak[1]) if peak else -99.
