"""Paints everything in art/ that is really there: the diner at three times of day, the counter, bottles, napkins and table things.
People and mustard things are not here, they are squeezed live (lib/people.py, lib/treasure.py).
You only need this file to change a picture or to add one of your own: python make_art.py"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import people as P                                                                            # noqa: E402
from sauce import KETCHUP, MUSTARD, Canvas, curve, grain, napkin, over, ring, save, squeeze, wet  # noqa: E402
from treasure import THINGS                                                                   # noqa: E402

ART = Path(__file__).resolve().parent / "art"


def solid(rgb, a=None):
    a = np.ones(rgb.shape[:2], np.float32) if a is None else a
    return np.dstack([np.clip(rgb, 0, 1) * a[..., None], a]).astype(np.float32)


def soft(shape, draw, blur=1.2):
    m = np.zeros(shape, np.uint8)
    draw(m)
    return cv2.GaussianBlur(m, (0, 0), blur).astype(np.float32) / 255


def blend(im, mask, colour, k=1.0):
    im[:] = im * (1 - k * mask[..., None]) + np.array(colour, np.float32) / 255 * (k * mask[..., None])


def box(shape, a, b, r):
    """A rounded box, as something to draw into soft()."""
    def f(m):
        cv2.rectangle(m, (a[0] + r, a[1]), (b[0] - r, b[1]), 255, -1)
        cv2.rectangle(m, (a[0], a[1] + r), (b[0], b[1] - r), 255, -1)
        for x in (a[0] + r, b[0] - r):
            for y in (a[1] + r, b[1] - r):
                cv2.circle(m, (x, y), r, 255, -1, cv2.LINE_AA)
    return f


# ------------------------------------------------------------------ the diner, three times of day
def diner(mode):
    w, h = 1500, 1800
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    wall, low, high, glow = dict(evening=((20, 118, 122), (255, 146, 120), (66, 58, 140), 1.), night=((9, 40, 62), (40, 66, 130), (10, 14, 48), .0),
                                 morning=((64, 170, 166), (206, 232, 236), (96, 178, 232), .28))[mode]
    im = np.zeros((h, w, 3), np.float32)
    im[:] = np.array(wall) / 255
    im *= (1.10 - .35 * (y / h))[..., None]
    win = soft((h, w), lambda m: cv2.rectangle(m, (120, 260), (1380, 1060), 255, -1), 2)
    sky = np.dstack([np.interp(y, [260, 1060], [a, b]) / 255 for a, b in zip(high, low)])
    im[:] = im * (1 - win[..., None]) + sky * win[..., None]
    r = np.random.default_rng(5)
    if mode != "morning":
        for _ in range(26):
            cx, cy, q = r.uniform(140, 1360), r.uniform(700, 1040), r.uniform(12, 34)
            g = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * q * q)) * win
            im += g[..., None] * np.array([(1, .8, .4), (1, .45, .45), (.5, .9, 1)][r.integers(3)]) * (.7 if mode == "evening" else .5)
    if mode == "night":                                                                        # a big moon in the window
        d = np.hypot(x - 470, y - 520)
        im += (np.exp(-(d / 260) ** 2) * .5 * win)[..., None] * np.array([.55, .75, 1.])
        blend(im, np.clip((120 - d) / 3, 0, 1) * win, (244, 244, 224))
        for a, b, q in ((440, 490, 22), (510, 560, 30), (480, 450, 14)):
            blend(im, np.clip((q - np.hypot(x - a, y - b)) / 4, 0, 1), (206, 212, 204))
        for _ in range(60):
            cx, cy = r.integers(140, 1360), r.integers(280, 700)
            cv2.circle(im, (int(cx), int(cy)), 2, (.8, .9, 1.), -1, cv2.LINE_AA)
    if mode == "morning":                                                                      # clouds. The sun is a mustard thing: T.gold("sun", ...)
        for cx, cy, q in ((900, 480, 1.), (1180, 640, .8), (700, 760, .7)):
            for dx, dy, e in ((0, 0, 60), (70, 12, 48), (-66, 14, 46), (24, -30, 46), (130, 26, 30), (-120, 26, 28)):
                blend(im, np.clip((e * q - np.hypot((x - cx - dx * q), (y - cy - dy * q) * 1.25)) / 9, 0, 1) * win, (255, 255, 252), .9)
    blend(im, soft((h, w), lambda m: [cv2.rectangle(m, (120, 260), (1380, 1060), 255, 26), cv2.rectangle(m, (742, 260), (758, 1060), 255, -1)], 1.5), (232, 238, 230) if mode != "night" else (70, 96, 130))
    # the neon sign: a burger, no words
    lines = [([(944, 640), (950, 684), (990, 706), (1070, 710), (1150, 706), (1190, 684), (1196, 640)], (1, .62, .15)), ([(926, 606), (966, 632), (1008, 602), (1050, 632), (1092, 602), (1134, 632), (1176, 602), (1214, 616)], (.45, 1, .55)),
             ([(942, 566), (956, 496), (1010, 452), (1070, 442), (1130, 452), (1184, 496), (1198, 566), (1070, 574), (942, 566)], (1, .35, .45))]
    for pts, col in lines:
        line = np.zeros((h, w), np.uint8)
        cv2.polylines(line, [np.round(curve(pts) * 16).astype(np.int32)], False, 255, 13, cv2.LINE_AA, 4)
        f = line.astype(np.float32) / 255
        if mode == "night":
            blend(im, f, (70, 80, 110))
        else:
            im += (cv2.GaussianBlur(f, (0, 0), 34) * 1.1 + cv2.GaussianBlur(f, (0, 0), 9) * .6)[..., None] * np.array(col) * glow
            blend(im, f, (255, 246, 240))
    for cx in (330, 1010):
        if mode != "night":
            im += (np.exp(-(((x - cx) / 330) ** 2 + ((y - 330) / 330) ** 2)) * .42 * glow)[..., None] * np.array([1, .78, .42])
        dim = .35 if mode == "night" else 1
        blend(im, soft((h, w), lambda m: cv2.line(m, (cx, 0), (cx, 180), 255, 6)), (30, 30, 38))
        blend(im, soft((h, w), lambda m: cv2.ellipse(m, (cx, 290), (150, 120), 0, 180, 360, 255, -1)), tuple(q * dim for q in (238, 74, 46)))
        blend(im, soft((h, w), lambda m: cv2.ellipse(m, (cx, 292), (150, 20), 0, 0, 360, 255, -1)), (255, 240, 196) if mode != "night" else (40, 50, 70))
    for x0 in (40, 780):
        b = soft((h, w), lambda m: cv2.rectangle(m, (x0, 1150), (x0 + 680, 1800), 255, -1), 9)
        shade = .82 + .18 * np.cos((x - x0) / 680 * 2 * np.pi * 5)
        col = np.array([236, 120, 62] if mode != "night" else [70, 50, 84]) / 255
        im[:] = im * (1 - b[..., None]) + col * (shade * b)[..., None]
        blend(im, soft((h, w), lambda m: cv2.rectangle(m, (x0, 1128), (x0 + 680, 1176), 255, -1), 5), (255, 226, 190) if mode != "night" else (92, 88, 120))
    save(ART / f"room_{mode}.webp", cv2.resize(solid(im), (1000, 1200), interpolation=cv2.INTER_AREA))


def counter():
    n = 1024
    y, x = np.mgrid[0:n, 0:n]
    k = ((x // 256 + y // 256) % 2).astype(np.float32)
    a, b = np.array([250, 244, 228]) / 255, np.array([128, 205, 184]) / 255
    im = (a * (1 - k[..., None]) + b * k[..., None]).astype(np.float32)
    e = np.minimum(np.minimum(x % 256, 255 - x % 256), np.minimum(y % 256, 255 - y % 256)).astype(np.float32)
    im *= (1 - .20 * np.exp(-(e / 3.2) ** 2) + .05 * np.exp(-((e - 9) / 4) ** 2))[..., None]
    r = np.random.default_rng(1)
    im *= (1 + .05 * cv2.GaussianBlur(r.normal(0, 1, (n, n)).astype(np.float32), (0, 0), 3))[..., None]
    im *= (1 + .02 * (r.uniform(-1, 1, (4, 4))[(y // 256), (x // 256)]))[..., None]
    save(ART / "counter.webp", solid(im))


# ------------------------------------------------------------------ things that are really there
def bottle(name, colour, cap, seed):
    """A plastic squeeze bottle. The nozzle is sharp, the far end is already a little out of focus."""
    w, h = 760, 1990
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    s = w / 420
    prof = np.interp(y / s, [0, 12, 40, 205, 222, 250, 262, 300, 312, 340, 420, 470, 1060, 1100], [12, 14, 17, 52, 60, 148, 158, 160, 152, 172, 190, 193, 193, 180]) * s
    u = (x - w / 2) / prof
    a = np.clip((1 - np.abs(u)) * prof / 2, 0, 1)
    lit = .50 + .46 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) + .75 * np.exp(-((u + .46) / .085) ** 2) + .16 * np.exp(-((u + .62) / .2) ** 2) + .26 * np.exp(-((u - .78) / .09) ** 2)
    rgb = np.array(colour, np.float32) / 255 * lit[..., None]
    rgb += (.30 * np.exp(-((u + .46) / .05) ** 2))[..., None]
    capm = np.clip((306 * s - y) / 3, 0, 1)
    ridge = 1 - .16 * ((np.sin(np.arcsin(np.clip(u, -1, 1)) * 30) > 0) & (y > 262 * s) & (y < 304 * s))
    rgb = rgb * (1 - capm[..., None]) + np.array(cap, np.float32) / 255 * (lit * ridge)[..., None] * capm[..., None]
    rgb *= (1 - .35 * np.exp(-((y - 309 * s) / (5 * s)) ** 2))[..., None]
    for q in (520, 1010):                                                                       # moulded rings
        rgb *= (1 - .16 * np.exp(-((y - q * s) / (4 * s)) ** 2) + .14 * np.exp(-((y - (q + 9) * s) / (4 * s)) ** 2))[..., None]
    c = Canvas((0, 0, 420, 1100), s, seed)                                                      # sauce at the tip, one drip down the cone
    col = KETCHUP if seed == 1 else MUSTARD
    c.dot(col, 210, 14, 17, 15)
    c.line(col, "drip", [(214, 14), (226, 60), (222, 112), (230, 138)], 13)
    im = over(solid(rgb, a), c.image())
    far = cv2.GaussianBlur(im, (0, 0), 7)
    k = np.clip((y / h - .30) / .6, 0, 1)[..., None]
    save(ART / f"bottle_{name}.webp", cv2.resize(im * (1 - k) + far * k, (570, 1492), interpolation=cv2.INTER_AREA))
    if seed == 1:
        sh = cv2.GaussianBlur(cv2.copyMakeBorder(cv2.resize(a, (190, 498)), 60, 60, 60, 60, cv2.BORDER_CONSTANT), (0, 0), 9)
        save(ART / "bottle_shadow.webp", np.dstack([sh * .16, sh * .05, sh * .08, sh]) * .55)


def dispenser():
    """The chrome napkin box: a throne, a house, a stage."""
    w, h = 900, 660
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = x / w
    v = np.interp(u, [0, .05, .12, .22, .36, .5, .62, .75, .86, .94, 1], [.35, .92, .50, .72, .99, .82, .97, .55, .90, .66, .34])
    v *= np.interp(y, [0, 40, 90, 560, 620, 660], [1.10, 1.16, .96, .84, .66, .45])
    rgb = np.dstack([v * .95, v * 1.0, v * 1.04])
    warm = np.exp(-((u - .30) / .05) ** 2) * .30 + np.exp(-((u - .80) / .03) ** 2) * .25
    rgb += warm[..., None] * np.array([.9, .25, .12]) - warm[..., None] * np.array([0, .16, .22])
    rgb += (np.exp(-((u - .55) / .04) ** 2) * .14)[..., None] * np.array([.1, .9, .9])
    a = soft((h, w), box((h, w), (10, 8), (w - 10, h - 4), 58), 1.5)
    edge = a - cv2.erode(a, np.ones((23, 23)))
    rgb = rgb * (1 - .25 * edge[..., None]) + .25 * edge[..., None]
    slot = soft((h, w), box((h, w), (170, 180), (730, 500), 60), 2)
    rgb = rgb * (1 - slot[..., None]) + np.array([.10, .11, .14]) * slot[..., None]
    rim = soft((h, w), box((h, w), (150, 160), (750, 520), 74), 2) - slot
    rgb = rgb * (1 - .55 * np.clip(rim, 0, 1)[..., None]) + .55 * np.clip(rim, 0, 1)[..., None]
    im = solid(rgb, a)
    n = napkin(500, 330, 9)
    m = np.zeros_like(im)
    m[196:196 + 280, 200:700] = n[:280]
    m *= slot[..., None]
    save(ART / "dispenser.webp", over(im, m))


def flag(i, name="flag", paint=None):
    """A paper flag on a toothpick, stuck in an olive. paint(fx, fy) -> colours 0..1, fx and fy go from 0 to 1 across the flag.
    A country: flag(i, "sweden", lambda x, y: ...) for i in 0, 1, 2 gives sweden0, sweden1 and sweden2, the same flag in the wind."""
    w, h = 520, 1000
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    im = np.zeros((h, w, 4), np.float32)
    stick = np.clip((9 - np.abs(x - 70)) / 1.5, 0, 1) * np.clip((y - 24) / 2, 0, 1) * np.clip((900 - y) / 2, 0, 1)
    im = over(im, solid(np.dstack([np.full((h, w), q, np.float32) for q in (.93, .78, .52)]) * (1.05 - .035 * np.abs(x - 66))[..., None], stick))
    d = np.hypot((x - 86) / 80, (y - 916) / 66)                                                  # the olive
    al = np.clip((1 - d) * 40, 0, 1)
    z = np.sqrt(np.clip(1 - d * d, 0, 1))
    lit = .38 + .62 * np.clip(-.45 * (x - 86) / 80 - .6 * (y - 916) / 66 + .62 * z, 0, 1)
    ol = np.array([.55, .66, .22]) * lit[..., None] + (.9 * np.exp(-(np.hypot(x - 58, y - 886) / 13) ** 2))[..., None]
    red = np.clip((1 - np.hypot((x - 126) / 20, (y - 916) / 24)) * 20, 0, 1)
    ol = ol * (1 - red[..., None]) + np.array([.86, .18, .10]) * red[..., None]
    im = over(im, solid(ol, al))
    wave = 13 * np.sin((x - 70) / 74 - i * 2.1) * np.clip((x - 70) / 200, 0, 1)
    fy, fx = (y - 60 - wave) / 270, (x - 74) / 430
    m = np.clip(np.minimum(np.minimum(fx * 430, (1 - fx) * 430), np.minimum(fy * 270, (1 - fy) * 270)) / 1.5 + .5, 0, 1)
    if paint:
        col = np.asarray(paint(fx, fy), np.float32)
    else:                                                                                       # nobody's flag: cream with three red stripes
        s = np.clip((.5 - np.abs(np.mod(fy * 3.5, 1) - .5) - .25) * 40 + .5, 0, 1)
        col = np.array([252, 246, 230]) / 255 * (1 - s[..., None]) + np.array([214, 40, 26]) / 255 * s[..., None]
    col = col * (1.0 + .20 * np.cos((x - 70) / 74 - i * 2.1) * np.clip((x - 70) / 200, 0, 1))[..., None] * (1 + .03 * grain((h, w), 5, 5, 3))[..., None]
    save(ART / f"{name}{i}.webp", cv2.resize(over(im, solid(col, m)), (390, 750), interpolation=cv2.INTER_AREA))


def turned_thing(h, w, prof_y, prof_w):
    """A round thing from its outline: how wide it is (half) at each height. -> x, y, u from -1 to 1 across it, its shape"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    prof = np.interp(y, prof_y, prof_w)
    return x, y, (x - w / 2) / np.maximum(prof, 1), np.clip(prof - np.abs(x - w / 2), 0, 1) * (prof > 1)


