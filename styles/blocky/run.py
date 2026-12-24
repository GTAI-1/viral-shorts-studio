"""Draws blocky scenes with Blender. scene.py has build(cam) and returns frame(T), which places everything at second T."""
import json
import os
import platform
import subprocess
from pathlib import Path

from vss.env import blender
from vss.project import shared
from vss.workers import share

LIB = Path(__file__).resolve().parent / "lib"


def _run(job, want):
    job = dict(job, root=str(LIB.parents[2]))
    exe, why = blender()
    if not exe:
        raise SystemExit(f"This style needs Blender: {why}. Run the installer, or get it from https://www.blender.org/download/")
    cmd = [exe, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(LIB / "render.py"), "--", json.dumps(job)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (p.stdout + p.stderr).splitlines()
    if p.returncode or not any(x.startswith(want) for x in lines):
        raise SystemExit("Blender stopped:\n" + "\n".join(lines[-15:]))
    return lines


def work(job):
    _run(job, "FRAME")
    return len(job["frames"])


def draw(project, frames, out_dir, width, fast):
    # a fresh Blender for every 40 pictures: a fault can never spread far, and a stopped render loses little
    base = dict(scene=str(project.dir), libs=shared(project.style, "lib"), out=str(out_dir), pct=round(width / 10.8), fast=fast, samples=(16 if width < 1080 else 32) if fast else 28)
    jobs = [dict(base, frames=frames[i:i + 40]) for i in range(0, len(frames), 40)]
    if "VSS_WORKERS" not in os.environ:
        big = platform.system() == "Darwin" and (os.cpu_count() or 1) >= 10
        os.environ["VSS_WORKERS"] = "2" if big else "1"
    share("blocky", jobs, len(frames), small=len(frames) < 24)


def audit(project):
    lines = _run(dict(scene=str(project.dir), libs=shared(project.style, "lib"), audit=True, frames=list(range(project.total)), cuts=project.cuts), "GOOD")
    return [x[5:] for x in lines if x.startswith("NOTE ")], [x[5:] for x in lines if x.startswith("GOOD ")]
