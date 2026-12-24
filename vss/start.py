"""Where are we? What works on this computer, which videos exist and how far they are. And: open a video in the computer's own player."""
import json
import os
import platform
import subprocess

from .env import CMD, ROOT, VIDEOS, blender, have, words_ready
from .project import STYLES, styles

NOTES = ROOT / "my-channel.md"


def stage(d):
    """How far is the video in folder d?"""
    if (d / "out" / f"{d.name}.mp4").exists():
        return "finished"
    if (d / "out" / f"{d.name}-draft.mp4").exists():
        return "has a preview, not finished"
    look = json.loads((d / "project.json").read_text(encoding="utf-8")).get("style", "")
    example = STYLES / look / "example" / "script.txt"
    script = d / "script.txt"
    if script.exists() and example.exists() and script.read_text(encoding="utf-8") == example.read_text(encoding="utf-8"):
        return "just made, still the example's story"
    if (d / "voice.wav").exists() and script.exists() and (d / "voice.wav").stat().st_mtime >= script.stat().st_mtime:
        return "has a script and a voice"
    return "has a script, no voice yet"


def start():
    from .google_voice import key
    from .study import links_ready
    from .voice import MODEL
    kokoro = MODEL.exists() and have("kokoro_onnx")
    print("Viral Shorts Studio\n")
    print("On this computer:")
    for good, yes, no in ((kokoro, "the free voice works", "the free voice is not installed: run the installer"),
                          (words_ready(), "word timing works", "word timing is not installed: run the installer"),
                          (blender()[0], "Blender works, for the blocky look", "no Blender: every look works except blocky"),
                          (links_ready(), "reading channels works", "reading channels is not installed: saved video files work, or run the installer"),
                          (key(), "Google's voices are switched on", "Google's voices are not set up (optional)")):
        print(f"  {'+' if good else '-'} {yes if good else no}")
    vids = sorted((p.parent for p in VIDEOS.glob("*/project.json")), key=lambda d: -d.stat().st_mtime)
    print("\nVideos and studies:" if vids else "\nNo videos yet.")
    for d in vids:
        print(f"  {d.name}: {stage(d)}")
    studies = sorted(p.parent for p in (ROOT / "studies").glob("*/study.json"))
    for d in studies:
        print(f"  {d.name}: {'art styles proposed' if (d / 'proposals.jpg').exists() else 'channels studied, no art styles proposed yet'}")
    print(f"\nNotes about the channel: {'my-channel.md' if NOTES.exists() else 'none yet'}")
    print("\nAssistant: go on with docs/START.md, in this chat")


def newest(name):
    """The thing to look at now: the latest of the audition, the preview and the finished video."""
    if not (VIDEOS / name).exists() and (ROOT / "studies" / name).exists():
        pages = [f for f in (ROOT / "studies" / name).glob("*.*") if f.name in ("proposals.mp4", "proposals.jpg", "compare.jpg")]
        if pages:
            return max(pages, key=lambda f: (f.stem == "proposals", f.stat().st_mtime))
    out = VIDEOS / name / "out"
    files = [f for f in (out / f"{name}.mp4", out / f"{name}-draft.mp4", out / "audition.wav") if f.exists()]
    if not files:
        raise SystemExit(f"There is nothing to show for {name} yet. Make a preview first: {CMD} draft {name}")
    return max(files, key=lambda f: f.stat().st_mtime)


def show(name=None):
    film = ROOT / "docs" / "looks.mp4"
    f = newest(name) if name else film if film.exists() else film.with_suffix(".jpg")
    if not f.exists():
        raise SystemExit(f"{f} is missing. Download the studio again.")
    print(f)
    if os.environ.get("VSS_NO_OPEN"):
        return
    if platform.system() == "Windows":
        os.startfile(f)
    else:
        subprocess.run(["open" if platform.system() == "Darwin" else "xdg-open", str(f)], check=False)