def shaker():
    """The salt shaker: a tower, a skyscraper, a lighthouse."""
    w, h = 460, 1000
    x, y, u, a = turned_thing(h, w, [6, 14, 50, 120, 200, 214, 262, 276, 300, 420, 900, 960, 990, 994], [40, 90, 150, 176, 184, 196, 196, 170, 172, 186, 214, 214, 196, 0])
    ang = np.arcsin(np.clip(u, -1, 1))
    chrome = np.interp(u, [-1, -.8, -.55, -.35, -.1, .15, .4, .62, .8, 1], [.30, .75, 1.05, .62, .92, 1.0, .58, .88, .52, .28])
    facet = np.floor(ang / np.pi * 9 + .5)
    edge = np.exp(-(np.abs(ang / np.pi * 9 + .5 - np.floor(ang / np.pi * 9 + .5) - 0) / .06) ** 2)
    glass = .62 + .26 * np.cos(facet * 1.9 + .6) + .35 * edge
    salt = np.clip((y - 470 - 16 * np.sin(x / 60)) / 5, 0, 1)
    body = np.dstack([.62 * glass, .82 * glass, .84 * glass]) * (1 - salt[..., None]) + np.dstack([q * (.80 + .16 * np.cos(facet * 1.9 + .6) + .10 * edge) * (1 + .05 * grain((h, w), 3, 3, 4)) for q in (1.0, .99, .95)]) * salt[..., None]
    top = np.clip((268 - y) / 3, 0, 1)
    rgb = body * (1 - top[..., None]) + np.dstack([chrome * .97, chrome, chrome * 1.03]) * top[..., None]
    rgb += (.55 * np.exp(-((u + .52) / .05) ** 2) * np.clip((y - 290) / 20, 0, 1) * np.clip((940 - y) / 30, 0, 1))[..., None]
    rgb *= (1 - .4 * np.exp(-((y - 270) / 5) ** 2))[..., None]
    for i, (hx, hy) in enumerate(((230, 40), (186, 58), (274, 58), (150, 88), (230, 82), (310, 88))):
        blend(rgb, np.clip((1 - np.hypot((x - hx) / 11, (y - hy) / 7)) * 6, 0, 1), (26, 28, 34))
    alpha = a * (1 - (1 - top) * (1 - salt) * .30)
    save(ART / "shaker.webp", cv2.resize(solid(rgb, alpha), (345, 750), interpolation=cv2.INTER_AREA))


