"""People squeezed out of a ketchup bottle, on a napkin 620 wide and 1000 high. x = 310 is the middle, y goes down.

    ADA = Who(body="coat", hair="bun", glasses=True)              # what somebody looks like. Never changes
    person(canvas, ADA, eyes="happy", mouth="grin", hands=[(150, 520), None])      # what they do right now

Mix the parts freely: they fit every head. Look at parts.jpg before you choose. A new part is a small function with @part."""
from dataclasses import dataclass

import numpy as np

from sauce import BLUSH, CREAM, INSIDE, KETCHUP, ROBE, SKIN, ring, turned
from treasure import THINGS

R = KETCHUP
BODY, HAIR, HAT, TASH = {}, {}, {}, {}
HEADS = dict(round=(446, 126, 122), long=(436, 108, 138), wide=(450, 146, 122), kid=(520, 168, 156), big=(430, 152, 140))   # y, half width, half height


@dataclass(frozen=True)
class Who:
    body: str = "sweater"
    head: str = "round"
    hair: str = ""
    hat: str = ""
    tash: str = ""
    beard: bool = False
    glasses: bool = False
    monocle: bool = False
    mask: bool = False
    brows: bool = False

    def __post_init__(self):
        for what, have in (("body", BODY), ("head", HEADS), ("hair", HAIR), ("hat", HAT), ("tash", TASH)):
            v = getattr(self, what)
            if v and v not in have:
                raise SystemExit(f'Who({what}="{v}") does not exist. You have: {", ".join(have)}')


def part(shelf, name, y=446, r=126, ry=122, behind=False):
    """Put a drawing on the shelf. y, r, ry: the head it was drawn for, it is fitted to every other one. behind: under the face."""
    def add(f):
        shelf[name] = (f, (y, r, ry), behind)
        return f
    return add


flip = lambda pts: [(620 - x, y) for x, y in pts]


# ------------------------------------------------------------------ bodies. fat: 1 normal, 3 enormous (only "round" can grow)
def torso(c, left, k=.55, colour=ROBE, low=944):
    pts = left + [(200, low + 6), (310, low), (420, low + 6)] + flip(left)[::-1]
    c.fill(colour, pts, k, "body")
    c.line(R, "body", pts, 25)


@part(BODY, "sweater")
def _(c, fat):
    torso(c, [(236, 610), (164, 690), (138, 816), (128, 936)])
    c.line(R, "neck", [(236, 616), (310, 648), (384, 616)], 21)


@part(BODY, "stripes")
def _(c, fat):
    torso(c, [(236, 600), (166, 664), (150, 800), (146, 936)], .12)
    for i, y in enumerate((672, 746, 820, 892)):
        w = (138, 152, 156, 158)[i]
        c.line(R, f"stripe{i}", [(310 - w, y), (310, y + 14), (310 + w, y)], 30)


@part(BODY, "coat")
def _(c, fat):
    torso(c, [(240, 596), (170, 660), (146, 800), (140, 936)], .9, SKIN)
    for y in (706, 784, 862):
        for x in (272, 348):
            c.dot(R, x, y, 14)
    c.line(R, "scarf", [(228, 612), (310, 664), (392, 612)], 32)


@part(BODY, "uniform")
def _(c, fat):
    torso(c, [(232, 590), (150, 624), (134, 780), (140, 936)])
    c.line(R, "sash", [(210, 610), (320, 750), (470, 884)], 30)
    for x in (156, 464):
        c.line(R, f"pad{x}", [(x - 46, 620), (x, 598), (x + 46, 620)], 26)
        for i in (-30, 0, 30):
            c.line(R, f"fringe{x}{i}", [(x + i, 628), (x + i * 1.15, 670)], 13)
    for i in range(3):
        c.dot(R, 250 + 8 * i, 730 + 60 * i, 17)


@part(BODY, "belts")
def _(c, fat):
    torso(c, [(236, 590), (166, 624), (160, 780), (166, 936)])
    c.line(R, "belt0", [(196, 620), (310, 766), (440, 924)], 19)
    c.line(R, "belt1", [(424, 620), (310, 766), (180, 924)], 19)


