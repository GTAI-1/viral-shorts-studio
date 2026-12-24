"""Ideas for a new art style, and one page that shows them side by side.

studies/<study>/ideas/<idea>/
  idea.json     title, sentence, what it takes from which channel, what is new, which second to show
  scene.py      a small test scene: one hero, one place, one light. Drawn as the picture on the page
  picture.png   or a picture made another way. It is used instead of the scene"""
import json
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .env import CMD, FONT, STYLES
from .project import Project, chain, maker, runner, styles
from .study import STUDIES


def new_idea(study, name, base):
    if base not in styles():
        raise SystemExit(f'There is no look called "{base}". You have: {", ".join(styles())}')
    base = maker(base)
    dst = STUDIES / study / "ideas" / name
    if dst.exists():
        raise SystemExit(f"{dst} already exists. Pick another name.")
    start = next((STYLES / s / "starter" for s in chain(base) if (STYLES / s / "starter").exists()), None)
    if start:
        shutil.copytree(start, dst, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        dst.mkdir(parents=True)
    f = STUDIES / study / "study.json"
    channels = [c for c in json.loads(f.read_text(encoding="utf-8"))["channels"] if c != "files"] if f.exists() else []
    (dst / "project.json").write_text(json.dumps(dict(style=base, fps=30, seconds=3, captions=False), indent=1), encoding="utf-8")
    (dst / "idea.json").write_text(json.dumps(dict(title="", sentence="", takes={c: "" for c in channels}, new="", at=1.0), indent=1, ensure_ascii=False), encoding="utf-8")
    return dst, bool(start)


def _wrap(d, text, font, width):
    lines, cur = [], ""
    for w in text.split():
        if cur and d.textlength(f"{cur} {w}", font=font) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur] if cur else lines


def _moving(root, study, dirs, page, x0, step, box):
    """The page again, with the pictures moving: three seconds of every idea, small and quick."""
    import cv2

    from .env import ffmpeg
    clips, n = [], 90
    for d in dirs:
        if list(d.glob("picture.*")):
            clips.append(None)                                      # a picture made another way stands still
            continue
        p = Project(str(d))
        tmp = p.out / "moving"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        n = min(n, p.total)
        runner(p.style).draw(p, list(range(n)), tmp, 540, True)
        clips.append(tmp)
    base = cv2.cvtColor(np.asarray(page.resize((page.width // 2 & ~1, page.height // 2 & ~1), Image.LANCZOS)), cv2.COLOR_RGB2BGR)
    x0, step, w, h = x0 // 2, step // 2, box[0] // 2, box[1] // 2
    out = root / "proposals.mp4"
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{base.shape[1]}x{base.shape[0]}", "-r", "30", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", str(out)]
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in [*range(n), *range(n - 2, 0, -1)] * 2:                 # there and back, so it loops without a jump
        for k, c in enumerate(clips):
            if c:
                base[x0:x0 + h, x0 + k * step:x0 + k * step + w] = cv2.resize(cv2.imread(str(c / f"{i:05d}.png")), (w, h), interpolation=cv2.INTER_AREA)
        pipe.stdin.write(base.tobytes())
    pipe.stdin.close()
    if pipe.wait():
        raise SystemExit("ffmpeg could not write the moving page.")
    for c in clips:
        if c:
            shutil.rmtree(c)
    return out


def _picture(d, idea):
    for f in sorted(d.glob("picture.*")):
        return Image.open(f).convert("RGB")
    p = Project(str(d))
    n = min(p.total - 1, round(float(idea.get("at", 1)) * p.fps))
    out = p.out / "stills"
    out.mkdir(exist_ok=True)
    (out / f"{n:05d}.png").unlink(missing_ok=True)
    runner(p.style).draw(p, [n], out, 1080, False)      # the finished light: glass and jelly look different in the quick one
    return Image.open(out / f"{n:05d}.png").convert("RGB")


def board(study, moving=False):
    """Draw every idea and put them on one page: the picture, the name, what comes from where and what is new."""
    root = STUDIES / study
    dirs = sorted(p.parent for p in (root / "ideas").glob("*/idea.json"))
    if not dirs:
        raise SystemExit(f"There are no ideas for {study} yet. Make one with: {CMD} idea {study} <name> --from <look>")
    f = lambda n: ImageFont.truetype(str(FONT), n)
    W, PIC, notes, cards, low = 720, 1138, [], [], 0
    for i, d in enumerate(dirs, 1):
        idea = json.loads((d / "idea.json").read_text(encoding="utf-8"))
        takes = {k: v for k, v in idea.get("takes", {}).items() if v}
        for k in ("title", "sentence", "new"):
            if not idea.get(k):
                notes.append(f'{d.name}: "{k}" in idea.json is empty')
        if len(idea.get("takes", {})) > 1 and len(takes) < 2:
            notes.append(f"{d.name} takes from one channel only, that is a copy and not a mix")
        im = Image.new("RGB", (W, PIC + 760), "#15131C")
        pic = _picture(d, idea)
        light = np.asarray(pic.convert("L").resize((90, 160))).mean() / 255
        if light < .22:
            notes.append(f"{d.name} is too dark to judge on a phone. Add light, then draw the page again")
        w, h = pic.size
        cut = min(w, h * 9 // 16)
        im.paste(pic.crop(((w - cut) // 2, 0, (w + cut) // 2, min(h, cut * 16 // 9))).resize((640, PIC), Image.LANCZOS), (40, 40))
        t, y = ImageDraw.Draw(im), PIC + 62
        for line in _wrap(t, f"{i}. {idea.get('title') or d.name}", f(50), 640)[:2]:
            t.text((40, y), line, font=f(50), fill="#FFC828")
            y += 58
        y += 6
        for line in _wrap(t, idea.get("sentence", ""), f(29), 640)[:4]:
            t.text((40, y), line, font=f(29), fill="#FFFFFF")
            y += 38
        y += 14
        for who, what in [*takes.items(), *([("New", idea["new"])] if idea.get("new") else [])]:
            for line in _wrap(t, f"{who}: {what}", f(26), 640)[:2]:
                t.text((40, y), line, font=f(26), fill="#7CF5B0" if who == "New" else "#B9B2D6")
                y += 35
        low = max(low, y)
        cards.append(np.asarray(im))
    page = root / "proposals.jpg"
    im = Image.fromarray(np.hstack(cards)[:low + 40])
    im.save(page, quality=90)
    if moving:
        page = _moving(root, study, dirs, im, 40, W, (640, PIC))
    return page, notes
