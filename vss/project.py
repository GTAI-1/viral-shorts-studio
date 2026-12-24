"""One video = one folder: project.json, script.txt, scene.py, sounds.json, and whatever the scene needs."""
import json
import math
import re
import shutil
from pathlib import Path

from .env import CMD, STYLES, VIDEOS


class Project:
    def __init__(self, name):
        p = Path(name)
        self.dir = (p if (p / "project.json").exists() else VIDEOS / name).resolve()
        if not (self.dir / "project.json").exists():
            raise SystemExit(f'There is no video called "{name}". Make one with: {CMD} new {name} --style blocky')
        self.name = self.dir.name
        self.cfg = json.loads((self.dir / "project.json").read_text(encoding="utf-8"))
        self.style = self.cfg["style"]
        self.fps = int(self.cfg.get("fps", 30))
        self.seconds = float(self.cfg["seconds"])
        self.out = self.dir / "out"
        self.out.mkdir(exist_ok=True)

    @property
    def total(self):
        return round(self.seconds * self.fps)

    def read(self, name, default):
        p = self.dir / name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default

    @property
    def words(self):
        return self.read("words.json", [])

    @property
    def cuts(self):
        """Seconds where a new shot starts. Checks need them, so a cut is not mistaken for a fault."""
        return list(self.cfg.get("cuts", []))

    @property
    def between(self):
        """The cuts where the picture really changes: always between two pictures, the same way say.cuts counts them in a scene."""
        return [(math.floor(c * self.fps + 1e-6) + .5) / self.fps for c in self.cuts]


def styles():
    """Every folder in styles/ with a style.json is a look. Adding one is adding a folder."""
    out = {}
    for f in sorted(STYLES.glob("*/style.json")):
        out[f.parent.name] = json.loads(f.read_text(encoding="utf-8")) | {"dir": f.parent}
    return out


def chain(style):
    """A look can be built on another one: "drawn_by" in its style.json. -> [the look, the one below it, ..., the one that draws]"""
    have, out = styles(), []
    while style and style not in out:
        if style not in have:
            raise SystemExit(f'There is no style called "{style}". You have: {", ".join(have)}')
        out.append(style)
        style = have[style].get("drawn_by")
    return out


def shared(style, folder):
    """The lib/ or art/ folders of a look and of the looks below it. Every video in that look can use what is in them."""
    return [str(STYLES / s / folder) for s in chain(style) if (STYLES / s / folder).is_dir()]


def maker(style):
    """The nearest look that brings code of its own. New looks and ideas are built on that one."""
    return next(s for s in chain(style) if (STYLES / s / "lib").is_dir() or (STYLES / s / "run.py").exists())


def runner(style):
    """The run.py that draws this look: draw(project, frames, out_dir, width, fast) writes 00000.png ... into out_dir."""
    from importlib.util import module_from_spec, spec_from_file_location
    style = chain(style)[-1]
    f = STYLES / style / "run.py"
    if not f.exists():
        raise SystemExit(f'Nothing draws the style "{style}": it has no run.py, and no "drawn_by" in its style.json.')
    spec = spec_from_file_location(f"vss_style_{style}", f)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def new(name, style):
    if style not in styles():
        raise SystemExit(f'There is no style called "{style}". You have: {", ".join(styles())}')
    dst = VIDEOS / name
    if dst.exists():
        raise SystemExit(f"{dst} already exists. Pick another name.")
    shutil.copytree(STYLES / style / "example", dst, ignore=shutil.ignore_patterns("out", "__pycache__"))
    p = dst / "project.json"
    text = p.read_text(encoding="utf-8")
    p.write_text(re.sub(r'\n\s*"speed": [\d.]+,', "", text), encoding="utf-8")      # without one, the narrator finds the right pace by itself
    return dst


LOOK = """# {title}

The rules of this look. Fill in every line before drawing anything, and keep to it in every video.

- **In one sentence:**
- **Why {base} draws it:**
- **Shapes and people:** head, body, eyes, hands. What makes them recognisable as a black shadow?
- **Colours:** four or five, with their numbers. Which one is only for the hero?
- **Light:** where from, how hard, what colour are the shadows?
- **Lines and surfaces:**
- **Camera:** how high, how close, how it moves, how often it cuts.
- **Movement:** what do people do with their bodies here that they do in no other look?
- **Captions and sound:**
- **Learned from the reference:** pace, structure, energy.
- **Ours, not theirs:** the characters, the places, the jokes and at least two things in the picture that the reference never does.
"""


def new_look(name, base, idea=None):
    """A new look on an existing one: its own characters, colours, light, camera and rules, drawn by the same code.
    idea = "study/idea": the art style the person picked. Its test scene and its words come along."""
    told = {}
    if idea:
        src = STYLES.parent / "studies" / Path(idea).parent / "ideas" / Path(idea).name
        if not (src / "idea.json").exists():
            raise SystemExit(f"There is no idea called {idea}. Write it as study/idea.")
        told, base = json.loads((src / "idea.json").read_text(encoding="utf-8")), json.loads((src / "project.json").read_text(encoding="utf-8"))["style"]
    if base not in styles():
        raise SystemExit(f'There is no style called "{base}". You have: {", ".join(styles())}')
    dst = STYLES / name
    if dst.exists():
        raise SystemExit(f"{dst} already exists. Pick another name.")
    base = maker(base)
    shutil.copytree(STYLES / base / "example", dst / "example", ignore=shutil.ignore_patterns("out", "__pycache__"))
    title = name.replace("-", " ").capitalize()
    (dst / "style.json").write_text(json.dumps({"title": title, "about": "write one sentence here", "drawn_by": base, "needs": styles()[base].get("needs", [])}, indent=1), encoding="utf-8")
    rules = LOOK.format(title=told.get("title") or title, base=base)
    if told:
        rules = rules.replace("- **In one sentence:**", "- **In one sentence:** " + told.get("sentence", ""))
        rules = rules.replace("- **Learned from the reference:** pace, structure, energy.", "- **Learned from the references:** " + "; ".join(f"{k}: {v}" for k, v in told.get("takes", {}).items() if v))
        rules = rules.replace("- **Ours, not theirs:**", f"- **New, and in every video:** {told.get('new', '')}\n- **Ours, not theirs:**")
        if (src / "scene.py").exists():
            shutil.copy(src / "scene.py", dst / "test-picture.py")
        if (src / "art").is_dir():                                    # ink: the drawings and the code that made them belong to the look
            shutil.copytree(src / "art", dst / "test-art")
            if (src / "make_art.py").exists():
                shutil.copy(src / "make_art.py", dst / "make_art.py")
        for f in src.glob("picture.*"):
            shutil.copy(f, dst / f.name)
    (dst / "LOOK.md").write_text(rules, encoding="utf-8")
    p = dst / "example" / "project.json"
    p.write_text(p.read_text(encoding="utf-8").replace(f'"style": "{base}"', f'"style": "{name}"'), encoding="utf-8")
    return dst