@part(BODY, "suit")
def _(c, fat):
    torso(c, [(236, 600), (160, 654), (146, 800), (140, 936)])
    c.fill(SKIN, [(250, 610), (370, 610), (310, 760), (250, 610)], 1., "shirt", soft=1.5, streak=0)
    c.line(R, "lapel", [(246, 612), (310, 764), (374, 612)], 21)
    c.line(R, "tie", [(310, 640), (290, 716), (310, 776), (330, 716)], 17, closed=True)
    c.dot(R, 310, 850, 14)


@part(BODY, "dress")
def _(c, fat):
    torso(c, [(250, 596), (228, 704), (150, 820), (96, 936)])
    c.line(R, "hem", [(120, 868), (180, 890), (240, 862), (310, 892), (380, 862), (440, 890), (500, 868)], 18)
    c.line(R, "belt", [(232, 712), (310, 726), (388, 712)], 20)


@part(BODY, "robe")
def _(c, fat):
    torso(c, [(236, 600), (176, 690), (140, 800), (120, 936)])
    c.line(R, "front", [(310, 650), (306, 790), (312, 930)], 20)


@part(BODY, "apron")
def _(c, fat):
    torso(c, [(240, 590), (206, 700), (150, 820), (120, 936)])
    p = [(256, 670), (222, 800), (206, 936), (414, 936), (398, 800), (364, 670)]
    c.fill(SKIN, p, .9, "apron", streak=.03)
    c.line(R, "apron", p, 19)


@part(BODY, "shawl")
def _(c, fat):
    torso(c, [(236, 606), (160, 700), (140, 820), (130, 936)])
    c.line(R, "shawl", [(200, 646), (310, 806), (420, 646)], 23)


@part(BODY, "kid")
def _(c, fat):
    torso(c, [(230, 690), (190, 760), (176, 850), (170, 936)])


@part(BODY, "round")
def _(c, fat):
    """Everything somebody eats, takes or believes about themselves goes in here: turn up fat and they swell off the napkin."""
    b, f = max(0., fat - 1), min(fat, 1.)
    ys = [582, 668 - 6 * b, 770, 868 + 12 * b, 934 + 36 * b]
    w = [138 + 12 * b, (130 + 56 * f) + 62 * b, (154 + 66 * f) + 138 * b, (158 + 68 * f) + 154 * b, (142 + 60 * f) + 88 * b]
    left = [(310 - a, y) for a, y in zip(w, ys)]
    pts = left + [(310 - w[-1] * .5, ys[-1] + 10), (310, ys[-1] + 8 + 6 * b), (310 + w[-1] * .5, ys[-1] + 11)] + flip(left)[::-1]
    c.fill(ROBE, pts, .60, "body")
    c.line(R, "body", pts, 25)
    k = 1 + .2 * b
    c.line(R, "collar", [(310 + x * k * (.8 + .2 * f), y + 14 * b) for x, y in ((-152, 664), (-116, 698), (-78, 680), (-40, 712), (0, 688), (40, 712), (78, 680), (116, 698), (152, 664))], 21)
    for y in (764, 824, 882):
        c.dot(R, 310, y + 22 * b, 15 * (1 + .3 * b))


# ------------------------------------------------------------------ hair and hats. h(points) fits them to the head, w: multiply every thickness by it
@part(HAIR, "three", 470, 262, 238)
def _(c, h, w):
    for i, x in enumerate((262, 310, 358)):
        c.line(R, f"hair{i}", h([(x, 236), (x - 16 + 14 * i, 190), (x + 8 + 10 * i, 160 + 8 * i)]), 14)


@part(HAIR, "tuft", 520, 168, 156)
def _(c, h, w):
    c.line(R, "tuft", h([(300, 388), (276, 420), (318, 440), (336, 412)]), 17 * w)


@part(HAIR, "short", 356, 104, 122)
def _(c, h, w):
    p = h([(212, 330), (190, 250), (250, 196), (340, 190), (420, 232), (412, 330), (380, 262), (300, 252), (240, 272)])
    c.fill(ROBE, p, .6, "hair")
    c.line(R, "hair", p, 21 * w, closed=True)


@part(HAIR, "side", 440, 124, 132)
def _(c, h, w):
    p = h([(184, 420), (180, 310), (250, 246), (380, 238), (446, 316), (440, 420), (410, 340), (300, 322), (240, 356)])
    c.fill(ROBE, p, .75, "hair")
    c.line(R, "hair", p, 23 * w, closed=True)


