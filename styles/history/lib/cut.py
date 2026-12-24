"""From painted sheets to people and things a scene can use.

    ./vss.sh cut <video> [name ...]

Reads videos/<video>/sheets/ and writes art/, like the movie poster look (a thing on plain green is cut out, a place fills its sheet), and does more:

- Several things on one sheet: the name of the file lists them with a + in between, row by row from left to right: guard-1+guard-2+guard-3.jpg
- The two dot eyes of a simple person are found, painted over and written down in art/faces.json. The scene draws its own, so they look around and blink.
- A famous person has a painted face. Where the head sits on the body is measured, and where an open mouth is, so that it can move with the voice.
- The drops around a painted splash become pictures of their own, splash-bit-1, splash-bit-2 ..., so that drops() in lib/action.py can throw them.
- A map is written down, not painted: sheets/map.json becomes art/map.jpg. See lib/atlas.py.

art/check.jpg shows everything on pink, with what was found drawn on top: blue eyes, a blue line under the head, a blue box around the mouth. Look at it.

What is wrong there is put right in art/faces.json, in pixels of the cut-out picture, from its left and top edge:
    "eyes": [[x, y, how big], [x, y, how big]]     "neck": how far down the head sits on the body     "head": [x, y], its middle     "looks": -1 left, 0 at us, 1 right
    "mouth": [under the upper teeth, end of the lower lip, end of the chin, where nothing moves any more, 70 left of the mouth, 10 before its right end]
             the first four are heights from top to bottom; the fourth is usually the chin + 1.7 times how high the mouth is
    "beard": true, a beard goes up with the lip.
    "lips": 8, a simple person with a beard: how far below his eyes the drawn mouth belongs, in eye radii (without it the scene looks for the bare
             spot under the moustache by itself). Cutting that sheet again measures everything anew."""
import importlib.util
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

BASE = Path(__file__).resolve().parents[2] / "poster/lib"
sys.path += [str(Path(__file__).resolve().parent), str(BASE), str(BASE.parents[2])]
from atlas import paint  # noqa: E402
from cards import cut_out  # noqa: E402

spec = importlib.util.spec_from_file_location("poster_cut", BASE / "cut.py")
poster = importlib.util.module_from_spec(spec)
spec.loader.exec_module(poster)
BLUE = (255, 120, 0)


def split(im, names):
    """One sheet with several things on it -> {name: a sheet with only this one}."""
    b, g, r = (im[..., i].astype(int) for i in range(3))
    solid = (~((g > 150) & (g - np.maximum(r, b) > 70))).astype(np.uint8)
    solid[:6], solid[-6:], solid[:, :6], solid[:, -6:] = 0, 0, 0, 0
    small = cv2.resize(solid, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(small, np.ones((13, 13))))      # loose drops stay with their splash
    big = sorted(range(1, n), key=lambda i: -st[i, 4])[:len(names)]
    if len(big) < len(names):
        raise SystemExit(f"{'+'.join(names)}: only {len(big)} things on this sheet, its name lists {len(names)}. Do two of them touch?")
    rows, high = [], np.median([st[i, 3] for i in big])
    for i in sorted(big, key=lambda i: mid[i][1]):                             # which row does it lie in
        if rows and mid[i][1] - np.mean([mid[j][1] for j in rows[-1]]) < .42 * high:
            rows[-1].append(i)
        else:
            rows.append([i])
    out = {}
    for name, i in zip(names, [i for row in rows for i in sorted(row, key=lambda i: mid[i][0])]):
        keep = cv2.resize((lab == i).astype(np.uint8), im.shape[1::-1], interpolation=cv2.INTER_NEAREST)
        out[name] = np.where(keep[..., None] > 0, im, np.uint8((0, 255, 0)))
    return out


