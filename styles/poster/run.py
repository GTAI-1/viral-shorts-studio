"""Films paper on the graphics card. A scene has shot(t) -> dict(pile, cam, lamps), and if it likes top(t) for words that lie on the picture."""
import sys
from pathlib import Path

from vss.project import shared
from vss.workers import ask, share

LIB = Path(__file__).resolve().parent / "lib"


def _load(folder, libs):
    import importlib.util
    sys.path[:0] = [folder, *libs, str(LIB)]
    import film
    spec = importlib.util.spec_from_file_location("scene", Path(folder) / "scene.py")
    scene = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scene)
    return film, scene


def work(job):
    folder, frames, out, width, fast, fps, cuts, libs = job
    import cv2
    film, scene = _load(folder, libs)
    stage = film.Set(width, 30 if fast else 72)
    for f in frames:
        t, open_for = f / fps + .001, .5 / fps
        if any(t < c <= t + open_for for c in cuts):
            open_for = 0                                                       # never blur across a cut
        pic = film.develop(stage.draw(scene.shot, t, open_for, still=not open_for), t, **getattr(scene, "LOOK", {}))          # LOOK = dict(glow=..., grain=..., dark=...)
        if hasattr(scene, "top"):
            pic = scene.top(stage, pic, t)
        cv2.imwrite(f"{out}/{f:05d}.png", pic, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return len(frames)


def draw(project, frames, out_dir, width, fast):
    jobs = [(str(project.dir), frames[i:i + 12], str(out_dir), width, fast, project.fps, project.between, shared(project.style, "lib")) for i in range(0, len(frames), 12)]
    share("poster", jobs, len(frames), small=len(frames) < 12)


def _boxes(film, d):
    """Where every painted picture is on the screen: (which one, left, top, right, bottom), 0 to 1."""
    import numpy as np
    v, i = d["pile"].pack()
    q = np.c_[v[:, :3], np.ones(len(v))] @ film.lens(d["cam"], 1080, 1920).T
    out = []
    for pic, start, n, *_ in d["pile"].items:
        c = q[np.unique(i.ravel()[start:start + n])]
        if pic is not None and (c[:, 3] > 60).all():
            x, y = c[:, 0] / c[:, 3] / 2 + .5, .5 - c[:, 1] / c[:, 3] / 2
            out.append((id(pic), *np.clip((x.min(), y.min(), x.max(), y.max()), 0, 1)))
    return out


def _swapped(a, b):
    """A picture that goes while another one comes in the same place: both would be seen in one picture."""
    gone, new = [r for r in a if r[0] not in {k[0] for k in b}], [r for r in b if r[0] not in {k[0] for k in a}]
    for _, l, t, r, u in gone:
        for _, l2, t2, r2, u2 in new:
            both = max(0, min(r, r2) - max(l, l2)) * max(0, min(u, u2) - max(t, t2))
            if both > .01 and both > .5 * max((r - l) * (u - t), (r2 - l2) * (u2 - t2)):
                return (l + r) / 2, (t + u) / 2
    return None


def _jumped(film, shot, t, end, W=1080, H=1920, k=8):
    """Something that stands in two places in one picture: a pose, an arm or the camera that snaps while the shutter is open."""
    import numpy as np

    def places(t):
        d, seen = shot(t), {}
        v, i = d["pile"].pack()
        q, i = np.c_[v[:, :3], np.ones(len(v))] @ film.lens(d["cam"], W, H).T, i.ravel()
        for pic, start, n, *_ in d["pile"].items:
            m = np.unique(i[start:start + n])
            seen.setdefault((id(pic) if pic is not None else 0, len(m)), []).append((q[m], float(v[m, 11].max())))
        return seen
    now, worst = [places(t + (end - t) * j / k) for j in range(k + 1)], (0, ())
    for key, first in now[0].items():
        rows = [p.get(key, ()) for p in now]
        if any(len(r) != len(first) for r in rows):                            # one more or one less of them: not the same things in the same order
            continue
        found, moved_up = [], 0
        for things in zip(*rows):
            c = np.stack([q for q, _ in things])
            if (c[..., 3] < 60).any() or min(a for _, a in things) < .3:
                continue
            x, y = (c[..., 0] / c[..., 3] / 2 + .5) * W, (.5 - c[..., 1] / c[..., 3] / 2) * H
            wide, high = np.ptp(np.clip(x, 0, W), axis=1).min(), np.ptp(np.clip(y, 0, H), axis=1).min()
            if wide * high < (.02 if key[0] else .008) * W * H:                 # too small to notice
                continue
            on = ((x > -99) & (x < W + 99) & (y > -99) & (y < H + 99))
            on = on[1:] | on[:-1]                                              # only what anybody can see
            far = np.where(on, np.hypot(np.diff(x, axis=0), np.diff(y, axis=0)), 0).max(1)
            big, usual = far.max(), np.sort(far)[-3]
            if big > 26 and big > 5 * usual + 6:
                j = int(far.argmax())
                near = min(np.hypot(*((r[0][:, :2] / r[0][:, 3:] - c[j + 1, :, :2] / c[j + 1, :, 3:]) * (W / 2, H / 2)).T)[on[j]].max() for r in rows[j])
                moved_up += near < .7 * big                                    # one of its twins stood there: they only moved up in the list, like the tiles of a floor
                found.append((big, (float(np.clip(x[j], 0, W).mean() / W), float(np.clip(y[j], 0, H).mean() / H))))
        if found and not moved_up:
            worst = max(worst, max(found))
    return worst[1]                                                            # across, down. Empty: all is well


def examine(job):
    """-> [(second, what is wrong, across, down)] for these pictures."""
    folder, frames, fps, cuts, libs, step = job
    import cv2
    import numpy as np
    film, scene = _load(folder, libs)
    stage, out = film.Set(270, 8), []
    stage.empty = 0., 60., 0., 0.                                              # where nothing stands it shines bright green

    def backwards(t):
        d = scene.shot(t)
        d["pile"].items.reverse()
        return d

    def spot(mask, least):
        """The middle of the biggest patch, if there is enough of it for anybody to see."""
        if mask.mean() < least:
            return None
        n, _, st, mid = cv2.connectedComponentsWithStats(cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3))))
        k = 1 + int(st[1:, 4].argmax())
        return mid[k][0] / mask.shape[1], mid[k][1] / mask.shape[0]

    for f in frames:
        t, end = f / fps + .001, (f + .5) / fps + .001                          # exactly as long as the shutter is open
        cut = any(t < c <= end for c in cuts)
        if not cut:
            both = _swapped(_boxes(film, scene.shot(t)), _boxes(film, scene.shot(end)))
            if both:
                out.append((f / fps, "swap", *both))
            jump = _jumped(film, scene.shot, t, end)
            if jump:
                out.append((f / fps, "jump", *jump))
        if f % step:
            continue
        a, b = stage.draw(scene.shot, t, still=True), stage.draw(backwards, t, still=True)
        hole = spot((a if cut else stage.draw(scene.shot, t, end - t - .002))[..., 1] > 30, .006)            # with the shutter open: a blur hides a lot
        if hole:
            out.append((f / fps, "hole", *hole))
        same = spot(np.abs(np.clip(a, 0, 1) ** .45 - np.clip(b, 0, 1) ** .45).max(2) > .12, .001)
        if same:
            out.append((f / fps, "depth", *same))
    return out


WRONG = {"depth": "two cards stand at the same depth and will flicker. Give one of them another z",
         "hole": "nothing is painted there, the set is too small for this camera",
         "jump": "something snaps to another place while the shutter is open, so it shows twice. Let it land on a picture: on(t)",
         "swap": "one picture replaces another while the shutter is open, so both show. Decide it with frame(t)"}


def audit(project):
    """Every pose change, and every fifth picture drawn tiny, twice: the second time in the opposite order."""
    jobs = [(str(project.dir), list(range(i, min(i + 60, project.total))), project.fps, project.between, shared(project.style, "lib"), 5) for i in range(0, project.total, 60)]
    found = sorted(ask("poster", jobs))
    notes, good = [], []
    for kind, what in WRONG.items():
        rows, last = [r for r in found if r[1] == kind], -9.
        for t, _, x, y in rows:
            if t - last > .7:                                                  # once for each stretch of time
                notes.append(f"{t:.2f}s, {x:.0%} from the left, {y:.0%} from the top: {what}")
            last = t
        if not rows:
            good.append({"depth": "no two cards at the same depth", "hole": "the set fills every picture", "swap": "no two poses in one picture", "jump": "nothing stands in two places in one picture"}[kind])
    return notes, good
