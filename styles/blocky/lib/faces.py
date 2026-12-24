"The printed faces, drawn from scratch. Change or add one here, then run:  python styles/blocky/lib/faces.py Two sheets of 6 x 4 tiles (1024 px): 'rest' (whites, brows, mouth) and\n'pup' (pupils, moved by the gaze), and 'mask' (where pupils may show). One tile = 1.5 stud wide, 1.2 high, face centre in the middle."
from PIL import Image, ImageDraw, ImageFilter
import math, os, numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
S = 2
T = 1024
K = T * S / 1.5
INK = (22, 18, 20, 255)
WH = (255, 255, 255, 255)
DARK = (74, 12, 20, 255)
TON = (236, 92, 92, 255)


def P(x, y):
    return (T * S / 2 + x * K, T * S / 2 - y * K)


def bez(*p, n=60):
    out = []
    for i in range(n + 1):
        q = [tuple(a) for a in p]
        t = i / n
        while len(q) > 1:
            q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(q, q[1:])]
        out.append(q[0])
    return out


def spline(pts, n=16, closed=False):
    """Catmull-Rom through the points."""
    p = list(pts)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        g = (lambda j: p[j % m]) if closed else lambda j: p[min(max(j, 0), m - 1)]
        a, b, c, d = (g(i - 1), g(i), g(i + 1), g(i + 2))
        for k in range(n):
            t = k / n
            out.append(tuple((0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1))))
    if not closed:
        out.append(p[-1])
    return out


