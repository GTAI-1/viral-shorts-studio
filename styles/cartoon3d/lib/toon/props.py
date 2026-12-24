"""High-craft beveled mechanical props, vintage gauges, decals, snow caps, icicles & practical lanterns."""

from math import cos, pi, radians, sin

import numpy as np

from .core import V, align, eye3, lerp, roll, rot, tilt, unit


def decal_quad(m, pos, w, h, slot, R=eye3):
    """Single crisp front-facing (normal +Z in local space, rotated by R) printed decal quad (mat 61)."""
    hw, hh = w * 0.5, h * 0.5
    local_p = np.array([
        [[-hw, -hh, 0.0], [hw, -hh, 0.0]],
        [[-hw, hh, 0.0], [hw, hh, 0.0]],
    ], dtype=float)
    uv = np.array([
        [[0.0, 0.0, 1.0], [1.0, 0.0, 1.0]],
        [[0.0, 1.0, 1.0], [1.0, 1.0, 1.0]],
    ], dtype=float)
    R_a = np.asarray(R, dtype=float)
    n_vec = unit(R_a @ V(0.0, 0.0, 1.0))
    n = np.broadcast_to(n_vec, local_p.shape).copy()
    m.add(local_p @ R_a.T + np.asarray(pos, dtype=float), 61, seed=float(slot), n=n, uv=uv, closed=False)


def beveled_box(m, pos, size, mat_id=60, seed=0.0, R=eye3, bevel=0.04, uv_scale=0.38):
    """Chamfered 3D box with 12 slim angled edge strips catching crisp specular rim highlights."""
    sx, sy, sz = (float(size[0]), float(size[1]), float(size[2]))
    b = min(float(bevel), sx * 0.22, sy * 0.22, sz * 0.22)
    p = np.asarray(pos, dtype=float)
    R_a = np.asarray(R, dtype=float)
    # 3 overlapping inner core slabs forming crisp clean outer planes
    m.box(p, (sx - 2 * b, sy, sz - 2 * b), mat_id, seed=seed, R=R_a)
    m.box(p, (sx, sy - 2 * b, sz - 2 * b), mat_id, seed=seed, R=R_a)
    m.box(p, (sx - 2 * b, sy - 2 * b, sz), mat_id, seed=seed, R=R_a)
    # 12 rotated edge chamfer strips
    cw = b * 1.42
    for cy_s in (-1.0, 1.0):
        for cz_s in (-1.0, 1.0):
            m.box(p + R_a @ V(0.0, cy_s * (sy * 0.5 - b * 0.5), cz_s * (sz * 0.5 - b * 0.5)), (sx - 2 * b, cw, b * 0.72), mat_id, seed=seed, R=R_a @ tilt(pi * 0.25 * cy_s * cz_s))
    for cx_s in (-1.0, 1.0):
        for cz_s in (-1.0, 1.0):
            m.box(p + R_a @ V(cx_s * (sx * 0.5 - b * 0.5), 0.0, cz_s * (sz * 0.5 - b * 0.5)), (b * 0.72, sy - 2 * b, cw), mat_id, seed=seed, R=R_a @ rot(pi * 0.25 * cx_s * cz_s))
    for cx_s in (-1.0, 1.0):
        for cy_s in (-1.0, 1.0):
            m.box(p + R_a @ V(cx_s * (sx * 0.5 - b * 0.5), cy_s * (sy * 0.5 - b * 0.5), 0.0), (b * 0.72, cw, sz - 2 * b), mat_id, seed=seed, R=R_a @ roll(pi * 0.25 * cx_s * cy_s))


def rivet_strip(m, a, b, count=8, r=0.028, mat_id=60, seed=3.0):
    """Line of 3D metallic rivet domes along hull/panel seams."""
    p0 = np.asarray(a, dtype=float)
    p1 = np.asarray(b, dtype=float)
    for i in range(max(2, count)):
        m.ball(lerp(p0, p1, i / float(max(1, count - 1))), r, mat_id, seed=seed, n=8, m=6)


def louver_panel(m, pos, w, h, slats=7, R=eye3):
    """Recessed dark steel vent bezel containing crisp angled 3D louver slats (tile 3 + tile 6)."""
    p = np.asarray(pos, dtype=float)
    R_a = np.asarray(R, dtype=float)
    m.box(p - R_a @ V(0.0, 0.0, 0.04), (w + 0.14, h + 0.14, 0.08), 60, seed=3.0, R=R_a)
    m.box(p - R_a @ V(0.0, 0.0, 0.01), (w, h, 0.04), 60, seed=6.0, R=R_a)
    for i in range(slats):
        fy = -h * 0.42 + i * (h * 0.84 / max(1, slats - 1))
        m.box(p + R_a @ V(0.0, fy, 0.03), (w - 0.06, h / max(2, slats * 1.9), 0.055), 60, seed=3.0, R=R_a @ tilt(0.38))


