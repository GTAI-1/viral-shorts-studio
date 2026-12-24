"""When is every word said? Whisper listens to voice.wav; the spelling comes from script.txt, so captions are never misheard."""
import difflib
import json
import re

from .env import HOME
from .voice import script_words

plain = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())


def listen(path):
    from faster_whisper import WhisperModel
    model = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=str(HOME / "whisper"))
    segs, _ = model.transcribe(str(path), word_timestamps=True, beam_size=5)
    return [dict(w=w.word.strip(), s=round(w.start, 3), e=round(w.end, 3)) for s in segs for w in s.words]


def align(heard, wanted):
    """Give the script's words the times Whisper heard. A misheard stretch shares its time out by word length."""
    a, b = [plain(w["w"]) for w in heard], [plain(w) for w in wanted]
    out, wrong = [], []
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            out += [dict(w=wanted[j], s=heard[i]["s"], e=heard[i]["e"]) for i, j in zip(range(i0, i1), range(j0, j1))]
        elif j1 > j0:
            t0 = heard[i0]["s"] if i1 > i0 else (out[-1]["e"] if out else 0.0)
            t1 = heard[i1 - 1]["e"] if i1 > i0 else (heard[i0]["s"] if i0 < len(heard) else t0 + .25 * (j1 - j0))
            sizes = [max(1, len(b[j])) for j in range(j0, j1)]
            t = t0
            for j, n in zip(range(j0, j1), sizes):
                e = t + max(.04, (t1 - t0) * n / sum(sizes))
                out.append(dict(w=wanted[j], s=round(t, 3), e=round(e, 3)))
                t = e
            wrong.append((" ".join(w["w"] for w in heard[i0:i1]), " ".join(wanted[j0:j1])))
    return out, wrong


def time_words(project):
    heard = listen(project.dir / "voice.wav")
    words, wrong = align(heard, script_words((project.dir / "script.txt").read_text(encoding="utf-8")))
    (project.dir / "words.json").write_text(json.dumps(words, indent=1), encoding="utf-8")
    return words, wrong