class F:

    def __init__(s):
        s.R = Image.new('RGBA', (T * S,) * 2, 0)
        s.U = Image.new('RGBA', (T * S,) * 2, 0)
        s.M = Image.new('L', (T * S,) * 2, 0)
        s.r, s.u, s.m = (ImageDraw.Draw(s.R), ImageDraw.Draw(s.U), ImageDraw.Draw(s.M))

    def line(s, pts, w=0.03, col=INK, taper=0.0, d=None):
        d = d or s.r
        q = [P(*a) for a in pts]
        L = len(q)
        for i in range(L - 1):
            (x0, y0), (x1, y1) = (q[i], q[i + 1])
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2))
            for k in range(n + 1):
                t = k / n
                u = (i + t) / (L - 1)
                r = w * K / 2 * (1 - taper * (1 - math.sin(math.pi * min(max(u, 0.0), 1.0)) ** 0.5))
                x, y = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
                d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    def fill(s, pts, col, d=None):
        (d or s.r).polygon([P(*a) for a in pts], fill=col)

    def oval(s, x, y, w, h, col, d=None):
        a, b = (P(x - w / 2, y + h / 2), P(x + w / 2, y - h / 2))
        (d or s.r).ellipse((*a, *b), fill=col)

    def dot(s, x, y, w=0.12, h=0.2, shine=True, free=True):
        """A classic black oval eye."""
        s.oval(x, y, w, h, INK, s.u)
        if shine:
            s.oval(x + w * 0.16, y + h * 0.22, w * 0.34, h * 0.28, WH, s.u)
        if free:
            s.oval(x, y, w * 3, h * 2.4, 255, s.m)

    def white(s, x, y, w, h, pup=0.07, px=0.0, py=0.0, out=0.022, sq=0.0, lid=None, lidcol=None, iris=None):
        """A big white eye with an outline; lid = (left, right) cuts from the top, 0..1."""
        pts = []
        for i in range(72):
            a = 2 * math.pi * i / 72
            c, z = (math.cos(a), math.sin(a))
            e = 2 / (2 + sq * 3)
            pts.append((x + w / 2 * abs(c) ** e * (1 if c > 0 else -1), y + h / 2 * abs(z) ** e * (1 if z > 0 else -1)))
        if lid:
            top = lambda X: y + h / 2 - h * (lid[0] + (lid[1] - lid[0]) * ((X - x) / w + 0.5))
            pts = [(a, min(b, top(a))) for a, b in pts]
        s.fill(pts, WH)
        s.fill(pts, 255, s.m)
        s.line(pts + pts[:1], out)
        if lid:
            s.line([(x - w * 0.54, min(top(x - w * 0.54), y + h / 2)), (x + w * 0.54, min(top(x + w * 0.54), y + h / 2))], 0.04)
        if iris:
            s.oval(x + px, y + py, pup * 1.9, pup * 1.9, iris, s.u)
        s.oval(x + px, y + py, pup, pup * 1.1, INK, s.u)
        s.oval(x + px + pup * 0.2, y + py + pup * 0.25, pup * 0.32, pup * 0.32, WH, s.u)

    def mouth(s, pts, teeth=0.0, low=0.0, tongue=None, col=DARK, out=0.024, cut=0):
        """An open mouth: closed curve; teeth = height of the top row, low = the bottom row."""
        m = Image.new('L', s.R.size, 0)
        ImageDraw.Draw(m).polygon([P(*a) for a in pts], fill=255)
        I = Image.new('RGBA', s.R.size, col)
        d = ImageDraw.Draw(I)
        xs = [a[0] for a in pts]
        ys = [a[1] for a in pts]
        x0, x1, y0, y1 = (min(xs), max(xs), min(ys), max(ys))
        if tongue:
            s.oval(*tongue, TON, d)
        g = np.asarray(m) > 0
        if teeth or low:
            A = np.asarray(I).copy()
            any_ = g.any(0)
            tp = g.argmax(0)
            bt = g.shape[0] - 1 - g[::-1].argmax(0)
            Y = np.arange(g.shape[0])[:, None]
            band = np.zeros_like(g)
            if teeth:
                band |= any_ & (Y >= tp) & (Y < tp + teeth * K)
            if low:
                band |= any_ & (Y <= bt) & (Y > bt - low * K)
            A[band] = WH
            I = Image.fromarray(A)
            d = ImageDraw.Draw(I)
            for i in range(1, cut):
                X = x0 + (x1 - x0) * i / cut
                s.line([(X, y1), (X, y1 - teeth)] if not low else [(X, y1), (X, y0)], 0.01, (150, 140, 150, 255), d=d)
        s.R.paste(I, (0, 0), m)
        s.r = ImageDraw.Draw(s.R)
        s.line(list(pts) + [pts[0]], out)

    def sweat(s, x, y, k=0.1):
        s.fill(spline([(x, y + k), (x + k * 0.38, y), (x, y - k * 0.4), (x - k * 0.38, y)], closed=True), (150, 214, 255, 255))
        s.oval(x - k * 0.1, y, k * 0.16, k * 0.3, WH)

    def blush(s, x, y, w=0.17, h=0.09, col=(255, 120, 90, 90)):
        s.oval(x, y, w, h, col)


def smilebox(w, top, bot, y):
    return bez((-w, y + top), (0, y + top - 0.05), (w, y + top)) + bez((w, y + top), (w * 0.8, y + bot), (0, y + bot), (-w * 0.8, y + bot), (-w, y + top))[1:-1]


def wob(x0, x1, y, a, n, ph=0):
    return [(x0 + (x1 - x0) * i / 80, y + a * math.sin(ph + n * 2 * math.pi * i / 80)) for i in range(81)]


