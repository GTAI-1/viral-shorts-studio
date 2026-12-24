"""Mustard things: what everybody wants. Each one is about 400 units wide around its own middle.

    coin(c, x, y, k, turn)          # k: size, turn: degrees. The same drawing works on a napkin, in a hand and on its own
Your own: write a function like these and add it to THINGS, for example THINGS["guitar"] = guitar."""
import numpy as np

from sauce import CREAM, GOLD, KETCHUP, MUSTARD, ring, turned

R, Y = KETCHUP, MUSTARD


def _put(x, y, k, turn, middle=(0, 0)):
    return lambda pts: turned((np.asarray(pts, float) - middle) * k, (0, 0), turn) + (x, y)


def _solid(c, pts, colour=GOLD, name="gold"):
    c.fill(colour, pts, 1., name)


def crown(c, x=0, y=0, k=1., turn=0):
    k *= .84
    o = _put(x, y, k, turn, (500, 172))
    _solid(c, o([(286, 262), (266, 96), (372, 182), (500, 54), (628, 182), (734, 96), (714, 262), (500, 292)]))
    c.line(Y, "crown", o([(286, 262), (262, 88), (372, 182), (500, 46), (628, 182), (738, 88), (714, 262)]), 34 * k)
    c.line(Y, "band", o([(276, 268), (390, 292), (500, 298), (610, 292), (724, 268)]), 34 * k)
    for p in o([(262, 70), (500, 42), (738, 70)]):
        c.dot(Y, *p, 27 * k)
    c.lift()


def coin(c, x=0, y=0, k=1., turn=0):
    o = _put(x, y, k, turn)
    _solid(c, o(ring(0, 0, 160, 164, 0, 340, 16)))
    c.line(Y, "coin", o(ring(0, 0, 164, 168, 0, 336, 16)), 38 * k, closed=True)
    c.line(Y, "coin in", o(ring(0, 0, 104, 108, 30, 366, 14)), 15 * k, closed=True)
    c.line(Y, "coin bar", o([(0, -46), (0, 46)]), 30 * k)
    c.lift()


def heart(c, x=0, y=0, k=1., turn=0):
    o = _put(x, y, k, turn)
    p = [(0, 160), (-96, 84), (-168, -8), (-158, -112), (-84, -150), (0, -84), (84, -150), (158, -112), (168, -8), (96, 84)]
    _solid(c, o(p))
    c.line(Y, "heart", o(p), 38 * k, closed=True)
    c.lift()


def star(c, x=0, y=0, k=1., turn=0):
    o = _put(x, y, k, turn)
    a = np.radians(-90 + 36 * np.arange(10))
    r = np.where(np.arange(10) % 2, 84, 184)
    p = np.stack([np.cos(a) * r, np.sin(a) * r], 1)
    _solid(c, o(p))
    c.line(Y, "star", o(p), 36 * k, closed=True)
    c.lift()


def sun(c, x=0, y=0, k=1., turn=0):
    o = _put(x, y, k, turn)
    for i in range(11):
        a = np.radians(i * 360 / 11)
        c.line(Y, f"ray{i}", o([(np.cos(a) * 146, np.sin(a) * 146), (np.cos(a) * 208, np.sin(a) * 208)]), 30 * k)
    c.lift()
    _solid(c, o(ring(0, 0, 104, 104, 0, 340, 14)))
    c.line(Y, "sun", o(ring(0, 0, 108, 106, 0, 336, 14)), 34 * k, closed=True)
    c.lift()


def key(c, x=0, y=0, k=1., turn=0):
    o = _put(x, y, k, turn)
    c.line(Y, "bow", o(ring(-104, 0, 78, 82, 10, 346, 12)), 42 * k, closed=True)
    c.line(Y, "shaft", o([(-22, 0), (70, 3), (180, 0)]), 42 * k)
    for i, q in enumerate((104, 164)):
        c.line(Y, f"tooth{i}", o([(q, 8), (q, 74 - 12 * i)]), 34 * k)
    c.lift()


def cup(c, x=0, y=0, k=1., turn=0):
    """The prize."""
    o = _put(x, y, k, turn)
    for s in (-1, 1):
        c.line(Y, f"ear{s}", o([(s * 108, -120), (s * 178, -116), (s * 172, -26), (s * 84, 14)]), 26 * k)
    c.lift()
    p = [(-116, -156), (-108, -48), (-58, 34), (0, 52), (58, 34), (108, -48), (116, -156)]
    _solid(c, o(p))
    c.line(Y, "bowl", o(p), 34 * k)
    c.line(Y, "rim", o([(-124, -160), (0, -148), (124, -160)]), 34 * k)
    c.line(Y, "stem", o([(0, 60), (0, 120)]), 40 * k)
    c.line(Y, "foot", o([(-84, 160), (0, 152), (84, 160)]), 46 * k)
    c.lift()