@part(HAIR, "bun")
def _(c, h, w):
    c.line(R, "knot", h(ring(310, 190, 62, 54, 0, 340, 10)), 23 * w, closed=True)
    p = h([(176, 440), (174, 310), (240, 236), (310, 226), (380, 236), (446, 310), (444, 440), (400, 330), (310, 300), (220, 330)])
    c.fill((255, 226, 218), p, .9, "hair", streak=.04)
    c.line(R, "hair", p, 23 * w, closed=True)


@part(HAIR, "bob")
def _(c, h, w):
    p = h([(168, 560), (156, 420), (190, 290), (310, 236), (430, 290), (464, 420), (452, 560), (408, 566), (420, 430), (372, 352), (310, 366), (248, 352), (200, 430), (212, 566)])
    c.fill(ROBE, p, .72, "hair")
    c.line(R, "hair", p, 23 * w, closed=True)


@part(HAIR, "punk", 450, 126, 124)
def _(c, h, w):
    p = h([(240, 336), (206, 176), (262, 246), (276, 96), (310, 226), (352, 84), (362, 240), (424, 172), (380, 336)])
    c.fill(ROBE, p, .8, "hair")
    c.line(R, "hair", p, 23 * w)


@part(HAIR, "braids", 450, 138, 128, behind=True)
def _(c, h, w):
    for s in (0, 1):
        for i, y in enumerate((520, 596, 672)):
            q = ring(146 - 6 * i, y, 40, 42, 0, 335, 9)
            c.line(R, f"braid{s}{i}", h(flip(q) if s else q), 21 * w, closed=True)
    c.lift()
    yield                                                             # what comes after the yield is drawn over the face
    p = h([(168, 440), (170, 330), (240, 262), (310, 250), (380, 262), (450, 330), (452, 440), (400, 352), (350, 380), (310, 330), (262, 380), (216, 352)])
    c.fill(ROBE, p, .75, "fringe")
    c.line(R, "fringe", p, 23 * w, closed=True)


@part(HAIR, "afro", 460, 130, 124, behind=True)
def _(c, h, w):
    a = np.radians(np.linspace(130, 410, 25))
    p = h([(310 + np.cos(t) * (212 + 20 * (i % 2)), 392 + np.sin(t) * (212 + 20 * (i % 2))) for i, t in enumerate(a)])
    c.fill(ROBE, p, .75, "hair")
    c.line(R, "hair", p, 24 * w)
    c.lift()
    yield


@part(HAIR, "long", 450, 124, 128, behind=True)
def _(c, h, w):
    p = h([(140, 720), (150, 420), (204, 270), (310, 214), (416, 270), (470, 420), (480, 720), (410, 700), (410, 420), (310, 330), (210, 420), (210, 700)])
    c.fill(ROBE, p, .6, "hair")
    c.line(R, "hair", p, 24 * w, closed=True)
    c.lift()
    yield
    c.line(R, "fringe", h([(196, 400), (260, 340), (330, 336), (424, 400)]), 21 * w)


@part(HAIR, "swirl", 472, 124, 112, behind=True)
def _(c, h, w):
    p = h(ring(310, 236, 176, 206, 0, 340, 16))
    c.fill(ROBE, p, .42, "wig")
    c.line(R, "wig", p, 25 * w, closed=True)
    c.line(R, "swirl", h([(310, 350), (208, 300), (206, 176), (310, 120), (408, 184), (400, 280), (318, 300), (278, 246), (316, 204)]), 22 * w)
    for y in (400, 478):
        for x in (158, 462):
            c.line(R, f"curl{x}{y}", h(ring(x, y, 33, 31, 0, 330, 9)), 17 * w, closed=True)
    c.lift()
    yield


@part(HAIR, "curls", 420, 112, 136)
def _(c, h, w):
    p = h([(196, 330), (214, 226), (310, 176), (406, 226), (424, 330), (366, 296), (310, 318), (254, 296)])
    c.fill(ROBE, p, .42, "top")
    c.line(R, "top", p, 24 * w, closed=True)
    for i, y in enumerate((338, 424, 512, 596)):
        for x in (166 - 8 * (i % 2), 454 + 8 * (i % 2)):
            q = ring(x, y, 50, 46, 30, 400, 11)
            c.fill((255, 226, 218), h(q), .9, "curl", streak=0)
            c.line(R, f"curl{x}{y}", h(np.vstack([q, [(x + 4, y + 4)]])), 19 * w)


