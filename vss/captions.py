"""Big captions, one to three words at a time, lit word by word. They sit where project.json says, never over a face.

project.json: "captions": {"y": 0.74, "colour": "#FFC828", "hide": [[4.0, 4.6]], "moves": [[2.0, 3.1, 0.2]]}
y is the height on screen (0 top, 1 bottom); "moves" gives a stretch of time its own height.
"letters": [["art/letters.png", "ABC DEF"], ...] sets the words from a painted alphabet on a hand-cut strip of paper instead of a font.
"most": 16 lets up to 16 letters into one caption and parts every sentence where it reads best;
"lines": ["How to steal", "the Mona Lisa", ...] says exactly which words stand together."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .env import FONT
from .letters import Alphabet, strip

SMALL = set("the a an of in on to at by for and so or he she it is are was we you i his her my no".split())


def chunks(words, most=13):
    """Group words so a caption is quick to read and never ends on a word like "the"."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        text = " ".join(c["w"] for c in cur)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None or w["w"][-1] in ".!?,:;" or nxt["s"] - w["e"] > .25:
            out.append(cur)
            cur = []
        elif len(text) + 1 + len(nxt["w"]) > most:
            keep = len(cur) > 1 and w["w"].lower() in SMALL          # a loose "a" or "the" moves on to the next caption
            out.append(cur[:-1] if keep else cur)
            cur = [w] if keep else []
    return out


LOOSE = set("the a an of in on to at by for and so or his my no off with under from than its our their when".split())


def phrases(words, most):
    """The best way to part each sentence: names stay together, no caption flashes by, none ends on a loose little word."""
    out, start = [], 0
    bare = [w["w"].strip('",.;:!?') for w in words]
    for i, w in enumerate(words):
        last = i == len(words) - 1
        if not (last or w["w"][-1] in ".!?,:;" or words[i + 1]["s"] - w["e"] > .25):
            continue
        n = i + 1 - start
        best = [(0., 0)] + [(1e9, 0)] * n
        for b in range(1, n + 1):
            for a in range(b):
                p, q = start + a, start + b
                size = len(" ".join(bare[p:q]))
                if size > most and b - a > 1:
                    continue
                time = (words[q]["s"] if q < len(words) else words[q - 1]["e"] + .35) - words[p]["s"]
                cost = 1 + .10 * max(size - 13, 0) + 5 * max(.5 - time, 0)
                if b < n:
                    cost += 1.0 * (bare[q - 1].lower() in LOOSE) + 6 * (bare[q - 1][:1].isupper() and bare[q][:1].isupper() and q - 1 > start)
                if best[a][0] + cost < best[b][0]:
                    best[b] = best[a][0] + cost, a
        cut, b = [], n
        while b:
            cut.append(words[start + best[b][1]:start + b])
            b = best[b][1]
        out += cut[::-1]
        start = i + 1
    return out


def alphabet(project):
    """The painted letters of this video, or None. Stops when the narrator says something that nobody has painted."""
    cfg, abc = project.cfg.get("captions", {}) or {}, None
    for path, rows, *only in cfg.get("letters", []):
        abc = (abc or Alphabet()).add(project.dir / path, rows, *only)
    lost = sorted({c for w in project.words or [] for c in w["w"].upper() if c.isalnum() or c in "%&$+"} - set(abc.g)) if abc else []
    if lost:
        raise SystemExit(f'The painted letters have no {" ".join(lost)}. Add a sheet with them to "letters" in project.json, or say it in other words.')
    return abc


