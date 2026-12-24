"""Study a reference: a channel link, a video link or video files you have. Measures pace, camera, light, colours and lines,
and makes picture sheets, so an assistant can design a NEW look in the same spirit. Nothing from the reference goes into a look."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .env import CMD, FONT, ROOT, ffmpeg, have
from .video import sheet

STUDIES = ROOT / "studies"
HOW = f"Try {CMD} refresh once. If that does not help, save or record two or three of the videos yourself and give me the files."


def links_ready():
    return have("yt_dlp") or bool(shutil.which("yt-dlp"))


def refresh():
    """Sites change, and then yt-dlp needs its newest version. Only ever touches the studio's own copy."""
    uv = ROOT / ".tools" / "uv" / ("uv.exe" if os.name == "nt" else "uv")
    if not have("yt_dlp") or not uv.exists():
        raise SystemExit("yt-dlp was not installed by the studio. Run the installer, or update it the way you installed it.")
    return subprocess.run([str(uv), "pip", "install", "--python", sys.executable, "-U", "yt-dlp[default,deno]"]).returncode


def _ytdlp(*args):
    here = str(Path(sys.executable).parent)                      # the installer puts yt-dlp and its helper next to Python
    exe = [sys.executable, "-m", "yt_dlp"] if have("yt_dlp") else [shutil.which("yt-dlp")]
    if not exe[0]:
        raise SystemExit(f"Reading links needs the free program yt-dlp. Run the installer again to add it. Or: {HOW}")
    p = subprocess.run([*exe, "--no-warnings", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env=os.environ | {"PATH": here + os.pathsep + os.environ.get("PATH", "")})
    return p.stdout.strip().splitlines(), p.stderr.strip().splitlines()[-1:] or [""]


def _views(row):
    lines, _ = _ytdlp("--skip-download", "--print", "%(view_count)s", "--", row["url"])
    row["views"] = int(lines[0]) if lines and lines[0].isdigit() else 0


def shorts(link, newest=20):
    """The channel's newest Shorts, most watched first: what works now, not what worked years ago."""
    if link.startswith("@"):
        link = "https://www.youtube.com/" + link
    if re.search(r"youtube\.com/(@|channel/|c/|user/)", link) and not re.search(r"/(shorts|videos)/?$", link):
        link = link.rstrip("/") + "/shorts"
    lines, err = _ytdlp("--flat-playlist", "--playlist-end", str(newest), "--print", "%(id)s|%(view_count)s|%(url)s|%(title)s", "--", link)
    rows = [dict(id=i, views=int(v) if v.isdigit() else 0, url=u, title=t) for i, v, u, t in (x.split("|", 3) for x in lines if x.count("|") >= 3)]
    if not rows:
        raise SystemExit(f"That link gave no videos. {err[0]} {HOW}")
    if len(rows) > 1 and not any(r["views"] for r in rows):       # Shorts lists often leave the views out: ask one by one
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(_views, rows))
    return sorted(rows, key=lambda r: -r["views"])


def fetch(url, dest):
    """A small copy, only for measuring. It is deleted again after the study."""
    for f in ("bv*[height<=1280][ext=mp4]+ba[ext=m4a]/b[height<=1280]/b", "b[ext=mp4]/18/b"):      # the second one is plainer and refused less often
        _, err = _ytdlp("-f", f, "--merge-output-format", "mp4", "--ffmpeg-location", ffmpeg(), "-o", str(dest), "--", url)
        if dest.exists():
            return None
    return err[0]