def clean(o, src):
    """The last green shine on the very edge goes, and green paint further in (a uniform, a hat, a tree) comes back exactly as it was painted."""
    key = cv2.morphologyEx(((src[..., 1] > 170) & (src[..., 1].astype(int) - src[..., [0, 2]].max(2) > 60)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
    whole = np.zeros(key.shape, np.uint8)
    cv2.drawContours(whole, cv2.findContours((o[..., 3] > 90).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, 1, -1)
    whole[key > 0] = 0
    deep = cv2.distanceTransform(whole, cv2.DIST_L2, 5) > 7
    o[deep] = np.dstack([src, np.full(key.shape, 255, np.uint8)])[deep]
    a = (o[..., 3] > 250).astype(np.uint8)
    rim = (cv2.erode(a, np.ones((9, 9))) == 0) & (o[..., 3] > 0)
    c = o[..., :3].astype(int)
    top = np.maximum(c[..., 0], c[..., 2])
    hit = rim & (c[..., 1] > top)
    o[..., 1][hit] = top[hit]
    # hair has no outline: its last strands lie half on the green. They get the colour of the hair they grow out of
    d = cv2.distanceTransform((o[..., 3] > 90).astype(np.uint8), cv2.DIST_L2, 5)
    far, c = (d > 12).astype(np.float32), o[..., :3].astype(np.float32)
    w = cv2.GaussianBlur(far, (0, 0), 26)
    red, grn = (cv2.GaussianBlur(c[..., i] * far, (0, 0), 26) / np.maximum(w, 1e-4) for i in (2, 1))
    most = c[..., 2] * (grn / np.maximum(red, 1) + .03)
    hit = (d <= 12) & (o[..., 3] > 0) & (w > 1e-3) & (red > 1.12 * grn) & (c[..., 1] > most)
    o[..., 1][hit] = most[hit]
    # and where the green shines through between two curls, it goes as well
    c = o[..., :3].astype(int)
    top = c[..., [0, 2]].max(2)
    n, lab, st, _ = cv2.connectedComponentsWithStats(((c[..., 1] > 1.7 * top + 8) & (c[..., 1] > 45) & (o[..., 3] > 0)).astype(np.uint8), connectivity=8)
    cloth = cv2.blur((c[..., 1] > 1.2 * top).astype(np.float32), (41, 41)) > .45                     # but never the weave of a green coat
    spot = np.r_[False, st[1:, 4] < 3e-4 * d.size][lab] & ~cloth
    o[..., 1][spot] = top[spot]
    return o


def _face(o):
    """The biggest area of one flat warm colour in the upper part: the skin. -> its colour, its mask"""
    a, c = o[..., 3] > 200, o[..., :3].astype(int)
    top, foot = np.where(a.any(1))[0][[0, -1]]
    k = np.zeros_like(a)
    k[top:int(top + .72 * (foot - top))] = True
    k &= a & (c[..., 2] >= c[..., 1]) & (c[..., 2] - c[..., 0] > 8) & (c[..., 2] > 60)
    q = c[k] // 10
    if len(q) < 400:
        return None, None
    n = np.bincount(q[:, 0] * 676 + q[:, 1] * 26 + q[:, 2])
    b = int(n.argmax())
    skin = np.array((b // 676, b // 26 % 26, b % 26)) * 10 + 5
    m = (a & (np.abs(c - skin).max(2) < 24)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5))))
    return skin, lab == 1 + int(st[1:, 4].argmax()) if n > 1 else None


def eyes(o):
    """The two dot eyes: round, black, the same size, side by side on the flat skin of a ball head. -> [(x, y, r), (x, y, r)] and the picture without them. Or [] and the picture as it was."""
    a, g = o[..., 3], o[..., :3].astype(int)
    dark = ((g.max(2) < 70) & (a > 200)).astype(np.uint8)
    n, lab, st, mid = cv2.connectedComponentsWithStats(dark)
    hit = []
    for i in range(1, n):
        x, y, w, h, s = st[i]
        if w < .010 * o.shape[1] or w > .10 * o.shape[1] or not .78 < w / h < 1.28 or s < .66 * w * h:
            continue
        x0, y0, x1, y1 = max(x - w, 0), max(y - h, 0), min(x + 2 * w, o.shape[1]), min(y + 2 * h, o.shape[0])
        k = g[y0:y1, x0:x1][(cv2.dilate(dark[y0:y1, x0:x1], np.ones((5, 5))) == 0) & (a[y0:y1, x0:x1] > 250)]
        if len(k) < w * h:
            continue
        skin = np.median(k, 0)
        if skin[2] > 85 and skin[2] >= skin[0] and (np.abs(k - skin).max(1) < 26).mean() > .62:            # mostly one flat colour around it
            hit.append((*map(float, mid[i]), (w + h) / 4, skin))
    for p, q in sorted(((p, q) for i, p in enumerate(hit) for q in hit[i + 1:]), key=lambda p: -p[0][2] - p[1][2]):
        if abs(p[1] - q[1]) > 1.2 * p[2] or not .7 < p[2] / q[2] < 1.4 or not 3 < abs(p[0] - q[0]) / (p[2] + q[2]) < 9 or np.abs(p[3] - q[3]).max() > 14:
            continue
        m = ((np.abs(g - p[3]).max(2) < 26) & (a > 200)).astype(np.uint8)      # is it really a head: one big patch of that skin around both of them
        _, lab, st, _ = cv2.connectedComponentsWithStats(m)
        k = lab[max(int(p[1] - 2 * p[2]), 0), int(p[0])]
        if not k or st[k, 2] < .28 * o.shape[1] or st[k, 2] < 2.2 * abs(p[0] - q[0]):
            continue
        o = o.copy()
        for x, y, r, skin in (p, q):
            cv2.circle(o, (round(x), round(y)), int(r * 1.35) + 2, (*map(float, skin), 255), -1, cv2.LINE_AA)
        return sorted(e[:3] for e in (p, q)), o
    return [], o


def mouth(o):
    """An open painted mouth. -> [under the upper teeth, lower lip, chin, where the pull ends, left, right] in pixels, and whether he has a beard. Or None"""
    skin, face = _face(o)
    if face is None:
        return None
    y, x = np.where(face)
    whole = np.zeros(face.shape, np.uint8)
    cv2.drawContours(whole, cv2.findContours(face.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, 1, -1)
    b, g, r = (o[..., i].astype(int) for i in range(3))
    red = (whole > 0) & (r > 38) & (r < 165) & (g < 66) & (b < 76) & (r > 1.55 * np.maximum(g, b))                        # inside it is dark red,
    k = max(round(.013 * o.shape[1]), 5)
    black = cv2.morphologyEx(((whole > 0) & (o[..., :3].max(2) < 62)).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))      # or black, and thicker than any line
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx((red | (black > 0)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9))))
    hole = (whole > 0) & ~cv2.dilate(face.astype(np.uint8), np.ones((3, 3))).astype(bool)                                  # teeth, tongue and lips belong to it
    _, lab2, st2, _ = cv2.connectedComponentsWithStats(hole.astype(np.uint8))
    bite = (o[..., :3].min(2) > 185) | ((r > 105) & (r > 1.35 * np.maximum(g, b)))                                         # teeth or a tongue: without them it is a nostril or a moustache
    for i in sorted(range(1, n), key=lambda i: -st[i, 4]):
        if st[i, 1] < y.min() + .55 * np.ptp(y) or st[i, 4] < .004 * face.sum():
            continue
        who = np.bincount(lab2[lab == i])
        who[0] = 0
        w = int(who.argmax())
        if who[w] and (bite & (lab2 == w)).sum() > .06 * st2[w, 4]:
            break
    else:
        return None
    x0, y0, wide, h = st2[w, :4]
    middle = range(int(st[i, 0] + .3 * st[i, 2]), int(st[i, 0] + .7 * st[i, 2]))
    teeth = float(np.median([np.where(lab[:, q] == i)[0].min() for q in middle if (lab[:, q] == i).any()]))
    lip, chin = float(y0 + h - 4), float(y.max())
    side, far = 1 if x0 + wide / 2 > x.mean() else -1, []                      # is there hair between his cheek and the air, on the side he looks to?
    for v in range(int(teeth - .02 * o.shape[0]), int(teeth), 4):
        row = np.where(face[v])[0]
        if len(row):
            e = row.max() if side > 0 else row.min()
            q = o[v, np.arange(e + side, np.clip(e + side * round(.12 * o.shape[1]), 0, o.shape[1] - 1), side)].astype(int)
            air = np.where(q[:, 3] < 200)[0]
            q = q[:air[0]] if len(air) else q
            far.append(((np.abs(q[:, :3] - skin).max(1) > 40) | (q[:, 2] - q[:, 0] < .5 * (skin[2] - skin[0]))).sum() / o.shape[1])
    chin = max(chin, lip + .3 * h)
    return [teeth, lip, chin, chin + 1.7 * (lip - teeth), float(x0 - 70), float(x0 + wide - 10)], bool(far and np.median(far) > .02)


