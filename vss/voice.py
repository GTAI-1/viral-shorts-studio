"""The narrator: script.txt in, voice.wav out, with no dead air. Two free sources:
Google AI Studio if a key is saved (a few recordings a day), and Kokoro, which runs on this computer and never runs out.

script.txt: one line per sentence. Start a line with a voice name to change speaker, and add a mood or a speed if you like:
    Nobody has ever beaten this level.
    bf_emma 1.1: Dinner!
    Kore (furious, shouting): Dinner!
    0.9: And then nothing.
The last one keeps the narrator and only changes the speed. A name at the start of a line always wins over "voice" in project.json.
Names from either source work with both: each voice has a stand-in. Kokoro has no moods, Google has no exact speed.
Lines starting with # are notes."""
import re
import subprocess

import numpy as np

from . import google_voice as google
from .env import CMD, HOME, ffmpeg
from .sound import SR, resample, save

GAP = .12                # seconds of silence left between two lines
VOICES = dict(am_michael="American man", am_fenrir="American man, deep", am_puck="American man, bright", af_heart="American woman",
              af_bella="American woman, lively", af_nicole="American woman, soft", bf_emma="British woman", bm_george="British man", bm_fable="British man, storyteller")
MODEL, STYLES_BIN = HOME / "kokoro-v1.0.onnx", HOME / "voices-v1.0.bin"


PICK = dict(man=["am_puck", "am_michael", "bm_fable"], woman=["af_bella", "af_heart", "bf_emma"], british=["bm_fable", "bf_emma", "bm_george"],
            calm=["am_michael", "af_nicole", "bm_george"], excited=["am_puck", "af_bella", "am_fenrir"])
START, FASTEST = 1.12, 1.35       # Kokoro's speed when nobody sets one, and the most it may be sped up to reach the pace


def parse(text, voice="am_michael", speed=None, mood=""):
    """(words, voice, speed, mood) for every line. A speed of None means: as fast as the pace needs."""
    names = "|".join([*google.MEN, *google.WOMEN])
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(rf"^([ab][fm]_[a-z]+|{names})(?:\s+([\d.]+))?(?:\s*\(([^)]*)\))?\s*:\s*(.+)$", line)
        n = re.match(r"^([012]\.\d+)\s*:\s*(.+)$", line)
        if m:
            yield m[4], m[1], float(m[2]) if m[2] else speed, m[3] or mood
        else:
            yield (n[2], voice, float(n[1]), mood) if n else (line, voice, speed, mood)


def script_words(text):
    return [w for line, *_ in parse(text) for w in line.split()]