def mug():
    """The coffee mug: a round tower, a bath, a volcano."""
    w, h = 940, 760
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    cx = 360
    prof = np.interp(y, [60, 90, 600, 660, 700, 728, 744, 752], [312, 316, 303, 298, 288, 272, 252, 226])
    u = (x - cx) / prof
    lit = .56 + .44 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) + .30 * np.exp(-((u + .55) / .10) ** 2) + .12 * np.exp(-((u - .80) / .07) ** 2)
    col = np.array([252, 244, 226]) / 255
    rgb = col * lit[..., None]
    round_ = y - 34 * np.sqrt(np.clip(1 - u ** 2, 0, 1))                                          # seen from a little above
    for a, b in ((230, 316), (338, 358)):
        s = np.clip(np.minimum(round_ - a, b - round_) / 2, 0, 1)
        rgb = rgb * (1 - s[..., None]) + np.array([214, 48, 32]) / 255 * (lit * s)[..., None]
    body = np.clip(prof - np.abs(x - cx), 0, 1) * np.clip((y - 64) / 2, 0, 1) * np.clip((750 - y + 30 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) - 30) / 2 + .5, 0, 1)
    ear = np.hypot((x - 690) / 190, (y - 370) / 210)                                             # the handle
    e = np.clip((.23 - np.abs(ear - .80)) * 60, 0, 1) * (x > cx + 200)
    im = solid(col * (.60 + .55 * np.clip(1 - np.abs(ear - .74) / .23, 0, 1))[..., None], e)
    im = over(im, solid(rgb, body))
    rim = np.hypot((x - cx) / 314, (y - 66) / 50)
    im = over(im, solid(np.broadcast_to(col * 1.02, (h, w, 3)) * 1., np.clip((1 - rim) * 90, 0, 1)))
    inner = np.hypot((x - cx) / 286, (y - 70) / 40)
    im = over(im, solid(np.dstack([np.full((h, w), q, np.float32) for q in (.62, .56, .46)]), np.clip((1 - inner) * 80, 0, 1)))
    coffee = np.hypot((x - cx) / 262, (y - 82) / 29)
    im = over(im, solid(np.array([.20, .10, .06]) * (1 + 1.4 * np.exp(-((x - cx + 90) / 60) ** 2 - ((y - 80) / 8) ** 2))[..., None], np.clip((1 - coffee) * 60, 0, 1)))
    save(ART / "mug.webp", cv2.resize(im, (705, 570), interpolation=cv2.INTER_AREA))


