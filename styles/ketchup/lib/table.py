"""The stage of this look: a diner counter where paper napkins stand, walk, bow and fall.

    T = Table(stage)
    T.start(t, hold, cam, "evening")                       # first: the time, the camera and the light of this picture
    up = T.person(ADA, x=-.4, eyes="happy") + T.gold("crown", x=.5, h=.3)
    return T.done(up), cam, 8                              # last: the room, the counter and all reflections

Metres: a grown-up's napkin is .62 wide and 1 high. Everything stands on y. The camera looks towards -z, z = 0 is the middle of the stage.
A place on a napkin is given in napkin units: 620 wide, 1000 high, y goes down (see people.py)."""
from collections import OrderedDict

import numpy as np

import people as P
from kit import clamp, ease, ease_in, ease_out, mix, smooth, spring, twos
from sauce import KETCHUP, MUSTARD, dry_run, squeeze
from treasure import THINGS

rad = np.radians
part_of = lambda t, a, b: clamp((t - a) / (b - a))                    # 0 before a, 1 after b
LIGHT = dict(
    evening=dict(sun=2.0, cool=(.86, .84, .98), warm=(1.08, 1.02, .94), lit=.40, ink=.40, counter=(1., 1., 1.), glow=.18),
    night=dict(sun=-.55, cool=(.56, .62, .96), warm=(1.02, 1.05, 1.12), lit=1., ink=.5, counter=(.44, .54, .90), glow=.28),
    morning=dict(sun=.4, cool=(.90, .92, 1.0), warm=(1.07, 1.03, .95), lit=.45, ink=.45, counter=(1., 1., 1.), glow=.16))
FINE = [.2 * 1.25 ** i for i in range(10)]
DROPS = dict(ketchup=("drop0", "drop1", "drop2"), mustard=("gold0", "gold1", "gold2"), cream=("cream",), paper=("card",))


# ------------------------------------------------------------------ moves. They say how to hold a napkin: T.person(..., **walk(q))
def walk(q, speed=3.3, high=.07, k=1.):
    """A napkin walks by rocking from corner to corner. q: twos(hold). k: 0 stands still."""
    s = np.sin(np.pi * q * speed) * k
    return dict(roll=8 * s, y=high * abs(s))


def hop(t, t0, high=.15, long=.22):
    """-> y. One hop, for a fright, a landing next door or joy."""
    return max(0., high * np.sin(np.pi * clamp((t - t0) / long)))


def fall(t, t0, long=.45, way=1):
    """-> lean. Stands until t0, then falls over like a card. way: 1 onto the back, -1 onto the face."""
    s = t - t0
    k = ease_in(s / long, 2.4) if s > 0 else 0
    return way * (mix(2, 88, k) - (9 * np.exp(-(s - long) * 9) * abs(np.sin((s - long) * 20)) if s > long else 0))


def rise(t, t0, way=1):
    """-> lean. Lies flat until t0, then flips up like a page in a pop-up book."""
    return way * mix(88, 2, spring(t - t0, 1.9, 7.5))


def fly(a, b, k, up=.3):
    """-> x, y, z. A throw from a to b, k from 0 to 1."""
    k = clamp(k)
    return mix(a[0], b[0], k), mix(a[1], b[1], k) + 4 * up * k * (1 - k), mix(a[2], b[2], k)


def on(px, py, x=0., y=0., z=0., size=1.):
    """-> x, y, z in metres of a place on an upright napkin that stands at x, y, z."""
    return x + (px - 310) / 1000 * size, y + (1000 - py) / 1000 * size, z + .03


def boil(t, n=3, start=0):
    """Which of the n drawings of the same thing is on now. The sauce is never still."""
    return (int(round(twos(t, 6) * 6)) + start) % n


