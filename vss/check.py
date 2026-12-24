"""Look at the finished file, not at the plan. Finds what a viewer would notice: black or frozen pictures, a wall that lost its paint,
silence, a mumbled pace, too many whooshes, wrong loudness. Then it lays the whole video out on one page to look at."""
import numpy as np

from .sound import drowned, loudness
from .video import frames_of, sheet


def _cells(im):
    import cv2
    return cv2.resize(im, (9, 16), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def check(project, mp4):
    notes, good = [], []
    prev, prev_dark, still, small, keep = None, None, 0, [], []
    cuts = {round(c * project.fps) for c in project.cuts}
    n = 0
    for i, im in enumerate(frames_of(mp4, 180)):
        n, t = i + 1, i / project.fps
        c = _cells(im)
        dark = c.max(2) < .035
        if im.mean() < 4:
            notes.append(f"{t:.2f}s: the picture is black")
        if prev is not None:
            move = float(np.abs(im.astype(np.int16) - prev).mean())
            still = still + 1 if move < .12 else 0
            if still == round(.5 * project.fps):
                notes.append(f"{t - .5:.2f}s: nothing moves for half a second")
            near_cut = any(abs(i - k) <= 1 for k in cuts)
            if not near_cut and dark.mean() - prev_dark.mean() > .12:
                notes.append(f"{t:.2f}s: a large part of the picture suddenly turned black (a lost material? render that shot again)")
        prev, prev_dark = im.astype(np.int16), dark
        small.append(im.copy())
    if n != project.total:
        notes.append(f"the video has {n} pictures, the plan says {project.total}")
    lufs, peak = loudness(mp4)
    if lufs < -60:
        notes.append("there is no sound")
    elif not -15.5 <= lufs <= -12.5:
        notes.append(f"loudness is {lufs:.1f} LUFS, it should be near -14")
    else:
        good.append(f"loudness {lufs:.1f} LUFS, peak {peak:.1f} dB")
    if peak > -.1:
        notes.append(f"the sound peaks at {peak:+.1f} dB and can crackle on a phone, it should stay under 0")
    words = project.words
    if words:
        gaps = [(a["e"], b["s"] - a["e"]) for a, b in zip(words, words[1:]) if b["s"] - a["e"] > .35]
        notes += [f"{t:.2f}s: the voice stops for {g:.2f}s, viewers leave in gaps like this" for t, g in gaps]
        pace = len(words) / max(.1, words[-1]["e"] - words[0]["s"]) * 60
        ok = 190 <= pace <= 240
        (good if ok else notes).append(f"the voice runs at {pace:.0f} words a minute" + ("" if ok else ', aim for 200 to 230. Take "speed" out of project.json and record again: it finds the pace by itself'))
    cues = project.read("sounds.json", {}).get("cues", [])
    air = sum(c["sound"].startswith(("whoosh", "swish")) for c in cues)
    if air > max(1, round(project.seconds / 20)):
        notes.append(f"{air} whooshes in {project.seconds:.0f}s is too many, use at most {max(1, round(project.seconds / 20))}")
    over = drowned(project)
    notes += [f"{t:.2f}s: the {what} is {d:.0f} dB louder than the voice there. Turn it down by {d + 4:.0f}, or put it between two words" for t, what, d in over]
    if words and cues and not over:
        good.append("no effect is louder than the voice")
    step = max(1, n // 30)
    page = sheet(small[::step], [f"{i / project.fps:.1f}" for i in range(0, n, step)], project.out / "sheet.jpg", 8, 180)
    return notes, good, page