def fork():
    """A fork that stands on its handle: a tree, a gate, a flagpole, four prison bars."""
    w, h = 300, 1500
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round(curve([(150, 1496), (116, 1480), (112, 1380), (128, 1000), (132, 640), (120, 560), (52, 480), (34, 380), (36, 300), (264, 300), (266, 380), (248, 480), (180, 560), (168, 640), (172, 1000), (188, 1380), (184, 1480)], True)).astype(np.int32)], 255, cv2.LINE_AA)
    for i in range(4):
        q = 54 + i * 64
        cv2.fillPoly(m, [np.array([(q - 19, 330), (q - 17, 60), (q - 6, 8), (q + 6, 8), (q + 17, 60), (q + 19, 330)])], 255, cv2.LINE_AA)
    a = cv2.GaussianBlur(m, (0, 0), 1).astype(np.float32) / 255
    d = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5)
    d = cv2.GaussianBlur(np.minimum(d, 15), (0, 0), 2.5)
    gx, gy = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3) / 8
    v = .74 + .42 * np.clip(-gx * 1.0 - gy * .5, -1, 1) + .10 * np.sin(y / 170 + x / 90)
    rgb = np.dstack([v * .96, v, v * 1.05])
    rgb += (np.exp(-((y - 760) / 60) ** 2) * .16)[..., None] * np.array([.9, .3, .2])
    save(ART / "fork.webp", cv2.resize(solid(rgb, a), (200, 1000), interpolation=cv2.INTER_AREA))


