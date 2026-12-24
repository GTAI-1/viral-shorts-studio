"""Round-headed people. One painted picture is the whole person; the eyes, brows, tears, mouth and arms are drawn on top of it and bend, nod and hop with it.
An arm is one thick dark line. There are no hands: things stick to the end of it.

    cook = Person(A, "cook")
    out = cook.put(P, x, floor, z, 1000, t, look=(.4, .1), arms=[dict(side=1, hand=(.5, .6))])
    A.picture(P, "ladle", *out[0]["at"], 200)                                  # he holds it

A simple person has two dot eyes, a famous one a painted face. Both are the same body, and the scene treats them the same way."""
import json
import wave
from pathlib import Path

import numpy as np

from cards import alive, card, clamp, joint, mix, smooth, squash
from film import place

lin = lambda h: tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))   # "#8E1622" -> a tint for P.put
INK, BLACK, MOUTH, TONGUE, TEAR = lin("#1A1F2E"), lin("#050505"), lin("#5A1218"), lin("#E2808A"), lin("#7FC8F2")


def fan(q):
    """A closed outline without deep dents -> mesh points and triangles around its middle."""
    q = np.asarray(q, float)
    n = len(q)
    return np.vstack([q.mean(0), q]), np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])


def ring(x, y, rx, ry=None, n=22):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.c_[x + rx * np.cos(a), y + (rx if ry is None else ry) * np.sin(a)]


def line(q, wide, n=9):
    """A thick line with round ends through the points q (2 or 3 numbers each; its width lies in the first two)."""
    q = np.asarray(q, float)
    d = np.gradient(q[:, :2], axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    s = np.c_[-d[:, 1], d[:, 0]] * wide / 2
    w = np.broadcast_to(np.asarray(wide, float), len(q)) if np.ndim(wide) else np.full(len(q), wide)
    P, T = [], []
    a, b = q.copy(), q.copy()
    a[:, :2] += s
    b[:, :2] -= s
    m = len(q)
    P += [a, b]
    for i in range(m - 1):
        T += [(i, i + 1, m + i), (i + 1, m + i + 1, m + i)]
    base = 2 * m
    for i, sign in ((0, -1), (m - 1, 1)):                                      # the round ends
        t0 = np.arctan2(d[i, 1], d[i, 0]) + (np.pi if sign < 0 else 0)
        ang = np.linspace(t0 - np.pi / 2, t0 + np.pi / 2, n)
        c = np.repeat(q[i][None], n + 1, 0)
        c[1:, 0] += np.cos(ang) * w[i] / 2
        c[1:, 1] += np.sin(ang) * w[i] / 2
        P.append(c)
        T += [(base, base + 1 + k, base + 2 + k) for k in range(n - 1)]
        base += n + 1
    return np.vstack(P), np.array(T)


def curve(a, c, b, n=18):
    """From a to b, pulled towards c."""
    u = np.linspace(0, 1, n)[:, None]
    a, b, c = (np.asarray(q, float) for q in (a, b, c))
    return (1 - u) ** 2 * a + 2 * u * (1 - u) * c + u * u * b


def jaw(p, spec, open_, beard=False):
    """A painted open mouth closes: the lower lip moves up, and the bare skin below it gives way, so that the chin hardly pulls at the collar. A beard goes up with the lip.
    spec: "mouth" in faces.json. open_: 1 as it was painted, 0 as far shut as it still looks right (a mouth that shouts very wide stays about half open)."""
    teeth, lip, chin, end, x0, x1 = spec
    high, wide = lip - teeth, x1 - x0
    d = (1 - max(open_, .12 if beard else max(.12, 1 - 1.15 * (chin - lip) / high))) * high
    c = d if beard else .4 * d                                                 # what the chin does of it

    def f(x, y, u, v):
        k = np.where(v < lip, d * np.clip((v - teeth) / high, 0, 1), np.where(v < chin, d + (c - d) * smooth((v - lip) / (chin - lip)), c * (1 - smooth((v - chin) / (end - chin)))))
        return x, y + k * smooth((u - x0 + .35 * wide) / (.6 * wide)) * (1 - smooth((u - x1) / (.32 * wide))) / p.h
    return f


def blinks(t, seed=0., every=2.3):
    """0 open .. 1 shut. Everybody blinks at their own time."""
    r = np.random.default_rng(int(seed * 97) + 3)
    x = r.uniform(.3, every)
    while x < t + .2:
        if 0 <= t - x < .13:
            return float(np.sin(np.pi * (t - x) / .13))
        x += r.uniform(.6, 1.4) * every
    return 0.


class Talk:
    """talk = Talk(__file__): how loud the narrator is right now, about 0 to 1. A mouth that opens with it speaks: talk(t)"""
    def __init__(self, scene_file):
        d = Path(scene_file).resolve().parent
        cfg = json.loads((d / "project.json").read_text(encoding="utf-8"))
        self.late, self.q = cfg.get("scene_from", 0) + cfg.get("voice_at", 0), np.zeros(1)
        if (d / "voice.wav").exists():
            f = wave.open(str(d / "voice.wav"))
            x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32).reshape(-1, f.getnchannels()).mean(1)
            n = f.getframerate() // 100
            r = np.convolve(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)), np.ones(5) / 5, "same")
            self.q = r / max(np.percentile(r, 97), 1e-6)

    def __call__(self, t):
        i = int((t - self.late + .04) * 100)                                   # a mouth opens a moment before we hear it
        return float(min(self.q[i], 1.1)) if 0 <= i < len(self.q) else 0.


