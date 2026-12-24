"""From painted sheets to pictures a scene can use.

    ./vss.sh cut <video> [name ...]

Reads videos/<video>/sheets/. A person or a thing painted on plain green (#00FF00) becomes art/<name>.png, cut out, and art/boxes.json remembers where it was
on its sheet. A place fills its sheet and becomes art/<name>.jpg without its paper margin. art/check.jpg shows every cut-out on pink: look at it, a
green or dark rim, a missing finger or a hole in a white shirt shows at once. The names of the sheets are the names in the scene."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cards import cut_out  # noqa: E402

PINK = np.array((140, 45, 220), np.float32)


def green(im):
    """Is this a thing on a green sheet?"""
    small = cv2.resize(im, (160, 160), interpolation=cv2.INTER_AREA).astype(int)
    b, g, r = small[..., 0], small[..., 1], small[..., 2]
    rim = np.ones((160, 160), bool)
    rim[8:-8, 8:-8] = False
    return ((g > 170) & (g - np.maximum(b, r) > 70))[rim].mean() > .45


def trim(im):
    """Cuts the light paper margin off a painted place, and a little more, because its edge is rough."""
    h, w = im.shape[:2]
    light = im.min(2) > 205
    x0, y0, x1, y1 = 0, 0, w, h
    while y0 < h * .1 and light[y0].mean() > .5:
        y0 += 1
    while y1 > h * .9 and light[y1 - 1].mean() > .5:
        y1 -= 1
    while x0 < w * .1 and light[:, x0].mean() > .5:
        x0 += 1
    while x1 > w * .9 and light[:, x1 - 1].mean() > .5:
        x1 -= 1
    m = round(.012 * min(h, w))
    return im[y0 + m:y1 - m, x0 + m:x1 - m]


def one(f, art):
    im = cv2.imread(str(f))
    if not green(im):
        o = trim(im)
        cv2.imwrite(str(art / f"{f.stem}.jpg"), o, [cv2.IMWRITE_JPEG_QUALITY, 95])
        return f.stem, None, f"place, {o.shape[1]} x {o.shape[0]}"
    o, (x, y) = cut_out(im)
    cv2.imwrite(str(art / f"{f.stem}.png"), o, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    at_rim = [side for side, line in (("left", im[:, 2]), ("top", im[2]), ("right", im[:, -3]), ("bottom", im[-3])) if (line[:, 1].astype(int) - np.maximum(line[:, 0], line[:, 2]) < 40).mean() > .02]
    return f.stem, (x, y, im.shape[1], im.shape[0]), "cut out" + (f", runs out of its sheet: {', '.join(at_rim)}" if at_rim else "")


def page(art, names, out, high=520, wide=2000):
    """All cut-outs on pink."""
    rows, row, used = [], [], 0
    for n in names:
        o = cv2.imread(str(art / f"{n}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
        o = cv2.resize(o, (max(round(o.shape[1] * high / o.shape[0]), 8), high), interpolation=cv2.INTER_AREA)[:, :wide]
        a = o[..., 3:] / 255
        o = (o[..., :3] * a + PINK * (1 - a)).astype(np.uint8)
        cv2.putText(o, n, (8, high - 12), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 2, cv2.LINE_AA)
        if used + o.shape[1] > wide:
            rows.append(np.pad(np.hstack(row), ((0, 0), (0, wide - used), (0, 0))))
            row, used = [], 0
        row.append(o)
        used += o.shape[1]
    if row:
        rows.append(np.pad(np.hstack(row), ((0, 0), (0, wide - used), (0, 0))))
    if rows:
        cv2.imwrite(str(out), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])


def main(folder, only=()):
    folder = Path(folder)
    art = folder / "art"
    art.mkdir(exist_ok=True)
    files = sorted(f for f in (folder / "sheets").glob("*.*") if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and (not only or f.stem in only))
    if not files:
        raise SystemExit(f"No pictures in {folder / 'sheets'}. Put the painted sheets there, named as the scene calls them.")
    known = art / "boxes.json"
    boxes = json.loads(known.read_text(encoding="utf-8")) if known.exists() else {}
    with ThreadPoolExecutor(4) as pool:
        for name, box, note in pool.map(lambda f: one(f, art), files):
            print(f"  {name}: {note}")
            if box:
                boxes[name] = box
    known.write_text(json.dumps(boxes, indent=1), encoding="utf-8")
    page(art, [f.stem for f in files if (art / f"{f.stem}.png").exists()], art / "check.jpg")
    print(f"\nLook at {art / 'check.jpg'}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
