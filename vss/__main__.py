"""vss: the one command of Viral Shorts Studio."""
import argparse
import platform
import sys
import time

from . import __version__, env
from .project import Project, new, new_look, runner, styles


def doctor(_):
    ok = True

    def row(good, name, text):
        nonlocal ok
        ok &= bool(good)
        print(f"  {'ok     ' if good else 'MISSING'}  {name:<16} {text}")
    print(f"Viral Shorts Studio {__version__} on {platform.system()} {platform.machine()}, Python {platform.python_version()}")
    for m, what in (("numpy", "maths"), ("cv2", "pictures"), ("PIL", "text"), ("scipy", "sound"), ("moderngl", "the fast looks")):
        row(env.have(m), m, what)
    try:
        row(True, "ffmpeg", env.ffmpeg())
    except SystemExit:
        row(False, "ffmpeg", "writes the video")
    path, version = env.blender()
    row(path, "Blender", f"{version} (needed for the blocky style only)")
    from .voice import MODEL, STYLES_BIN
    row(env.have("kokoro_onnx") and MODEL.exists() and STYLES_BIN.exists(), "voice", "Kokoro, the free narrator")
    from .google_voice import key
    print(f"  {'ok     ' if key() else 'not set'}  {'Google voices':<16} optional. {'Your key is saved.' if key() else 'Add your free key with: ' + env.CMD + ' key'}")
    row(env.words_ready(), "word timing", "Whisper, for captions")
    from .study import links_ready
    print(f"  {'ok     ' if links_ready() else 'not set'}  {'channel links':<16} optional. yt-dlp, to study other channels")
    row(env.FONT.exists(), "caption font", "Montserrat Black")
    try:
        import moderngl
        c = moderngl.create_standalone_context(require=330)
        row(True, "graphics", c.info["GL_RENDERER"])
        c.release()
    except Exception as e:
        row(False, "graphics", str(e))
    print("Everything is ready." if ok else "Something is missing. Run the installer again: install.sh (Mac) or install.ps1 (Windows).")
    return 0 if ok else 1


def list_styles(_):
    for name, s in styles().items():
        print(f"  {name:<12} {s['title']}: {s['about']}")


def make(a):
    print(f"Made {new(a.name, a.style)}. It still holds the example's story. Next: write your own in script.txt, then {env.CMD} audition {a.name}")


def find(a):
    from .study import find as go
    print(f"Look at {go(' '.join(a.words))}. Then: {env.CMD} study <name> @one @two @three")


def study(a):
    from .study import study as go
    out = go(a.name, a.source, a.count)
    print(f"\nLook at {out / 'compare.jpg'} and the sheets next to it, then follow docs/MAKE-YOUR-LOOK.md.")


def refresh(a):
    from .study import refresh as go
    return go()


def connect(a):
    from .connect import connect as go
    go(a.remove)


def idea(a):
    from .ideas import new_idea
    d, scene = new_idea(a.study, a.name, a.base)
    print(f"Made {d}. Fill in idea.json, then " + ("change scene.py." if scene else "put a picture of the style there as picture.png."))


def board(a):
    from .ideas import board as go
    page, notes = go(a.study, a.moving)
    for n in notes:
        print("  LOOK ", n)
    print(page)


def look(a):
    if bool(a.base) == bool(a.idea):
        raise SystemExit("Say what to start from: --from <look>, or --idea <study>/<idea>.")
    d = new_look(a.name, a.base, a.idea)
    print(f"Made {d}. Fill in {d / 'LOOK.md'} first, then change {d / 'example' / 'scene.py'}.")


def voice(a):
    from .voice import record
    from .words import time_words
    p = Project(a.name)
    d = record(p, a.voice, a.speed, a.source)
    words, wrong = time_words(p)
    print(f"voice.wav is {d:.2f}s, {len(words)} words timed.")
    for heard, want in wrong:
        print(f'  listen to this one: the script says "{want}", it sounds like "{heard}"')
    if abs(d - p.seconds) > 1:
        print(f"  project.json says the video is {p.seconds:.2f}s. Change \"seconds\" to fit the voice.")


def audition(a):
    from .voice import audition as go
    p = Project(a.name)
    for i, (v, what) in enumerate(go(p, a.voices, a.line), 1):
        print(f"  {i}. {v}: {what}")
    print(f"Hear them: {env.CMD} show {p.name}. Then write the name you like as \"voice\" in project.json.")