class Captions:
    def __init__(self, project, width):
        cfg = project.cfg.get("captions", {})
        self.off = cfg is False or not project.words
        if self.off:
            return
        self.k, self.y = width / 1080, cfg.get("y", .74)
        self.hide, self.moves, self.items = cfg.get("hide", []), cfg.get("moves", []), []
        lit = tuple(int(cfg.get("colour", "#FFC828").lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
        words, abc = project.words, alphabet(project)
        if "lines" in cfg:                                                     # somebody has decided it word for word
            n = np.cumsum([0] + [len(l.split()) for l in cfg["lines"]])
            if n[-1] != len(words):
                raise SystemExit(f'"lines" in project.json has {n[-1]} words, the narrator says {len(words)}.')
            groups = [words[a:b] for a, b in zip(n, n[1:])]
        else:
            groups = phrases(words, cfg["most"]) if "most" in cfg else chunks(words)
        shift = project.cfg.get("voice_at", 0)
        for g, nxt in zip(groups, groups[1:] + [None]):
            parts = [w["w"].strip('",.;:').upper() for w in g]
            text = " ".join(parts)
            if abc:
                self.items.append((*self._span(g, nxt, shift), [w["s"] + shift for w in g], self._cut(abc, parts, lit)))
                continue
            size = 150
            while size > 60 and ImageFont.truetype(str(FONT), size).getlength(text) > 900:
                size -= 4
            font = ImageFont.truetype(str(FONT), size)
            x0 = 540 - font.getlength(text) / 2
            xs = [x0 + font.getlength(" ".join(parts[:j]) + (" " if j else "")) for j in range(len(parts))]
            tiles = []
            for n in range(1, len(parts) + 1):
                im = Image.new("RGBA", (1080, 300), 0)
                d = ImageDraw.Draw(im)
                d.text((x0 + 5, 160), text, font=font, fill=(12, 10, 20, 255), anchor="lm", stroke_width=15, stroke_fill=(12, 10, 20, 255))
                for j, p in enumerate(parts):
                    d.text((xs[j], 150), p, font=font, fill=lit if j < n else (255, 252, 244, 255), anchor="lm", stroke_width=11, stroke_fill=(12, 10, 20, 255))
                for j, p in enumerate(parts):
                    d.text((xs[j], 150), p, font=font, fill=lit if j < n else (255, 252, 244, 255), anchor="lm")
                tiles.append(np.asarray(im, np.float32) / 255)
            self.items.append((*self._span(g, nxt, shift), [w["s"] + shift for w in g], tiles))

    @staticmethod
    def _span(g, nxt, shift):
        a, b = g[0]["s"] + shift, g[-1]["e"] + shift
        return a, min(b + .35, nxt[0]["s"] + shift) if nxt else b + .35

    @staticmethod
    def _cut(abc, parts, lit):
        """The same caption from painted letters on a strip of black paper."""
        high = 124
        while high > 60 and (sum(abc.line(p, high)[1] for p in parts) + .30 * high * (len(parts) - 1)) > 880:
            high -= 3
        lines = [abc.line(p, high) for p in parts]
        w = sum(l[1] for l in lines) + .30 * high * (len(parts) - 1)
        base, tiles = strip(w + 92, high + 64, sum(map(ord, "".join(parts)))), []
        for n in range(1, len(parts) + 1):
            c, x = base.copy(), 540 - w / 2
            for j, (l, wide) in enumerate(lines):
                abc.paint(c, l, x, 150 + high / 2, [v / 255 for v in lit[:3]] if j < n else (.985, .955, .885))
                x += wide + .30 * high
            tiles.append(c)
        return tiles

    def draw(self, bgr, t):
        """Draw onto an 8-bit BGR frame, in place."""
        if self.off or any(a <= t < b for a, b in self.hide):
            return bgr
        for a, b, starts, tiles in self.items:
            if a - .02 <= t < b - .001:
                tile = tiles[max(0, sum(t >= s - .02 for s in starts) - 1)]
                u = min(1., (t - a + .02) / .12)
                z = self.k * (.80 + .28 * u / .8 if u < .8 else 1.08 - .08 * (u - .8) / .2)
                H, W = bgr.shape[:2]
                y = next((m[2] for m in self.moves if m[0] <= t < m[1]), self.y)
                w, h = round(1080 * z), round(300 * z)
                c = cv2.resize(tile, (w, h), interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_LINEAR)
                x0, y0 = (W - w) // 2, int(y * H) - h // 2
                sx, sy, ex, ey = max(0, -x0), max(0, -y0), min(w, W - x0), min(h, H - y0)
                c = c[sy:ey, sx:ex]
                roi = bgr[y0 + sy:y0 + ey, x0 + sx:x0 + ex]
                al = c[..., 3:]
                roi[:] = (roi * (1 - al) + c[..., 2::-1] * al * 255 + .5).astype(np.uint8)
                break
        return bgr
