"""Tie a scene to the voice. In scene.py:

    from vss.timing import Voice
    say = Voice(__file__)
    PUSH = say.at("pushes")            # the second the word starts. at("the turtle", 2) = the second time it is said
    say.end("table")                   # the second the word ends
    shot = say.shot(T)                 # 0, 1, 2 ... which shot is on, from "cuts" in project.json

Record the voice again, and everything still lands on its word."""
import json
import math
import re
from pathlib import Path

_plain = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())


class Voice:
    def __init__(self, scene_file):
        d = Path(scene_file).resolve().parent
        cfg = json.loads((d / "project.json").read_text(encoding="utf-8"))
        f = d / "words.json"
        self.words = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        self.fps, self.start, self.seconds = cfg.get("fps", 30), cfg.get("scene_from", 0), cfg["seconds"]
        self.late = self.start + cfg.get("voice_at", 0)
        # a cut happens between two pictures, never in the middle of one
        self.cuts = [self.start + (math.floor(c * self.fps + 1e-6) + .5) / self.fps for c in cfg.get("cuts", [])]

    def _find(self, text, nth):
        want, have = [_plain(w) for w in text.split()], [_plain(w["w"]) for w in self.words]
        hits = [i for i in range(len(have) - len(want) + 1) if have[i:i + len(want)] == want]
        if len(hits) < nth:
            raise SystemExit(f'The voice says "{text}" {len(hits)} time{"" if len(hits) == 1 else "s"}, not {nth}. It says: {" ".join(w["w"] for w in self.words)}')
        return hits[nth - 1], len(want)

    def at(self, text, nth=1):
        return self.late + self.words[self._find(text, nth)[0]]["s"]

    def end(self, text, nth=1):
        i, n = self._find(text, nth)
        return self.late + self.words[i + n - 1]["e"]

    def shot(self, t):
        return sum(t >= c for c in self.cuts)