class Person:
    """who = Person(A, "cook"). `cut` has measured the picture. Only if art/check.jpg shows a mistake:
    looks: the side he was painted to look to, -1 left, 1 right. neck: how many pixels down the head ends.
    lips: how far below his eyes the mouth belongs, in eye radii (it finds the bare spot under a moustache by itself)."""
    def __init__(self, A, name, looks=None, neck=None, lips=None):
        self.A, self.name = A, name
        f = A.art / "faces.json"
        self.faces = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        p, face = A(name), self.faces.get(name, {})
        self.h, self.w = p.h, p.w
        a = p.rgba[..., 3] > 60
        rows = np.where(a.any(1))[0]
        x = np.where(a[int(rows[-1] - .04 * p.h):rows[-1] - 6].any(0))[0]
        self.L, self.R, self.foot = float(x.min()), float(x.max()), (float(x.min() + x.max()) / 2, float(rows[-1]))
        self.bw = self.R - self.L                                              # how wide the body is
        self.eyes = face.get("eyes") or []
        self.neck = self.foot[0], neck or face.get("neck") or mix(rows[0], self.foot[1], .55)
        self.head = tuple(face.get("head") or (self.foot[0], mix(rows[0], self.neck[1], .5)))
        self.looks = looks or face.get("looks") or 1
        self.lips = self._lips(p.rgba, lips or face.get("lips")) if self.eyes else None

    def _lips(self, rgba, down=None):
        """Where the mouth belongs, seen from the middle between the eyes, in eye radii: to the side, down; and whether hair grows around it."""
        (ax, y, r), (bx, _, _) = self.eyes
        x, c = (ax + bx) / 2, rgba[..., :3].astype(float)
        skin = np.median(c[int(y - .5 * r):int(y + 1.8 * r), int(x - .6 * r):int(x + .6 * r)].mean(1), 0)
        odd = lambda z: np.abs(z - skin).mean(-1) > .055 * max(skin.max(), 1)
        hair, k, n = odd(c[int(y + 1.8 * r):int(y + 15 * r), int(x - .6 * r):int(x + .6 * r)].mean(1)), max(1, int(.7 * r)), max(1, int(.45 * r))
        a = np.where(np.convolve(hair, np.ones(k), "valid") >= .8 * k)[0]
        if not len(a) or not .2 < a[0] / r < 5.4:                              # no moustache (or paint right below the eyes)
            return 0., down or 3.6, False
        b = np.where(np.convolve(~hair[a[0] + k:], np.ones(n), "valid") >= n)[0]
        top = down or (min(a[0] + k + b[0], a[0] + 8 * r) if len(b) else a[0] + 3.4 * r) / r + 2.05
        row = odd(c[int(y + (top + .2) * r):int(y + (top + 1.2) * r)].mean(0))
        left, right = np.where(row[:int(x)])[0], np.where(row[int(x):])[0]
        side = ((left[-1] if len(left) else -1e4) + x + (right[0] if len(right) else 1e4)) / 2 - x if not row[int(x)] else 0.
        return float(np.clip(side / r, -1.4, 1.4)) if abs(side) < 5 * r else 0., float(top), True

    def eye(self, size=1000., facing=None):
        """Where the middle between the two dot eyes is, measured from the hem: x, y. To look through a hole, or over a wall."""
        k, (ax, ay, _), (bx, _, _) = size / (2 * (self.foot[1] - self.neck[1])), *self.eyes
        return ((ax + bx) / 2 - self.foot[0]) * k * (-1 if facing not in (None, self.looks) else 1), (self.foot[1] - ay) * k

    def put(self, P, x, y, z, size=1000., t=0., seed=0., facing=None, rot=0., tall=1., nod=0., look=(0., 0.), shut=None, wide=1., brow=None, mouth=None, arms=(), rest=None, tint=(1, 1, 1), face=None, open=None,
            live=1., tears=0., turn=0., bends=(), cells=(14, 34), **kw):
        """x, y, z: where the hem stands. size: twice as high as his body, in units: from the hem to the top of the bare head if that is a ball. A long face stands out higher, and a hat comes on top. seed: another number for everybody, so they don't move together.
        facing: -1 looks to the left, 1 to the right, whichever way he was painted. Left and right are always those of the finished picture.
        rot: degrees, the whole person, + tips over to the left. nod: only the head, + forward, - back. tall: from beat(). wide: how big the dot eyes are. tint: the light of the place.
        look: where the dot eyes go, in eye widths, x to the right, y up. shut: 0..1, None = blinks by itself. brow: (degrees towards the nose, how far up): (16, .3) angry, (-18, .6) sad.
        mouth: ("o", width, height) open, ("-", width, bend) a line, + bends into a smile; in eye widths. tears: 0..1.
        face: another picture of the same person, painted on the same sheet: "king-shout". open: how far its mouth is open, 1 as it was painted, 0 shut: open=.3 + .8 * talk(t).
        arms: [dict(side=-1 or 1, hand=(x, y) in body widths from the shoulder, or to=(x, y) a point in the room, bow=how round, pull=(x, y), behind=True)].
        rest: on which sides a quiet arm hangs. None: on every side that has nothing in arms.
        -> {0: dict(at=the end of the first arm, deg=where it points), 1: ..., "head": the middle of the head, "left", "right": his shoulders, "wide": how thick his arms are}, in the room"""
        A, p, k = self.A, self.A(face or self.name), size / (2 * (self.foot[1] - self.neck[1]))              # the head is as tall as the body
        flip = facing is not None and facing != self.looks                     # then the picture is turned over, and left and right with it
        H, (fx, fy) = p.h, self.foot
        if face:                                                               # the other picture was cropped a little differently
            (bx, by), (cx, cy) = A.corner(self.name), A.corner(face)
            fx, fy = fx + bx - cx, fy + by - cy
            q = self.faces.get(face, {})
            if open is not None and q.get("mouth"):
                bends = (jaw(p, q["mouth"], open, q.get("beard")), *bends)
        ox, oy = self.foot[0] - fx, self.foot[1] - fy                          # from this picture's pixels to the other one's
        b = [*bends, joint((self.neck[0] - self.foot[0]) / H, (self.foot[1] - self.neck[1]) / H, -self.looks * nod, .035)]
        b += [squash(tall)] if tall != 1. else []
        b += [alive(t, seed, .0035 * live, .008 * live)]
        M = place(x, y, z, rot, sx=-1. if flip else 1., turn=turn)
        P.put(card(p, H * k, (fx / p.w, 1 - fy / p.h), b, cells if open is None else (max(cells[0], 40), max(cells[1], 120))), M, p, tint=tint, face=1., **kw)

        def bend(q):
            q = np.asarray(q, float)
            u, v = q[:, 0] - ox, q[:, 1] - oy
            X, Y = (q[:, 0] - self.foot[0]) / H, (self.foot[1] - q[:, 1]) / H
            for f in b:
                X, Y = f(X, Y, u, v)
            return X * H * k, Y * H * k

        def ink(q, tri, dz, colour, shadow=False):
            X, Y = bend(q)
            P.put((np.c_[X, Y, np.full(len(X), dz)], np.zeros((len(X), 2)), tri), M, tint=tuple(np.array(colour) * np.array(tint)), face=1., shadow=shadow)

        out = {}
        if self.eyes:
            s = blinks(t, seed) if shut is None else shut
            r = self.eyes[0][2]
            for i, (ex, ey, _) in enumerate(self.eyes):
                ex, ey = ex + look[0] * 2 * r * (1 if not flip else -1), ey - look[1] * 2 * r
                if s < .55:
                    ink(*fan(ring(ex, ey, r * wide, r * wide * (1 - s))), 3 + i * .2, BLACK)
                else:
                    ink(*line(curve((ex - r * 1.15, ey), (ex, ey + r * .55), (ex + r * 1.15, ey), 8), r * .42), 3 + i * .2, BLACK)
                if brow:
                    d, up = brow
                    c = 1 if i == 0 else -1                                     # both slant down towards the nose
                    a = np.radians(d) * c
                    q = np.array([(-1.9, 0), (0, 0), (1.9, 0)]) * r
                    q = np.c_[q[:, 0] * np.cos(a), q[:, 0] * np.sin(a)] + (ex, ey - (1.9 + up) * r)
                    ink(*line(q, r * .62), 3.6 + i * .2, BLACK)
                if tears:
                    for j in range(2):
                        q = (t * 1.35 + j * .5 + i * .23) % 1.
                        ty = ey + r * (1.5 + 6.2 * q ** 1.5)
                        ink(*fan(ring(ex + (i * 2 - 1) * r * .5, ty, r * .52 * tears, r * .74 * tears, 14)), 3.9 + i * .2 + j * .1, BLACK)
                        ink(*fan(ring(ex + (i * 2 - 1) * r * .5, ty, r * .34 * tears, r * .55 * tears, 14)), 4.3 + i * .2 + j * .1, TEAR)
            if mouth:
                side, down, hairy = self.lips
                mx, my = (self.eyes[0][0] + self.eyes[1][0]) / 2 + (side + look[0] * (.7 if hairy else 2)) * r, self.eyes[0][1] + (down - look[1] * (.3 if hairy else 1)) * r
                kind, w, v = mouth
                if kind == "-":
                    ink(*line(curve((mx - w * r, my), (mx, my + 2 * v * r), (mx + w * r, my), 12), r * .34), 3.2, BLACK)
                else:                                                          # a half moon: dark red, a tongue, a black rim
                    def moon(w, v, dy=0.):
                        a = np.linspace(0, np.pi, 18)
                        return np.r_[np.c_[mx + w * np.cos(a), my + dy + v * np.sin(a) ** .8], [(mx - w * .5, my + dy - v * .06), (mx + w * .5, my + dy - v * .06)]]
                    ink(*fan(moon(w * r + r * .3, v * r + r * .34, -r * .14)), 3.2, BLACK)
                    ink(*fan(moon(w * r, v * r)), 3.5, MOUTH)
                    ink(*fan(ring(mx, my + v * r * .72, w * r * .55, v * r * .24)), 3.8, TONGUE)
        near = self.bw * .058
        rest = [s for s in (-1, 1) if s not in {q["side"] for q in arms}] if rest is None else rest
        m = -1 if flip else 1
        for i, q in enumerate([dict(side=s) for s in rest] + list(arms)):
            q = {k_: (m * v if k_ in ("side", "bow") else (m * v[0], v[1]) if k_ in ("hand", "pull") else v) for k_, v in q.items()}      # from the room to the picture
            s = q["side"]
            y0 = mix(self.neck[1], self.foot[1], .20)
            a = np.array([(self.L + .17 * self.bw) if s < 0 else (self.R - .17 * self.bw), y0])
            hand = q.get("hand", (.02 * s, -.44 * (self.foot[1] - self.neck[1]) / self.bw / .80))
            e = a + np.array([hand[0], -hand[1]]) * self.bw
            if "to" in q:                                                      # a point in the world
                X = np.linalg.solve(M, np.array([*q["to"][:2], z, 1.]))[:2] / k
                e = np.array([self.foot[0] + X[0], self.foot[1] - X[1]])
            bow = q.get("bow", .17 * s)
            d = e - a
            c = (a + e) / 2 + np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-6) * -bow * self.bw * np.clip(d[1] / (.10 * self.bw), -1, 1) if "pull" not in q else a + np.array([q["pull"][0], -q["pull"][1]]) * self.bw
            pts = curve(a, c, e)
            dz = (-9 if q.get("behind") else 11) + i * 1.5
            ink(*line(pts, near), dz, INK, True)
            X, Y = bend(e[None])
            w = M @ np.array([X[0], Y[0], dz, 1.])
            tang = pts[-1] - pts[-3]
            out[i - len(rest)] = dict(at=w[:3], deg=float(np.degrees(np.arctan2(-tang[1], m * tang[0]))))
        y0 = mix(self.neck[1], self.foot[1], .20)
        X, Y = bend(np.array([self.head, (self.L + .17 * self.bw, y0), (self.R - .17 * self.bw, y0)]))
        q = (np.c_[X, Y, (0, 14, 14), (1, 1, 1)] @ M.T)[:, :3]
        out |= {"head": q[0], "left": q[2 if flip else 1], "right": q[1 if flip else 2], "wide": near * k}
        return out


