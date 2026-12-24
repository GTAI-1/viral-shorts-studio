# Add a completely new way of drawing

Most new looks do not need this: `MAKE-YOUR-LOOK.md` builds on one that is already here. Use this page when none of them can draw
what you want, for example clay, paper cut-outs with real folds, or pixel art.

A look is a folder in `styles/`. The studio finds it by itself.

```
styles/my-look/
  style.json      {"title": "...", "about": "one sentence", "needs": []}
  run.py          draws the pictures
  lib/            anything run.py needs
  example/        a short finished video: script.txt, voice.wav, words.json, sounds.json, project.json, scene.py
```

`run.py` needs two functions, and may have a third:

```python
from vss.workers import share

def work(job):
    """Draw the pictures in this job and save them as <out>/00012.png. Return how many."""

def draw(project, frames, out_dir, width, fast):
    """Split the pictures into jobs and share them between processes."""
    jobs = [dict(scene=str(project.dir), out=str(out_dir), width=width, frames=frames[i:i + 40]) for i in range(0, len(frames), 40)]
    share("my-look", jobs, len(frames))

def audit(project):
    """Optional. Look for mistakes without drawing. Return (notes, good), two lists of sentences."""
```

- `width` is 540 for a draft and 1080 for the real one. The height is always 16/9 of it.
- The same second must always give the same picture. Pictures are drawn in any order by several processes.
- Voice, captions, sound and checks work by themselves: a look only draws.
- `styles/ink/run.py` is the shortest one to learn from.
- The example is what people see first, and what the assistant learns from. Six seconds, one joke, clean code.
