"""The paint box of this look: ketchup and mustard that look wet, thick and freshly squeezed, and paper napkins.

A Canvas is measured in napkin units: a person's napkin is 620 wide and 1000 high, x goes right, y goes down. k = pixels for one unit.
seed = which drawing of the same thing this is. Three of them take turns, so the sauce never sits still."""
import zlib

import cv2
import numpy as np

KETCHUP, MUSTARD, INSIDE = (196, 18, 10), (250, 184, 10), (92, 6, 10)
GOLD, CREAM, ROBE, BLUSH, SKIN = (255, 206, 60), (255, 250, 232), (226, 60, 44), (232, 84, 66), (255, 252, 246)
_id = lambda name: zlib.crc32(name.encode())


def curve(pts, closed=False, n=20):
    """A soft line through the points."""
    p = np.array(pts, float)
    q = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:]):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + ([p[:1]] if closed else [p[-1:]]))


def ring(cx, cy, rx, ry, a0=0, a1=360, n=14, turn=0):
    a = np.radians(np.linspace(a0, a1, n))
    x, y, r = np.cos(a) * rx, np.sin(a) * ry, np.radians(turn)
    return np.stack([cx + x * np.cos(r) - y * np.sin(r), cy + x * np.sin(r) + y * np.cos(r)], 1)


def turned(pts, about, deg, sx=1., sy=1., dx=0., dy=0.):
    a, p = np.radians(deg), (np.asarray(pts, float) - about) * (sx, sy)
    return np.stack([p[:, 0] * np.cos(a) - p[:, 1] * np.sin(a), p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a)], 1) + about + (dx, dy)


def grain(shape, cw, ch, seed):
    g = np.random.default_rng(seed).normal(0, 1, (int(shape[0] / ch) + 3, int(shape[1] / cw) + 3)).astype(np.float32)
    return cv2.resize(g, (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC)


_L = np.array([-.45, -.68, .58]) / np.linalg.norm([-.45, -.68, .58])
_H = (_L + [0, 0, 1]) / np.linalg.norm(_L + [0, 0, 1])


def wet(mask, colour, k, seed, fat=17):
    """A mask becomes thick sauce: round edges and a hard shine. -> rgb, alpha"""
    fat = fat * k
    a = mask.astype(np.float32) / 255
    d = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 5)
    t = np.minimum(d / fat, 1)
    h = fat * np.sqrt(np.maximum(1 - (1 - t) ** 2, 0)) + grain(mask.shape, 17 * k, 17 * k, seed) * t * .34 * k
    h = cv2.GaussianBlur(h, (0, 0), 2.2 * k)
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    q = 1 / np.sqrt(gx * gx + gy * gy + .3844)
    nx, ny, nz = -gx * q, -gy * q, .62 * q
    dif = np.clip(nx * _L[0] + ny * _L[1] + nz * _L[2], 0, 1)
    sp = np.clip(nx * _H[0] + ny * _H[1] + nz * _H[2], 0, 1)
    c = np.array(colour, np.float32) / 255
    rgb = c * (.42 + .78 * dif)[..., None] + np.array([1, .96, .9], np.float32) * (.95 * sp ** 70 + .16 * sp ** 12)[..., None]
    rgb += (np.clip(ny, 0, 1) ** 2 * .22)[..., None] * np.array([1, .55, .3], np.float32)
    return np.clip(rgb, 0, 1), a


