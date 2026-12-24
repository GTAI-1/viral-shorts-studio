"""Checks the voice code with a pretend Google and a pretend Kokoro: no internet, no key, no free recordings spent.
Run from the studio's folder: python tests/test_voices.py"""
import base64, io, json, os, sys, tempfile, threading, types
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
KEY = "pretend-0123456789-abcdefgh"
seen, plan = [], []


def tone(sr=24000):
    t = np.arange(sr) / sr
    x = (np.sin(2 * np.pi * 220 * t) * 9000 * ((t < .4) | (t > .8))).astype("<i2")      # 0.4 s of silence in the middle
    return x


class Google(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def answer(self, code, body):
        b = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        good = self.headers["x-goog-api-key"] == KEY and KEY not in self.path
        self.answer(200 if good else 400, {})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.append(body)
        what = plan.pop(0) if plan else "wav"
        if what == "minute":
            return self.answer(429, {"error": {"message": "per minute", "details": [{"retryDelay": "0.1s"}]}})
        if what == "day":
            return self.answer(429, {"error": {"message": "Quota exceeded", "details": [{"quotaId": "RequestsPerDayPerProject"}, {"retryDelay": "30s"}]}})
        raw = tone().tobytes()
        if what == "wav":
            b = io.BytesIO(); wavfile.write(b, 24000, tone()); raw = b.getvalue()
        mime = "audio/L16;rate=24000" if what == "pcm" else "audio/wav"
        self.answer(200, {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": mime, "data": base64.b64encode(raw).decode()}}]}}]})


server = HTTPServer(("127.0.0.1", 0), Google)
threading.Thread(target=server.serve_forever, daemon=True).start()
home = Path(tempfile.mkdtemp())
for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
    os.environ.pop(k, None)
os.environ.update(VSS_GOOGLE_API=f"http://127.0.0.1:{server.server_port}", VSS_HOME=str(home))
from vss import google_voice as g, voice as v

g.time.sleep = lambda s: None
kokoro = []
fake = types.ModuleType("kokoro_onnx")
fake.Kokoro = lambda *a: types.SimpleNamespace(create=lambda line, voice, speed, lang: (kokoro.append(voice), (tone() / 32768, 24000))[1])
sys.modules["kokoro_onnx"] = fake
(home / "kokoro-v1.0.onnx").touch()


def video(script):
    d = Path(tempfile.mkdtemp())
    (d / "script.txt").write_text(script)
    return types.SimpleNamespace(dir=d, out=d / "out", cfg={"voice": "am_puck"})


# the key: a bad one changes nothing, a good one is saved for this person only
g.getpass.getpass = lambda p: "short"
assert g.set_key() == 1 and not g.KEY_FILE.exists()
g.getpass.getpass = lambda p: KEY[:-1] + "x"
assert g.set_key() == 1 and not g.KEY_FILE.exists()
v.record(video("Hello."))
assert set(kokoro) == {"am_puck"} and not seen, "without a key, Kokoro reads"
g.getpass.getpass = lambda p: KEY
assert g.set_key() == 0 and g.key() == KEY
if os.name == "posix":
    assert g.KEY_FILE.stat().st_mode & 0o077 == 0

# neighbouring lines are one request, a new speaker or mood is another, and silences are shortened
p = video("One.\nTwo.\nKore (furious): Dinner!\nbf_emma 1.1: Now.\n")
plan[:] = ["wav", "pcm", "minute", "wav"]
kokoro.clear()
d = v.record(p)
part = lambda i: seen[i]["contents"][0]["parts"][0]
assert len(seen) == 4 and part(0)["text"] == "One.\nTwo." and part(1) == {"text": "Dinner!", "speech_metadata": {"style": "furious"}}
assert [s["generationConfig"]["speechConfig"]["voiceConfig"]["voice"] for s in seen] == ["Puck", "Kore", "Kore", "Kore"]
assert not kokoro and 2.0 < d < 2.7, d
v.record(p)
assert len(seen) == 4, "the same words are not recorded twice"

# the day's limit is used up halfway: Kokoro reads everything, so nobody's voice changes
p = video("Charon: One.\nKore: Two.\n")
plan[:] = ["wav", "day"]
v.record(p)
assert kokoro[:2] == ["am_michael", "bf_emma"] and set(kokoro) == {"am_michael", "bf_emma"}, kokoro
v.record(video("Hello."), source="kokoro")
assert kokoro[-1] == "am_puck" and len(seen) == 6
p = video("Kore (furious): Dinner!\nNow.")
assert list(v.parse("0.9: Slowly now.\nplain words", "bf_emma")) == [("Slowly now.", "bf_emma", .9, ""), ("plain words", "bf_emma", None, "")]
kokoro.clear()
assert len(v.audition(p)) == 3 and list(dict.fromkeys(kokoro)) == ["am_puck", "bm_fable", "af_bella"] and len(seen) == 6, "an audition never spends a Google recording"
assert (p.out / "audition.wav").stat().st_size > 1000
g.set_key(remove=True)
assert g.key() is None
print("The voices work: key, one request per speaker, waiting, kept takes, fallback to Kokoro, auditions.")