@part(HAT, "beanie", 430, 132, 122)
def _(c, h, w):
    p = h([(176, 366), (180, 266), (244, 196), (310, 182), (376, 196), (440, 266), (444, 366), (310, 344)])
    c.fill(ROBE, p, .8, "hat")
    c.line(R, "hat", p, 24 * w, closed=True)
    c.line(R, "rib", h([(184, 312), (310, 286), (436, 312)]), 17 * w)
    c.dot(R, *h([(310, 150)])[0], 40 * w, 38 * w)


@part(HAT, "cap")
def _(c, h, w):
    """With a peak: a driver, a policeman, a captain."""
    p = h([(178, 356), (150, 280), (196, 214), (310, 196), (424, 214), (470, 280), (442, 356), (310, 330)])
    c.fill(ROBE, p, .85, "hat")
    c.line(R, "hat", p, 24 * w, closed=True)
    c.line(R, "band", h([(172, 322), (310, 296), (448, 322)]), 17 * w)
    c.dot(R, *h([(310, 252)])[0], 23 * w)
    peak = h([(186, 366), (230, 388), (310, 398), (390, 388), (434, 366), (310, 346)])
    c.fill(R, peak, 1., "peak", soft=2, streak=.1)
    c.line(R, "peak", peak, 21 * w, closed=True)


@part(HAT, "bicorne", 430, 126, 122)
def _(c, h, w):
    p = h([(96, 352), (150, 268), (232, 190), (310, 150), (388, 190), (470, 268), (524, 352), (420, 318), (310, 306), (200, 318)])
    c.fill(ROBE, p, .85, "hat")
    c.line(R, "hat", p, 25 * w, closed=True)
    c.dot(R, *h([(310, 236)])[0], 25 * w)
    c.line(R, "plume", h([(310, 150), (330, 92), (296, 44)]), 38 * w)


@part(HAT, "bearskin", 446, 112, 108)
def _(c, h, w):
    c.line(R, "strap", h([(206, 440), (240, 542), (310, 566), (380, 542), (414, 440)]), 13 * w)
    p = h([(198, 392), (176, 220), (206, 90), (310, 46), (414, 90), (444, 220), (422, 392), (310, 366)])
    c.fill(ROBE, p, .85, "hat")
    c.line(R, "hat", p, 25 * w, closed=True)
    for i, (x, y) in enumerate(((258, 160), (340, 130), (300, 230), (376, 250), (240, 290), (330, 310))):
        c.line(R, f"fur{i}", h([(x, y), (x + 12, y + 34)]), 13 * w)


@part(HAT, "frill", 450, 130, 122, behind=True)
def _(c, h, w):
    p = h(ring(310, 370, 178, 176, 158, 382, 14))
    c.fill((255, 226, 218), p, .8, "cap", streak=.05)
    c.line(R, "cap", p, 24 * w)
    c.lift()
    yield
    c.line(R, "frill", h([(150, 430), (176, 340), (214, 352), (238, 296), (282, 318), (310, 280), (338, 318), (382, 296), (406, 352), (444, 340), (470, 430)]), 19 * w)


@part(HAT, "cook", 350, 130, 126)
def _(c, h, w):
    p = h([(192, 218), (144, 158), (180, 104), (260, 118), (310, 98), (360, 118), (440, 104), (476, 158), (428, 218)])
    c.fill(SKIN, p, .95, "hat", streak=.03)
    c.line(R, "hat", p, 25 * w)
    c.line(R, "band", h([(192, 222), (310, 236), (428, 222)]), 25 * w)


@part(HAT, "top")
def _(c, h, w):
    p = h([(208, 340), (196, 196), (204, 72), (310, 60), (416, 72), (424, 196), (412, 340), (310, 330)])
    c.fill(ROBE, p, .85, "hat")
    c.line(R, "hat", p, 25 * w)
    c.line(R, "ribbon", h([(206, 268), (310, 284), (414, 268)]), 34 * w)
    c.line(R, "brim", h([(128, 332), (210, 356), (310, 362), (410, 356), (492, 332)]), 34 * w)


@part(HAT, "bowler")
def _(c, h, w):
    p = h([(204, 340), (194, 244), (236, 160), (310, 134), (384, 160), (426, 244), (416, 340), (310, 330)])
    c.fill(ROBE, p, .85, "hat")
    c.line(R, "hat", p[:-1], 25 * w)
    c.line(R, "ribbon", h([(200, 284), (310, 298), (420, 284)]), 24 * w)
    c.line(R, "brim", h([(130, 312), (200, 352), (310, 364), (420, 352), (490, 312)]), 34 * w)


