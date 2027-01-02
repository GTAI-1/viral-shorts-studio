# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs inside Blender: draws the pictures the studio asks for, or checks the scene without drawing (--audit)."""
import importlib.util
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import block

job = json.loads(sys.argv[sys.argv.index("--") + 1])
sys.path.append(job["root"])                                       # for vss.timing
sys.path[:0] = [job["scene"], *job.get("libs", [])]
spec = importlib.util.spec_from_file_location("scene", os.path.join(job["scene"], "scene.py"))
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
look = getattr(scene, "LOOK", {})

if job.get("audit"):
    import audit
    block.setup("BLENDER_EEVEE", pct=25, spp=1, blur=0)
    cam = block.Cam()
    audit.run(scene.build(cam), cam, job["frames"], job["cuts"], getattr(scene, "HIDDEN_ON_PURPOSE", ()))
else:
    block.setup("EEVEE" if job["fast"] else "CYCLES", pct=job["pct"], spp=job["samples"], **look)
    cam = block.Cam()
    block.go(scene.build(cam), job["frames"], job["out"])
