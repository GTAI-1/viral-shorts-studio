"""A map of a real place on a table: dark sea, flat bright countries, white glowing borders. It is made from longitude and latitude, so everything lies where it really is,
and people can stand on it.

sheets/<name>.json, and then `cut` paints art/<name>.jpg from it:

    {"west": 3.02, "east": 4.86, "south": 50.97, "north": 51.88,
     "lands": [{"colour": "#DEAC26", "shapes": [[[2.54, 51.09], [2.92, 51.23], ...]]},
               {"colour": "#2A54C4", "shapes": [[[4.28, 51.37], ...], [[3.84, 51.81], ...]]}],
     "rivers": [[[3.02, 51.45, 26], [3.30, 51.44, 17], [4.40, 51.22, 4]]]}

A shape is one coast or border all the way round, [longitude, latitude]; a later land lies over an earlier one. A river also has its width in km; make it wider than it is,
so that it can be seen. Small bays come by themselves. In the scene:

    MAP = MapTable(A, "map", wide=2000, top=-560, back=60)
    MAP.put(P)
    x, y, z = MAP.at(4.40, 51.22)                              # this is where Antwerp is
    MAP.route(P, [(3.12, 51.45), (3.60, 51.41), (4.40, 51.22)], go=.7)"""
import json

import cv2
import numpy as np

from cards import sheet
from film import place
from people import lin, rope

SEA = "#0A0B2E"
bgr = lambda h: np.float32([int(h[i:i + 2], 16) for i in (5, 3, 1)])


def _curve(p, n=900):
    """A smooth line through every point."""
    p = np.asarray(p, float)
    u = np.linspace(0, len(p) - 1, n)
    i = np.clip(u.astype(int), 0, len(p) - 2)
    v = (u - i)[:, None]
    a, b, c, d = (p[np.clip(i + k, 0, len(p) - 1)] for k in (-1, 0, 1, 2))
    return .5 * (2 * b + (c - a) * v + (2 * a - 5 * b + 4 * c - d) * v ** 2 + (3 * b - a - 3 * c + d) * v ** 3)


