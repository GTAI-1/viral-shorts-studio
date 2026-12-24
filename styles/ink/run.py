"""Draws ink scenes on the graphics card. A scene is a function frame(t, hold) -> (layers, camera, samples)."""
import sys
from pathlib import Path

from vss.project import shared
from vss.workers import share

LIB = Path(__file__).resolve().parent / "lib"


def _open(folder, width, sharp, libs, arts):
    import importlib.util
    sys.path[:0] = [folder, *libs, str(LIB)]
    import kit
    import stage
    spec = importlib.util.spec_from_file_location("scene", Path(folder) / "scene.py")
    scene = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scene)
    st = stage.Stage(width, width * 16 // 9, sharp)
    for a in [*reversed(arts), Path(folder) / "art"]:         # the look's own drawings first, a video can replace any of them
        kit.load_art(st, a)
    return st, scene.setup(st)


def work(job):
    folder, frames, out, width, fast, fps, cuts, libs, arts = job
    import cv2
    import numpy as np
    st, frame = _open(folder, width, 1.0 if fast else 1.5, libs, arts)
    h = width * 16 // 9
    y, x = np.mgrid[-1:1:h * 1j, -1:1:width * 1j]
    corners = (1 - .20 * np.clip(np.hypot(x * .8, y) - .62, 0, 1) ** 1.5).astype(np.float32)[..., None]
    for f in frames:
        t = f / fps + .002
        layers, cam, n = frame(t, t)
        n, shutter = max(1, n // 2) if fast else n, .5 / fps
        if any(t < c <= t + shutter for c in cuts):
            n = 1                                             # never blur across a cut
        pic = 0
        for j in range(n):                                    # the camera blurs, the drawing holds still inside one frame
            layers, cam, _ = frame(t + j / n * shutter, t)
            pic = pic + np.clip(st.render(layers, cam), 0, 1) ** 2
        pic = np.clip((pic / n) ** .5, 0, 1)
        pic = (pic + .2 * (pic - pic * pic) * (pic - .35)) * corners
        cv2.imwrite(f"{out}/{f:05d}.png", (np.clip(pic[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return len(frames)


def draw(project, frames, out_dir, width, fast):
    look = shared(project.style, "lib"), shared(project.style, "art")
    jobs = [(str(project.dir), frames[i:i + 24], str(out_dir), width, fast, project.fps, project.between, *look) for i in range(0, len(frames), 24)]
    share("ink", jobs, len(frames), small=len(frames) < 24)
