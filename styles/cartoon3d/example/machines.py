"""Plane, cars and wheels: Blender-prepared meshes placed and animated per frame."""

from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

import numpy as np

from toon.core import V, eye3, rot, tilt, roll, smooth_profile, unit
from street import ROW, boxes, quad

ASSETS = Path(__file__).parent / "assets"
CABIN = {"fuselage": ((-.84, .86, -1.50), (.84, 2.99, 1.16)), "body": ((-.77, .44, -1.62), (.77, 1.93, 1.04))}


@lru_cache(None)
def _npz(name):
    z = np.load(ASSETS / f"{name}.npz")
    out = {}
    for k in {k[:-2] for k in z.files}:
        v, n, i = z[f"{k}_v"].astype(np.float32), z[f"{k}_n"].astype(np.float32), z[f"{k}_i"].astype(np.int32)
        inner = np.zeros(len(v), np.float32)
        if k in CABIN:                                     # cabin lining: faces that look at the cabin centre
            lo, hi = CABIN[k]
            tri = v[i].mean(1)
            c = np.array([0, (lo[1] + hi[1]) / 2, 0], np.float32)
            c = np.repeat(c[None], len(tri), 0)
            c[:, 2] = np.clip(tri[:, 2], lo[2] + .5, hi[2] - .5)
            fn = np.cross(v[i[:, 1]] - v[i[:, 0]], v[i[:, 2]] - v[i[:, 0]])
            fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
            d = c - tri
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            face = ((tri > lo) & (tri < hi)).all(1) & ((fn * d).sum(1) > .15)
            # split shared vertices so the flag stays per triangle
            v, n, inner = v[i.ravel()], n[i.ravel()], np.repeat(face, 3).astype(np.float32) * 20.0
            i = np.arange(len(v), dtype=np.int32)
        out[k] = (v, n, i.ravel(), inner)
    return out


def part(m, mesh, name, pos, R, mat, seed=0.0, scale=1.0, squash=None):
    v, n, i, inner = _npz(mesh)[name]
    a = np.empty((len(v), 11), np.float32)
    R32 = np.asarray(R, np.float32)
    a[:, :3] = (v * np.float32(scale)) @ R32.T + np.asarray(pos, np.float32)
    a[:, 3:6] = n @ R32.T
    a[:, 6:9] = v
    a[:, 9] = mat
    a[:, 10] = seed + inner
    m.v.append(a)
    m.i.append((i + m.count).astype(np.int32))
    m.count += len(v)


WHEELS = ((.86, 1.45), (-.86, 1.45), (.86, -1.45), (-.86, -1.45))


def car(m, pos, yaw, colour=0, roll_angle=0.0, steer=0.0, pitch=0.0, lean=0.0, lights=True, taxi=False, scale=1.12):
    """Round 1950s sedan. Body pitches/leans on its springs; wheels stay on the road."""
    p = np.asarray(pos, float)
    Ry = rot(yaw)
    B = Ry @ roll(lean) @ tilt(pitch)
    lift = V(0, .40, 0) * scale
    bp = p + lift - B @ lift
    part(m, "car", "body", bp, B, 98, colour, scale)
    part(m, "car", "chrome", bp, B, 100, 0.0, scale)
    part(m, "car", "lamps", bp, B, 103 if lights else 100, 1.0, scale)
    part(m, "car", "tails", bp, B, 103 if lights else 91, 2.0 if lights else 4.0, scale)
    for x, z in WHEELS:
        c = p + Ry @ (V(x, .40, z) * scale)
        W = Ry @ (rot(steer) if z > 0 else eye3) @ tilt(roll_angle)
        part(m, "wheel", "tire", c, W, 101, 1.0, scale)
        part(m, "wheel", "hub", c, W, 100, 0.0, scale)
    for s in (-1, 1):                                                              # slim chrome corner pillars
        for a, b in (((.60, 1.84, .50), (.74, 1.16, .93)), ((.56, 1.82, -1.12), (.72, 1.18, -1.44))):
            m.rod(bp + B @ (V(s * a[0], a[1], a[2]) * scale), bp + B @ (V(s * b[0], b[1], b[2]) * scale), .040 * scale, 100, n=12)
    # bench and wheel
    boxes(m, [bp + B @ (V(0, .92, -.52) * scale)], [np.array((1.36, .62, .20)) * scale], 109, 1.0, B)
    if taxi:
        boxes(m, [bp + B @ (V(0, 2.09, -.15) * scale)], [np.array((.80, .24, .30)) * scale], 93, 0.0, B)
        for q in (-1, 1):
            quad(m, bp + B @ (V(0, 2.09, -.15 + q * .158) * scale), B @ V(q, 0, 0), B @ V(0, 1, 0), .76 * scale, .21 * scale, 106, ROW["TAXI"] + 192.0)
    return bp, B


HUB_Y = 1.40


