"""Draws the pictures of this idea in code: no image tool needed. Change it and run it again, the results go into art/.
Pictures from an image tool work just as well: put them in art/ as PNG with a see-through background.
A shape is a list of points; ink() paints it, puts a shade on the side away from the sun and draws a brush line that gets thick and thin."""
from pathlib import Path

import cv2
import numpy as np

ART = Path(__file__).resolve().parent / "art"
INK, SKIN, COAT, HAIR, SKY, HILL, GROUND = "#17111F", "#F3B48C", "#D93A3A", "#2B1B3D", ("#F7C66B", "#EE7B5C"), ("#B65C78", "#6C4B8C", "#3D3767"), ("#E9A66B", "#C97F55")
bgr = lambda h: tuple(int(h[i:i + 2], 16) for i in (5, 3, 1))


def soft(points, n=14):
    """A round line through the points, closed."""
    p = np.array(points, float)
    q = np.vstack([p[-1], p, p[:2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    return np.vstack([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:])])


def oval(x, y, rx, ry, turn=0):
    a, r = np.linspace(0, 2 * np.pi, 40, endpoint=False), np.radians(turn)
    return np.stack([x + rx * np.cos(a) * np.cos(r) - ry * np.sin(a) * np.sin(r), y + rx * np.cos(a) * np.sin(r) + ry * np.sin(a) * np.cos(r)], 1)


def ink(im, shape, colour, line=11, shade=.62, seed=0):
    p = np.asarray(shape, float)
    mask = np.zeros(im.shape[:2], np.uint8)
    cv2.fillPoly(mask, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    a = mask[..., None] / 255
    col = np.array(bgr(colour), float)
    size = max(np.ptp(p[:, 0]), np.ptp(p[:, 1]))
    lit = np.roll(mask, (int(size * .05), int(-size * .13)), (0, 1))                                  # the sun stands on the right
    c = np.where(lit[..., None] > 127, col, col * shade + np.array([38, 8, 18]))
    im[..., :3] = im[..., :3] * (1 - a) + c * a
    im[..., 3:] = np.maximum(im[..., 3:], a * 255)
    if line:
        r = np.random.default_rng(seed)
        k = np.linspace(0, 2 * np.pi, len(p))
        w = line * (.72 + .30 * np.sin(k + r.uniform(0, 6)) + .16 * np.sin(5 * k + r.uniform(0, 6)))
        for i in range(len(p)):
            cv2.line(im, *(tuple(np.round(q * 16).astype(int)) for q in (p[i], p[(i + 1) % len(p)])), (*bgr(INK), 255), max(1, round(w[i])), cv2.LINE_AA, 4)


def hero(shut=False):
    """A small man in a huge coat. Everything about him is a decision: change the shape first, then the colours."""
    im = np.zeros((1500, 900, 4), np.float64)
    for s in (-1, 1):
        ink(im, soft([(450 + s * 70, 1250), (450 + s * 130, 1250), (450 + s * 125, 1400), (450 + s * 195, 1455), (450 + s * 60, 1465)]), INK, 6, seed=s + 2)
    ink(im, soft([(330, 560), (570, 560), (700, 800), (800, 1290), (450, 1345), (100, 1290), (200, 800)]), COAT, 15, seed=3)
    for y in (760, 930, 1100):
        ink(im, oval(450, y, 22, 22), SKY[0], 7, seed=y)
    for s in (-1, 1):                                                                                # sleeves, then hands on the chest
        ink(im, soft([(450 + s * 130, 610), (450 + s * 255, 760), (450 + s * 215, 930), (450 + s * 70, 905), (450 + s * 90, 800)]), COAT, 13, seed=7 + s)
        ink(im, soft([(450 + s * 105, 830), (450 + s * 50, 850), (450 + s * 22, 905), (450 + s * 70, 950), (450 + s * 125, 915)]), SKIN, 9, seed=11 + s)
    ink(im, soft([(300, 590), (450, 640), (600, 590), (590, 510), (310, 510)]), HILL[2], 12, seed=13)      # scarf
    ink(im, oval(268, 385, 36, 52), SKIN, 9, seed=14)
    ink(im, soft([(290, 250), (450, 190), (612, 250), (625, 400), (560, 530), (450, 566), (340, 530), (275, 400)]), SKIN, 14, seed=15)
    ink(im, soft([(255, 330), (270, 190), (400, 105), (560, 110), (660, 200), (640, 330), (590, 268), (500, 235), (430, 275), (340, 240), (300, 300)]), HAIR, 10, seed=16)
    for s in (-1, 1):
        x = 470 + s * 72
        if shut:
            cv2.ellipse(im, (x, 375), (34, 14), 0, 10, 170, (*bgr(INK), 255), 9, cv2.LINE_AA)
        else:
            ink(im, oval(x, 370, 36, 44), "#FFF6E4", 8, shade=.95, seed=17 + s)
            cv2.circle(im, (x + 10, 376), 14, (*bgr(INK), 255), -1, cv2.LINE_AA)
        cv2.line(im, (x - 36, 306 + s * 8), (x + 34, 300 - s * 8), (*bgr(INK), 255), 13, cv2.LINE_AA)
    ink(im, soft([(478, 385), (520, 455), (470, 470), (446, 448)]), "#E98A6C", 8, seed=20)
    cv2.ellipse(im, (478, 505), (44, 16), 0, 190, 350, (*bgr(INK), 255), 10, cv2.LINE_AA)
    return im


def hills():
    h, w = 1500, 1000
    k = np.linspace(0, 1, h)[:, None, None]
    im = np.dstack([np.broadcast_to(np.array(bgr(SKY[1])) * (1 - k) + np.array(bgr(SKY[0])) * k, (h, w, 3)), np.full((h, w, 1), 255.)]).copy()
    ink(im, oval(735, 440, 120, 120), "#FFE9B0", 0, shade=1)
    x = np.linspace(-40, w + 40, 60)
    for i, (y, a, f) in enumerate(((820, 90, .0050), (980, 70, .0072), (1150, 50, .0095))):
        ink(im, np.vstack([np.stack([x, y - a * np.sin(x * f + 2 * i) - 30 * np.sin(x * .021 + i)], 1), [(w + 60, h + 60), (-60, h + 60)]]), HILL[i], 10, shade=.9, seed=30 + i)
    return im


def ground():
    r, im = np.random.default_rng(5), np.full((700, 700, 4), 255.)
    im[..., :3] = bgr(GROUND[0])
    for _ in range(60):
        x, y, s = r.uniform(0, 700), r.uniform(0, 700), r.uniform(8, 60)
        ink(im, oval(x, y, s, s * .22), GROUND[1], 0, shade=1)
    return im


def lamp():
    im = np.zeros((1500, 420, 4), np.float64)
    ink(im, soft([(190, 380), (230, 380), (236, 1490), (184, 1490)]), INK, 8, seed=40)
    ink(im, soft([(110, 130), (310, 130), (270, 390), (150, 390)]), "#FFE27A", 14, shade=.95, seed=41)
    ink(im, soft([(80, 130), (210, 30), (340, 130), (210, 150)]), INK, 8, seed=42)
    return im


if __name__ == "__main__":
    ART.mkdir(exist_ok=True)
    for name, im in dict(hero=hero(), hero_shut=hero(True), hills=hills(), ground=ground(), lamp=lamp()).items():
        cv2.imwrite(str(ART / f"{name}.png"), np.clip(im, 0, 255).astype(np.uint8))
    print("Drawn:", ", ".join(sorted(f.name for f in ART.glob("*.png"))))