def snow_cap(m, pos, w, d, h=0.22, R=eye3, seed=0.0):
    """Organic multi-lobe snow pillow perched naturally on roofs, eaves, and windowsills."""
    p = np.asarray(pos, dtype=float)
    R_a = np.asarray(R, dtype=float)
    rng = np.random.default_rng(int(round(abs(seed) * 100.0 + abs(p[0]) * 13.0 + abs(p[2]) * 7.0)))
    n_lobes = max(3, int(round(max(w, d) * 1.8)))
    for i in range(n_lobes):
        u = (i + 0.5) / float(n_lobes) - 0.5
        if w >= d:
            off = V(u * w * 0.90, float(rng.uniform(-0.02, 0.04)), float(rng.uniform(-d * 0.12, d * 0.12)))
            rad = (max(0.18, w / n_lobes * 0.88), h * float(rng.uniform(0.75, 1.25)), d * float(rng.uniform(0.46, 0.62)))
        else:
            off = V(float(rng.uniform(-w * 0.12, w * 0.12)), float(rng.uniform(-0.02, 0.04)), u * d * 0.90)
            rad = (w * float(rng.uniform(0.46, 0.62)), h * float(rng.uniform(0.75, 1.25)), max(0.18, d / n_lobes * 0.88))
        m.ball(p + R_a @ off, rad, 24, seed=seed, R=R_a, n=12, m=8)


def icicle_row(m, a, b, count=10, max_len=0.45, seed=0.0):
    """Row of varied translucent glacial ice cones hanging cleanly straight down (-Y)."""
    p0 = np.asarray(a, dtype=float)
    p1 = np.asarray(b, dtype=float)
    rng = np.random.default_rng(int(round(abs(seed) * 97.0 + abs(p0[0]) * 11.0)))
    for i in range(count):
        if rng.random() < 0.18:
            continue
        u = (i + float(rng.uniform(-0.25, 0.25))) / float(max(1, count - 1))
        top = lerp(p0, p1, float(np.clip(u, 0.0, 1.0)))
        ln = max_len * float(rng.uniform(0.35, 1.0))
        rad = max(0.018, ln * 0.105)
        m.shape(top, [0.008, rad * 0.55, rad], [-ln, -ln * 0.35, 0.02], 60, seed=12.0, n=8)


def coiled_spring(m, a, b, radius=0.14, turns=5, wire_r=0.026, mat_id=60, seed=3.0):
    """Sculpted helical steel coil spring for train bogies and suspension assemblies."""
    p0 = np.asarray(a, dtype=float)
    p1 = np.asarray(b, dtype=float)
    d = unit(p1 - p0)
    ref = V(0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else V(0.0, 1.0, 0.0)
    u_ax = unit(np.cross(d, ref))
    v_ax = np.cross(d, u_ax)
    n_pts = turns * 8 + 1
    pts = [lerp(p0, p1, i / float(n_pts - 1)) + (u_ax * cos(i / float(n_pts - 1) * turns * 2.0 * pi) + v_ax * sin(i / float(n_pts - 1) * turns * 2.0 * pi)) * radius for i in range(n_pts)]
    for i in range(len(pts) - 1):
        m.rod(pts[i], pts[i + 1], wire_r, mat_id, seed=seed, n=6)


def vintage_gauge(m, pos, radius, decal_slot, needle_deg=0.0, R=eye3, snow_cap_on=False):
    """Brass-bezel vintage thermometer or fuel gauge with printed decal face and 3D needle."""
    p = np.asarray(pos, dtype=float)
    R_a = np.asarray(R, dtype=float)
    # Dark iron cylindrical casing + brass bezel ring
    m.shape(p - R_a @ V(0.0, 0.0, 0.14), [radius * 1.08, radius * 1.08], [0.0, 0.24], 60, seed=3.0, R=R_a @ tilt(pi * 0.5), n=28)
    m.shape(p + R_a @ V(0.0, 0.0, 0.06), [radius * 1.02, radius * 1.09, radius * 1.02], [-0.04, 0.02, 0.08], 60, seed=5.0, R=R_a @ tilt(pi * 0.5), n=28)
    # Crisp printed circular dial face sitting inside bezel
    decal_quad(m, p + R_a @ V(0.0, 0.0, 0.125), radius * 1.92, radius * 1.92, decal_slot, R=R_a)
    # 3D crimson needle pivoting from center
    nr = R_a @ roll(radians(needle_deg))
    m.box(p + nr @ V(0.0, radius * 0.34, 0.155), (radius * 0.055, radius * 0.68, 0.024), 60, seed=0.0, R=nr)
    m.ball(p + R_a @ V(0.0, 0.0, 0.165), radius * 0.085, 60, seed=5.0, n=12, m=8)
    if snow_cap_on:
        snow_cap(m, p + R_a @ V(0.0, radius * 1.02, -0.02), radius * 1.35, 0.30, h=0.14, R=R_a, seed=radius)


def vintage_lantern(m, pos, scale=1.0, light_col=(1.8, 0.92, 0.36), light_rad=9.0):
    """Caged brass/iron practical lantern that automatically registers a warm point light."""
    p = np.asarray(pos, dtype=float)
    s = float(scale)
    m.rod(p + V(0.0, 0.42 * s, 0.0), p + V(0.0, 0.24 * s, 0.0), 0.02 * s, 60, seed=3.0, n=6)
    m.shape(p + V(0.0, 0.14 * s, 0.0), [0.24 * s, 0.10 * s, 0.02 * s], [0.0, 0.10 * s, 0.14 * s], 60, seed=3.0, n=14)
    m.ball(p + V(0.0, -0.02 * s, 0.0), 0.11 * s, 52, n=12, m=8)
    m.shape(p + V(0.0, -0.18 * s, 0.0), [0.14 * s, 0.18 * s], [0.0, 0.05 * s], 60, seed=5.0, n=12)
    m.lights.append((p.tolist(), tuple(float(c) for c in light_col), float(light_rad)))