@part(HAT, "beret")
def _(c, h, w):
    p = h([(190, 350), (120, 300), (150, 222), (290, 178), (440, 204), (478, 280), (440, 350), (310, 322)])
    c.fill(ROBE, p, .85, "hat")
    c.line(R, "hat", p, 25 * w, closed=True)
    c.line(R, "stalk", h([(292, 176), (306, 128)]), 22 * w)


@part(HAT, "cowboy")
def _(c, h, w):
    p = h([(206, 330), (212, 214), (256, 142), (310, 186), (364, 142), (408, 214), (414, 330), (310, 344)])
    c.fill(ROBE, p, .8, "hat")
    c.line(R, "hat", p, 25 * w)
    c.line(R, "ribbon", h([(208, 290), (310, 306), (412, 290)]), 21 * w)
    c.line(R, "brim", h([(74, 270), (150, 344), (310, 366), (470, 344), (546, 270)]), 36 * w)


@part(HAT, "crown")
def _(c, h, w):
    x, y = h([(310, 250)])[0]
    THINGS["crown"](c, x, y, .78 * w)


# ------------------------------------------------------------------ on the lip
@part(TASH, "big")
def _(c, h, w):
    for i, s in enumerate((-1, 1)):
        c.line(R, f"tash{i}", h([(310, 480), (310 + s * 42, 462), (310 + s * 86, 480), (310 + s * 124, 454)]), 30 * w)


@part(TASH, "curl", 430, 126, 122)
def _(c, h, w):
    for i, s in enumerate((-1, 1)):
        c.line(R, f"tash{i}", h([(310, 470), (310 + s * 60, 446), (310 + s * 122, 478), (310 + s * 174, 436)]), 32 * w)


@part(TASH, "thin")
def _(c, h, w):
    for i, s in enumerate((-1, 1)):
        c.line(R, f"tash{i}", h([(310 + s * 8, 482), (310 + s * 44, 476), (310 + s * 86, 462)]), 15 * w)


# ------------------------------------------------------------------ the face
EYES = "dot shut happy big cross smug".split()
MOUTHS = "flat smile sad wave o open grin heart none".split()


