"""An alphabet that somebody painted: one picture with all the letters in rows, on nothing. Words are set from it by hand, letter by letter.

    abc = Alphabet("art/letters.png", "ABCDEFGHI JKLMNOPQR STUVWXYZ").add("art/digits.png", "0123456789 .,!?'")
    abc.line("PARIS", 300)  -> [(picture, x, y, width, height, degrees), ...], width of the whole word"""
import cv2
import numpy as np


class Alphabet:
    def __init__(self, path=None, rows="", seed=0):
        self.g, self.seed = {}, seed
        if path:
            self.add(path, rows)

    def add(self, path, rows, only=None):
        """rows: the letters of each row from left to right, rows parted by a space. only: take just these."""
        im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        solid = (im[..., 3] > 110).astype(np.uint8)
        n, lab, st, mid = cv2.connectedComponentsWithStats(solid, connectivity=8)
        ids = [i for i in range(1, n) if st[i, 4] > .012 * st[1:, 4].max()]
        rows = rows.split(" ")
        tall = np.median(sorted(st[i, 3] for i in ids)[-max(3, len(ids) // 2):])
        lines = []
        for i in sorted(ids, key=lambda i: mid[i][1]):                         # which row does it stand in
            for l in lines:
                if abs(np.mean([mid[j][1] for j in l]) - mid[i][1]) < tall * .55:
                    l.append(i)
                    break
            else:
                lines.append([i])
        for want, l in zip(rows, lines):
            l, parts = sorted(l, key=lambda i: st[i, 0]), []
            for i in l:                                                        # ! ? : come in two pieces that stand above one another
                if parts and st[i, 0] < max(st[j, 0] + st[j, 2] for j in parts[-1]) - .3 * st[i, 2]:
                    parts[-1].append(i)
                else:
                    parts.append([i])
            if len(parts) != len(want):
                raise SystemExit(f"{path}: the row {want} has {len(parts)} pieces instead of {len(want)}.")
            foot = np.median([max(st[j, 1] + st[j, 3] for j in p) for p in parts])
            high = np.median([foot - min(st[j, 1] for j in p) for p in parts])
            for ch, p in zip(want, parts):
                if only and ch not in only:
                    continue
                x0, y0 = min(st[j, 0] for j in p) - 3, min(st[j, 1] for j in p) - 3
                x1, y1 = max(st[j, 0] + st[j, 2] for j in p) + 3, max(st[j, 1] + st[j, 3] for j in p) + 3
                x0, y0 = max(x0, 0), max(y0, 0)
                c = im[y0:y1, x0:x1].copy()
                c[..., 3] = np.where(cv2.dilate(np.isin(lab[y0:y1, x0:x1], p).astype(np.uint8), np.ones((5, 5))) > 0, c[..., 3], 0)
                self.g[ch] = c, (foot - y1) / high, high                       # picture, how far its foot is above the line, height of a letter
        return self

    def _apostrophe(self):
        """A sheet without an apostrophe gets one: the top of the painted I, cut to a wedge."""
        c, low, high = self.g["I"]
        c = c[:round(c.shape[0] * .37)].copy()
        h, w = c.shape[:2]
        m = np.zeros((h * 4, w * 4), np.uint8)
        cv2.fillPoly(m, [(np.array([(.04, 0), (.98, 0), (.62, .97), (.20, 1.)]) * (w * 4, h * 4)).astype(np.int32)], 255)
        c[..., 3] = (c[..., 3] * (cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA) / 255.)).astype(np.uint8)
        self.g["'"] = c, low + (self.g["I"][0].shape[0] - h) / high, high

    def _edges(self, ch, n=24):
        """How far the letter reaches to the left and to the right at n heights, in letter heights."""
        c, low, high = self.g[ch]
        a, h, w = c[..., 3] > 110, c.shape[0], c.shape[1]
        L, R = np.full(n, np.nan), np.full(n, np.nan)
        for k in range(n):
            y = h - ((k + .5) / n - low) * high                                # this height on the sheet
            row = a[int(np.clip(y - high / n / 2, 0, h - 1)):int(np.clip(y + high / n / 2, 0, h - 1)) + 1].any(0) if 0 <= y < h else np.zeros(w, bool)
            if row.any():
                q = np.where(row)[0]
                L[k], R[k] = q[0] / high, (w - 1 - q[-1]) / high
        return L, R

    def line(self, text, high, gap=.055, space=.30, wild=1., squeeze=1.):
        """-> letters (character, left, foot, width, height, degrees) in pixels, and how wide it all is."""
        r, out, x, before = np.random.default_rng(self.seed + sum(map(ord, text))), [], 0., None
        text = text.replace("\u2019", "'")
        if "'" in text and "'" not in self.g and "I" in self.g:
            self._apostrophe()
        for ch in text:
            if ch == "'" and ch not in self.g:
                continue
            if ch not in self.g:
                x, before = x + space * high * squeeze, None
                continue
            c, low, hh = self.g[ch]
            k = high / hh
            if before is not None:                                             # as close as the two shapes allow, wherever they come nearest
                a, b = self._edges(before)[1], self._edges(ch)[0]
                near = np.nanmin(np.where(np.isnan(a) | np.isnan(b), np.nan, a + b)) if (~np.isnan(a) & ~np.isnan(b)).any() else 0.
                x += (gap - min(near, .16)) * high * squeeze
            out.append((ch, x, low * high + r.uniform(-.018, .018) * high * wild, c.shape[1] * k * squeeze, c.shape[0] * k, r.uniform(-2.6, 2.6) * wild))
            x, before = x + c.shape[1] * k * squeeze, ch
        return out, x

    def paint(self, canvas, letters, x, foot, tint):
        """Lay letters from line() onto a float RGBA canvas (0..1, straight alpha, RGB). x, foot: where the line begins. tint: colour that the cream paper becomes."""
        for ch, lx, low, w, h, deg in letters:
            c = self.g[ch][0].astype(np.float32) / 255
            s = min(1., 2 * h / c.shape[0])
            c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else c
            a, b = np.radians(deg), (x + lx + w / 2, foot - low - h / 2)
            kx, ky = w / c.shape[1], h / c.shape[0]
            M = np.array([[np.cos(a) * kx, np.sin(a) * ky, 0], [-np.sin(a) * kx, np.cos(a) * ky, 0]], np.float32)
            M[:, 2] = b - M[:, :2] @ (c.shape[1] / 2, c.shape[0] / 2)
            c[..., :3] *= c[..., 3:]
            q = cv2.warpAffine(c, M, canvas.shape[1::-1], flags=cv2.INTER_AREA)
            al = q[..., 3:]
            rgb = q[..., 2::-1] / np.maximum(al, 1e-4)
            rgb = rgb / np.array([.957, .922, .843], np.float32) * np.array(tint, np.float32)
            out = al + canvas[..., 3:] * (1 - al)
            canvas[..., :3] = (np.clip(rgb, 0, 1) * al + canvas[..., :3] * canvas[..., 3:] * (1 - al)) / np.maximum(out, 1e-4)
            canvas[..., 3:] = out
        return canvas


def strip(w, h, seed, colour=(.050, .048, .055), size=(1080, 300)):
    """A strip of paper cut by hand, with its shadow, in the middle of a float RGBA canvas."""
    r = np.random.default_rng(seed)
    W, H = size
    j = lambda s: r.uniform(-s, s)
    slant = r.choice([-1, 1]) * r.uniform(5, 13)
    p = np.array([(W / 2 - w / 2 + j(16), H / 2 - h / 2 + slant + j(5)), (W / 2 + w / 2 + j(16), H / 2 - h / 2 - slant + j(5)),
                  (W / 2 + w / 2 + j(16), H / 2 + h / 2 - slant * .4 + j(5)), (W / 2 - w / 2 + j(16), H / 2 + h / 2 + slant * .4 + j(5))])
    m = np.zeros((H * 4, W * 4), np.uint8)
    cv2.fillPoly(m, [np.round(p * 4).astype(np.int32)], 255)
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    dark = cv2.GaussianBlur(np.roll(m, (9, 4), (0, 1)), (0, 0), 7) * .55
    brush = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=26, sigmaY=1.1)
    brush = brush / brush.std() * .008
    a = m + dark * (1 - m)
    rgb = (np.array(colour, np.float32) + brush[..., None]) * (m / np.maximum(a, 1e-4))[..., None]
    return np.dstack([np.clip(rgb, 0, 1), a]).astype(np.float32)