def tighten(x, sr=SR, keep=GAP, floor=.012):
    """Shorten every silence inside a take to `keep` seconds. Viewers leave in the gaps."""
    n = int(.01 * sr)
    k = len(x) // n
    loud = np.abs(x[:k * n]).reshape(k, n).max(1) > floor * np.abs(x).max() * 2
    if not loud.any():
        return x
    idx = np.flatnonzero(loud)
    parts, start, room = [], max(0, idx[0] - 2), int(keep / 2 * 100)
    for a, b in zip(idx, idx[1:]):
        if b - a > keep * 100:
            parts.append(x[start * n:(a + 1 + room) * n])
            start = b - room
    parts.append(x[start * n:min(k, idx[-1] + 6) * n])
    f = int(.004 * sr)
    for p in parts:
        r = min(f, len(p) // 2)
        p[:r] *= np.linspace(0, 1, r)
        p[len(p) - r:] *= np.linspace(1, 0, r)
    return np.concatenate(parts)


def _even(x):
    """Every take at the same loudness."""
    return x / np.sqrt((x[np.abs(x) > .01] ** 2).mean()) * .12


def quicken(x, words, pace, most=1.15):
    """Google has no exact speed. If it reads slower than `pace` words a minute, play it a little faster at the same pitch."""
    faster = min(most, pace / (words / (len(x) / SR) * 60))
    if faster < 1.02 or words < 6:
        return x
    raw = subprocess.run([ffmpeg(), "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={faster:.4f}", "-f", "f32le", "-"],
                         input=x.astype("<f4").tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(float)


def _google(lines, folder, pace):
    """Neighbouring lines of one speaker in one mood are recorded together: it sounds better and saves the free limit."""
    groups = []
    for line, voice, _, mood in lines:
        if groups and groups[-1][1:] == [voice, mood]:
            groups[-1][0] += "\n" + line
        else:
            groups.append([line, voice, mood])
    print(f"Google AI Studio, {len(groups)} recording{'s' if len(groups) > 1 else ''}:")
    for text, voice, mood in groups:
        mood = ("British accent, " if voice[:1] == "b" else "") + (mood or "fast, punchy storyteller, no pauses")
        x, sr = google.speak(text, google.to_google(voice), mood, folder)
        print(f"  {google.to_google(voice)}: " + text.replace("\n", " "))
        yield _even(quicken(tighten(resample(x, sr)), len(text.split()), pace))


def _kokoro(lines, pace=215):
    if not MODEL.exists():
        raise SystemExit("The Kokoro voice is not installed yet. Run the installer (install.sh or install.ps1).")
    from kokoro_onnx import Kokoro
    k = Kokoro(str(MODEL), str(STYLES_BIN))
    print("Kokoro, on this computer:")

    def say(line, voice, speed):
        v = google.to_kokoro(voice)
        x, sr = k.create(line, voice=v, speed=speed, lang="en-gb" if v[0] == "b" else "en-us")
        return tighten(resample(np.asarray(x, float), sr))
    takes = [say(line, voice, speed or START) for line, voice, speed, _ in lines]
    free = [i for i, x in enumerate(lines) if x[2] is None]
    if free:                                                  # nobody set a speed: read it again, just fast enough
        now = sum(len(lines[i][0].split()) for i in free) / sum(len(takes[i]) / SR + GAP for i in free) * 60
        faster = min(FASTEST, START * pace / now)
        if faster > START * 1.03:
            for i in free:
                takes[i] = say(lines[i][0], lines[i][1], faster)
    for (line, voice, *_), x in zip(lines, takes):
        print(f"  {google.to_kokoro(voice)}: {line}")
    return [_even(x) for x in takes]


def record(project, voice=None, speed=None, source="auto"):
    cfg = project.cfg
    text = (project.dir / "script.txt").read_text(encoding="utf-8")
    lines = list(parse(text, voice or cfg.get("voice", "am_michael"), speed or cfg.get("speed"), cfg.get("mood", "")))
    if source == "google" and not google.key():
        raise SystemExit(f"There is no Google key yet. Add one with: {CMD} key")
    takes = None
    if source != "kokoro" and google.key():
        try:
            takes = list(_google(lines, project.out / "takes", cfg.get("pace", 215)))
        except google.NoVoice as e:
            if source == "google":
                raise SystemExit(str(e))
            print(f"{e} Kokoro reads the whole script instead, so the voice does not change halfway.")
    takes = takes or _kokoro(lines, cfg.get("pace", 215))
    gap = np.zeros(int(GAP * SR))
    y = np.concatenate([p for t in takes for p in (t, gap)][:-1])
    save(project.dir / "voice.wav", y / max(1, np.abs(y).max() / .95))
    return len(y) / SR


def audition(project, voices=(), line=None):
    """The first line of the script in a few voices, one after the other, to pick one by ear. Always Kokoro: it never runs out."""
    voices = [v for w in (list(voices) or ["am_puck", "bm_fable", "af_bella"]) for v in PICK.get(w.lower(), [w])]
    known = [*VOICES, *google.MEN, *google.WOMEN]
    if bad := [v for v in voices if v not in known]:
        raise SystemExit(f'There is no voice called "{bad[0]}". Say {", ".join(PICK)}, or a name: {", ".join(known)}')
    voices = list(dict.fromkeys(voices))[:5]
    line = line or next(parse((project.dir / "script.txt").read_text(encoding="utf-8")))[0]
    takes = [t for v in voices for t in _kokoro([(line, v, project.cfg.get("speed"), "")], project.cfg.get("pace", 215))]
    project.out.mkdir(exist_ok=True)
    save(project.out / "audition.wav", np.concatenate([np.concatenate([x, np.zeros(int(.7 * SR))]) for x in takes]))
    return [(v, VOICES.get(google.to_kokoro(v), "")) for v in voices]
