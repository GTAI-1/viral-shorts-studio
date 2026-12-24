"""The cast of one video: every picture in its art/ folder, ready to stand on the set, hang on a wall or fly through the air.

    A = Cast(__file__)
    A.stand(P, "hero", 0, -600, 0, t=t)

A person is painted in several poses, on sheets of the same size and in the same scale. So a pose can change from one frame to the next and
the shoes stay where they are. One unit is one pixel of the finished 1080 x 1920 picture, at depth 0."""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from cards import alive, at, card, clamp, flat, joint, limb, mix, pic, shake, sheet, smooth, spring, squash, sway, turn, two_bones  # noqa: F401 (for the scene)
from film import FAR, Pile, place

FPS = 30


def frame(t):
    """The start of this frame. Decide with it which pose is on, so a pose never changes while the shutter is open."""
    return np.floor(t * FPS + .001) / FPS


def on(t):
    """The first picture that starts at t or later. A hit, a landing, a new pose: on(the word), so it never happens while the shutter is open."""
    return np.ceil(t * FPS - .02) / FPS


def beat(t, t0, amount=.09):
    """A new pose lands at t0: crouches just before, stretches as it snaps in, settles. -> how tall, for stand(tall=...)"""
    u = t - on(t0)                                                             # it snaps between two pictures, never while the shutter is open
    if u < -.09:
        return 1.
    return 1 - amount * .8 * smooth(u / .09 + 1) if u < 0 else 1 + amount * np.exp(-9 * u) * np.cos(2 * np.pi * 3.1 * u)


def steps(t, t0, t1, n, x0, x1, hop=26.):
    """n hops from x0 to x1. -> x, how high, lean, which foot"""
    u = clamp((t - t0) / (t1 - t0)) * n
    i = min(int(u), n - 1)
    f = u - i
    going = 0 < u < n
    return mix(x0, x1, (i + smooth(f)) / n), hop * np.sin(np.pi * f) * going, 4 * np.cos(np.pi * u) * going, min(int(clamp((frame(t) - t0) / (t1 - t0)) * n + .001), n - 1) % 2


def lob(t, *stops):
    """Something thrown: (time, x, y, degrees, how high it goes on the way there), ... -> x, y, degrees"""
    for (a, xa, ya, da, _), (b, xb, yb, db, up) in zip(stops, stops[1:]):
        if t < b:
            u = clamp((t - a) / (b - a))
            return mix(xa, xb, u), mix(ya, yb, u) + 4 * up * u * (1 - u), mix(da, db, u)
    return stops[-1][1:4]


def dust(P, t, t0, x, y, z, n=9, reach=150., size=26., tint=(.96, .9, .78), seed=1, up=.6):
    """Scraps of paper that jump off when something lands. up=0: in all directions."""
    u = (t - t0) / .55
    if not 0 < u < 1:
        return
    r = np.random.default_rng(seed)
    for i in range(n):
        a = r.uniform(.1, np.pi - .1) if up else r.uniform(0, 2 * np.pi)
        d = reach * r.uniform(.5, 1.25) * (1 - (1 - u) ** 3)
        s = size * r.uniform(.4, 1.) * (1 - u) ** .7
        P.put(sheet(1., .7), place(x + np.cos(a) * d, y + np.sin(a) * d * (up or 1.) - 160 * u * u, z + i * 3, r.uniform(0, 360) + u * r.uniform(-400, 400), s), tint=tint, face=1.)


class Cast:
    def __init__(self, here, feet=None):
        """here: __file__ of the scene. feet: {pose: (x, y)} in pixels of its sheet, where a pose needs another point than the middle of its lowest shoe."""
        self.art = Path(here).resolve().parent / "art"
        f = self.art / "boxes.json"
        self.box = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        self._feet = dict(feet or {})

    def __call__(self, name):
        return pic(str(self.art), name)

    def has(self, name):
        return any((self.art / f"{name}{e}").exists() for e in (".png", ".jpg", ".webp"))

    def corner(self, name):
        """Where the cut-out begins on the sheet it was painted on."""
        return tuple(self.box.get(name, (0, 0))[:2])

    def feet(self, name):
        """Where a pose stands, in pixels of its sheet: the middle of its lowest shoe."""
        if name not in self._feet:
            a, (bx, by) = self(name).rgba[..., 3] > 60, self.corner(name)
            y = np.where(a.any(1))[0].max()
            x = np.where(a[max(y - 90, 0):y + 1].any(0))[0]
            self._feet[name] = (x.min() + x.max()) / 2 + bx, y + by
        return self._feet[name]

    def next_step(self, name, foot):
        """The second step of a walk, `name-2`, if it was painted."""
        return f"{name}-2" if foot and self.has(f"{name}-2") else name

    def stand(self, P, name, x, y, z, k=.5, flip=False, bends=(), joints=(), limbs=(), rot=0., tint=(1, 1, 1), tall=1., foot=None, t=None, seed=0., cells=None, **kw):
        """A person with the shoes at x, y, z. k: units per pixel of the sheet; the same k keeps the same size in every pose.
        joints: (pixel x, pixel y, degrees, how soft): everything above that point turns, the highest first: a neck, a waist.
        limbs: (corners, pixel x, pixel y, degrees): what is inside the corners turns around that point: an arm.
        t: the time, for breath. tall: from beat(). flip: looks the other way."""
        p, (bx, by) = self(name), self.corner(name)
        fx, fy = foot or self.feet(name)
        b = [limb(p, [(u - bx, v - by) for u, v in q[0]], q[1] - bx, q[2] - by, q[3], *q[4:]) for q in limbs]
        b += [joint((u - fx) / p.h, (fy - v) / p.h, d, s) for u, v, d, s in joints]
        b += [squash(tall)] if tall != 1. else []
        b += [alive(t, seed)] if t is not None else []
        m = card(p, p.h * k, ((fx - bx) / p.w, 1 - (fy - by) / p.h), (*b, *bends), cells or (20, 40))
        P.put(m, place(x, y, z, rot, sx=-1. if flip else 1.), p, tint=tint, face=1., **kw)

    def spot(self, name, px, py, k=.5, t=None, seed=0., rot=0., tall=1.):
        """Where one pixel of a standing person is, measured from the shoes, so that something can sit on it: a hat, a bird."""
        p, (bx, by), (fx, fy) = self(name), self.corner(name), self.feet(name)
        x, y, u, v = (np.array([float(q)]) for q in ((px - fx) / p.h, (fy - py) / p.h, px - bx, py - by))
        for b in ([squash(tall)] if tall != 1. else []) + ([alive(t, seed)] if t is not None else []):
            x, y = b(x, y, u, v)
        a = np.radians(rot)
        return (x[0] * np.cos(a) - y[0] * np.sin(a)) * p.h * k, (x[0] * np.sin(a) + y[0] * np.cos(a)) * p.h * k

    def picture(self, P, name, x, y, z, tall, rot=0., anchor=(.5, .5), bends=(), sx=1., turn=0., lean=0., part=None, **kw):
        """Anything that does not stand: a hand, a letter, a picture on a wall. x, y, z is where its anchor goes."""
        p = self(name)
        P.put(card(p, tall, anchor, bends, part=part), place(x, y, z, rot, sx=sx, turn=turn, lean=lean), p, face=1., **kw)