def kid(k):
    f = F()
    E = 0.22
    if k == 'classic':
        f.dot(-E, 0.1)
        f.dot(E, 0.1)
        f.line(bez((-0.25, -0.13), (-0.14, -0.29), (0.14, -0.29), (0.25, -0.13)), 0.034, taper=0.35)
    if k == 'classic_b':
        [f.line(bez((x - 0.08, 0.08), (x, 0.14), (x + 0.08, 0.08)), 0.03) for x in (-E, E)]
        f.line(bez((-0.25, -0.13), (-0.14, -0.29), (0.14, -0.29), (0.25, -0.13)), 0.034, taper=0.35)
    if k == 'focus':
        f.white(-E, 0.08, 0.27, 0.22, 0.1, lid=(0.18, 0.52))
        f.white(E, 0.08, 0.27, 0.22, 0.1, lid=(0.52, 0.18))
        f.line([(-0.4, 0.28), (-0.09, 0.13)], 0.055)
        f.line([(0.4, 0.28), (0.09, 0.13)], 0.055)
        f.mouth(spline([(-0.2, -0.17), (0, -0.14), (0.2, -0.17), (0.22, -0.27), (0, -0.31), (-0.22, -0.27)], closed=True), teeth=0.2, cut=6, col=WH)
        f.line([(-0.21, -0.225), (0.21, -0.225)], 0.012)
    if k == 'tongue':
        f.white(-E, 0.1, 0.25, 0.25, 0.11, lid=(0.3, 0.42))
        f.white(E, 0.1, 0.25, 0.25, 0.11, lid=(0.42, 0.3))
        f.line([(-0.38, 0.24), (-0.1, 0.2)], 0.045)
        f.line([(0.38, 0.24), (0.1, 0.2)], 0.045)
        f.fill(spline([(0.07, -0.18), (0.2, -0.17), (0.23, -0.28), (0.16, -0.35), (0.08, -0.29)], closed=True), TON)
        f.line(spline([(0.07, -0.18), (0.2, -0.17), (0.23, -0.28), (0.16, -0.35), (0.08, -0.29)], closed=True), 0.02)
        f.line(bez((-0.22, -0.16), (0, -0.22), (0.24, -0.15)), 0.034)
    if k in ('shock', 'shock2'):
        z = 1.12 if k == 'shock2' else 1
        f.white(-E - 0.02, 0.13, 0.33 * z, 0.37 * z, 0.06)
        f.white(E + 0.02, 0.13, 0.33 * z, 0.37 * z, 0.06)
        f.line(bez((-0.38, 0.4), (-0.24, 0.48), (-0.12, 0.42)), 0.036)
        f.line(bez((0.38, 0.4), (0.24, 0.48), (0.12, 0.42)), 0.036)
        if k == 'shock':
            f.mouth(spline([(0, -0.14), (0.07, -0.2), (0, -0.31), (-0.07, -0.2)], closed=True))
        else:
            f.mouth(spline([(0, -0.11), (0.13, -0.18), (0.11, -0.38), (0, -0.44), (-0.11, -0.38), (-0.13, -0.18)], closed=True), tongue=(0, -0.4, 0.2, 0.13), teeth=0.035)
    if k == 'scream':
        f.white(-E - 0.03, 0.19, 0.36, 0.33, 0.05)
        f.white(E + 0.03, 0.16, 0.32, 0.38, 0.05)
        f.line([(-0.42, 0.34), (-0.14, 0.46)], 0.042)
        f.line([(0.42, 0.36), (0.14, 0.46)], 0.042)
        f.mouth(spline([(-0.2, -0.05), (0, -0.02), (0.21, -0.05), (0.27, -0.28), (0.17, -0.49), (0, -0.52), (-0.18, -0.48), (-0.26, -0.26)], closed=True), teeth=0.06, tongue=(0, -0.46, 0.3, 0.22))
        f.sweat(-0.52, 0.3)
        f.sweat(0.54, 0.16, 0.08)
    if k == 'panic':
        f.white(-E - 0.02, 0.13, 0.33, 0.32, 0.055)
        f.white(E + 0.02, 0.13, 0.3, 0.27, 0.055)
        f.line([(-0.4, 0.27), (-0.12, 0.4)], 0.042)
        f.line([(0.4, 0.25), (0.12, 0.38)], 0.042)
        a = wob(-0.27, 0.27, -0.17, 0.018, 3)
        b = wob(0.27, -0.27, -0.31, 0.018, 3)
        f.mouth(a + b, teeth=0.001, low=0.001, cut=8, col=WH)
        f.line(wob(-0.27, 0.27, -0.24, 0.018, 3), 0.012)
        f.sweat(-0.53, 0.2)
        f.sweat(0.55, 0.33, 0.085)
    if k == 'yell':
        for sx in (-1, 1):
            f.line([(sx * 0.37, 0.22), (sx * 0.11, 0.12), (sx * 0.36, 0.03)], 0.045)
            f.line([(sx * 0.4, 0.35), (sx * 0.12, 0.25)], 0.05)
        f.mouth(spline([(-0.27, -0.06), (0, -0.03), (0.27, -0.06), (0.28, -0.26), (0.16, -0.46), (0, -0.49), (-0.16, -0.46), (-0.28, -0.26)], closed=True), teeth=0.075, tongue=(0, -0.44, 0.32, 0.2))
    if k == 'yell2':
        for sx in (-1, 1):
            f.line([(sx * 0.37, 0.2), (sx * 0.11, 0.11), (sx * 0.36, 0.03)], 0.045)
            f.line([(sx * 0.4, 0.32), (sx * 0.12, 0.23)], 0.05)
        f.mouth(spline([(-0.22, -0.12), (0, -0.1), (0.22, -0.12), (0.2, -0.27), (0, -0.33), (-0.2, -0.27)], closed=True), teeth=0.06, tongue=(0, -0.3, 0.24, 0.1))
    if k == 'dread':
        f.white(-E, 0.1, 0.3, 0.3, 0.045, lid=(0.12, 0.06))
        f.white(E, 0.1, 0.3, 0.3, 0.045, lid=(0.06, 0.12))
        f.line(bez((-0.33, -0.09), (-0.22, -0.12), (-0.11, -0.09)), 0.015)
        f.line(bez((0.33, -0.09), (0.22, -0.12), (0.11, -0.09)), 0.015)
        f.line([(-0.38, 0.3), (-0.13, 0.37)], 0.036)
        f.line([(0.38, 0.3), (0.13, 0.37)], 0.036)
        f.line(wob(-0.17, 0.17, -0.25, 0.02, 2.5), 0.032)
        f.sweat(-0.5, 0.26)
    if k == 'smug':
        f.white(-E, 0.1, 0.28, 0.27, 0.11, 0.03, lid=(0.46, 0.46))
        f.white(E, 0.1, 0.28, 0.27, 0.11, 0.03, lid=(0.4, 0.4))
        f.line(bez((-0.38, 0.22), (-0.22, 0.28), (-0.09, 0.23)), 0.04)
        f.line(bez((0.09, 0.3), (0.24, 0.42), (0.38, 0.33)), 0.04)
        f.line(bez((-0.18, -0.2), (0.05, -0.29), (0.27, -0.1)), 0.036)
    if k == 'joy':
        for x in (-E, E):
            f.line(bez((x - 0.11, 0.06), (x, 0.24), (x + 0.11, 0.06)), 0.042)
        f.mouth(smilebox(0.27, 0.1, -0.26, -0.18), teeth=0.06, tongue=(0, -0.4, 0.28, 0.16))
        f.blush(-0.42, -0.06)
        f.blush(0.42, -0.06)
    if k == 'ko':
        for x in (-E, E):
            f.line([(x - 0.09, 0.19), (x + 0.09, 0.01)], 0.045)
            f.line([(x + 0.09, 0.19), (x - 0.09, 0.01)], 0.045)
        f.mouth(spline([(-0.13, -0.18), (0, -0.15), (0.13, -0.18), (0.1, -0.31), (0, -0.34), (-0.1, -0.31)], closed=True), tongue=(0.02, -0.33, 0.16, 0.12))
    return f