def measure(path):
    """Numbers for one video, and the pictures for its sheets."""
    c = cv2.VideoCapture(str(path))
    fps = c.get(cv2.CAP_PROP_FPS) or 30
    small, prev, hist, i = [], None, None, 0
    moves, cuts, looks = [], [], []
    while True:
        ok, im = c.read()
        if not ok:
            break
        h, w = im.shape[:2]
        s = cv2.resize(im, (96, max(2, 96 * h // w)), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).astype(np.float32)
        hs = cv2.calcHist([s], [0, 1, 2], None, [6, 6, 6], [0, 256] * 3).ravel() / (s.shape[0] * s.shape[1])
        if prev is not None:
            d = float(np.abs(g - prev).mean())
            if d > 14 and .5 * np.abs(hs - hist).sum() > .38 and (not cuts or i / fps - cuts[-1] > .2):
                cuts.append(i / fps)
            else:
                moves.append(d)
        prev, hist = g, hs
        if i % max(1, round(fps / 4)) == 0:
            small.append((i / fps, cv2.resize(im, (540, 540 * h // w), interpolation=cv2.INTER_AREA)))
        i += 1
    if not small:
        raise SystemExit(f"{path} is not a video I can read.")
    secs = i / fps
    for _, im in small[::4]:
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
        thin = cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(int) - g      # dark lines on lighter paint
        soft = np.abs(cv2.Laplacian(cv2.GaussianBlur(g, (3, 3), 0), cv2.CV_32F))
        looks.append((float(((thin > 60) & (g < 70)).mean()), float((soft < 1.0).mean()), float(hsv[..., 1].mean() / 255), float(hsv[..., 2].mean() / 255)))
    px = np.concatenate([cv2.cvtColor(im, cv2.COLOR_BGR2LAB)[::12, ::12].reshape(-1, 3) for _, im in small[::4]]).astype(np.float32)
    cv2.setRNGSeed(1)
    _, lab, mid = cv2.kmeans(px, 6, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, .5), 3, cv2.KMEANS_PP_CENTERS)
    order = np.argsort(-np.bincount(lab.ravel(), minlength=6))
    rgb = cv2.cvtColor(mid[order].astype(np.uint8)[None], cv2.COLOR_LAB2RGB)[0]
    lines, plain, sat, bright = np.median(looks, 0)
    m = np.array(moves) if moves else np.zeros(1)
    return dict(seconds=round(secs, 1), fps=round(fps, 2), cuts_per_minute=round(len(cuts) / secs * 60, 1),
                longest_shot=round(float(np.diff([0, *cuts, secs]).max()), 1), movement=round(float(m.mean() * fps / 30), 2),
                still_share=round(float((m < .25).mean()), 2), dark_lines=round(float(lines), 4), plain_areas=round(float(plain), 3),
                saturation=round(float(sat), 2), brightness=round(float(bright), 2), colours=["#%02X%02X%02X" % tuple(x) for x in rgb]), small


def listen_to(path):
    """Words a minute and the first sentence, if Whisper is installed and there is a voice."""
    if not have("faster_whisper"):
        return {}
    from .words import listen
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "v.wav"
        subprocess.run([ffmpeg(), "-y", "-v", "error", "-i", str(path), "-ar", "16000", "-ac", "1", str(wav)], check=False)
        w = listen(wav) if wav.exists() else []
    w = [x for x in w if re.search(r"\w", x["w"]) and not re.search(r"[*\[\]()♪♫]", x["w"])]      # "*squeak*" and "(music)" are not words
    if len(w) < 8:
        return {}
    return dict(words_per_minute=round(len(w) / (w[-1]["e"] - w[0]["s"]) * 60), first_words=" ".join(x["w"] for x in w[:12]))


def first_guess(rows):
    """Measured on 21 Shorts: dark drawn lines cover 2 to 9 % of a drawn picture and under 2 % of a 3D one. Captions add a little.
    Which kind of drawing, round or square people, and real film are for eyes to decide."""
    lines = float(np.median([r["dark_lines"] for r in rows]))
    share = f"dark lines cover {lines * 100:.1f} % of the picture"
    if lines >= .025:
        return "ink, poster or history", f"{share}, so it looks drawn. A still drawing and a moving camera: ink. Cut-outs with shadows: poster. Simple people with big heads, maps: history"
    if lines > .018:
        return "not clear", f"{share}, which can be drawn or 3D. Look at the sheets"
    return "blocky or cartoon3d", f"{share}, so it looks 3D or filmed. Square toy people: blocky. Round people: cartoon3d. Real film: none of them"


def _name(source):
    """@channel for a channel, "links" for single videos, "files" for files."""
    if Path(source).expanduser().is_file():
        return "files"
    m = re.search(r"(@[\w.\-]+)", source)
    return m[1] if m and "watch" not in source else "links"


TRAITS = (("cuts_per_minute", "cuts most often", "{:.0f} cuts a minute"), ("movement", "moves most", "movement {:.1f}"), ("words_per_minute", "talks fastest", "{:.0f} words a minute"),
          ("saturation", "strongest colours", "colour {:.0%}"), ("dark_lines", "most drawn lines", "lines {:.1%}"), ("brightness", "brightest", "light {:.0%}"))


def _middle(rows):
    return {k: round(float(np.median([r[k] for r in rows if k in r])), 4) for k, *_ in TRAITS if any(k in r for r in rows)}


def compare(out, channels):
    """One strip per channel: its numbers, eight moments of its biggest video and its colours."""
    f = lambda n: ImageFont.truetype(str(FONT), n)
    W, H, strip = 1760, 372, []
    for label, c in channels.items():
        im = Image.new("RGB", (W, H + 100), "#15131C")
        d = ImageDraw.Draw(im)
        d.text((24, 16), label, font=f(40), fill="#FFC828")
        facts = "   ".join(t.format(c["middle"][k]) for k, _, t in TRAITS[:3] if k in c["middle"])
        d.text((24, 62), facts, font=f(23), fill="#FFFFFF")
        for j, h in enumerate(c["videos"][0]["colours"]):
            d.rectangle((W - 24 - 62 * (6 - j), 20, W - 32 - 62 * (5 - j), 78), fill=h)
        pics = c.pop("pics")
        for j, p in enumerate(pics[::max(1, len(pics) // 8)][:8]):
            p = p[:, :, ::-1]
            h = min(p.shape[0], p.shape[1] * 16 // 9)
            im.paste(Image.fromarray(np.ascontiguousarray(p[:h])).resize((209, 209 * h // p.shape[1])), (10 + 218 * j, 100))
        strip.append(np.asarray(im))
    cv2.imwrite(str(out / "compare.jpg"), np.vstack(strip)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    if len(channels) > 1:
        print("\nWho is strongest at what, to borrow one thing from each:")
        for k, what, t in TRAITS:
            best = max((c["middle"].get(k, -1), n) for n, c in channels.items())
            if best[0] >= 0:
                print(f"  {what:<18} {best[1]}  ({t.format(best[0])})")


def study(name, sources, count=3):
    """Measure one channel or several side by side. Several is how a new style is mixed."""
    out = STUDIES / name
    out.mkdir(parents=True, exist_ok=True)
    todo, spare = [], {}
    for s in sources:
        if Path(s).expanduser().is_file():
            todo.append((_name(s), dict(title=Path(s).stem, views=0, url=None), Path(s).expanduser()))
        elif re.match(r"@|https?://", s):
            print(_name(s))
            rows = shorts(s)
            spare[_name(s)] = rows[count:count + 3]               # when a video cannot be read, the next one takes its place
            for r in rows[:count]:
                print(f"  {r['views']:>12,} views  {r['title']}")
                todo.append((_name(s), r, None))
        else:
            raise SystemExit(f"{s} is neither a channel, a link nor a file. A channel starts with @.")
    with tempfile.TemporaryDirectory() as d:
        def one(job):
            n, (label, row, path) = job
            while path is None:
                path = Path(d) / f"{n}.mp4"
                if why := fetch(row["url"], path):
                    path = None
                    print(f"  could not read \"{row['title']}\": {why}")
                    if not spare[label]:
                        return None
                    row = spare[label].pop(0)
            return label, row, path, *measure(path)
        print(f"Measuring {len(todo)} video{'s' if len(todo) > 1 else ''} ...", flush=True)
        with ThreadPoolExecutor(3) as pool:
            done = [x for x in pool.map(one, enumerate(todo)) if x]
        if not done:
            raise SystemExit(f"None of the videos could be read. {HOW}")
        if lost := {j[0] for j in todo} - {x[0] for x in done}:
            print(f"Nothing could be read from {', '.join(lost)}. {HOW}")
        channels, numbers = {}, {}
        for label, row, path, m, pics in done:
            c = channels.setdefault(label, dict(videos=[], pics=[p for _, p in pics]))
            n = numbers[label] = numbers.get(label, 0) + 1
            m |= listen_to(path)
            base = f"{label.lstrip('@')}-{n}"
            sheet([p for _, p in pics[:20]], [f"{t:.2f}" for t, _ in pics[:20]], out / f"{base}-first-5-seconds.jpg", 5, 324)
            whole = pics[::max(1, len(pics) // 40)][:40]
            sheet([p for _, p in whole], [f"{t:.0f}" for t, _ in whole], out / f"{base}-whole-video.jpg", 8, 216)
            c["videos"].append(dict(title=row["title"], link=row["url"], views=row["views"]) | m)
    for label, c in channels.items():
        c["first_guess"], c["why"] = first_guess(c["videos"])
        c["middle"] = _middle(c["videos"])
        print(f"\n{label}: " + ", ".join(t.format(c["middle"][k]) for k, _, t in TRAITS if k in c["middle"]))
        print(f"  First guess, from the numbers only: {c['first_guess']}. {c['why'][0].upper() + c['why'][1:]}.")
    compare(out, channels)
    (out / "study.json").write_text(json.dumps(dict(channels=channels), indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def _is_short(i):
    """YouTube answers 200 for a real Short and sends every other video somewhere else. If it can't be asked, the video stays in."""
    import http.client
    try:
        c = http.client.HTTPSConnection("www.youtube.com", timeout=10)
        c.request("HEAD", f"/shorts/{i}", headers={"User-Agent": "Mozilla/5.0"})
        return c.getresponse().status not in (301, 302, 303, 307, 308, 404)
    except OSError:
        return True


def _now(c):
    """The middle of three recent Shorts, not counting the newest two, which are still collecting: what the channel gets now, not what it once got."""
    ids, _ = _ytdlp("--flat-playlist", "--playlist-items", "3:5", "--print", "%(id)s", "--", f"https://www.youtube.com/{c['handle']}/shorts")
    lines, _ = _ytdlp("--skip-download", "--ignore-errors", "--print", "%(view_count)s", "--", *[f"https://www.youtube.com/watch?v={i}" for i in ids]) if ids else ([], "")
    n = [int(x) for x in lines if x.isdigit()]
    c["now"] = int(np.median(n)) if n else None


GENERAL = set("animation animated 3d funny weird strange true real best cute crazy story stories fact facts history video videos channel".split())


def _tags(words):
    """"weird food history" -> weirdfoodhistory, weirdfood, foodhistory, foodanimation ... YouTube keeps a page of real Shorts for every hashtag."""
    w = [x for x in re.findall(r"\w+", words.lower()) if x not in ("the", "a", "an", "of", "and", "about", "with", "for", "in", "on", "to", "shorts")]
    tags = ["".join(w), *("".join(p) for p in zip(w, w[1:])), *(x + "animation" for x in w if x not in GENERAL), *(["animated" + w[-1]] if w else [])]
    return list(dict.fromkeys(t for t in tags if len(t) > 3))[:9]


def find(words, most=12):
    """Which channels make Shorts about this, or in this style? One picture each. Some will be off the topic: eyes decide."""
    from urllib.request import urlopen
    found, seen = {}, {}
    fields = "%(id)s|%(uploader_id)s|%(view_count)s|%(duration)s|%(channel)s|%(title)s"

    def note(lines, into):
        for x in lines:
            i, who, views, secs, channel, title = x.split("|", 5) if x.count("|") >= 5 else ("", "NA", "", "", "", "")
            if who.startswith("@") and views.isdigit() and secs.replace(".", "").isdigit() and float(secs) <= 181 and int(views) >= 1000:
                into[i] = (who, int(views), channel, title)

    def by_tag(tag):
        return _ytdlp("--flat-playlist", "--playlist-end", "14", "--print", "%(id)s", "--", f"https://www.youtube.com/hashtag/{tag}/shorts")

    def by_words(q):
        return _ytdlp("--flat-playlist", "--playlist-end", "50", "--print", fields, "--", q)

    def details(ids):
        return _ytdlp("--skip-download", "--ignore-errors", "--print", fields, "--", *[f"https://www.youtube.com/watch?v={i}" for i in ids])
    with ThreadPoolExecutor(6) as pool:
        tags = pool.map(by_tag, _tags(words))
        err = [""]
        for lines, err in pool.map(by_words, [f"ytsearch50:{words}{extra} #shorts" for extra in ("", " animation", " animated story")]):
            note(lines, found)
        for i, short in zip(found, pool.map(_is_short, found)):      # search calls many landscape films Shorts
            if short:
                seen[i] = found[i]
        rows = [t for t, _ in tags]
        ids = [r[k] for k in range(14) for r in rows if k < len(r)]      # the first of every hashtag, then the second ...
        ids = [i for i in dict.fromkeys(ids) if i not in seen][:72]
        for lines, _ in pool.map(details, [ids[k::6] for k in range(6) if ids[k::6]]):
            note(lines, seen)
    best = {}
    for i, (who, views, channel, title) in seen.items():
        c = best.setdefault(who, dict(channel=channel, handle=who, views=-1, hits=set()))
        c["hits"].add(i)
        if views > c["views"]:
            c.update(views=views, id=i, title=title)
    # a channel that turns up again and again makes this kind of video; one giant hit alone may be about something else
    rows = sorted(best.values(), key=lambda c: -(np.log10(c["views"]) + 1.3 * min(3, len(c["hits"]) - 1)))[:most]
    if not rows:
        raise SystemExit(f"The search found nothing. {err[0]} Try other words, or name a channel yourself.")

    def picture(c):
        for f in ("oardefault", "hqdefault"):
            try:
                with urlopen(f"https://i.ytimg.com/vi/{c['id']}/{f}.jpg", timeout=15) as r:
                    im = cv2.imdecode(np.frombuffer(r.read(), np.uint8), 1)
                h, w = im.shape[:2]
                w2 = min(w, h * 9 // 16)
                return cv2.resize(im[:, (w - w2) // 2:(w + w2) // 2], (270, 480), interpolation=cv2.INTER_AREA)
            except Exception:
                continue
        return np.full((480, 270, 3), 40, np.uint8)
    with ThreadPoolExecutor(6) as pool:
        pics = pool.map(picture, rows)
        list(pool.map(_now, rows))
        pics = list(pics)
    out = STUDIES / "found"
    out.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")[:50]
    page = sheet(pics, [str(i) for i in range(1, len(pics) + 1)], out / f"{slug}.jpg", 6, 270)
    for i, c in enumerate(rows, 1):
        now = f"{c['now']:,}" if c["now"] is not None else "not known"
        print(f"  {i:>2}. {c['handle']:<28} {len(c['hits'])} found, best {c['views']:>13,} views, these days {now:>11}  {c['title'][:50]}")
    (out / f"{slug}.json").write_text(json.dumps([c | dict(hits=len(c["hits"])) for c in rows], indent=1, ensure_ascii=False), encoding="utf-8")
    return page
