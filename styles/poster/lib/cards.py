"""Painted pictures become cards: cut out of their green sheet, bent at their joints, hung in depth. Plus the tools that move things in time.

A picture is measured from the feet up: y 0 at the bottom of the card, 1 at its top, x in the same unit, 0 at the anchor."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from film import place

# ------------------------------------------------------------------------------------------ time
clamp = lambda x, a=0., b=1.: min(b, max(a, x))
mix = lambda a, b, k: a + (b - a) * k


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def at(t, *keys):
    """at(t, (0, 5), (1, 8, "o"), (2, 3)): 5 at second 0, then 8 at second 1, then 3. Numbers, or tuples of numbers.
    How it gets there: s soft both ends, o fast then soft landing, q the same but faster, i slow then fast, b lands with a little too much, l even, h waits and jumps."""
    if t <= keys[0][0]:
        return _val(keys[0][1])
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u, how = (t - a[0]) / (b[0] - a[0]), b[2] if len(b) > 2 else "s"
            u = {"s": u * u * (3 - 2 * u), "o": 1 - (1 - u) ** 3, "i": u ** 2.6, "l": u, "h": 0., "b": 1 - (1 - u) ** 3 * np.cos(u * 5.2), "q": 1 - (1 - u) ** 5}[how]
            return mix(np.asarray(_val(a[1]), float), np.asarray(_val(b[1]), float), u)
    return _val(keys[-1][1])


def _val(v):
    return np.asarray(v, float) if isinstance(v, (tuple, list)) else v


def spring(t, freq=2.4, damp=7.):
    """A knock at t = 0 that rings out: 0 before, then swings around 0."""
    return float(np.exp(-damp * t) * np.sin(2 * np.pi * freq * t)) if t > 0 else 0.


def shake(t, t0, amount=14., long=.35):
    """A thud goes through the picture. -> x, y"""
    u = (t - t0) / long
    if not 0 <= u < 1:
        return 0., 0.
    k = amount * (1 - u) ** 2
    return k * np.sin(t * 95), k * np.cos(t * 83 + 1)


# ------------------------------------------------------------------------------------------ pictures
class Picture:
    def __init__(self, rgba, name=""):
        self.rgba, self.name = rgba, name
        self.h, self.w = rgba.shape[:2]
        self.masks = {}

    def mask(self, shape, soft):
        """Where a limb is: shape = corners in pixels. -> 0..1, soft at the rim."""
        k = shape, soft
        if k not in self.masks:
            q = 4
            m = np.zeros((self.h // q + 1, self.w // q + 1), np.float32)
            cv2.fillPoly(m, [np.round(np.array(shape) / q).astype(np.int32)], 1.)
            self.masks[k] = cv2.GaussianBlur(m, (0, 0), max(soft / q, .6))
        return self.masks[k]


@lru_cache(None)
def pic(folder, name):
    f = next((p for p in (Path(folder) / f"{name}{e}" for e in (".png", ".jpg", ".webp")) if p.exists()), None)
    if f is None:
        raise SystemExit(f"There is no picture called {name} in {folder}. A sheet in sheets/ becomes a picture with lib/cut.py.")
    im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
    im = im if im.shape[2] == 4 else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    return Picture(im[..., [2, 1, 0, 3]].copy(), name)


def cut_out(im, box=None):
    """A drawing on a pure green sheet -> the drawing with a clean see-through edge, cropped. im: BGR."""
    im = im.astype(np.float32)
    b, g, r = im[..., 0], im[..., 1], im[..., 2]
    pure = im[(g > 200) & (r < 90) & (b < 90)]
    bg = np.median(pure if len(pure) > 5000 else im[:40].reshape(-1, 3), 0)
    k = bg[1] - max(bg[0], bg[2])
    al = np.clip(1 - np.clip((g - np.maximum(b, r) - k * .12) / (k * .60), 0, 1), 0, 1)[..., None]
    c = (im - bg * (1 - al)) / np.maximum(al, .05)
    edge = (al[..., 0] < .995) | (cv2.dilate((al[..., 0] < .9).astype(np.uint8), np.ones((7, 7))) > 0)
    c[..., 1] = np.where(edge, np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) * 1.02), c[..., 1])
    out = np.dstack([np.clip(c, 0, 255), al[..., 0] * 255]).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats((out[..., 3] > 60).astype(np.uint8))
    small = np.isin(lab, [i for i in range(1, n) if st[i, 4] < 260])
    out[small, 3] = 0
    out[..., 3][out[..., 3] < 8] = 0
    y, x = np.where(out[..., 3] > 20)
    m = 6
    x0, y0, x1, y1 = box or (max(x.min() - m, 0), max(y.min() - m, 0), min(x.max() + m, im.shape[1]), min(y.max() + m, im.shape[0]))
    out = out[y0:y1, x0:x1]
    return fill_rim(warm_rim(out)), (int(x0), int(y0))


def warm_rim(o, wide=5):
    """Skin, gold and orange keep a thin lime line where they met the green. There the green goes down to what the same paint has a little further in."""
    a = (o[..., 3] > 40).astype(np.uint8)
    d = cv2.distanceTransform(a, cv2.DIST_L2, 5)
    deep = (d >= wide + 1).astype(np.uint8)
    far, lab = cv2.distanceTransformWithLabels(1 - deep, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    y, x = np.where(deep)
    if not len(y):
        return o
    who = np.zeros(lab.max() + 1, int)
    who[lab[y, x]] = np.arange(len(y))
    b, g, r = (o[..., i].astype(np.float32) for i in range(3))
    rim = (a > 0) & (deep == 0) & (far < 2.5 * wide) & (b < .72 * r) & (r > 60)   # coloured paint only: a white cuff stays white
    k = who[lab[rim]]
    inner = o[y[k], x[k]].astype(np.float32)
    warm = inner[:, 2] > inner[:, 0] * 1.2                                    # the paint further in is warm too
    for i, c, loose in ((1, g, 1.04), (0, b, 1.12)):                           # and no more blue than there, or red gets a pink line
        share = np.clip(inner[:, i] / np.maximum(inner[:, 2], 1), .03, 1.02)
        o[..., i][rim] = np.where(warm, np.minimum(c[rim], r[rim] * share * loose + 2), c[rim]).astype(np.uint8)
    return o


def fill_rim(o):
    """Give the see-through pixels the colour of their neighbours, so a shrunk picture has no dark or green rim."""
    a = (o[..., 3] > 200).astype(np.uint8)
    far, lab = cv2.distanceTransformWithLabels(1 - a, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    y, x = np.where(a)
    if not len(y):
        return o
    who = np.zeros(lab.max() + 1, int)
    who[lab[y, x]] = np.arange(len(y))
    near = (far > 0) & (far < 24)
    k = who[lab[near]]
    q = o[..., :3][near].astype(np.float32)
    w = o[..., 3][near].astype(np.float32)[:, None] / 255
    o[..., :3][near] = (q * w + o[..., :3][y[k], x[k]] * (1 - w)).astype(np.uint8)
    return o


# ------------------------------------------------------------------------------------------ cards
@lru_cache(None)
def grid(nx, ny):
    u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1))
    i = np.arange((nx + 1) * ny).reshape(ny, nx + 1)[:, :-1].ravel()
    a, b, c, d = i, i + 1, i + nx + 1, i + nx + 2
    return u.ravel(), v.ravel(), np.stack([np.stack([a, c, b], 1), np.stack([b, c, d], 1)], 1).reshape(-1, 3)


def card(p, tall, anchor=(.5, 0.), bends=(), cells=None, part=None):
    """A flat picture `tall` units high. anchor: the point of the picture that sits at 0, 0 (x from the left, y from the bottom).
    bends: functions (x, y, u, v) -> x, y. part: (left, top, right, bottom) in pixels, if only a piece of the picture is wanted."""
    x0, y0, x1, y1 = part or (0, 0, p.w, p.h)
    nx, ny = cells or ((22, 44) if bends else (1, 1))
    u, v, tri = grid(nx, ny)
    px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
    x, y = (px - anchor[0] * p.w) / p.h, 1 - py / p.h - anchor[1]
    for b in bends:
        x, y = b(x, y, px, py)
    return np.stack([x * tall, y * tall, np.zeros_like(x)], 1), np.stack([px / p.w, py / p.h], 1), tri


def turn(x, y, px, py, deg, w=1.):
    a = np.radians(deg) * w
    c, s = np.cos(a), np.sin(a)
    dx, dy = x - px, y - py
    return px + dx * c - dy * s, py + dx * s + dy * c


def joint(px, py, deg, soft=.05):
    """Everything above the height py turns around the point (px, py): a neck, a waist, ankles."""
    return lambda x, y, u, v: turn(x, y, px, py, deg, smooth((y - py) / soft * .5 + .5))


def limb(p, shape, px, py, deg, soft=9.):
    """The part of the picture inside shape (corners in pixels of the picture) turns around the pixel (px, py)."""
    m = p.mask(tuple(map(tuple, shape)), soft)

    def f(x, y, u, v):
        w = cv2.remap(m, (u / 4).astype(np.float32)[None], (v / 4).astype(np.float32)[None], cv2.INTER_LINEAR)[0]
        ox, oy = x[0] - u[0] / p.h, y[0] + v[0] / p.h                       # from pixels to card units; right while nothing else has bent that corner
        return turn(x, y, ox + px / p.h, oy - py / p.h, deg, w)
    return f


def squash(k):
    """k > 1 taller and thinner, k < 1 lower and wider. The feet stay."""
    return lambda x, y, u, v: (x / np.sqrt(k), y * k)


def sway(amount, y0=.0):
    """Leans like grass: nothing at the feet, `amount` (in heights) at the top."""
    return lambda x, y, u, v: (x + amount * np.clip((y - y0) / (1 - y0), 0, 1) ** 2, y)


def alive(t, seed=0., breath=.0045, lean=.006):
    """Nobody is ever a statue: breath in the chest, a slow lean of the whole body."""
    a, b = np.sin(t * 2.5 + seed), np.sin(t * 1.3 + seed * 1.7)
    return lambda x, y, u, v: (x * (1 + breath * a * np.clip(1 - np.abs(y - .7) * 3, 0, 1)) + lean * b * np.clip(y, 0, 1) ** 1.6, y + breath * a * np.clip(y * 2 - .6, 0, 1))


@lru_cache(None)
def sheet(w, h, u0=0., v0=0., u1=1., v1=1.):
    """A plain flat rectangle around 0, 0."""
    a, b = w / 2, h / 2
    return np.array([(-a, b, 0), (a, b, 0), (-a, -b, 0), (a, -b, 0)], float), np.array([(u0, v0), (u1, v0), (u0, v1), (u1, v1)], float), np.array([(0, 2, 1), (1, 2, 3)])


def flat(points):
    """A flat many-sided shape without a hole and without dents: fan of triangles."""
    q = np.asarray(points, float)
    n = len(q)
    return np.c_[q, np.zeros(n)] if q.shape[1] == 2 else q, np.zeros((n, 2)), np.array([(0, i, i + 1) for i in range(1, n - 1)])


# ------------------------------------------------------------------------------------------ legs
def two_bones(hip, foot, a, b, side=1.):
    """Where the knee goes. side 1: it points to +x."""
    hip, foot = np.asarray(hip, float), np.asarray(foot, float)
    d = foot - hip
    L = np.hypot(*d)
    if L > (a + b) * .9995:
        d, L = d * (a + b) * .9995 / L, (a + b) * .9995
        foot = hip + d
    x = (a * a - b * b + L * L) / (2 * L)
    q = np.array([-d[1], d[0]]) / L
    return hip + d / L * x + q * np.sqrt(max(a * a - x * x, 0)) * side, foot


def step(ph, stride=1., lift=.12):
    """One foot of a walk. ph 0..1: 0 heel lands in front, 0.6 toe leaves behind. -> x (in strides, + in front), y, turn of the shoe in degrees (+ toe up)"""
    ph %= 1.
    if ph < .6:
        u = ph / .6
        return stride * (.5 - u), 0., at(u, (0, 22.), (.16, 0., "o"), (.62, 0.), (1, -38., "i"))
    u = (ph - .6) / .4
    return stride * (-.5 + smooth(u)), lift * np.sin(np.pi * u ** .8), at(u, (0, -38.), (.35, -46., "o"), (.8, 14.), (1, 22.))