def reach(P, out, side, to, eye, high=260.):
    """An arm right through the room: over a table, onto the map, towards us. out: what put() gave back; side: his arm on the left -1 or on the right 1; to: any point;
    eye: where the camera stands; high: how much the arm arches. put(rest=...) must leave out the arm that hangs on this side."""
    a, b = out["left" if side < 0 else "right"], np.asarray(to, float)
    rope(P, bezier(a, a + (190 * side, 10, 170), b + (60 * side, high, -40), b), out["wide"], eye)


def rope(P, pts, wide, eye, colour=INK, shadow=True):
    """A line arm that reaches through the room: a 3D path, always turned to the camera."""
    q = np.asarray(pts, float)
    d = np.gradient(q, axis=0)
    s = np.cross(d, np.asarray(eye, float) - q)
    s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
    n = len(q)
    v = np.vstack([q + s * wide / 2, q - s * wide / 2])
    tri = [t for i in range(n - 1) for t in ((i, i + 1, n + i), (i + 1, n + i + 1, n + i))]
    for i in (0, n - 1):                                                       # round ends
        f = np.asarray(eye, float) - q[i]
        f /= np.linalg.norm(f)
        u = np.cross(f, s[i])
        a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        c = len(v)
        v = np.vstack([v, q[i], q[i] + (np.cos(a)[:, None] * s[i] + np.sin(a)[:, None] * u) * wide / 2])
        tri += [(c, c + 1 + k, c + 1 + (k + 1) % 14) for k in range(14)]
    P.put((v, np.zeros((len(v), 2)), np.array(tri)), None, tint=colour, face=1., shadow=shadow)


def bezier(a, b, c, d, n=26):
    u = np.linspace(0, 1, n)[:, None]
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d))
    return (1 - u) ** 3 * a + 3 * u * (1 - u) ** 2 * b + 3 * u * u * (1 - u) * c + u ** 3 * d