class Canvas:
    """line, dot and fill draw. lift() ends a layer: what comes next lies on top of it."""
    def __init__(self, box, k=1., seed=0):
        self.x0, self.y0, x1, y1 = box
        self.upto, self.plan, self.used, self.way, self.dry = {}, None, {}, {}, False
        self.log, self.cue, self.nth = [], {}, {}
        self.k, self.seed = k, seed
        self.h, self.w = round((y1 - self.y0) * k), round((x1 - self.x0) * k)
        self.P, self.A = np.zeros((self.h, self.w, 3), np.float32), np.zeros((self.h, self.w), np.float32)
        self.m = self.col = None

    def px(self, p):
        return (np.asarray(p, float) - (self.x0, self.y0)) * self.k

    def _share(self, colour, length):
        """How much of the next stroke is there already, while the bottle is still at work? 0..1"""
        before = self.used.get(colour, 0.)
        self.used[colour] = before + length
        if self.plan is None:
            return 1.
        return float(np.clip((self.plan.get(colour, 0.) * self.upto.get(colour, min(self.upto.values())) - before) / max(length, 1e-6), 0, 1))

    def _on(self, colour):
        if self.m is None or self.col != colour:
            self.lift()
            self.m, self.col = np.zeros((self.h, self.w), np.uint8), colour

    def line(self, colour, name, pts, w=31, upto=1., closed=False, tail=1.):
        """One squeeze of the bottle through these points. w: how thick. The same name always gives the same hand."""
        c = np.asarray(pts, float)
        c = curve(c, closed) if len(c) > 2 else c
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        self.way.setdefault(colour, []).append((self.used.get(colour, 0.), d[-1], c, d))
        if self.dry:
            self.log.append(("line", colour, self.used.get(colour, 0.), d[-1], _even(c, d, 24)))
        upto *= self._share(colour, d[-1])
        if upto <= 0 or self.dry:
            return
        self._on(colour)
        own, boil = np.random.default_rng(_id(name)).uniform(0, 6.28, 5), np.random.default_rng(_id(name) + 7919 * (self.seed + 1)).uniform(0, 6.28, 4)
        s = np.arange(0, d[-1] * min(upto, 1) + .1, 3.5 / max(self.k, .4))
        z = min(1, w / 26)
        x = np.interp(s, d, c[:, 0]) + z * (2.4 * np.sin(s / 61 + own[0]) + 1.7 * np.sin(s / 43 + boil[0]) + 1.0 * np.sin(s / 23 + boil[1]))
        y = np.interp(s, d, c[:, 1]) + z * (2.4 * np.sin(s / 57 + own[1]) + 1.7 * np.sin(s / 47 + boil[2]) + 1.0 * np.sin(s / 27 + boil[3]))
        f = w * (1 + .11 * np.sin(s / 38 + own[2]) + .06 * np.sin(s / 15 + own[3]) + .05 * np.sin(s / 29 + boil[1]))
        if not closed:
            f += w * .22 * np.exp(-s / (w * .7)) + tail * w * .26 * np.exp(-(s[-1] - s) / (w * .7))
        for a, b, r in zip((x - self.x0) * self.k, (y - self.y0) * self.k, f * self.k / 2):
            if -99 < a < self.w + 99 and -99 < b < self.h + 99:
                cv2.circle(self.m, (round(a * 16), round(b * 16)), max(1, round(r * 16)), 255, -1, cv2.LINE_AA, 4)

    def dot(self, colour, x, y, rx, ry=None, turn=0):
        ry = rx if ry is None else ry
        self.way.setdefault(colour, []).append((self.used.get(colour, 0.), rx + ry, np.array([(x, y)] * 2, float), np.array([0., rx + ry])))
        g = self._share(colour, rx + ry)
        rx, ry = rx * g, ry * g
        if min(rx, ry) <= 1 or self.dry:
            return
        self._on(colour)
        r = np.random.default_rng(int(abs(x) * 7 + abs(y)) + 31 * self.seed).uniform(-1.6, 1.6, 2)
        a, b = self.px((x + r[0] * .6, y + r[1] * .6))
        cv2.ellipse(self.m, (round(a * 16), round(b * 16)), (round((rx + r[0]) * self.k * 16), round((ry + r[1]) * self.k * 16)), turn, 0, 360, 255, -1, cv2.LINE_AA, 4)

    def _over(self, box, rgb, a):
        y0, y1, x0, x1 = box
        a = a[..., None]
        self.P[y0:y1, x0:x1] = self.P[y0:y1, x0:x1] * (1 - a) + rgb * a
        self.A[y0:y1, x0:x1] += (1 - self.A[y0:y1, x0:x1]) * a[..., 0]

    def _box(self, m, pad):
        x, y, w, h = cv2.boundingRect(m)
        pad = int(pad * self.k)
        return (max(0, y - pad), min(self.h, y + h + pad), max(0, x - pad), min(self.w, x + w + pad)) if w else None

    def lift(self):
        """The bottle leaves the paper: what is there now is finished, the next line lies on top of it."""
        if self.m is None or self.dry:
            return
        m, col, self.m = self.m, self.col, None
        b = self._box(m, 46)
        if b is None:
            return
        rgb, a = wet(m[b[0]:b[1], b[2]:b[3]], col, self.k, self.seed + _id(str(col)) % 97)
        tint = np.array(col, np.float32) / 255
        self._over(b, tint, .20 * cv2.GaussianBlur(a, (0, 0), 13 * self.k))                    # it soaks into the paper
        sh = np.zeros_like(a)
        i, j = max(1, round(9 * self.k)), max(1, round(7 * self.k))
        sh[i:, j:] = a[:-i, :-j]
        self._over(b, np.array([.10, .02, .03], np.float32), .46 * cv2.GaussianBlur(sh, (0, 0), 7 * self.k))
        self._over(b, rgb, a)

    def fill(self, colour, pts, k=.6, name="film", soft=3, streak=.22, closed=True):
        """A thin smear inside a shape: streaky, like spread with a knife. k: how much of it. The picture under it still shows through below 1.
        Call it before the line around it. While the bottle works, the smear waits until that line is nearly closed."""
        shape, self.nth[name] = curve(pts, closed), self.nth.get(name, 0) + 1
        if self.dry:
            self.log.append(("fill", (name, self.nth[name]), shape))
            return
        self.lift()
        if self.plan is not None and (name, self.nth[name]) in self.cue:
            pot, a, b = self.cue[name, self.nth[name]]
            k *= float(np.clip((self.plan[pot] * self.upto.get(pot, min(self.upto.values())) - a) / max(b - a, 1e-6), 0, 1))
        if k <= 0:
            return
        m = np.zeros((self.h, self.w), np.uint8)
        cv2.fillPoly(m, [np.round(self.px(shape) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        b = self._box(m, 8)
        if b is None:
            return
        a = cv2.GaussianBlur(m[b[0]:b[1], b[2]:b[3]], (0, 0), soft * self.k).astype(np.float32) / 255
        g = .5 + .5 * np.tanh(grain(a.shape, 90 * self.k, 14 * self.k, _id(name) % 9999))
        self._over(b, np.array(colour, np.float32) / 255 * (.86 + .14 * g)[..., None], a * (k if k > .95 else k * (1 - streak + streak * g)))

    def tip(self, colour, upto, slow=.05):
        """Where is the nozzle when this much of the drawing is done? A hand does not jump from line to line, so it cuts the corners."""
        way = self.way.get(colour)
        if not way:
            return None
        spots, total = [], way[-1][0] + way[-1][1]
        for s in np.clip(upto + np.linspace(-slow, slow, 11), 0, 1) * total:
            start, _, c, d = next((q for q in way if s <= q[0] + q[1]), way[-1])
            spots.append((np.interp(s - start, d, c[:, 0]), np.interp(s - start, d, c[:, 1])))
        return tuple(np.mean(spots, 0))

    def image(self):
        self.lift()
        return np.dstack([self.P, self.A])


def _even(c, d, n):
    """n points with the same distance along a line. d: how far each of its points is from the start."""
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, c[:, 0]), np.interp(s, d, c[:, 1])], 1)


