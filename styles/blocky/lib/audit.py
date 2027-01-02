# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks a blocky scene in Blender without drawing it. Finds the five things that ruin a render: a jump inside one shutter
(a see-through ghost), a hidden face, something pressed against the lens, a body through a thing, and a foot that slides."""
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import block

BASE = lambda o: o.name.split(".")[0]
FEET = ("legR", "legL", "footR", "footL", "fR", "fL", "bR", "bL")
_mesh = {}


def _tree(o, shrink=.88):
    """The object slightly smaller, so that touching is fine and going through is not."""
    if o.data.name not in _mesh:
        m = o.data
        m.calc_loop_triangles()
        v, f = np.empty(len(m.vertices) * 3), np.empty(len(m.loop_triangles) * 3, int)
        m.vertices.foreach_get("co", v)
        m.loop_triangles.foreach_get("vertices", f)
        v = v.reshape(-1, 3)
        c = (v.min(0) + v.max(0)) / 2
        _mesh[o.data.name] = (c + (v - c) * shrink, f.reshape(-1, 3).tolist())
    v, f = _mesh[o.data.name]
    w = np.array(o.matrix_world)
    return BVHTree.FromPolygons((v @ w[:3, :3].T + w[:3, 3]).tolist(), f)


def _face(person, cam, graph, people):
    """V visible, o something in front, b turned away, x out of the picture, . not there"""
    head, sc = person.o["head"], bpy.context.scene
    if head.hide_render or not hasattr(person, "W"):
        return "."
    h = person.W["head"] @ Matrix.Translation((0, -.66, 0))
    p, eye = h.translation, cam.o.matrix_world.translation
    u = world_to_camera_view(sc, cam.o, p)
    if u.z < 0 or not (.02 < u.x < .98 and .02 < u.y < .99):
        return "x"
    if (h.to_3x3() @ Vector((0, -1, 0))).dot(eye - p) < 0:
        return "b"
    start, d = eye.copy(), (p - eye).normalized()
    for _ in range(20):
        hit, at, _, _, o, _ = sc.ray_cast(graph, start, d)
        if not hit or (at - eye).length > (p - eye).length - .15:
            return "V"
        if o.hide_render or people.get(o.name) is person or not o.visible_shadow:
            start = at + d * .01
            continue
        return "o"
    return "V"


def run(frame, cam, frames, cuts, expected=()):
    sc, notes = bpy.context.scene, []
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.visible_shadow and len(o.data.vertices) < 60000]
    people = {o.name: p for p in block.PEOPLE for o in list(p.o.values()) + list(p.props.values())}
    ghosts, lens, through, faces = {}, {}, {}, {p.name: "" for p in block.PEOPLE}
    slides, last = {}, {}
    for f in frames:
        t, snaps = f / block.FPS, []
        if not any(abs(t - c) < .5 / block.FPS for c in cuts):
            for d in (-.21, -.07, .07, .21):
                frame((f + d) / block.FPS)
                snaps.append([(np.array(o.matrix_world), o.hide_render) for o in objs + [cam.o]])
            for i, o in enumerate(objs + [cam.o]):
                hidden = {s[i][1] for s in snaps}
                if hidden == {True}:
                    continue
                pts = [s[i][0] @ np.array([[0, 0, 0, 1], [1, 0, 0, 1], [0, 0, 1, 1]]).T for s in snaps]
                steps = sorted(np.abs(b - a)[:3].max() for a, b in zip(pts, pts[1:]))
                if len(hidden) > 1 or (steps[2] > .22 and steps[2] > 4 * steps[1] + .10):
                    ghosts.setdefault(BASE(o), []).append(t)
        frame(t)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        for p in block.PEOPLE:
            faces[p.name] += _face(p, cam, graph, people)
            for n in [n for n in p.o if n in FEET and hasattr(p, "W") and not p.o[n].hide_render]:
                now, before = p.W[n] @ Vector((0, 0, -1 if n[:3] == "leg" else 0)), last.get((p.name, n))
                last[p.name, n] = now.copy()
                if before is None or any(abs(t - c) < 1.5 / block.FPS for c in cuts):
                    continue
                flat = p.W[n].to_3x3().normalized().col[2].z > .985                  # the sole is on the ground, and stays there
                if flat and abs(now.z - before.z) < .012 and (now - before).length > .07:
                    slides.setdefault(p.name, []).append(t)
        eye, corner = cam.o.matrix_world.translation, cam.c.view_frame(scene=sc)
        for x in (.1, .5, .9):
            for y in (.1, .5, .9):
                q = cam.o.matrix_world @ (corner[2].lerp(corner[1], x).lerp(corner[3].lerp(corner[0], x), y))
                hit, at, _, _, o, _ = sc.ray_cast(graph, eye, (q - eye).normalized())
                if hit and (at - eye).length < .8 and not o.hide_render:
                    lens.setdefault(BASE(o), []).append(t)
        if f % 3 == 0:
            shown = [o for o in objs if not o.hide_render and o.visible_shadow and BASE(o) not in expected]
            box = [np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in shown]
            lo, hi = np.array([b.min(0) for b in box]), np.array([b.max(0) for b in box])
            for i, o in enumerate(shown):
                if o.name not in people:
                    continue
                for j in np.nonzero(((lo[i] + .06 < hi) & (hi[i] - .06 > lo)).all(1))[0]:
                    q = shown[j]
                    if people.get(q.name) is people[o.name] or (q.name in people and j < i):
                        continue
                    if _tree(o).overlap(_tree(q)):
                        through.setdefault(f"{BASE(o)} and {BASE(q)}", []).append(t)
    span = lambda v: f"{v[0]:.2f}s" + (f" to {v[-1]:.2f}s" if len(v) > 1 else "")
    for k, v in ghosts.items():
        notes.append(f"{k} jumps while the shutter is open, it will look see-through ({span(v)})")
    for k, v in lens.items():
        notes.append(f"{k} is right against the lens ({span(v)})")
    for k, v in slides.items():
        if len(v) > 3:
            notes.append(f"{k}'s feet slide over the ground ({span(v)}). Lift one foot at a time, see walk() in animals.py")
    for k, v in through.items():
        notes.append(f"{k} go through each other ({span(v)})")
    for n in notes:
        print("NOTE", n, flush=True)
    for k, v in faces.items():
        print("GOOD", f"{k}'s face is visible in {v.count('V') * 100 // max(1, len(v))} % of the pictures", flush=True)
