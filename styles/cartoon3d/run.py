"""Draws cartoon 3D scenes on the graphics card. scene.py has a Scene called `scene`; its time starts at "scene_from" in project.json."""
import sys
from pathlib import Path

from vss.project import shared
from vss.workers import share

LIB = Path(__file__).resolve().parent / "lib"


def _scene(folder, libs):
    import importlib.util
    sys.path[:0] = [str(folder), *libs, str(LIB)]
    spec = importlib.util.spec_from_file_location("scene", Path(folder) / "scene.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.scene


def work(job):
    folder, frames, out, width, fast, start, libs = job
    import cv2
    import numpy as np
    np.seterr(over="ignore")
    scene = _scene(folder, libs)
    from toon.renderer import Renderer
    r = Renderer(scene, width, fast)
    for f in frames:
        cv2.imwrite(f"{out}/{f:05d}.png", r.draw(f + start), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return len(frames)


def _start(project):
    return round(project.cfg.get("scene_from", 0) * project.fps)


def draw(project, frames, out_dir, width, fast):
    size = 40
    jobs = [(str(project.dir), frames[i:i + size], str(out_dir), width, fast, _start(project), shared(project.style, "lib")) for i in range(0, len(frames), size)]
    share("cartoon3d", jobs, len(frames), small=len(frames) < 24)


def audit(project):
    scene = _scene(project.dir, shared(project.style, "lib"))
    from toon.audit import audit as look
    return look(scene, _start(project), _start(project) + project.total)