def lady(k):
    f = F()
    E = 0.22
    BR = (92, 34, 26, 255)
    LIP = (196, 38, 62, 255)

    def lash(sx, x, y, up=0.05):
        [f.line([(sx * (x + a), y + b), (sx * (x + a + 0.07), y + b + up * c)], 0.026) for a, b, c in ((0.0, 0.0, 1.0), (0.02, -0.045, 0.5))]
    if k == 'lady_side':
        f.white(-E, 0.1, 0.29, 0.24, 0.1, lid=(0.44, 0.5), iris=(66, 140, 76, 255))
        f.white(E, 0.1, 0.29, 0.24, 0.1, lid=(0.5, 0.44), iris=(66, 140, 76, 255))
        [lash(s, 0.35, 0.11) for s in (-1, 1)]
        f.line([(-0.4, 0.27), (-0.1, 0.18)], 0.05, BR)
        f.line([(0.4, 0.27), (0.1, 0.18)], 0.05, BR)
        f.line(bez((-0.13, -0.25), (0, -0.2), (0.13, -0.25)), 0.05, LIP, taper=0.5)
    if k in ('lady_yell', 'lady_yell2'):
        w = 1 if k == 'lady_yell' else 0.66
        f.white(-E - 0.01, 0.14, 0.32, 0.3, 0.055, lid=(0.02, 0.44))
        f.white(E + 0.01, 0.14, 0.32, 0.3, 0.055, lid=(0.44, 0.02))
        [lash(s, 0.38, 0.17) for s in (-1, 1)]
        f.line([(-0.42, 0.4), (-0.08, 0.2)], 0.068, BR)
        f.line([(0.42, 0.4), (0.08, 0.2)], 0.068, BR)
        f.line([(-0.03, 0.24), (-0.02, 0.16)], 0.02)
        f.line([(0.03, 0.24), (0.02, 0.16)], 0.02)
        q = [(-0.28, -0.09), (0, -0.05), (0.28, -0.09), (0.31, -0.28), (0.19, -0.49 * w - 0.16 * (1 - w)), (0, -0.53 * w - 0.16 * (1 - w)), (-0.19, -0.49 * w - 0.16 * (1 - w)), (-0.31, -0.28)]
        q = [(x, max(y, -0.53)) for x, y in q]
        f.mouth(spline(q, closed=True), teeth=0.075, low=0.04, tongue=(0, -0.45 * w - 0.1 * (1 - w), 0.34, 0.2), out=0.046)
        f.line(spline(q, closed=True) + [q[0]], 0.046, LIP)
    if k == 'lady_sweet':
        for x in (-E, E):
            f.line(bez((x - 0.11, 0.06), (x, 0.22), (x + 0.11, 0.06)), 0.04)
            lash(1 if x > 0 else -1, 0.3, 0.08)
        f.line(bez((-0.36, 0.27), (-0.22, 0.35), (-0.1, 0.29)), 0.036, BR)
        f.line(bez((0.36, 0.27), (0.22, 0.35), (0.1, 0.29)), 0.036, BR)
        f.mouth(smilebox(0.22, 0.06, -0.14, -0.18), teeth=0.07, col=LIP)
        f.blush(-0.42, -0.06)
        f.blush(0.42, -0.06)
    return f


