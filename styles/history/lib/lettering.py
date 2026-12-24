"""Everything that is written: fat white hand-lettered words with a black rim. They pop in one by one, when the voice says them.

    from lettering import Words, name_tag, shouted
    words = Words(say, shown={"seventeen eighty-four": "1784"})
    SIGNS = [name_tag("JOSEPH II", "HOLY ROMAN EMPEROR", .4, 3.2), shouted("FIRE!", 5.1, 6.3, .60, .25)]

    def top(stage, pic, t):
        return words.draw(pic, t, SIGNS)

project.json says "captions": false, because the scene writes the words itself. Whatever tells something new stays for 2.5 seconds or longer."""
import re
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from cards import Picture, at, card, clamp, smooth
from film import place
from vss.captions import phrases
from vss.letters import Alphabet

WHITE, GOLD = (1., 1., 1.), (1., .80, .16)
ABC = [Path(__file__).resolve().parents[1] / "art/letters.webp", "ABCDEFGHIJ KLMNOPQRST UVWXYZ!?,. 1234567890"]
bare = lambda q: re.sub(r"[^a-z0-9]", "", q.lower())


def letters(path, rows):
    """Another painted alphabet, before anything is drawn: the cut-out picture, and its rows from left to right with a space in between."""
    ABC[:] = path, rows
    alphabet.cache_clear()
    tile.cache_clear()


@lru_cache(None)
def alphabet():
    return Alphabet(*ABC)


@lru_cache(None)
def tile(text, high, tint=WHITE):
    """One word -> its picture (RGBA, 0..1) with room around it, and how wide the word is. high: a capital in pixels."""
    abc, m = alphabet(), round(high * .55)
    lost = sorted({c for c in text if c not in abc.g and c not in " '\u2019-"})
    if lost:
        raise SystemExit(f'"{text}": the painted letters have no {" ".join(lost)}. Write it in another way: "shown" in Words, or letters(...) with an alphabet that has it.')
    l, wide = abc.line(text, high, gap=0., wild=.8)
    return abc.paint(np.zeros((round(high + 2 * m), round(wide + 2 * m), 4), np.float32), l, m, m + high, tuple(np.array((.957, .922, .843)) * tint)), wide


def lay(pic, c, x, y, size=1., deg=0., alpha=1.):
    """Put a tile with its middle at x, y (pixels) onto the finished picture."""
    H, W = pic.shape[:2]
    h, w = c.shape[:2]
    a = np.radians(deg)
    M = np.array([[np.cos(a) * size, np.sin(a) * size, 0], [-np.sin(a) * size, np.cos(a) * size, 0]], np.float32)
    M[:, 2] = np.array([x, y]) - M[:, :2] @ (w / 2, h / 2)
    r = np.hypot(w, h) * size / 2 + 2
    x0, y0, x1, y1 = int(max(x - r, 0)), int(max(y - r, 0)), int(min(x + r, W)), int(min(y + r, H))
    if x1 <= x0 or y1 <= y0:
        return
    M[:, 2] -= x0, y0
    q = c.copy()
    q[..., :3] *= q[..., 3:]
    q = cv2.warpAffine(q, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if size < 1 else cv2.INTER_LINEAR) * alpha
    pic[y0:y1, x0:x1] = pic[y0:y1, x0:x1] * (1 - q[..., 3:]) + q[..., 2::-1] * 255


def row(pic, items, high, y, t, tint=WHITE, x=.5, room=.90):
    """items: (word, the second it pops in), ... in one row around x. It gets smaller until it fits."""
    k, W, space = pic.shape[1] / 1080, pic.shape[1], .34
    if high * k < 5:
        return
    while True:
        tiles = [tile(q, round(high * k), tint) for q, _ in items]
        total = sum(c[1] for c in tiles) + space * high * k * (len(items) - 1)
        if total <= room * W or high < 40:
            break
        high -= 4
    left = x * W - total / 2
    for i, ((c, wide), (_, t0)) in enumerate(zip(tiles, items)):
        u = (t - t0 + .034) / .17
        if u >= 0:
            lay(pic, c, left + wide / 2, y * pic.shape[0], at(u, (0, .55), (.45, 1.13, "o"), (1, 1.)), (1 - min(u, 1)) * (-7 if i % 2 else 7))
        left += wide + space * high * k