def face(c, who, x, y, r, ry, eyes, mouth, wide, look, brow, angry, puff, red=0.):
    s = r / 126
    skin = ring(x, y, r + 14 * puff, ry, 0, 335, 14)
    if puff > .05:                                                    # both cheeks are full
        skin[1:4, 0] += 20 * puff * s
        skin[4:7, 0] -= 20 * puff * s
    c.fill(SKIN, skin, .95, "skin", streak=.04)
    if red > 0:                                                       # shame, rage or too much wine: the head fills up from the chin
        a = np.arcsin(np.clip(1 - 2 * min(red, 1), -1, 1))
        c.fill((236, 74, 56), [(x + np.cos(q) * (r + 14 * puff), y + np.sin(q) * ry) for q in np.linspace(a, np.pi - a, 13)], .96, "red", soft=2, streak=.12)
    for q in (-1, 1):
        c.fill(BLUSH, ring(x + q * (r * .62 + 12 * puff), y + ry * .32, r * (.22 + .12 * puff), r * (.17 + .09 * puff), 0, 330, 8), .5, f"cheek{q}")
    c.line(R, "face", skin, 24 * min(s, 1.2), closed=True)
    c.lift()
    if who.mask:
        m = [(x + a * r, y + b * ry) for a, b in ((-1.06, -.44), (-.52, -.54), (0, -.40), (.52, -.54), (1.06, -.44), (1.02, .08), (.50, .20), (0, 0), (-.50, .20), (-1.02, .08))]
        c.fill(INSIDE, m, 1., "mask", soft=1.5, streak=.1)
        c.line(R, "mask", m, 14 * s, closed=True)
        c.lift()
    gap = .42 if r > 110 else .46
    for q in (-1, 1):
        ex, ey = x + q * r * gap, y - ry * .14
        px, py = ex + look[0] * r * .13, ey + look[1] * ry * .15
        if who.mask or eyes == "big":
            w = 36 if eyes == "big" else 33
            c.fill((255, 255, 255), ring(ex, ey, w * s, (w + 5 if eyes == "big" else 30) * s, 0, 330, 9), 1., "white", soft=1.5, streak=0)
            if not who.mask:
                c.line(R, f"big{q}", ring(ex, ey, w * s, (w + 5) * s, 0, 335, 10), 13 * s, closed=True)
        if eyes in ("dot", "big", "smug"):
            c.dot(R, px, py, 16 * s, (19 if who.mask or eyes == "big" else 22) * s)
        elif eyes == "shut":
            c.line(R, f"lid{q}", [(ex - 24 * s, ey), (ex, ey + 13 * s), (ex + 24 * s, ey)], 17 * s)
        elif eyes == "happy":
            c.line(R, f"lid{q}", [(ex - 25 * s, ey + 8 * s), (ex, ey - 13 * s), (ex + 25 * s, ey + 8 * s)], 17 * s)
        elif eyes == "cross":
            for j, a in enumerate((45, -45)):
                c.line(R, f"cross{q}{j}", turned([(ex - 27 * s, ey), (ex + 27 * s, ey)], (ex, ey), a), 16 * s)
        if eyes == "smug":                                            # half a lid
            c.lift()
            c.fill(INSIDE if who.mask else SKIN, [(ex - 34 * s, ey - 34 * s), (ex + 34 * s, ey - 34 * s), (ex + 34 * s, ey - 4 * s), (ex - 34 * s, ey - 4 * s)], 1., "half", soft=1, streak=0)
            c.line(R, f"lid{q}", [(ex - 30 * s, ey - 3 * s), (ex + 30 * s, ey - 3 * s)], 14 * s)
        if who.brows or brow or angry:
            b = ey - (46 + 22 * brow) * s
            c.line(R, f"brow{q}", [(ex - 27 * s, b + q * 13 * angry * s), (ex + 27 * s, b - q * 13 * angry * s)], 17 * s)
    my = y + ry * .52
    if mouth == "flat":
        c.line(R, "mouth", [(x - r * .26, my), (x, my - 4 * s), (x + r * .26, my)], 17 * s)
    elif mouth in ("smile", "sad"):
        d = (16 if mouth == "smile" else -20) * s
        c.line(R, "mouth", [(x - r * .38, my - d * .6), (x, my + d), (x + r * .38, my - d * .6)], 17 * s)
    elif mouth == "wave":
        c.line(R, "mouth", [(x - r * .40, my + 8 * s), (x - r * .2, my - 9 * s), (x, my + 9 * s), (x + r * .2, my - 9 * s), (x + r * .40, my + 8 * s)], 16 * s)
    elif mouth == "o":
        c.dot(R, x, my, r * .15, r * .18)
    elif mouth == "open":
        a, b = r * (.20 + .30 * wide), ry * (.12 + .32 * wide)
        c.fill(INSIDE, ring(x, my, a, b, 0, 335, 12), 1., "throat", soft=1.5, streak=0)
        if wide > .55:
            c.fill((214, 60, 56), ring(x, my + b * .60, a * .60, b * .34, 0, 330, 10), 1., "tongue", soft=2)
        c.line(R, "mouth", ring(x, my, a, b, 0, 335, 12), 16 * s, closed=True)
    elif mouth == "grin":
        g = [(x - r * .54, my - 18 * s), (x, my - 4 * s), (x + r * .54, my - 18 * s), (x + r * .36, my + 26 * s), (x, my + 40 * s), (x - r * .36, my + 26 * s)]
        c.fill((255, 255, 255), g, 1., "teeth", soft=1.5, streak=0)
        c.line(R, "bite", [(x - r * .44, my + 5 * s), (x, my + 17 * s), (x + r * .44, my + 5 * s)], 9 * s)
        c.line(R, "mouth", g, 16 * s, closed=True)
    elif mouth == "heart":
        c.dot(R, x - 10 * s, my, 14 * s, 11 * s)
        c.dot(R, x + 10 * s, my, 14 * s, 11 * s)
    c.lift()


# ------------------------------------------------------------------ arms: one fat squeeze each, as long as they need to be
def shoulder(who, side, fat=1.):
    b = max(0., fat - 1)
    return (310 + side * (96 if who.body == "kid" else 128 + 40 * b), 776 if who.body == "kid" else 690)