def begin(_):
    from .start import start
    start()


def show(a):
    from .start import show as go
    go(a.name)


def set_key(a):
    from .google_voice import key_window, set_key as go
    if not (a.remove or a.optional or a.wait) and not sys.stdin.isatty():      # an assistant runs this: the person gets a window of their own
        return key_window()
    code = go(a.remove, a.optional)
    if a.wait:
        input("\nYou can close this window now.")
    return code


def cut(a):
    """Painted sheets -> the cut-out pictures a scene stands on its set."""
    from importlib.util import module_from_spec, spec_from_file_location
    from pathlib import Path
    from .project import shared
    p = Project(a.name)
    f = next((f for d in shared(p.style, "lib") if (f := Path(d) / "cut.py").exists()), None)
    if not f:
        raise SystemExit(f"The {p.style} look has no painted sheets: there is nothing to cut out.")
    spec = spec_from_file_location("vss_cut", f)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main(p.dir, a.pictures)


def still(a):
    from .captions import Captions
    from .video import read_frame, sheet
    import cv2
    p = Project(a.name)
    d = p.out / "stills"
    frames = sorted({min(p.total - 1, max(0, round(t * p.fps))) for t in a.at})
    for f in frames:
        (d / f"{f:05d}.png").unlink(missing_ok=True)
    d.mkdir(exist_ok=True)
    runner(p.style).draw(p, frames, d, 1080, a.fast)
    caps = Captions(p, 1080)
    ims = [caps.draw(read_frame(d / f"{f:05d}.png", 1080).copy(), f / p.fps) for f in frames]
    for f, im in zip(frames, ims):
        cv2.imwrite(str(d / f"{f / p.fps:.2f}s.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 93])
    print(sheet(ims, [f"{f / p.fps:.2f}" for f in frames], p.out / "stills.jpg", min(4, len(ims)), 405))


def audit(a):
    """Look for mistakes in the scene itself, before anything is drawn."""
    from .captions import alphabet
    p = Project(a.name)
    alphabet(p)
    r = runner(p.style)
    if not hasattr(r, "audit"):
        print(f"The {p.style} style has no scene check. Look at stills instead: {env.CMD} still {p.name} 1 2 3")
        return
    notes, good = r.audit(p)
    for g in good:
        print("  ok   ", g)
    for n in notes:
        print("  LOOK ", n)


def movie(a, draft):
    from .captions import alphabet
    from .check import check
    from .sound import mix
    from .video import assemble
    p = Project(a.name)
    alphabet(p)                                                                # better now than after an hour of drawing
    width, kind = (540, "draft") if draft else (1080, "final")
    d = p.out / kind
    d.mkdir(exist_ok=True)
    if draft or a.again:
        for f in d.glob("*.png"):
            f.unlink()
    todo = [i for i in range(p.total) if not (d / f"{i:05d}.png").exists()]
    t = time.time()
    if todo:
        print(f"{len(todo)} pictures to draw at {width}x{width * 16 // 9}")
        runner(p.style).draw(p, todo, d, width, draft or a.fast)
        print(f"drawn in {time.time() - t:.0f}s")
    out = p.out / f"{p.name}{'-draft' if draft else ''}.mp4"
    assemble(p, d, width, out, mix(p))
    print(out)
    return report(check(p, out))


def report(result):
    notes, good, page = result
    for g in good:
        print("  ok   ", g)
    for n in notes:
        print("  LOOK ", n)
    print(f"Now look at {page}, then watch the video with sound on a phone.")
    return 0


def check_only(a):
    from .check import check
    p = Project(a.name)
    f = p.out / f"{p.name}.mp4"
    f = f if f.exists() else p.out / f"{p.name}-draft.mp4"
    return report(check(p, f))


def hear(a):
    from .sound import BEDS, HITS, save, sound
    if not a.sound:
        print("For one moment (cues):  ", ", ".join(HITS))
        print("In the background (beds):", ", ".join(BEDS))
        print("Music:                   bouncy (a game), sneaky (a plan), chase (trouble), royal (important people), march (soldiers), mourning (a funeral), and a small jazz band: heist, paris, stroll, hush")
        return
    f = env.VIDEOS / f"{a.sound}.wav"
    save(f, sound(a.sound, a.take) * .7)
    print(f)


def main():
    p = argparse.ArgumentParser(prog="vss", description="Make viral-style animated Shorts on your own computer.")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("start", help="where am I, and what now?").set_defaults(f=begin)
    q = s.add_parser("show", help="open the newest version of a video, or a film of the looks"); q.add_argument("name", nargs="?"); q.set_defaults(f=show)
    s.add_parser("doctor", help="is everything installed?").set_defaults(f=doctor)
    s.add_parser("styles", help="the looks you can use").set_defaults(f=list_styles)
    q = s.add_parser("new", help="start a video from a style's example"); q.add_argument("name"); q.add_argument("--style", required=True); q.set_defaults(f=make)
    q = s.add_parser("find", help="which channels make Shorts like this? Shows the most watched"); q.add_argument("words", nargs="+"); q.set_defaults(f=find)
    q = s.add_parser("refresh", help="update the program that reads channel links"); q.set_defaults(f=refresh)
    q = s.add_parser("connect", help="tell the AI assistants on this computer where the studio is"); q.add_argument("--remove", action="store_true"); q.set_defaults(f=connect)
    q = s.add_parser("idea", help="start an idea for a new art style, inside a study"); q.add_argument("study"); q.add_argument("name"); q.add_argument("--from", dest="base", required=True); q.set_defaults(f=idea)
    q = s.add_parser("board", help="draw all ideas of a study on one page"); q.add_argument("study"); q.add_argument("--moving", action="store_true", help="three moving seconds of each, as a video"); q.set_defaults(f=board)
    q = s.add_parser("study", help="measure one or more channels, links or video files, side by side"); q.add_argument("name"); q.add_argument("source", nargs="+"); q.add_argument("--count", type=int, default=3, help="how many of a channel's biggest recent Shorts"); q.set_defaults(f=study)
    q = s.add_parser("look", help="start your own look on top of an existing one"); q.add_argument("name"); q.add_argument("--from", dest="base"); q.add_argument("--idea", help="study/idea: the art style the person picked"); q.set_defaults(f=look)
    q = s.add_parser("voice", help="record script.txt and time every word"); q.add_argument("name"); q.add_argument("--voice"); q.add_argument("--speed", type=float); q.add_argument("--source", choices=["auto", "google", "kokoro"], default="auto", help="auto: Google if you saved a key, Kokoro when its free limit is used up"); q.set_defaults(f=voice)
    q = s.add_parser("audition", help="hear the first line in a few voices"); q.add_argument("name"); q.add_argument("voices", nargs="*", help="man, woman, british, calm, excited, or names of voices"); q.add_argument("--line"); q.set_defaults(f=audition)
    q = s.add_parser("key", help="add your free Google AI Studio key, for more voices"); q.add_argument("--remove", action="store_true"); q.add_argument("--optional", action="store_true", help=argparse.SUPPRESS); q.add_argument("--wait", action="store_true", help=argparse.SUPPRESS); q.set_defaults(f=set_key)
    q = s.add_parser("cut", help="cut painted people and things out of their green sheets (poster and history)"); q.add_argument("name"); q.add_argument("pictures", nargs="*", help="only these; all of them without"); q.set_defaults(f=cut)
    q = s.add_parser("still", help="full-size pictures at these seconds"); q.add_argument("name"); q.add_argument("at", type=float, nargs="+"); q.add_argument("--fast", action="store_true"); q.set_defaults(f=still)
    q = s.add_parser("audit", help="find mistakes in the scene before drawing (blocky, cartoon3d, poster and history)"); q.add_argument("name"); q.set_defaults(f=audit)
    q = s.add_parser("draft", help="the whole video, small and quick"); q.add_argument("name"); q.set_defaults(f=lambda a: movie(a, True))
    q = s.add_parser("render", help="the finished video, 1080x1920"); q.add_argument("name"); q.add_argument("--fast", action="store_true", help="simpler light, for slower computers"); q.add_argument("--again", action="store_true", help="draw every picture again"); q.set_defaults(f=lambda a: movie(a, False))
    q = s.add_parser("check", help="look for mistakes in the finished file"); q.add_argument("name"); q.set_defaults(f=check_only)
    q = s.add_parser("sounds", help="list the sound effects, or save one to hear it"); q.add_argument("sound", nargs="?"); q.add_argument("--take", type=int, default=1); q.set_defaults(f=hear)
    a = p.parse_args()
    sys.exit(a.f(a) or 0)


if __name__ == "__main__":
    main()