def plane(m, pos, yaw, pitch=0.0, bank=0.0, prop=0.0, wheel_spin=0.0, squat=0.0, aileron=0.0, rudder=0.0, flap=0.0):
    """Place the plane with its main wheels at `pos`. Returns (origin, basis) for attaching the pilot."""
    p = np.asarray(pos, float)
    B = rot(yaw) @ roll(bank) @ tilt(pitch)
    # pitch and bank pivot on the main axle; springs let the body sit down a little
    o = p + V(0, .42 - squat, 0) - B @ V(0, .42, .62)
    for nm, sd in (("fuselage", 0.0), ("wing", 1.0), ("stab", 2.0), ("fin", 3.0)):
        part(m, "plane", nm, o, B, 99, sd)
    X = lambda x, y, z: o + B @ V(x, y, z)
    for s in (-1, 1):
        # wing struts, jury strut, gear leg and wheel
        for a, b, r in ((X(s * .55, .98, .42), X(s * 3.38, 3.10, .30), .055), (X(s * .55, .98, .28), X(s * 3.34, 3.10, -.25), .036),
                        (X(s * 2.15, 2.10, .33), X(s * 2.15, 3.08, .22), .018)):
            m.rod(a, b, r, 100, n=20)
        # cuffs where the struts meet the hull and the wing
        m.ball(X(s * .845, 1.20, .32), (.075, .105, .24), 100, R=B @ roll(s * .10), n=24, m=16)
        m.ball(X(s * 3.27, 3.03, .04), (.17, .05, .42), 100, R=B, n=24, m=16)
        hub = p + rot(yaw) @ (roll(bank * .3) @ V(s * 1.42, .42, 0.0))
        knee = X(s * .30, 1.00, .60)
        for q in range(5):
            t0, t1 = q / 5, (q + 1) / 5
            c = lambda t: knee * (1 - t) + hub * t + B @ V(s * .16 * sin(pi * t), .10 * sin(pi * t), 0)
            m.rod(c(t0), c(t1), .062 - .008 * q, 100, n=12)
        W = rot(yaw) @ tilt(wheel_spin)
        part(m, "wheel", "tire", hub, W, 101, 1.0, 1.05)
        part(m, "wheel", "hub", hub, W, 100, 0.0, 1.05)
        # exhausts, ailerons
        m.rod(X(s * .34, .86, 1.75), X(s * .36, .70, 1.55), .055, 100, n=10)
        A = B @ tilt(s * aileron)
        boxes(m, [X(s * 3.95, 3.10, -.66) + A @ V(0, 0, -.16)], [(2.0, .045, .34)], 99, 1.0, A)
        F = B @ tilt(-flap)
        boxes(m, [X(s * 1.95, 3.06, -.66) + F @ V(0, 0, -.16)], [(1.75, .045, .34)], 99, 1.0, F)
        # window frames
        for z0, z1, y0, y1 in ((-.40, .80, 1.78, 2.80), (-1.30, -.54, 1.86, 2.78)):
            m.rod(X(s * .905, y0 - .01, z0), X(s * .905, y0 - .01, z1), .018, 100, n=6)
    # tail wheel
    m.rod(X(0, 1.52, -5.0), X(0, 1.14, -5.35), .035, 100, n=8)
    tw = X(0, 1.02, -5.42)
    part(m, "wheel", "tire", tw, B @ tilt(wheel_spin * 2.2), 101, 0.0, .40)
    part(m, "wheel", "hub", tw, B @ tilt(wheel_spin * 2.2), 100, 0.0, .40)
    # spinner and two-blade propeller
    c = X(0, HUB_Y, 2.72)
    A = B @ tilt(pi / 2)
    r_s, y_s = smooth_profile([.255, .25, .21, .12, .012], [-.10, .06, .22, .34, .40], rings=18)
    m.shape(c, r_s, y_s, 100, R=A, n=36)
    P = B @ roll(prop)
    for s in (-1, 1):
        t = np.linspace(0, 1, 12)
        rr = .10 + 1.10 * t
        ch = .145 * (np.sin(np.clip(t * 1.04, 0, 1) * pi) ** .45 * .75 + .25 * (1 - t))
        tw_a = 0.95 - .62 * t
        ring = []
        for k in range(12):
            ca, sa = cos(tw_a[k]), sin(tw_a[k])
            ring.append([(rr[k] * s, 0, 0) + np.array([0, ca * a * ch[k] - sa * b * .022, sa * a * ch[k] + ca * b * .022])
                         for a, b in ((-1, 0), (-.5, 1), (.5, 1), (1, 0), (.5, -1), (-.5, -1), (-1, 0))])
        g = np.array(ring)
        g = g @ P.T + c + B @ V(0, 0, .02)
        m.add(g[:11], 100)
        m.add(g[10:], 110, seed=9.0)
    # cabin: panel, seat back, yoke
    boxes(m, [X(0, 1.72, .98)], [(1.45, .36, .10)], 109, 2.0, B)
    boxes(m, [X(.12, 1.62, -.78)], [(1.15, 1.10, .16)], 109, 1.0, B)
    for q in range(3):
        m.ball(X(-.42 + .36 * q, 1.74, .92), (.11, .11, .03), 103, seed=0.0, R=B, n=12, m=8)
    return o, B