def arm(c, side, a, b, w=36, long=300):
    """From the shoulder a to the hand b. A short way bends the elbow, a long way stretches the arm."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    far = max(float(np.hypot(*d)), 1.)
    out = np.array([-d[1], d[0]]) / far
    out = out if out @ (side, .55) > 0 else -out
    bend = min(far * .8, np.sqrt(max(0., long ** 2 - far ** 2)) * .42)
    c.line(R, f"arm{side}", [a, (a + b) / 2 + out * bend, b], w, tail=0) if bend > 8 else c.line(R, f"arm{side}", [a, a + d * .33 + (0, 9), a + d * .66 + (0, -7), b], w, tail=0)
    c.lift()


def mitt(c, name, x, y, fingers=None, r=44):
    """A hand. fingers: the way they point, in degrees, 0 is right and 90 is down. None: a fist"""
    if fingers is not None:
        for i in (-1, 0, 1):
            a = np.radians(fingers + 36 * i)
            c.line(R, f"{name}finger{i}", [(x + np.cos(a) * r * .8, y + np.sin(a) * r * .8), (x + np.cos(a) * r * 1.75, y + np.sin(a) * r * 1.75)], 26)
        c.lift()
    q = ring(x, y, r, r * .92, 0, 335, 12)
    c.fill((255, 250, 242), q, 1., "mitt", soft=1.5, streak=0)
    c.line(R, name, q, 21, closed=True)
    c.lift()


def arms(c, who, hands=(None, None), fingers=(None, None), holds=(None, None), grip=(None, None), fat=1.):
    """Both arms and what is in the hands. The hand comes last, so it lies on the thing it holds."""
    for i, side in enumerate((-1, 1)):
        at = hands[i]
        if at is None:
            continue
        arm(c, side, shoulder(who, side, fat), at, long=200 if who.body == "kid" else 300)
        if holds[i]:
            what, size, *turn = holds[i]
            dx, dy = grip[i] or (0, -150 * size)
            THINGS[what](c, at[0] + dx, at[1] + dy, size, *turn)
        mitt(c, f"hand{side}", *at, fingers[i])
    c.lift()


# ------------------------------------------------------------------ everything together
POSE = dict(eyes="dot", mouth="flat", wide=.6, look=(0, 0), brow=0., angry=0., puff=0., red=0., nod=(0, 0), fat=1., hands=(None, None), fingers=(None, None), holds=(None, None), grip=(None, None))


def person(c, who, **pose):
    """eyes: dot shut happy big cross smug. mouth: flat smile sad wave o open grin heart none; wide: how far "open" opens, 0 to 1.5.
    look: (-1..1, -1..1) where the eyes go, (1, -1) is up to the right. brow: 1 raises them, angry: 1 cross, -1 worried. puff: full cheeks.
    red: 0..1, the head fills up with ketchup from the chin. nod: moves the head.
    hands: [left, right] as seen by us, a place on the napkin or None. They may leave the napkin. fingers: where they point, or None.
    holds: [left, right], what is in the hand: ("coin", .4) or ("key", .4, 30) with size and turn. grip: [left, right], where the middle of that
    thing is, seen from the hand. None: right above it, (0, -150 * size)."""
    wrong = set(pose) - set(POSE)
    if wrong:
        raise SystemExit(f'person() does not know {", ".join(sorted(wrong))}. It knows: {", ".join(POSE)}')
    p = {**POSE, **pose}
    if p["eyes"] not in EYES or p["mouth"] not in MOUTHS:
        raise SystemExit(f'There is no face eyes="{p["eyes"]}", mouth="{p["mouth"]}". Eyes: {", ".join(EYES)}. Mouths: {", ".join(MOUTHS)}')
    y, r, ry = HEADS[who.head]
    x, y = 310 + p["nod"][0], y + p["nod"][1]
    BODY[who.body][0](c, p["fat"])
    c.lift()
    if p["fat"] > 1.15:
        b = p["fat"] - 1
        c.line(R, "chin", ring(310, y + ry * .60, r * (.86 + .14 * b), ry * (.54 + .12 * b), 22, 158, 9), 21)
        c.lift()

    def worn(shelf, name):
        f, (y0, r0, ry0), behind = shelf[name]
        h = lambda pts: (np.asarray(pts, float) - (310, y0)) * (r / r0, ry / ry0) + (x, y)
        go = f(c, h, min(r / r0, ry / ry0))
        return go if behind else iter(())
    later = []
    for shelf, name in ((HAIR, who.hair), (HAT, who.hat)):            # what lies behind the face comes first
        if name and shelf[name][2]:
            go = worn(shelf, name)
            next(go, None)
            later.append((shelf, name, go))
    face(c, who, x, y, r, ry, *(p[k] for k in ("eyes", "mouth", "wide", "look", "brow", "angry", "puff", "red")))
    s = r / 126
    if who.glasses:
        for q in (-1, 1):
            c.line(R, f"lens{q}", ring(x + q * r * .43, y - ry * .14, 44 * s, 42 * s, 0, 335, 11), 12 * s, closed=True)
        c.line(R, "bridge", [(x - 12 * s, y - ry * .18), (x, y - ry * .24), (x + 12 * s, y - ry * .18)], 11 * s)
    if who.monocle:
        g = (58, 62) if p["eyes"] == "big" else (42, 44)               # around a wide open eye, not through it
        c.line(R, "glass", ring(x + r * .43, y - ry * .14, g[0] * s, g[1] * s, 0, 335, 11), 13 * s, closed=True)
        c.line(R, "chain", [(x + r * .80, y + ry * .04), (x + r * 1.12, y + ry * .70), (x + r * .90, y + ry * 1.5)], 10 * s)
    if who.beard:
        q = [(x + a * r, y + b * ry) for a, b in ((-.98, .08), (-.86, .90), (-.45, 1.41), (0, 1.52), (.45, 1.41), (.86, .90), (.98, .08), (.71, .57), (.38, .30), (0, .28), (-.38, .30), (-.71, .57))]
        if p["mouth"] in ("flat", "none"):
            c.fill(ROBE, q, .7, "beard")
        c.line(R, "beard", q, 20 * s, closed=True)
    for shelf, name in ((TASH, who.tash), (HAIR, who.hair), (HAT, who.hat)):
        if name:
            go = next((g for a, b, g in later if (a, b) == (shelf, name)), None)
            next(go, None) if go else worn(shelf, name)
            c.lift()
    arms(c, who, *(p[k] for k in ("hands", "fingers", "holds", "grip", "fat")))


CLOTHES = dict(
    today=(("sweater", "stripes", "coat", "suit", "dress", "shawl"), ("short", "side", "bun", "bob", "punk", "braids", "afro", "long"), ("beanie", "cap", "cowboy")),
    court=(("uniform", "robe", "dress", "belts", "apron"), ("swirl", "curls", "bun"), ("bicorne", "bearskin", "frill")))


def anybody(seed, kind="today"):
    """Somebody for a crowd. The same seed is always the same person."""
    r = np.random.default_rng(seed)
    pick = lambda a: str(a[r.integers(len(a))])
    body, hair, hat = CLOTHES[kind]
    hat = pick(hat) if r.uniform() < .35 else ""
    man = r.uniform() < .4
    return Who(body=pick(body), head=pick(("round", "round", "long", "wide")), hair="" if hat else pick(hair), hat=hat, beard=bool(man and r.uniform() < .4), tash=pick(TASH_NAMES) if man and r.uniform() < .4 else "",
               glasses=bool(r.uniform() < .25), brows=bool(r.uniform() < .3))


TASH_NAMES = ("big", "curl", "thin")


def room_for(who, **pose):
    """The piece of canvas that holds the drawing: the napkin, and more if a hand, a hat or a belly leaves it."""
    x0, y0, x1, y1 = -60., -50., 680., 1040.
    b = max(0., pose.get("fat", 1.) - 1)
    x0, x1, y1 = min(x0, 310 - 226 - 170 * b), max(x1, 310 + 226 + 170 * b), y1 + 40 * b
    for at, held, grip in zip(pose.get("hands") or (), pose.get("holds") or (None, None), pose.get("grip") or (None, None)):
        if at is not None:
            m = 130 + (260 * held[1] if held else 0)
            x0, y0, x1, y1 = min(x0, at[0] - m), min(y0, at[1] - m - (150 * held[1] if held else 0)), max(x1, at[0] + m), max(y1, at[1] + m)
            if held and grip:
                x0, y0, x1, y1 = min(x0, at[0] + grip[0] - m), min(y0, at[1] + grip[1] - m), max(x1, at[0] + grip[0] + m), max(y1, at[1] + grip[1] + m)
    return tuple(float(5 * round(q / 5)) for q in (x0, y0, x1, y1))


__all__ = ["Who", "person", "anybody", "part", "face", "arms", "arm", "mitt", "shoulder", "room_for", "BODY", "HAIR", "HAT", "TASH", "HEADS"]
