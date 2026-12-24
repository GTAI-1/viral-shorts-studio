"""Google AI Studio voices. Optional: they need the person's own free key, which stays on this computer.

The free tier allows only a few recordings a day (people report about ten), so a whole stretch of one speaker is one
request, and every take is kept: recording the same words again costs nothing."""
import base64
import getpass
import hashlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
import warnings

import numpy as np
from scipy.io import wavfile

from .env import CMD, HOME, ROOT

API = os.environ.get("VSS_GOOGLE_API", "https://generativelanguage.googleapis.com/v1beta")
MODEL = os.environ.get("VSS_GOOGLE_MODEL", "gemini-3.8-flash-tts")
KEY_FILE = HOME / "google-key.txt"
KEY_PAGE = "https://aistudio.google.com/apikey"
MEN = dict(Puck="upbeat", Charon="informative", Fenrir="excitable", Orus="firm", Enceladus="breathy", Iapetus="clear", Umbriel="easy-going",
           Algieba="smooth", Algenib="gravelly", Rasalgethi="informative", Alnilam="firm", Schedar="even", Achird="friendly",
           Zubenelgenubi="casual", Sadachbia="lively", Sadaltager="knowledgeable")
WOMEN = dict(Zephyr="bright", Kore="firm", Leda="youthful", Aoede="breezy", Callirrhoe="easy-going", Autonoe="bright", Despina="smooth",
             Erinome="clear", Laomedeia="upbeat", Achernar="soft", Gacrux="mature", Pulcherrima="forward", Vindemiatrix="gentle", Sulafat="warm")
# which voice stands in for which, in both directions
PAIRS = dict(am_michael="Charon", am_fenrir="Fenrir", am_puck="Puck", af_heart="Sulafat", af_bella="Laomedeia", af_nicole="Achernar",
             bf_emma="Kore", bm_george="Iapetus", bm_fable="Algieba")
BACK = {g: k for k, g in PAIRS.items()}


class NoVoice(Exception):
    """Google could not record this now. The message says why, in plain words."""


def to_google(voice):
    if voice in MEN or voice in WOMEN:
        return voice
    return PAIRS.get(voice) or ("Kore" if voice[1:2] == "f" else "Charon")


def to_kokoro(voice):
    if voice in MEN or voice in WOMEN:
        return BACK.get(voice) or ("af_heart" if voice in WOMEN else "am_michael")
    return voice


def key():
    """From the computer's own settings, or from the file that `key` saved. Never printed anywhere."""
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or (KEY_FILE.read_text(encoding="utf-8") if KEY_FILE.exists() else "")
    return k.strip() if looks_right(k) else None


def looks_right(k):
    k = k.strip()
    return bool(re.fullmatch(r"[A-Za-z0-9._~+/=-]{20,512}", k)) and not re.search(r"^(your|paste)|_key|key_here|example", k, re.I)