def plate():
    """A plate seen from above. Lying on the counter it is an island, a stage, an arena: T.prop("plate", x, .01, z, h=1.6, lean=-90, pivot=0)"""
    n = 900
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot(x - 450, y - 450) / 440
    a = np.clip((1 - r) * 440 / 1.5, 0, 1)
    v = .97 - .10 * np.exp(-((r - .68) / .03) ** 2) + .05 * np.exp(-((r - .73) / .03) ** 2) - .16 * np.clip((r - .95) / .05, 0, 1)
    v += .05 * np.exp(-(((x - 300) / 180) ** 2 + ((y - 260) / 120) ** 2))
    rgb = np.dstack([v, v * .985, v * .95])
    for q, t in ((.86, .022), (.92, .009)):
        blend(rgb, np.clip((t - np.abs(r - q)) * 200, 0, 1), (30, 150, 148))
    save(ART / "plate.webp", cv2.resize(solid(rgb, a), (760, 760), interpolation=cv2.INTER_AREA))


def splat():
    """Ketchup on the lens: it covers everything."""
    w, h = 1080, 1920
    r = np.random.default_rng(12)
    m = np.zeros((h, w), np.uint8)
    cv2.ellipse(m, (540, 960), (400, 720), 0, 0, 360, 255, -1)
    for i in range(30):                                                                         # arms of the splash, thick and thin
        a = i / 30 * 6.283 + r.uniform(-.08, .08)
        far, q = r.uniform(.80, 1.14) if i % 3 else r.uniform(1.10, 1.24), r.uniform(26, 62)
        x, y = 540 + np.cos(a) * 400 * far, 960 + np.sin(a) * 720 * far
        cv2.line(m, (540, 960), (int(x), int(y)), 255, int(q * 1.1), cv2.LINE_AA)
        cv2.circle(m, (int(x), int(y)), int(q), 255, -1, cv2.LINE_AA)
        if i % 2:
            x, y = 540 + np.cos(a) * 400 * (far + .13), 960 + np.sin(a) * 720 * (far + .08)
            cv2.circle(m, (int(np.clip(x, 40, w - 40)), int(np.clip(y, 40, h - 40))), int(q * .4), 255, -1, cv2.LINE_AA)
    m = ((cv2.GaussianBlur(m, (0, 0), 13) > 118) * 255).astype(np.uint8)
    lump = cv2.GaussianBlur(grain((h, w), 210, 260, 5), (0, 0), 24) * 34 + cv2.GaussianBlur(grain((h, w), 90, 120, 7), (0, 0), 14) * 7
    for _ in range(24):                                                                         # thick drops that hang in it
        x, y0, q = r.uniform(0, w), r.uniform(-100, h), r.uniform(34, 92)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        lump += q * .55 * np.exp(-(((xx - x) / q) ** 2 + (np.where(yy > y0, (yy - y0) / (q * 1.1), (y0 - yy) / (q * 5))) ** 2))
    gx, gy = cv2.Sobel(lump, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(lump, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-gx, -gy, np.full_like(gx, .62)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-.45, -.68, .58]) / np.linalg.norm([-.45, -.68, .58])
    H = (L + [0, 0, 1]) / np.linalg.norm(L + [0, 0, 1])
    dif, sp = np.clip(n @ L, 0, 1), np.clip(n @ H, 0, 1)
    rgb = np.array(KETCHUP) / 255 * (.42 + .80 * dif)[..., None] + (.95 * sp ** 90 + .14 * sp ** 12)[..., None] * np.array([1, .95, .9])
    a = cv2.GaussianBlur(m, (0, 0), 2).astype(np.float32) / 255
    save(ART / "splat.webp", cv2.resize(solid(rgb, a), (810, 1440), interpolation=cv2.INTER_AREA))
    s = np.clip(cv2.GaussianBlur(grain((480, 540), 160, 7, 9), (0, 0), 1.2) - .35, 0, 1)         # what the napkin leaves behind
    s = np.clip(s * 1.3, 0, .8).astype(np.float32)
    save(ART / "smear.webp", np.dstack([s * .80, s * .10, s * .06, s]))