def _cue(log, i, shape):
    """What smear number i waits for -> bottle, from, to: the last quarter of the lines that run along its edge. No such line: the next one."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(shape, axis=0).T))]
    edge, near = _even(shape, d, 240), np.clip(.08 * np.ptp(shape, 0).min(), 8, 30)
    along = lambda q: (np.hypot(*np.moveaxis(q[-1][:, None] - edge[None], 2, 0)).min(1) < near).mean() > .7
    before, after = ([q for q in part if q[0] == "line"] for part in (log[:i], log[i + 1:]))
    own = []
    for q in after[:8]:
        if along(q) and (not own or q[1] == own[0][1]):
            own.append(q)
        elif own:
            break
    if not own:                                                       # drawn after the line around it, or without one
        own = [q for q in before[-8:] if along(q)][-1:] or after[:1] or before[-1:]
    if not own:
        return None
    a, b = own[0][2], own[-1][2] + own[-1][3]
    return own[0][1], a + .75 * (b - a), b


def dry_run(draw):
    """The same drawing without any sauce: only the way of the nozzle, and what every smear waits for. Fast."""
    c = Canvas((0, 0, 1, 1))
    c.dry = True
    draw(c)
    c.cue = {q[1]: _cue(c.log, i, q[2]) for i, q in enumerate(c.log) if q[0] == "fill"}
    c.cue = {name: q for name, q in c.cue.items() if q}
    return c


def squeeze(draw, box, k=1., seed=0, upto=1.):
    """draw(canvas) -> the finished Canvas. upto below 1: only the first part of all the lines, the bottle is still at work."""
    c = Canvas(box, k, seed)
    if upto < 1.:
        dry = dry_run(draw)
        c.plan, c.cue, c.upto = dry.used, dry.cue, {KETCHUP: upto, MUSTARD: upto}
    draw(c)
    c.lift()
    return c


def napkin(w, h, seed):
    """A paper napkin: folds, a pressed border, a slightly wavy edge. -> premultiplied picture"""
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    v = np.full((h, w), .955, np.float32)
    v += .020 * cv2.resize(r.normal(0, 1, (9, 7)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) + .022 * cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.3)
    for pos, ax in ((w * .5, x), (h * .52, y)):
        d = ax - pos - 5 * np.sin((y if ax is x else x) / 190)
        v += -.10 * np.exp(-(d / 5) ** 2) + .05 * np.exp(-((d + 11) / 9) ** 2) - .028 * np.tanh(d / 46) * np.exp(-(d / 170) ** 2)
    e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
    along = np.where(np.minimum(x, w - x) < np.minimum(y, h - y), y, x)
    for k in (30, 52):
        dot = np.exp(-(((along % 22) - 11) ** 2 + (e - k) ** 2) / 26)
        v += -.10 * dot + .05 * np.roll(dot, (3, 3), (0, 1))
    wave = 7 + 4 * np.sin(along / 37 + seed) + 2 * np.sin(along / 13)
    a = np.clip((e - wave) / 2, 0, 1)
    v -= .10 * np.exp(-((e - wave) / 9) ** 2)
    rgb = np.clip(np.dstack([v, v * .975, v * .925]), 0, 1)
    return np.dstack([rgb * a[..., None], a]).astype(np.float32)


def over(back, front):
    """front on back, both premultiplied."""
    return front + back * (1 - front[..., 3:])


def save(path, im, quality=92):
    """A premultiplied picture -> a small .webp file with its see-through parts."""
    a = im[..., 3:]
    out = np.dstack([np.where(a > 0, im[..., :3] / np.maximum(a, 1e-4), 0)[..., ::-1], a])
    cv2.imwrite(str(path), (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, quality])