def alt(k):
    f = F()
    E = 0.21
    if k == 'girl':
        for sx in (-1, 1):
            f.white(sx * E, 0.08, 0.24, 0.3, 0.15, iris=(96, 58, 40, 255))
            [f.line([(sx * (0.31 + a), 0.19 + b), (sx * (0.38 + a), 0.25 + b)], 0.024) for a, b in ((0, 0), (0.02, -0.06))]
            f.line(bez((sx * 0.32, 0.32), (sx * 0.2, 0.37), (sx * 0.1, 0.33)), 0.026)
        f.mouth(smilebox(0.15, 0.03, -0.12, -0.2), teeth=0.04)
        f.blush(-0.4, -0.08)
        f.blush(0.4, -0.08)
    LSH = lambda x=0.33, y=0.17: [f.line([(sx * (x + a), y + b), (sx * (x + a + 0.08), y + b + 0.05)], 0.026) for sx in (-1, 1) for a, b in ((0, 0), (0.02, -0.07))]
    if k == 'girl_yay':
        for sx in (-1, 1):
            f.white(sx * (E + 0.01), 0.1, 0.27, 0.31, 0.17, iris=(96, 58, 40, 255))
            f.line(bez((sx * 0.36, 0.36), (sx * 0.22, 0.43), (sx * 0.1, 0.37)), 0.032)
        LSH()
        f.mouth(smilebox(0.26, 0.1, -0.27, -0.15), teeth=0.07, tongue=(0, -0.38, 0.28, 0.15))
        f.blush(-0.43, -0.08)
        f.blush(0.43, -0.08)
    if k == 'girl_side':
        for sx in (-1, 1):
            f.white(sx * (E + 0.01), 0.1, 0.27, 0.27, 0.14, lid=(0.4, 0.4), iris=(96, 58, 40, 255))
            f.line([(sx * 0.37, 0.29), (sx * 0.1, 0.25)], 0.036)
        LSH(0.33, 0.13)
        f.line(bez((-0.1, -0.2), (0.0, -0.23), (0.12, -0.2)), 0.034)
        f.blush(-0.42, -0.08)
        f.blush(0.42, -0.08)
    if k == 'girl_shock':
        for sx in (-1, 1):
            f.white(sx * (E + 0.02), 0.13, 0.32, 0.37, 0.07)
            f.line(bez((sx * 0.38, 0.39), (sx * 0.24, 0.48), (sx * 0.12, 0.42)), 0.034)
        LSH(0.38, 0.2)
        f.mouth(spline([(0, -0.11), (0.13, -0.18), (0.11, -0.36), (0, -0.42), (-0.11, -0.36), (-0.13, -0.18)], closed=True), tongue=(0, -0.38, 0.2, 0.13), teeth=0.035)
    if k == 'chill':
        [f.white(sx * E, 0.1, 0.26, 0.22, 0.1, lid=(0.42, 0.42)) for sx in (-1, 1)]
        f.line([(-0.33, 0.24), (-0.1, 0.24)], 0.04)
        f.line([(0.33, 0.24), (0.1, 0.24)], 0.04)
        f.line(bez((-0.12, -0.2), (0.05, -0.25), (0.2, -0.16)), 0.032)
    if k == 'cheer':
        [f.dot(sx * E, 0.12, 0.11, 0.17) for sx in (-1, 1)]
        f.mouth(smilebox(0.25, 0.08, -0.26, -0.15), teeth=0.06, tongue=(0, -0.38, 0.26, 0.14))
    return f