def drops():
    for i, (rx, ry, tail) in enumerate(((60, 74, 60), (48, 50, 0), (38, 64, 90))):
        for name, col in (("drop", KETCHUP), ("gold", MUSTARD)):
            m = np.zeros((300, 200), np.uint8)
            cv2.ellipse(m, (100, 190), (rx, ry), 0, 0, 360, 255, -1, cv2.LINE_AA)
            if tail:
                cv2.fillPoly(m, [np.array([(100 - rx + 6, 180), (100, 190 - ry - tail), (100 + rx - 6, 180)])], 255, cv2.LINE_AA)
            m = ((cv2.GaussianBlur(m, (0, 0), 7) > 127) * 255).astype(np.uint8)
            m = cv2.GaussianBlur(m, (0, 0), 1.2)
            rgb, a = wet(m, col, 1.7, i, 22)
            save(ART / f"{name}{i}.webp", solid(rgb, a))
    m = np.zeros((160, 160), np.uint8)
    cv2.circle(m, (80, 80), 62, 255, -1, cv2.LINE_AA)
    rgb, a = wet(m, (255, 250, 232), 1.2, 3, 30)
    save(ART / "cream.webp", solid(rgb, a))


def paper():
    for i in range(3):
        save(ART / f"napkin{i}.webp", cv2.resize(napkin(930, 1500, 20 + i), (806, 1300), interpolation=cv2.INTER_AREA))
    save(ART / "napkin_wide.webp", napkin(1000, 1240, 3))
    save(ART / "card.webp", napkin(500, 408, 14))