def neck(o, sheet):
    """Where a famous person's head sits on the body: under the chin, and never higher than on the plain body it was painted on. sheet: (width, height) -> how far down, and the middle of the face"""
    foot, (_, face) = np.where((o[..., 3] > 60).any(1))[0][-1], _face(o)
    plain = foot - (.374 if sheet[1] > sheet[0] else .402) * sheet[1]
    return [float(max(plain, np.where(face)[0].max() if face is not None else 0)), *(float(q.mean()) for q in np.where(face)[::-1])] if face is not None else [float(plain), o.shape[1] / 2, plain / 2]


def loose(o, name, art):
    """Round drops that lie around a splash -> each its own picture. -> how many"""
    for f in art.glob(f"{name}-bit-*.*"):
        f.unlink()
    n, lab, st, _ = cv2.connectedComponentsWithStats((o[..., 3] > 90).astype(np.uint8))
    k = 0
    for i in sorted(range(1, n), key=lambda i: -st[i, 4])[1:]:
        x, y, w, h, s = st[i]
        x0, y0 = max(x - 2, 0), max(y - 2, 0)
        l = (lab[y0:y + h + 2, x0:x + w + 2] == i).astype(np.uint8)
        hull = cv2.contourArea(cv2.convexHull(cv2.findContours(l, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0][0]))
        if s < .0002 * o.shape[0] * o.shape[1] or s < 160 or s < .80 * hull or k == 24:
            continue
        q = o[y0:y + h + 2, x0:x + w + 2].copy()
        q[..., 3] *= cv2.dilate(l, np.ones((5, 5)))
        k += 1
        cv2.imwrite(str(art / f"{name}-bit-{k}.png"), q)
    return k


