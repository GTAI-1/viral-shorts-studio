"""Helpers for ink scenes: easing, moving a flat drawing, ground, shadows, and cutting drawings out of a green sheet.

Units are metres. The ground is y = 0, the camera looks towards -z, a grown-up is about 1.75 high."""
from pathlib import Path

import cv2
import numpy as np

# ---------------------------------------------------------------- timing
clamp = lambda x, a=0., b=1.: min(b, max(a, x))
mix = lambda a, b, k: a + (b - a) * k


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x, p=3):
    return 1 - (1 - clamp(x)) ** p


def ease_in(x, p=2):
    return clamp(x) ** p


def ease(x, p=3):
    x = clamp(x)
    return .5 * (2 * x) ** p if x < .5 else 1 - .5 * (2 - 2 * x) ** p


def spring(t, freq=2.2, damp=5.):
    """0 before, overshoots 1, settles on 1."""
    return 1 - np.exp(-damp * t) * np.cos(2 * np.pi * freq * t) if t > 0 else 0.


def twos(t, fps=12):
    """Time that moves in steps, like a hand-drawn film. Use it for people and animals, never for the camera."""
    return np.floor(t * fps + .001) / fps


# ---------------------------------------------------------------- sheets that are not standing drawings
mirror = lambda a: np.where(a < 0, -a, np.where(a > 1, 2 - a, a))


def card(x, y, z, w, h, u0=0, u1=1, v0=0, v1=1):
    """An upright picture, w x h, standing on y. Going past 0..1 in u mirrors it, so a backdrop can be wider than its drawing."""
    return lambda u, v, cam: (x + (u - .5) * w, y + v * h, np.full_like(u, z), mirror(u0 + (u1 - u0) * u), v0 + (v1 - v0) * v)


def tiles(tex, size, x0, z0, nx, nz):
    """A drawing seen from above, laid on the ground in mirrored tiles."""
    def make(i, k):
        def f(u, v, cam):
            a = z0 + size * k
            b = max(a + .02, min(a + size, cam["z"] - .25))
            z = a + (b - a) * v
            t = (z - a) / size
            return x0 + size * (i + u), np.zeros_like(u), z, (1 - u if i % 2 else u), (1 - t if k % 2 else t)
        return f
    return [dict(tex=tex, ord=0, z=-20 + k, pts=make(i, k), mesh=(48, 16)) for k in range(nz) for i in range(nx)]


def shadow(x, z, w, depth, a=.85):
    """The soft dark patch that keeps a drawing on the ground. Everybody who stands needs one."""
    return dict(tex="shadow", ord=.5, z=z, pts=lambda u, v, cam: (x + (u - .5) * w, np.full_like(u, .012), z + (v - .5) * depth, u, v), a=a)


def alive(h, ratio, t, neck=.62, tilt=0., nod=0., breath=.006, wind=0.):
    """Keep a flat drawing alive: the head turns on the neck, the chest breathes, the hair lags behind.
    neck = where the neck is, 0 at the feet, 1 at the top."""
    a = np.radians(tilt)

    def warp(u, v):
        m = np.clip((v - neck + .06) / .14, 0, 1)
        m = m * m * (3 - 2 * m)
        x, y = (u - .5) * h * ratio, (v - neck) * h
        hair = np.clip((v - .84) / .16, 0, 1) ** 1.5 * (.010 * np.sin(t * 5.1) + wind)
        dx = m * (x * (np.cos(a) - 1) - y * np.sin(a)) + hair * h
        dy = m * (x * np.sin(a) + nod * h) + breath * h * np.sin(t * 2.6) * np.clip(v / .5, 0, 1)
        return dx, dy
    return warp


# ---------------------------------------------------------------- drawings
def load_art(stage, folder):
    """Every picture in the folder becomes a texture with the file's name."""
    for f in sorted(Path(folder).iterdir()) if Path(folder).is_dir() else ():
        if f.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg"):
            im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
            stage.load(f.stem, im if im.shape[2] == 4 else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]))
    y, x = np.mgrid[-1:1:128j, -1:1:128j]
    s = np.zeros((128, 128, 4), np.uint8)
    s[..., :3], s[..., 3] = (74, 22, 44), np.clip(1.15 - np.hypot(x, y) * 1.25, 0, 1) ** .8 * 190
    stage.load("shadow", s)


def cut_out(path, crop=True):
    """A drawing on a pure green sheet (#00FF00) -> the drawing with a clean see-through edge."""
    im = cv2.imread(str(path)).astype(np.float32)
    b, g, r = im[..., 0], im[..., 1], im[..., 2]
    pure = im[(g > 200) & (r < 90) & (b < 90)]
    bg = np.median(pure if len(pure) > 5000 else im[:40].reshape(-1, 3), 0)
    k = bg[1] - max(bg[0], bg[2])
    al = np.clip(1 - np.clip((g - np.maximum(b, r) - k * .16) / (k * .62), 0, 1), 0, 1)[..., None]
    c = (im - bg * (1 - al)) / np.maximum(al, .05)
    edge = (al[..., 0] < .995) | (cv2.dilate((al[..., 0] < .9).astype(np.uint8), np.ones((5, 5))) > 0)
    c[..., 1] = np.where(edge, np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) * 1.02), c[..., 1])
    out = np.dstack([np.clip(c, 0, 255), al[..., 0] * 255]).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats((out[..., 3] > 60).astype(np.uint8))
    for i in range(1, n):
        if st[i, 4] < 60:
            out[lab == i, 3] = 0
    if crop:
        y, x = np.where(out[..., 3] > 20)
        out = out[y.min():y.max() + 1, x.min():x.max() + 1]
    return out