KINDS = ['classic', 'classic_b', 'focus', 'tongue', 'shock', 'shock2', 'scream', 'panic', 'yell', 'yell2', 'dread', 'smug', 'joy', 'ko', 'lady_side', 'lady_yell', 'lady_yell2', 'lady_sweet', 'girl', 'chill', 'cheer', 'girl_yay', 'girl_side', 'girl_shock']
if __name__ == '__main__':
    A = {n: Image.new('RGBA', (T * 6, T * 4), 0) for n in ('rest', 'pup')}
    Mk = Image.new('L', (T * 6, T * 4), 0)
    prev = Image.new('RGB', (7 * 300, 4 * 240), (60, 60, 70))
    for i, k in enumerate(KINDS):
        f = lady(k) if k.startswith('lady') else alt(k) if k.startswith('girl') or k in ('chill', 'cheer') else kid(k)
        c = (i % 6 * T, i // 6 * T)
        r, u, m = (q.resize((T, T), Image.LANCZOS) for q in (f.R, f.U, f.M))
        A['rest'].paste(r, c)
        A['pup'].paste(u, c)
        Mk.paste(m, c)
        b = Image.new('RGBA', (T, T), (250, 205, 40, 255))
        b.alpha_composite(r)
        u.putalpha(Image.fromarray(np.minimum(np.asarray(u.getchannel('A')), np.asarray(m))))
        b.alpha_composite(u)
        prev.paste(b.crop((0, 102, T, 922)).resize((296, 237)).convert('RGB'), (i % 7 * 300, i // 7 * 240))
    [A[n].save(f'{OUT}/f_{n}.png') for n in A]
    Mk.save(f'{OUT}/f_mask.png')
    prev.save(f'{OUT}/f_preview.png')
    print(len(KINDS))