def paint(m, wide=2800):
    """The map -> a picture (BGR) and how large it is."""
    east = np.cos(np.radians((m["south"] + m["north"]) / 2))
    k = wide / ((m["east"] - m["west"]) * east)                                # pixels for one degree north
    W, H = wide, round((m["north"] - m["south"]) * k)
    if not 200 < H < 9000:
        raise SystemExit(f"This piece of the world is {W} x {H} pixels. Check west, east, south and north.")
    XY = lambda q: np.c_[(np.asarray(q, float)[:, 0] - m["west"]) * east * k, (m["north"] - np.asarray(q, float)[:, 1]) * k]

    def coast(q, seed):
        r, p = np.random.default_rng(seed), [tuple(v) for v in XY(q)]
        for _ in range(4):                                                     # small bays between the points
            p = [v for a, b in zip(p, p[1:] + p[:1]) for d in [np.hypot(b[0] - a[0], b[1] - a[1])] for j in [r.normal(0, .05) * min(d, .09 * W)]
                 for v in (a, ((a[0] + b[0]) / 2 - (b[1] - a[1]) / max(d, 1) * j, (a[1] + b[1]) / 2 + (b[0] - a[0]) / max(d, 1) * j))]
        return np.round(np.array(p) * 8).astype(np.int32)

    lands = []
    for i, l in enumerate(m["lands"]):
        q = np.zeros((H, W), np.uint8)
        for j, s in enumerate(l["shapes"]):
            cv2.fillPoly(q, [coast(s, 50 * i + j + 3)], 255, cv2.LINE_AA, 3)
        q = q.astype(np.float32) / 255
        lands = [p * (1 - q) for p in lands] + [q]
    if len(lands) > 1:                                                         # no crack of sea along the border between two countries
        both = np.max(lands, 0)
        ring = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))
        crack = (cv2.morphologyEx(both, cv2.MORPH_CLOSE, ring) - both) * (sum((cv2.dilate(p, ring) > .5).astype(int) for p in lands) > 1)
        for i, p in enumerate(lands):                                          # it goes to the first of the two
            lands[i] = np.clip(p + crack * (cv2.dilate(p, ring) > .5), 0, 1)
            crack = crack * (cv2.dilate(p, ring) <= .5)
    wet = np.zeros((H, W), np.uint8)
    for q in m.get("rivers", ()):
        c = _curve(np.c_[XY(q), np.asarray(q, float)[:, 2] * k / 111.2 / 2])
        for x, y, r in c:
            cv2.circle(wet, (round(x * 8), round(y * 8)), round(max(r, 4) * 8), 255, -1, cv2.LINE_AA, 3)
    wet = np.clip((cv2.GaussianBlur(wet.astype(np.float32) / 255, (0, 0), 3) - .5) * 4 + .5, 0, 1)
    lands = [p * (1 - wet) for p in lands]
    r = np.random.default_rng(7)
    cloud = lambda size, amount: cv2.resize(r.normal(0, 1, (H // size + 3, W // size + 3)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * amount
    im = np.zeros((H, W, 3), np.float32) + bgr(m.get("sea", SEA))
    im *= (1 + cloud(160, .06) + cloud(40, .03))[..., None]
    edge = np.zeros((H, W), np.float32)
    for p, l in zip(lands, m["lands"]):
        shade = .80 + .20 * np.clip((cv2.GaussianBlur(p, (0, 0), 26) - .5) * 2.4, 0, 1) + cloud(90, .018) + cloud(14, .014) + cloud(4, .014)      # a softer, darker rim, like brushed on
        im = im * (1 - p[..., None]) + bgr(l["colour"]) * shade[..., None] * p[..., None]
        edge = np.maximum(edge, np.clip(cv2.morphologyEx(cv2.GaussianBlur(p, (0, 0), 1.6), cv2.MORPH_GRADIENT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) * 1.25, 0, 1))
    glow = cv2.GaussianBlur(edge, (0, 0), 16) * .75 + cv2.GaussianBlur(edge, (0, 0), 5) * .35
    im = im + (255 - im) * np.clip(glow, 0, .55)[..., None]
    im = im * (1 - edge[..., None]) + 252 * edge[..., None]
    return np.clip(im, 0, 255).astype(np.uint8), (W, H)


class MapTable:
    """The map lies on a wooden table. wide: how wide it is in the room; top: how high; back: the z of its far edge, right in front of whoever stands behind it."""
    def __init__(self, A, name, wide=2000., top=-560., back=60.):
        self.p, self.wide, self.top, self.back = A(name), wide, top, back
        self.deep = wide * self.p.h / self.p.w
        self.m = json.loads((A.art / f"{name}.json").read_text(encoding="utf-8"))

    def at(self, lon, lat, up=0.):
        """A place on the map -> x, y, z in the room. up: this much above the table."""
        m = self.m
        return np.array([((lon - m["west"]) / (m["east"] - m["west"]) - .5) * self.wide, self.top + up, self.back + (m["north"] - lat) / (m["north"] - m["south"]) * self.deep])

    def put(self, P, wood="#4A2413", paper="#E9D9B4"):
        z = self.back + self.deep / 2
        for more, low, c, p in ((190, 14, lin(wood), None), (60, 5, lin(paper), None), (0, 0, (1, 1, 1), self.p)):
            P.put(sheet(self.wide + more, 1), place(0, self.top - low, z, sy=self.deep + more, lean=-90), p, tint=c, face=1.)
        P.put(sheet(self.wide + 190, 170), place(0, self.top - 100, self.back + self.deep + 95), tint=tuple(.55 * v for v in lin(wood)), face=1.)

    def route(self, P, points, go=1., wide=26., tint="#7FE3FF", head=False):
        """A glowing line over the map that grows with go, 0 to 1: a river, a march, a voyage. head: with the point of an arrow."""
        q = _curve([self.at(lon, lat, 4.) for lon, lat in points], 160)
        q = q[:max(int(len(q) * min(go, 1.)), 2)] if go > 0 else []
        if len(q):
            far = (q[0][0], self.top + 5000, q[0][2] + 1)
            rope(P, q, wide, far, lin(tint), False)
            if head and len(q) > 6:
                d = q[-1] - q[-6]
                d /= max(np.linalg.norm(d), 1e-6)
                s = np.array([d[2], 0, -d[0]])
                v = np.array([q[-1] + d * 3.4 * wide, q[-1] + s * 1.9 * wide, q[-1] - s * 1.9 * wide]) + (0, 1, 0)
                P.put((v, np.zeros((3, 2)), np.array([(0, 1, 2)])), None, tint=lin(tint), face=1., shadow=False)