class Table:
    def __init__(self, stage):
        self.stage, self.tex, self.known, self.crops, self.ways = stage, stage.tex, OrderedDict(), {}, {}
        self.tex["counter"].repeat_x = self.tex["counter"].repeat_y = True

    # -------------------------------------------------------------- one picture
    def start(self, t, hold, cam, light="evening", to=None, k=0., sharp=0., flat=False, far=False):
        """t, hold: as frame() gets them. cam: x, y, z, tilt, pan, roll, fov. light: evening, night or morning; to and k: on the way to
        another one, k 0..1. sharp: which z is in focus. flat: seen from above, the napkin lies on the counter, for drawing.
        far: a bigger room, for a high camera over a crowd."""
        a, b = LIGHT[light], LIGHT[to or light]
        now = {q: tuple(mix(i, j, k) for i, j in zip(a[q], b[q])) if isinstance(a[q], tuple) else mix(a[q], b[q], k) for q in a}
        self.t, self.hold, self.light, self.cam, self.rooms, self.flat, self.far = t, hold, now, cam, [(light, 1.)] + ([(to, k)] if to and k > 0 else []), flat, far
        for q, v in dict(fov=40, pat=1, sun=now["sun"], cool=now["cool"], warm=now["warm"], ap=0 if flat else 14, focus=max(.3, cam["z"] - sharp)).items():
            cam.setdefault(q, v)

    def done(self, up, over=(), shine=None):
        """The finished picture. up: everything that stands on the counter. over: what sticks to the lens."""
        if self.flat:
            back = [dict(tex="counter", ord=0, z=-1, mesh=(3, 3), mul=tuple(.92 * q for q in self.light["counter"]),
                         pts=lambda u, v, c: ((u - .5) * 7, (v - .5) * 9 + .5, np.full_like(u, -.02), (u - .5) * 7 / 1.3, (v - .5) * 9 / 1.3))]
            return back + list(up) + list(over)
        a = self.light["glow"] if shine is None else shine
        mirror = []
        for q in up:                                                  # the counter is polished: everything stands on its own reflection
            if q.get("ord", 1) == 1 and self.cam["z"] - q["z"] < 9 and a > 0:
                mirror.append(q | dict(pts=lambda u, v, c, f=q["pts"]: (lambda r: (r[0], -r[1], *r[2:]))(f(u, v, c)), ord=.3, a=a * q.get("a", 1), blur=q.get("blur", 0) + 5))
        return self._room() + mirror + list(up) + list(over)

    def _room(self):
        cam, (z, high, foot) = self.cam, (-12.5, 11, -4.3) if self.far else (-7., 6.3, -1.6)
        wide, out = high * self.tex["room_evening"].extra, []

        def wall(s):
            def f(u, v, c):
                U, V = u * 3 - 1, v * 2
                return (U - .5) * wide + .10, s * (V * high + foot), np.full_like(u, z), np.abs(np.mod(U + 1, 2) - 1), V
            return f
        for i, (name, a) in enumerate(self.rooms):
            out.append(dict(tex=f"room_{name}", ord=-1 + .01 * i, z=z, pts=wall(1), mesh=(3, 4), blur=2, a=a))
        ds = np.geomspace(.32, cam["z"] - z + .6, 11)
        for i, (d0, d1) in enumerate(zip(ds[:-1], ds[1:])):
            za, zb, xw, cx = cam["z"] - d1, cam["z"] - d0 + (.30 * d0 if i else 0), .75 * d1 + .3, cam.get("x", 0) + cam.get("pan", 0) * d1

            def pts(u, v, c, za=za, zb=zb, xw=xw, cx=cx):
                X, Z = cx + (u * 2 - 1) * xw, za + (zb - za) * v
                return X, np.zeros_like(X), Z, X / 1.05, Z / 1.05
            out.append(dict(tex="counter", ord=0, z=-i, pts=pts, mesh=(3, 3), mul=self.light["counter"]))
        for i, (name, a) in enumerate(self.rooms):
            out.append(dict(tex=f"room_{name}", ord=.1 + .01 * i, z=z, pts=wall(-1), mesh=(3, 4), blur=16, a=a * self.light["glow"]))
        return out

    # -------------------------------------------------------------- paper and things
    def sheet(self, name, x=0., y=0., z=0., w=.62, h=1., lean=0., turn=0., roll=0., curl=.03, part=(0, 1, 0, 1), lift=0., sit=0., pivot=None, **more):
        """A sheet that stands on its lower edge. lean: degrees back, minus is a bow. turn: around itself. roll: rocks on a corner.
        sit: 1 folds it over the edge of a seat. pivot: (x, y) it rolls around instead of the corner."""
        la, ta, ra = rad(lean), rad(turn), rad(roll)
        u0, u1, v0, v1 = part

        def pts(u, v, cam):
            a, b = (u0 + (u1 - u0) * u - .5) * w, (v0 + (v1 - v0) * v) * h
            c = curl * np.cos(np.clip(a / w, -.8, .8) * 3) - curl * .6 * (b / h - .5) ** 2 + lift
            if ra:
                q, o = (-np.sign(ra) * w / 2, 0) if pivot is None else pivot
                a, b = (a - q) * np.cos(ra) - (b - o) * np.sin(ra) + q, (a - q) * np.sin(ra) + (b - o) * np.cos(ra) + o
            if sit:
                b1, b2, th = .12 * h, .30 * h, sit * rad(84)
                m = np.clip(b - b1, 0, b2 - b1)
                b, c = b - m * (1 - np.cos(th)), c - m * np.sin(th)
            yy, zz = b * np.cos(la) + c * np.sin(la), c * np.cos(la) - b * np.sin(la)
            return x + a * np.cos(ta) + zz * np.sin(ta), y + yy, z - a * np.sin(ta) + zz * np.cos(ta), u, v
        return dict(tex=name, pts=pts, z=z + lift, mesh=more.pop("mesh", (22, 16)), **more)

    def shade(self, x, z, w, d=.3, a=.45):
        """The soft dark patch under everything that stands."""
        return dict(tex="shadow", ord=.5, z=z, pts=lambda u, v, cam: (x + (u - .5) * w, np.full_like(u, .004), z + (v - .5) * d, u, v), a=a)

    def prop(self, name, x=0., y=0., z=0., h=.5, rot=0., turn=0., lean=0., pivot=.5, wide=1., shade=.5, **more):
        """A painted thing from art/: dispenser, shaker, mug, fork, plate, flag, card, or one of your own. rot: turns around pivot (0 foot, 1 top)."""
        name = name if name in self.tex else f"{name}{boil(self.hold, 3, int(x * 7))}"         # flag: flag0, flag1, flag2 in turns
        w = h * self.tex[name].extra * wide
        dark = [self.shade(x, z + .02, w * 1.15, min(.5, .3 * w + .12), shade * clamp(1 - y / .5))] if shade and y < .5 and not self.flat else []
        return dark + [self.sheet(name, x, y, z, w, h, lean, turn, rot, 0, pivot=(0, pivot * h), mesh=(6, 6), **({"lit": self.light["lit"]} | more))]

    # -------------------------------------------------------------- live drawings
    def _live(self, name, make):
        """Every different drawing is made once and kept as long as there is room. -> what make() noted about it"""
        if name in self.known:
            self.known.move_to_end(name)
            return self.known[name][0]
        im, note = make()
        self.stage.load(name, im)
        self.known[name] = note, im.shape[0] * im.shape[1] * 10.7 / 1e6
        while sum(m for _, m in self.known.values()) > 300 and len(self.known) > 40:
            old, _ = self.known.popitem(last=False)
            self.tex.pop(old).release()
        return note

    def _fine(self, z, size):
        """How fine the sauce must be drawn to be sharp from here."""
        px = self.stage.h / (2 * np.tan(rad(self.cam.get("fov", 40)) / 2) * max(.35, self.cam["z"] - z)) * size / 1000 * 1.1
        return min(FINE, key=lambda k: abs(np.log(k / px)))

    def drawing(self, draw, x=0., y=0., z=0., size=1., args=(), drawn=None, box=(-60, -50, 680, 1040), wide=620, high=1000, paper=None, lean=2., turn=0., roll=0., curl=.03, sit=0., pivot=None,
                lift=.012, shade=.45, boils=3, fine=None, way=None, **more):
        """Any squeezed drawing: draw(canvas, *args) in napkin units. size: metres for 1000 units. box: the piece of canvas it needs.
        wide, high: the paper, in units. paper: a picture from art/ to draw on, or None. lift: metres in front of the paper.
        drawn=(from, to): the seconds in which the bottles squeeze it out. They come, draw and leave by themselves.
        way: where a bottle is, seen from its tip. dict(yellow=(.42, .62, .5)) brings the yellow one from the right instead of the left.
        boils: how many drawings take turns. fine: pixels for one unit, worked out from the distance to the camera."""
        k, seed = fine or self._fine(z, size), boil(self.hold, boils, sum(map(ord, repr(args)[:60])))
        key = f"{draw.__code__.co_filename[-40:]}:{draw.__code__.co_firstlineno}:{_short(args)}:{_short(tuple(q.cell_contents for q in draw.__closure__ or ()))}:{_short(draw.__defaults__ or ())}"
        full = lambda c: draw(c, *args)
        share = lambda s: 1. if not drawn else (s - drawn[0]) / (drawn[1] - drawn[0])
        some = round(clamp(share(self.hold)), 3)
        w, h = wide * size / 1000, high * size / 1000
        if self.flat:
            lean = curl = 0
        geo = dict(x=x, y=y, z=z, w=w, h=h, lean=lean, turn=turn, roll=roll, curl=curl * size, sit=sit, pivot=pivot)
        look = {"lit": 0 if self.flat else self.light["lit"]} | more
        out = []
        if paper and self.flat:
            out.append(self.sheet(paper, **(geo | dict(x=x + .02, y=y - .028, z=z - .01)), mul=(0, 0, 0), a=.42, blur=16, ord=.5))
        elif shade and not self.flat:
            out.append(self.shade(x, z + .03, w * (1.2 + .3 * abs(np.sin(rad(lean)))), .32 * size, shade * clamp(1 - .7 * y / size) * clamp(1.3 - abs(lean) / 88)))
        if paper:
            out.append(self.sheet(paper, **geo, **look))
        if some > 0:
            name = f"live:{key}:{box}:{k:.2f}:{seed}:{some}"
            self._live(name, lambda: (squeeze(full, box, k, seed, some).image(), None))
            out.append(self.sheet(name, **geo, part=(box[0] / wide, box[2] / wide, (high - box[3]) / high, (high - box[1]) / high), lift=lift, **(look if "lit" in more or self.flat else look | dict(lit=self.light["ink"]))))
        if drawn and drawn[0] - .15 < self.t < drawn[1] + .25:        # the bottles: their tips touch the paper where the sauce comes out
            if key not in self.ways:
                self.ways[key] = dry_run(full)
            gone = ease_in((self.t - drawn[1]) / .25, 1.6) + ease_in((drawn[0] - self.t) / .15, 1.6)
            for colour, pot, at in ((MUSTARD, "yellow", (-.42, .62, .50)), (KETCHUP, "red", (.50, -.62, .46))):
                tip, at = self.ways[key].tip(colour, clamp(share(self.t))), (way or {}).get(pot, at)
                if tip:
                    s = [float(q[0]) for q in self.sheet("", **geo, lift=lift + .02)["pts"](np.array([tip[0] / wide]), np.array([(high - tip[1]) / high]), self.cam)[:3]]
                    out += self.bottle(pot, np.array(s) + np.array(at) * 1.7 * gone, at, .82 * size, .4 * (gone == 0))
        return out

    def person(self, who, x=0., y=0., z=0., size=1., paper=True, **how):
        """who: a Who from people.py. Then how the napkin is held (lean, turn, roll, curl, sit, drawn ...: see drawing)
        and what the person does (eyes, mouth, look, hands, holds ...: see people.person). Work the acting out from twos(hold)."""
        pose = {q: how.pop(q) for q in list(how) if q in P.POSE}
        fat = pose.get("fat", 1.)
        name = None
        if paper:
            name = paper if isinstance(paper, str) else "napkin_wide" if fat > 1.3 else f"napkin{sum(map(ord, repr(who))) % 3}"
        wide = 1000 if name == "napkin_wide" else 620
        d = (wide - 620) / 2                                          # a big belly gets a wider napkin, the drawing stays in the middle
        b = P.room_for(who, **pose)
        return self.drawing(_wide if d else _person, x, y, z, size, args=(who, tuple(sorted(pose.items()))), box=(b[0] + d, b[1], b[2] + d, b[3]), wide=wide, paper=name, **how)

    def arms(self, who, x=0., y=0., z=0., size=1., hands=(None, None), fingers=(None, None), holds=(None, None), grip=(None, None), fat=1., lift=.05, **how):
        """Only somebody's arms, on a layer of their own: they lie on top of a thing, a second person or the bars of a cell. Draw the person without
        hands= then, and hold both napkins the same way (y, lean, roll, pivot ...). On top of a bottle: ord=3, dof=0, and give it to done(up, over)."""
        pose = dict(hands=hands, fingers=fingers, holds=holds, grip=grip, fat=fat)
        return self.drawing(_arms, x, y, z, size, args=(who, tuple(sorted(pose.items()))), box=P.room_for(who, **pose), lift=lift, **({"shade": 0} | how))

    def gold(self, name, x=0., y=0., z=0., h=.3, rot=0., turn=0., lean=0., pivot=.5, shade=.5, **more):
        """A mustard thing from treasure.py that stands or flies on its own. h: how high it is."""
        k, seed = self._fine(z, h * 2.4), boil(self.hold, 3, len(name))
        draw = THINGS[name]

        def make():
            p = np.vstack([q[2] for way in dry_run(draw).way.values() for q in way])
            box = (*np.minimum(-260, np.floor(p.min(0)) - 50), *np.maximum(260, np.ceil(p.max(0)) + 50))      # a tall thing gets a bigger canvas
            im = squeeze(draw, box, k, seed).image()
            if (name, k) not in self.crops:
                first = im if seed == 0 else squeeze(draw, box, k, 0).image()
                yy, xx = np.where(first[..., 3] > .5)
                self.crops[name, k] = max(0, yy.min() - 3), yy.max() + 3, max(0, xx.min() - 3), xx.max() + 3
            a, b, c, d = self.crops[name, k]
            return np.ascontiguousarray(im[a:b, c:d]), {}
        full = f"live:gold:{name}:{k:.2f}:{seed}"
        self._live(full, make)
        return self.prop(full, x, y, z, h, rot, turn, lean, pivot, shade=shade, **({"lit": 0} | more))

    def shine(self, x, y, z, w=1.2, a=.6, colour=(1., .80, .34)):
        """A soft light around something that glows: the sun at night, a jewel. It falls on what stands behind z. A napkin's z + .006 lights
        the paper and leaves the sauce on it dark and sharp."""
        return [dict(tex="shadow", z=z, pts=lambda u, v, cam: (x + (u - .5) * w, y + (v - .5) * w, np.full_like(u, z), u, v), mul=(0, 0, 0), add=colour, a=a)]

    def eyes_on(self, place, x=0., y=0., z=0., size=1.):
        """-> look= for somebody at x, y, z whose eyes follow a thing at place (x, y, z)."""
        px, py = self.reach(place, x, y, z, size)
        return round(float(clamp((px - 310) / 400, -1, 1)), 1), round(float(clamp((py - 440) / 400, -1, 1)), 1)

    def crowd(self, rows=5, x=0., z=-1., gap=.86, deep=.92, seed=1, kind="today", size=1., hops=0., watch=None, **pose):
        """Rows of people from z backwards, wider with every row, only those the camera sees. kind: today, court, or a list of your own people.
        watch: a place (x, y, z), all eyes follow it. The rest is what they all do (eyes="happy" ...), or pose=function(number, how far away)
        -> what this one does. lean, roll and everything else that T.person takes works too."""
        r, out, cam, n, before = np.random.default_rng(seed), [], self.cam, 0, []
        anybody = lambda: P.anybody(int(r.integers(1 << 30)), kind) if isinstance(kind, str) else kind[int(r.integers(len(kind)))]
        for row in range(rows):
            zz, m, line = z - deep * row, min(2 + row, 8), []
            for c in range(-m, m + 1):
                xx = x + (c + (.5 if row % 2 else 0)) * gap + r.uniform(-.03, .03)
                near = {w for a, w in before if abs(a - xx) < gap} | {w for _, w in line[-1:]}
                who = anybody()
                for _ in range(49):                                   # nobody stands next to somebody who looks the same
                    if who not in near:
                        break
                    who = anybody()
                line.append((xx, who))
                s, ph, dz = size * r.uniform(.94, 1.06), r.uniform(0, 6.28), r.uniform(-.1, .1)
                d = cam["z"] - zz
                n += 1
                if d < .4 or abs(xx - cam.get("x", 0) - cam.get("pan", 0) * d) > .215 * d * np.tan(rad(cam["fov"] / 2)) / .364 + .5:
                    continue
                q = twos(self.hold)
                p = dict(y=hops * abs(np.sin(q * 13 + ph)), roll=1.8 * np.sin(q * 5 + ph), boils=2, mesh=(8, 6)) | (pose["pose"](n, d) if "pose" in pose else pose)
                out += self.person(who, xx, z=zz + dz, size=s, **(dict(look=self.eyes_on(watch, xx, p["y"], zz + dz, s)) if watch else {}) | p)
            before = line
        return out

    # -------------------------------------------------------------- the bottles
    def bottle(self, colour, tip, way=(.5, -.62, .46), size=.82, squeeze=0., **more):
        """colour: red or yellow. tip: where the nozzle is. way: where the rest of the bottle is, seen from the tip. squeeze: 0..1
        One that stands on the counter: standing()."""
        tip, way = np.array(tip, float), np.array(way, float) / np.linalg.norm(way)
        side = np.cross(way, (0, 0, 1.))
        side /= max(1e-6, np.linalg.norm(side))
        ratio = self.tex[f"bottle_{colour}"].extra

        def at(u, v, a=1., b=1.):
            along, w = (1 - v) * size, (u - .5) * size * ratio
            return along * a, w * (1 - squeeze * .46 * np.exp(-((v - .36) / .17) ** 2)) * b

        def body(u, v, cam):
            a, w = at(u, v)
            return tip[0] + way[0] * a - side[0] * w, tip[1] + way[1] * a - side[1] * w, tip[2] + way[2] * a, u, v

        def dark(u, v, cam):
            a, w = at(u, v, 1.10, 1.35)
            return tip[0] + way[0] * a - side[0] * w + .20 * a, tip[1] + way[1] * a - side[1] * w - .24 * a, np.full_like(a, tip[2] - .01), u, v
        z = float(tip[2])
        if way[1] < -.98:                                             # it stands on the counter, nozzle up
            return [self.shade(tip[0], z + .02, .5 * size, .22 * size)] + [dict(tex=f"bottle_{colour}", pts=body, z=z, mesh=(24, 6), lit=self.light["ink"]) | more]
        return [dict(tex="bottle_shadow", pts=dark, z=z, ord=2, dof=0, mesh=(10, 6), a=.8), dict(tex=f"bottle_{colour}", pts=body, z=z + .5, ord=2.5, dof=0, mesh=(24, 6)) | more]

    def standing(self, colour, x=0., z=0., size=.82, **more):
        """A bottle on the counter, nozzle up. colour: red or yellow. size: how high it is."""
        return self.bottle(colour, (x, size, z), (0, -1, 0), size, **more)

    def reach(self, place, x=0., y=0., z=0., size=1.):
        """-> a place on the napkin that stands at x, y, z, for hands=. Seen through the camera it lies exactly on place (x, y, z), however
        far away that is: a hand takes the hat of somebody behind, or picks the sun out of the window."""
        cam = self.cam
        a, b = cam["z"] - place[2], cam["z"] - z
        px = cam.get("x", 0) + cam.get("pan", 0) * b + (place[0] - cam.get("x", 0) - cam.get("pan", 0) * a) * b / a
        py = cam.get("y", 0) + cam.get("tilt", 0) * b + (place[1] - cam.get("y", 0) - cam.get("tilt", 0) * a) * b / a
        return 310 + (px - x) / size * 1000, 1000 - (py - y) / size * 1000

    # -------------------------------------------------------------- drops, splashes, the lens
    def burst(self, t0, at, what="ketchup", n=16, speed=1.6, size=.06, seed=1, g=4., life=1., spread=(20, 160), forward=1., floor=0., **more):
        """Drops fly from at (x, y, z) at t0. what: ketchup, mustard, cream or paper. spread: degrees, 90 is straight up. forward: towards the lens."""
        s = self.t - t0
        if not 0 < s < life:
            return []
        r, out, names = np.random.default_rng(seed), [], DROPS[what]
        for i in range(n):
            a, v, q, fz = rad(r.uniform(*spread)), r.uniform(.4, 1) * speed, r.uniform(.6, 1.3) * size, r.uniform(-.2, 1) * forward
            x, y, z = at[0] + np.cos(a) * v * s, at[1] + np.sin(a) * v * s - g * s * s / 2, at[2] + fz * s
            if y >= floor + q * .2:
                way = np.degrees(np.arctan2(np.sin(a) * v - g * s, np.cos(a) * v)) + 90 if what != "paper" else 400 * s * r.uniform(-1, 1)
                out += self.prop(names[i % len(names)], x, y - q / 2, z, q, way, shade=0, **more)
        return out

    def lens(self, name, cx=0., cy=0., w=1., d=.6, rot=0., h=None, part=(0, 1), **more):
        """Something stuck to the lens. cx, cy: -1..1 across the picture. w: 1 is as wide as the picture. h: 1 is as high as the picture."""
        ar = self.tex[name].extra

        def pts(u, v, cam):
            fh = d * np.tan(rad(cam.get("fov", 40)) / 2)
            fw, r, q = fh * 9 / 16, rad(rot), rad(cam.get("roll", 0))
            uu = part[0] + (part[1] - part[0]) * u
            a, b = (uu * 2 - 1) * w * fw, (v * 2 - 1) * (h * fh if h else w * fw / ar)
            a, b = a * np.cos(r) - b * np.sin(r) + cx * fw, a * np.sin(r) + b * np.cos(r) + cy * fh
            a, b = a * np.cos(q) + b * np.sin(q), -a * np.sin(q) + b * np.cos(q)
            return cam.get("x", 0) + cam.get("pan", 0) * d + a, cam.get("y", 0) + cam.get("tilt", 0) * d + b, np.full_like(a, cam["z"] - d), uu, v
        return dict(tex=name, pts=pts, z=50 - d, ord=5, dof=0, mesh=(8, 8), **more)

    def splat(self, hit, wipe):
        """Ketchup hits the lens at hit and covers everything: cut to the next shot under it. A napkin wipes it off at wipe (takes .46 s)."""
        t, out = self.t, []
        s = t - hit
        if s < 0 or t > wipe + .55:
            return out
        edge = mix(2.35, -2.35, ease((t - wipe) / .46, 1.7))
        grow = mix(.25, 1.95, ease_out(s / .13, 2.2)) + .10 * part_of(t, hit + .1, wipe + .2)
        cut = clamp((edge + grow) / (2 * grow))
        if cut > 0:
            out.append(self.lens("splat", 0, .02 - .05 * part_of(t, hit, wipe + .2), grow, .6, part=(0, cut)))
        if t > wipe:
            a, tip = t - wipe, 11 - 18 * (t - wipe)
            out.append(self.lens("smear", 0, 0, 1.05, .62, h=1.05, part=(clamp((edge + 1.05) / 2.1), 1), a=.75 * (1 - part_of(a, .22, .5))))
            out.append(self.lens("napkin_wide", edge, .06 * np.sin(a * 7), .92, .5, rot=tip, h=1.5, blur=4))
            out.append(self.lens("smear", edge - .42, .06 * np.sin(a * 7), .46, .49, rot=tip, h=1.25, blur=4, a=.9 * part_of(a, .05, .18)))
        return out

    def slap(self, t0, long=.18):
        """A fresh napkin slaps onto the lens and covers the picture. End a shot with it, and start the next one on paper."""
        k = ease_in((self.t - t0) / long, 1.8)
        return [self.lens("napkin_wide", 0, mix(3.1, -.10, k), 1.45, .5, rot=mix(24, 4, k), blur=6 * (1 - k))] if k > 0 else []


def _person(c, who, items):
    P.person(c, who, **dict(items))


def _arms(c, who, items):
    P.arms(c, who, **dict(items))


def _wide(c, who, items):
    c.x0 -= 190
    P.person(c, who, **dict(items))
    c.x0 += 190


def _short(v):
    """A name for everything that changes the drawing, without the noise in the last digits."""
    if callable(v):
        return getattr(v, "__name__", "?")
    if isinstance(v, np.ndarray):
        v = v.tolist()
    if isinstance(v, (float, np.floating)):
        return f"{v:.3g}" if abs(v) < 10 else f"{v:.0f}"
    if isinstance(v, (tuple, list)):
        return "(" + ",".join(_short(q) for q in v) + ")"
    return repr(v)


__all__ = ["Table", "walk", "hop", "fall", "rise", "fly", "on", "boil", "part_of", "clamp", "ease", "ease_in", "ease_out", "mix", "smooth", "spring", "twos"]