# ------------------------------------------------------------------ parts.jpg: every part of the look with its name
def tile(job):
    kind, name, what, (x0, y0, x1, y1) = job
    if kind == "prop":
        im = cv2.imread(str(ART / f"{what}.webp"), -1).astype(np.float32) / 255
        im = np.dstack([im, np.ones(im.shape[:2], np.float32)]) if im.shape[2] == 3 else im
        im = np.dstack([im[..., 2::-1] * im[..., 3:], im[..., 3]])
    else:
        k = min(320 / (x1 - x0), 320 / (y1 - y0))
        im = squeeze(lambda c: P.person(c, what[0], **what[1]) if kind == "person" else THINGS[what](c), (x0, y0, x1, y1), k).image()
        if kind == "person":
            back = np.zeros((1400, 1400, 4), np.float32)
            back[200:1200, 390:1010] = napkin(620, 1000, 20)
            im = over(cv2.resize(back[200 + y0:200 + y1, 390 + x0:390 + x1], im.shape[1::-1], interpolation=cv2.INTER_AREA), im)
    k = min(150 / im.shape[1], 150 / im.shape[0])
    im = cv2.resize(im, (round(im.shape[1] * k), round(im.shape[0] * k)), interpolation=cv2.INTER_AREA)
    out = np.full((178, 150, 3), (.42, .68, .62), np.float32)
    y, x = (150 - im.shape[0]) // 2, (150 - im.shape[1]) // 2
    out[y:y + im.shape[0], x:x + im.shape[1]] = out[y:y + im.shape[0], x:x + im.shape[1]] * (1 - im[..., 3:]) + im[..., :3]
    return (np.clip(out, 0, 1) * 255).astype(np.uint8), name