def bag(c, x=0, y=0, k=1., turn=0):
    """Full of money."""
    o = _put(x, y, k, turn)
    p = [(-44, -96), (-128, -6), (-160, 88), (-116, 160), (0, 172), (116, 160), (160, 88), (128, -6), (44, -96)]
    _solid(c, o(p))
    c.line(Y, "sack", o(p), 36 * k)
    c.line(Y, "frill", o([(-78, -166), (-40, -126), (0, -160), (40, -126), (78, -166)]), 32 * k)
    c.line(Y, "string", o([(-54, -100), (0, -92), (54, -100)]), 30 * k)
    c.line(Y, "mark", o(ring(0, 52, 46, 48, 0, 336, 10)), 20 * k, closed=True)
    c.lift()


def bun(c, x=0, y=0, k=1., turn=0, lid=9):
    """A cream bun with far too much cream."""
    o = _put(x, y, k, turn)
    low = [(-176, 34), (-168, 104), (-104, 156), (0, 166), (104, 156), (168, 104), (176, 34)]
    _solid(c, o(low + [(0, 20)]), (255, 190, 56), "bottom")
    c.line(Y, "bottom", o(low), 33 * k)
    c.lift()
    for a, b, r in ((-150, 14, 50), (150, 14, 50), (-78, 26, 56), (78, 26, 56), (0, 32, 58), (-104, -40, 52), (104, -40, 52), (-36, -44, 56), (44, -46, 56)):
        c.dot(CREAM, *o([(a, b)])[0], r * k, r * .86 * k)
    c.lift()
    top = turned([(-112, -72), (-104, -128), (-48, -176), (30, -180), (98, -132), (112, -72)], (0, -90), lid)
    rim = turned([(-116, -70), (-50, -54), (0, -50), (50, -54), (116, -70)], (0, -90), lid)
    _solid(c, o(np.vstack([top, rim[::-1]])), (255, 190, 56), "lid")
    c.line(Y, "lid", o(top), 32 * k)
    c.line(Y, "rim", o(rim), 30 * k)
    c.lift()


def fish(c, x=0, y=0, k=1., turn=0):
    o = _put(x, y, k, turn)
    p = [(-176, 6), (-110, -76), (0, -96), (90, -40), (180, -108), (164, 0), (182, 104), (90, 44), (0, 98), (-110, 80)]
    _solid(c, o(p))
    c.line(Y, "fish", o(p), 34 * k, closed=True)
    c.line(Y, "gill", o([(-62, -58), (-34, 4), (-62, 64)]), 20 * k)
    c.lift()
    c.dot(R, *o([(-112, -16)])[0], 13 * k)
    c.lift()


def lobster(c, x=0, y=0, k=1., turn=0, snap=0.):
    o, both = _put(x, y, k, turn, (210, 210)), (lambda p: p, lambda p: [(420 - a, b) for a, b in p])
    for j, f in enumerate(both):
        for i, b in enumerate((262, 294, 326)):
            c.line(Y, f"leg{i}{j}", o(f([(168, b - 8), (110, b + 4), (84, b + 40)])), 17 * k)
        c.line(Y, f"feeler{j}", o(f([(194, 150), (176, 70), (126, 14)])), 13 * k)
        c.line(Y, f"arm{j}", o(f([(162, 220), (96, 214), (70, 158)])), 27 * k)
    c.lift()
    tail = [(150, 236), (152, 300), (172, 360), (130, 412), (210, 396), (290, 412), (248, 360), (268, 300), (270, 236), (250, 168), (210, 148), (170, 168)]
    _solid(c, o(tail))
    c.line(Y, "shell", o(tail), 25 * k, closed=True)
    for i, b in enumerate((248, 294, 338)):
        c.line(Y, f"seg{i}", o([(158 + 6 * i, b), (210, b + 14), (262 - 6 * i, b)]), 17 * k)
    for j, f in enumerate(both):
        claw = turned(f([(70, 158), (20, 110), (22, 36), (74, 10 - 14 * snap), (70, 70), (108, 26 - 8 * snap), (120, 96), (100, 146)]), f([(70, 158)])[0], (1 if j else -1) * 9 * snap)
        _solid(c, o(claw))
        c.line(Y, f"claw{j}", o(claw), 24 * k, closed=True)
    c.lift()
    for p in o([(188, 188), (232, 188)]):
        c.dot(R, *p, 11 * k, 13 * k)
    c.lift()


THINGS = dict(crown=crown, coin=coin, heart=heart, star=star, sun=sun, key=key, cup=cup, bag=bag, bun=bun, fish=fish, lobster=lobster)

__all__ = ["THINGS", *THINGS]