def ask(path, k, body=None, timeout=180):
    """(status, answer). The key travels in a header, never in the address."""
    r = urllib.request.Request(f"{API}/{path}", data=json.dumps(body).encode() if body else None, headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as a:
            return a.status, json.loads(a.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return 0, {}


def key_window():
    """Opens a window of its own for the key, so that nobody has to find a terminal and the key never passes through a chat."""
    HOME.mkdir(exist_ok=True)
    if os.name == "nt":
        subprocess.Popen([sys.executable, "-m", "vss", "key", "--wait"], cwd=ROOT, creationflags=subprocess.CREATE_NEW_CONSOLE)
    elif sys.platform == "darwin":
        f = HOME / "key.command"
        f.write_text(f"#!/bin/bash\nclear; cd {shlex.quote(str(ROOT))} && {shlex.quote(sys.executable)} -m vss key --wait\n", encoding="utf-8")
        f.chmod(0o700)
        if not os.environ.get("VSS_NO_OPEN"):
            subprocess.run(["open", str(f)], check=False)
    else:
        raise SystemExit(f"Type this in a terminal: {ROOT / CMD.lstrip('./')} key")
    print("A small window is open now. The person pastes the key there and presses Return.")
    return 0


def set_key(remove=False, optional=False):
    """The key is typed here, in the person's own window, checked with Google and saved for Viral Shorts Studio only."""
    if remove:
        KEY_FILE.unlink(missing_ok=True)
        print("The key is gone from this computer. The studio uses Kokoro now.")
        return 0
    print("Google AI Studio voices (free, a few recordings a day)")
    print(f"  1. Open {KEY_PAGE} and click Create API key.")
    print("  2. Copy the key, paste it here and press Return. Nothing shows while you paste.")
    print("  Your script is sent to Google to be spoken. On the free plan Google may use it to improve its products.")
    if optional:
        print("  Press Return to skip. The Kokoro voices work without a key.")
    try:
        k = getpass.getpass("Key: ").strip()
    except (EOFError, KeyboardInterrupt):
        k = ""
    if not k:
        print("No key saved." if not optional else f"Skipped. You can add a key any time with: {CMD} key")
        return 0
    if not looks_right(k):
        print("That does not look like a whole key. Copy it again. Nothing was changed.")
        return 1
    status, _ = ask("models?pageSize=1", k, timeout=30)
    if status != 200:
        print("Google could not be reached. Check your internet and try again." if status == 0 else "Google did not accept that key. Copy it again. Nothing was changed.")
        return 1
    HOME.mkdir(exist_ok=True)
    KEY_FILE.unlink(missing_ok=True)                                         # if it only points to a key kept elsewhere, leave that one alone
    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)     # only this person's account can read it
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(k)
    print(f"The key works and is saved. From now on, {CMD} voice uses Google first and Kokoro when the free limit is used up.")
    return 0


def _wait(answer):
    """Seconds to wait when only the limit per minute is reached. None when the limit of the day is used up."""
    t = json.dumps(answer)
    if re.search(r"per ?day|daily", t, re.I):
        return None
    m = re.search(r'"retryDelay":\s*"([\d.]+)s"', t) or re.search(r"retry in ([\d.]+)\s*s", t, re.I)
    if m or re.search(r"per ?minute", t, re.I):
        return min(65.0, float(m[1]) if m else 20.0) + 1
    return None


def speak(text, voice, mood, folder):
    """One take: (sound, sample rate)."""
    folder.mkdir(parents=True, exist_ok=True)
    kept = folder / (hashlib.sha1("|".join((MODEL, voice, mood, text)).encode()).hexdigest()[:16] + ".wav")
    if not kept.exists():
        body = {"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": mood}}]}],
                "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}}}
        for attempt in range(4):
            status, answer = ask(f"models/{MODEL}:generateContent", key(), body)
            wait = _wait(answer) if status == 429 else 3.0 * (attempt + 1) if status in (0, 500, 503) else None
            if status == 200 or wait is None or attempt == 3:
                break
            print(f"  Google asks to wait {wait:.0f} seconds")
            time.sleep(wait)
        if status != 200:
            raise NoVoice({0: "Google could not be reached.", 429: "The free Google recordings for now are used up."}.get(
                status, f"Google refused the recording ({status}: {answer.get('error', {}).get('message', 'no reason given')[:160]})"))
        parts = (answer.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        sound = next((p["inlineData"] for p in parts if p.get("inlineData", {}).get("data")), None)
        if not sound:
            raise NoVoice("Google sent no sound back.")
        raw = base64.b64decode(sound["data"])
        if raw[:4] != b"RIFF":                                              # some models send bare samples
            m = re.search(r"rate=(\d+)", sound.get("mimeType", ""))
            b = io.BytesIO()
            wavfile.write(b, int(m[1]) if m else 24000, np.frombuffer(raw[:len(raw) // 2 * 2], "<i2"))
            raw = b.getvalue()
        kept.write_bytes(raw)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                                     # Google adds a note to the file that is not sound
        sr, x = wavfile.read(kept)
    x = x.astype(float) / (np.iinfo(x.dtype).max if x.dtype.kind == "i" else 1)
    return (x.mean(1) if x.ndim > 1 else x), sr