def parts():
    """Made anything new in people.py or treasure.py? python make_art.py parts"""
    from PIL import Image, ImageDraw, ImageFont
    W, near = P.Who, (130, 220, 490, 620)
    base = {"kid": dict(hair="tuft", head="kid"), "round": dict(hair="three", head="big")}
    rows = [("body=", [("person", n, (W(body=n, **base.get(n, dict(hair="short"))), {}), (-40, 30, 660, 1000)) for n in P.BODY]),
            ("head=", [("person", n, (W(head=n, hair="tuft" if n == "kid" else "three"), {}), (60, 180, 560, 740)) for n in P.HEADS]),
            ("hair=", [("person", n, (W(hair=n), {}), (40, 0, 580, 740)) for n in P.HAIR]),
            ("hat=", [("person", n, (W(hat=n), {}), (40, 0, 580, 600)) for n in P.HAT]),
            ("tash=", [("person", n, (W(hair="short", tash=n), {}), (60, 160, 560, 680)) for n in P.TASH]),
            ("Who", [("person", n + "=True", (W(hair="short", **{n: True}), {}), (60, 160, 560, 680)) for n in ("beard", "glasses", "monocle", "mask", "brows")]),
            ("eyes=", [("person", n, (W(hair="short"), dict(eyes=n)), near) for n in P.EYES]),
            ("T.person", [("person", n, (W(hair="short"), eval(f"dict({n})") | ({"eyes": "big"} if "look" in n else {})), near) for n in ("look=(1,-1)", "angry=1", "angry=-1", "brow=1", "puff=1", "red=.6", "wide=1.4,mouth='open'")]),
            ("mouth=", [("person", n, (W(hair="short"), dict(mouth=n)), near) for n in P.MOUTHS]),
            ("T.gold", [("thing", n, n, (-225, -225, 225, 225)) for n in THINGS]),
            ("T.prop", [("prop", n, "flag0" if n == "flag" else n, (0, 0, 1, 1)) for n in ("dispenser", "shaker", "mug", "fork", "plate", "flag", "card")])]
    with ProcessPoolExecutor(5) as pool:
        done = iter(list(pool.map(tile, [j for _, r in rows for j in r], chunksize=4)))
    lines = [(name if i == 0 else "", [next(done) for _ in r[i:i + 10]]) for name, r in rows for i in range(0, len(r), 10)]
    im = Image.new("RGB", (1640, len(lines) * 184 + 8), (20, 20, 28))
    d, font = ImageDraw.Draw(im), str(Path(__file__).resolve().parents[2] / "assets" / "fonts" / "Montserrat-Black.otf")
    for r, (name, tiles) in enumerate(lines):
        d.text((10, 70 + r * 184), name, fill=(255, 200, 40), font=ImageFont.truetype(font, 25))
        for i, (t, label) in enumerate(tiles):
            im.paste(Image.fromarray(t), (134 + i * 150, 6 + r * 184))
            d.text((209 + i * 150, 170 + r * 184), label, fill=(20, 20, 28), font=ImageFont.truetype(font, 11 if len(label) > 15 else 16), anchor="mm")
    im.save(Path(__file__).resolve().parent / "parts.jpg", quality=84)


def paint(job):
    f, *a = job
    globals()[f](*a)


if __name__ == "__main__":
    ART.mkdir(exist_ok=True)
    jobs = [("diner", m) for m in ("evening", "night", "morning")] + [("counter",), ("paper",), ("dispenser",), ("shaker",), ("mug",), ("fork",), ("plate",), ("splat",), ("drops",)] + [("flag", i) for i in range(3)]
    jobs += [("bottle", "red", (214, 26, 16), (244, 240, 230), 1), ("bottle", "yellow", (250, 186, 20), (250, 240, 214), 2)]
    jobs = [j for j in jobs if not sys.argv[1:] or j[0] in sys.argv[1:]]                         # python make_art.py mug: only this one
    with ProcessPoolExecutor(5) as pool:
        list(pool.map(paint, jobs))
    if sys.argv[1:] in ([], ["parts"]):
        parts()
    print(len(list(ART.glob("*.webp"))), "pictures")