class Words:
    """What the voice says, one short line at a time.
    shown: {as it is said: as it is written}, for years, sums and shouts. "ten million": "10 MILLION"
    lines: ["THIS EMPEROR", "WANTS A RIVER", ...]: which words stand together, as they are written. Without it every sentence is parted where it reads best.
    big: {"ONE SOUP": (230, .165)}: this line is larger and stands somewhere else: the height of a capital, and how far down.
    y: how far down the words stand, 0 top, 1 bottom. moves: [(from second, to second, y)]: somewhere else for a while, never across a face."""
    def __init__(self, say, shown=(), lines=None, big=(), y=.80, moves=(), high=152, most=16):
        W = [dict(q) for q in say.words]
        for said, wrote in dict(shown).items():
            a, b, i, hits = [bare(q) for q in said.replace("-", " ").split()], wrote.split(), 0, 0
            flat = lambda part: [q for w in part for q in map(bare, w["w"].replace("-", " ").split()) if q]
            while i < len(W):
                n = next((n for n in range(1, len(a) + 1) if flat(W[i:i + n]) == a), 0)
                if n:
                    part, tail = W[i:i + n], re.search(r"[.!?,:;]*$", W[i + n - 1]["w"])[0]
                    first = [part[round(j * (n - 1) / max(len(b) - 1, 1))]["s"] for j in range(len(b))]
                    W[i:i + n] = [dict(w=q + tail * (j == len(b) - 1), s=first[j], e=[*first[1:], part[-1]["e"]][j]) for j, q in enumerate(b)]
                    hits += 1
                i += len(b) if n else 1
            if not hits:
                raise SystemExit(f'The voice never says "{said}". It says: {" ".join(q["w"] for q in say.words)}')
        if lines:
            want = [q for l in lines for q in l.split()]
            odd = next((i for i, (p, q) in enumerate(zip(want, W)) if bare(p) != bare(q["w"])), None)
            if odd is not None or len(want) != len(W):
                odd = min(len(want), len(W)) if odd is None else odd
                raise SystemExit(f'"lines" does not follow the voice. {"After " + chr(34) + " ".join(want[max(odd - 4, 0):odd]) + chr(34) if odd else "At the start"} the voice says "{" ".join(q["w"] for q in W[odd:odd + 4])}".')
            n = np.cumsum([0] + [len(l.split()) for l in lines])
            groups = [W[p:q] for p, q in zip(n, n[1:])]
        else:
            groups = phrases(W, most)
        self.items = [[[q["w"].strip('.,:;"').upper() for q in g], [q["s"] + say.late for q in g], g[-1]["e"] + say.late] for g in groups]
        for a, b in zip(self.items, self.items[1:]):                           # words leave with their picture
            a[2] = min(b[1][0] - .034, a[2] + .4, *(c for c in say.cuts if a[1][-1] < c < b[1][0]))
        if self.items:
            self.items[-1][2] += .7
        self.big, self.y, self.moves, self.high = {k.upper().strip(".,:;"): v for k, v in dict(big).items()}, y, moves, high

    def draw(self, pic, t, signs=()):
        """-> the picture with the words on it, and with every sign whose time it is."""
        pic = pic.astype(np.float32)
        for q in signs:
            q(pic, t)
        for words, starts, end in self.items:
            if starts[0] - .034 <= t < end:
                high, y = self.big.get(" ".join(words), (self.high, next((m[2] for m in self.moves if m[0] <= t < m[1]), self.y)))
                row(pic, list(zip(words, starts)), high, y, t)
        return np.clip(pic + .5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------------------------------ signs: what the voice does not say
def name_tag(name, title, t0, t1, y=.115):
    """Who this is, in gold, and below it what he is."""
    def draw(pic, t):
        if t0 - .034 <= t < t1:
            go = clamp((t1 - t) / .12)
            row(pic, [(q, t0 + .05 * i) for i, q in enumerate(name.upper().split())], 152 * go, y, t, GOLD)
            row(pic, [(q, t0 + .14 + .05 * i) for i, q in enumerate(title.upper().split())], 84 * go, y + .068, t)
    return draw


def shouted(text, t0, t1, x, y, high=200, deg=6., tint=GOLD):
    """What somebody shouts, in fat letters next to the mouth. x, y: 0..1 of the picture."""
    def draw(pic, t):
        if t0 - .034 <= t < t1:
            k = pic.shape[1] / 1080
            lay(pic, tile(text.upper(), round(high * k), tint)[0], x * pic.shape[1] + 5 * k * np.sin(t * 61), y * pic.shape[0], at((t - t0 + .034) / .17, (0, .4), (.45, 1.18, "o"), (1, 1.)), deg)
    return draw


def counter(a, b, t0, t1, hold=1., y=.14, high=250, tint=GOLD):
    """A number that runs from a to b between t0 and t1 and then stands still for a while: two hundred years go by."""
    def draw(pic, t):
        if t0 - .1 <= t < t1 + hold:
            k, n = pic.shape[1] / 1080, str(round(float(at(t, (t0, float(a)), (t1, float(b), "l")))))
            size = 1 + .14 * max(0, 1 - abs(t - t1 - .06) / .12)
            for i, c in enumerate(n):
                lay(pic, tile(c, round(high * k), tint)[0], (540 + (i - (len(n) - 1) / 2) * .712 * high) * k, y * pic.shape[0] + 5 * k * np.sin(t * 30 + i) * (t0 < t < t1), size)
    return draw


@lru_cache(None)
def _printed(text, tint, cap=170):
    c, _ = tile(text.upper(), cap, tint)
    y, x = np.where(c[..., 3] > .03)
    return Picture(np.clip(c[y.min():y.max() + 1, x.min():x.max() + 1] * 255 + .5, 0, 255).astype(np.uint8), text)


def printed(P, text, x, y, z, high, rot=0., tint=WHITE, own=.4, **kw):
    """Letters on a thing in the room: a sign, a crate, a letter. They turn with it and stand a little in front of it (z)."""
    p = _printed(text, tuple(tint))
    P.put(card(p, high * p.h / 170, (.5, .5)), place(x, y, z, rot), p, face=1., shadow=False, own=own, **kw)
