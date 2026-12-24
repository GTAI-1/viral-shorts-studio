"""Tells the AI assistants on this computer where the studio is, so the person can ask for a new Short in any chat.
One small text file per assistant, in the folder where that assistant looks for skills. `connect --remove` takes them away again."""
from pathlib import Path

from .env import CMD, ROOT

NAME = "viral-shorts-studio"
MARK = "<!-- written by Viral Shorts Studio -->"
#        name, the folder that shows it is used here, where its skills go
PLACES = (("Claude Code", ".claude", ".claude/skills"), ("Codex", ".codex", ".agents/skills"), ("Antigravity", ".gemini", ".gemini/config/skills"))
NOTE = """---
name: {name}
description: Make animated vertical Shorts on this computer (blocky 3D, cartoon 3D, ink drawings, ketchup people, painted film-title cut-outs, history cartoons), free and without AI video. Studies channels, mixes them into new art styles, writes, speaks, animates and renders. Use it when the person wants an animated Short, a new animation style, a style like a channel's, or names Viral Shorts Studio.
---
{mark}
The studio is installed in `{root}`.
Read `{root}/AGENTS.md` and follow it. All its commands work from anywhere with the full path: `{cmd}`.
"""


def connect(remove=False):
    done = []
    for who, sign, skills in PLACES:
        if not (Path.home() / sign).is_dir():
            continue
        f = Path.home() / skills / NAME / "SKILL.md"
        if f.exists() and MARK not in f.read_text(encoding="utf-8"):
            print(f"  {who} already has something else called {NAME}. Left alone.")
            continue
        if remove:
            if f.exists():
                f.unlink()
                if not any(f.parent.iterdir()):
                    f.parent.rmdir()
                done.append(who)
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(NOTE.format(name=NAME, mark=MARK, root=ROOT, cmd=ROOT / CMD.lstrip("./\\")), encoding="utf-8")
        done.append(who)
    if done:
        print(f"  {', '.join(done)} {'no longer knows' if remove else 'can now find'} the studio{'' if remove else ' in any chat'}.")
    return done