def one(f, art):
    """One sheet -> [(name, box, what was found, a note)]"""
    if f.suffix == ".json":
        im, size = paint(json.loads(f.read_text(encoding="utf-8")))
        cv2.imwrite(str(art / f"{f.stem}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
        (art / f"{f.stem}.json").write_text(json.dumps({k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if k in ("west", "east", "south", "north")}), encoding="utf-8")
        return [(f.stem, None, None, f"map, {size[0]} x {size[1]}")]
    im, names = cv2.imread(str(f)), f.stem.split("+")
    if not poster.green(im):
        o = poster.trim(im)
        cv2.imwrite(str(art / f"{f.stem}.jpg"), o, [cv2.IMWRITE_JPEG_QUALITY, 95])
        return [(f.stem, None, None, f"place, {o.shape[1]} x {o.shape[0]}")]
    out = []
    for name, q in (split(im, names) if len(names) > 1 else {f.stem: im}).items():
        o, (x, y) = cut_out(q)
        o = clean(o, q[y:y + o.shape[0], x:x + o.shape[1]])
        two, o = eyes(o)
        found, note = None, "cut out"
        if two:
            (x0, y0, r), (x1, _, _) = two
            d, row = x1 - x0, np.where(o[int(y0), :, 3] > 60)[0]
            side = np.clip(round(((x0 + x1) / 2 - (row[0] + row[-1]) / 2) / (.75 * d)), -1, 1)                   # the eyes sit on the side the person looks to
            found = dict(eyes=two, head=[(x0 + x1) / 2 - .89 * d * float(side), y0 - .40 * d], neck=y0 + 1.5 * d, looks=int(side))
            note += f", simple person, looks {('left', 'straight at us', 'right')[int(side) + 1]}"
        elif len(names) == 1 and o.shape[0] > 1.25 * o.shape[1]:
            q, hem, m = neck(o, im.shape[1::-1]), np.where((o[int(.93 * o.shape[0]):, :, 3] > 60).any(0))[0], mouth(o)
            side = q[1] - (hem[0] + hem[-1]) / 2                               # the face sits on the side he looks to
            found = dict(neck=q[0], head=q[1:], looks=int(np.sign(side)) if abs(side) > .015 * o.shape[1] else 0)
            note += f", a thing, or a person with a painted face who looks {('left', 'straight at us', 'right')[found['looks'] + 1]}"
            if m:
                found["mouth"], note = m[0], note + ", with an open mouth" + (" and a beard" if m[1] else "")
                if m[1]:
                    found["beard"] = True
            else:
                note += ", mouth shut"
        if not two:
            k = loose(o, name, art)
            note += f", and {k} drops" if k else ""
        at_rim = [side for side, line in (("left", im[:, 2]), ("top", im[2]), ("right", im[:, -3]), ("bottom", im[-3])) if (line[:, 1].astype(int) - np.maximum(line[:, 0], line[:, 2]) < 40).mean() > .02]
        cv2.imwrite(str(art / f"{name}.png"), o, [cv2.IMWRITE_PNG_COMPRESSION, 3])
        out.append((name, (x, y, im.shape[1], im.shape[0]), found, note + (f", runs out of its sheet: {', '.join(at_rim)}" if at_rim else "")))
    return out


def page(art, faces, names, out, high=620, wide=2200):
    """All cut-outs on pink, with what was found."""
    rows, row, used = [], [], 0
    for n in names:
        o = cv2.imread(str(art / f"{n}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
        a, q, w = o[..., 3:] / 255, faces.get(n) or {}, max(round(o.shape[0] / 160), 1)
        o = (o[..., :3] * a + poster.PINK * (1 - a)).astype(np.uint8)
        for x, y, r in q.get("eyes", ()):
            cv2.circle(o, (round(x), round(y)), round(r), BLUE, -1, cv2.LINE_AA)
        if "neck" in q:
            cv2.line(o, (0, round(q["neck"])), (o.shape[1] // 6, round(q["neck"])), BLUE, w)
        if "mouth" in q:
            m = [round(v) for v in q["mouth"]]
            cv2.rectangle(o, (m[4] + 70, m[0]), (m[5] + 10, m[1]), BLUE, w)
        k = min(high / o.shape[0], 760 / o.shape[1])
        o = cv2.resize(o, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        o = np.pad(o, ((0, high - o.shape[0]), (0, max(230 - o.shape[1], 12)), (0, 0)))
        cv2.putText(o, n, (8, high - 12), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 2, cv2.LINE_AA)
        if used + o.shape[1] > wide + 12:
            rows.append(np.pad(np.hstack(row), ((0, 8), (0, wide + 12 - used), (0, 0))))
            row, used = [], 0
        row.append(o)
        used += o.shape[1]
    if row:
        rows.append(np.pad(np.hstack(row), ((0, 8), (0, wide + 12 - used), (0, 0))))
        cv2.imwrite(str(out), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])


def main(folder, only=()):
    folder, only = Path(folder), set(only)
    art = folder / "art"
    art.mkdir(exist_ok=True)
    files = sorted(f for f in (folder / "sheets").glob("*.*") if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".json") and (not only or only & {f.stem, *f.stem.split("+")}))
    if not files:
        raise SystemExit(f"No pictures in {folder / 'sheets'}. Put the painted sheets there, named as the scene calls them. Several things on one sheet: a+b+c.jpg")
    boxes, faces = (json.loads((art / f).read_text(encoding="utf-8")) if (art / f).exists() else {} for f in ("boxes.json", "faces.json"))
    done = []
    with ThreadPoolExecutor(4) as pool:
        for rows in pool.map(lambda f: one(f, art), files):
            for name, box, found, note in rows:
                print(f"  {name}: {note}")
                if box:
                    boxes[name], done = box, [*done, name]
                    faces.pop(name, None)
                    if found:
                        faces[name] = found
    tidy = lambda v: round(v, 1) if isinstance(v, float) else {k: tidy(q) for k, q in v.items()} if isinstance(v, dict) else [tidy(q) for q in v] if isinstance(v, (list, tuple)) else v
    for f, what in (("boxes.json", boxes), ("faces.json", faces)):
        (art / f).write_text("{\n" + ",\n".join(f' {json.dumps(k)}: {json.dumps(tidy(v))}' for k, v in what.items()) + "\n}\n", encoding="utf-8")
    page(art, faces, done, art / "check.jpg")
    print(f"\nLook at {art / 'check.jpg'}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
