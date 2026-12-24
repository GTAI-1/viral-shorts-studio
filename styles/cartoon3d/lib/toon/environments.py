"""Procedural high-craft 3D alpine worlds: clock tower, spiral stairs, brass cannon, scalloped pines."""

from math import cos, pi, sin

import numpy as np

from .core import V, eye3, normals, roll, rot, tilt, triangles

# Shared spiral staircase constants so characters lock boots mathematically to treads
STAIR_COUNT = 20
STAIR_Y0 = 1.65
STAIR_DY = 0.305
STAIR_TH0 = -1.78
STAIR_DTH = 0.118
STAIR_R_MID = 2.56
DECK_TOP_Y = 7.56


def stair_pose(tower_origin, idx, side=0):
    """Return (world_pos_on_tread_top, yaw_rad) for spiral stair step index idx."""
    o = np.asarray(tower_origin, dtype=float)
    th = STAIR_TH0 + float(idx) * STAIR_DTH
    r = STAIR_R_MID - 0.15 * float(side)
    y = STAIR_Y0 + float(idx) * STAIR_DY + 0.06
    return o + V(r * sin(th), y, r * cos(th)), th + pi * 0.5


def terrain(m, xs, zs, height_fn, mat_id=20):
    X, Z = np.meshgrid(xs, zs)
    Y = height_fn(X, Z)
    q = np.stack((X, Y, Z), axis=2)
    m.add(q, mat_id, seed=0.0, n=-normals(q, closed=False), closed=False)


def alpine_peaks(m, center=(0.0, -8.0, 0.0), count=36, radius_range=(72.0, 128.0), seed=42):
    rng = np.random.default_rng(seed)
    c = np.asarray(center, dtype=float)
    ang = np.linspace(0.0, 2.0 * pi, 69)
    u = np.linspace(0.0, 1.0, 26)[:, None]
    for j in range(count):
        a = j * 2.39996 + rng.uniform(-0.08, 0.08)
        dist = float(rng.uniform(*radius_range))
        R = rot(a)
        base = c + R[:, 2] * dist
        h = dist * float(rng.uniform(0.32, 0.60))
        rad = float(rng.uniform(24.0, 48.0))
        folds = 1.0 + 0.12 * np.cos(6.0 * ang) + 0.09 * np.sin(11.0 * ang + j) + 0.06 * np.cos(17.0 * ang)
        dr = rad * ((1.0 - u) ** 1.08 * folds + u * (1.0 - u) * np.sin(5.0 * ang + u * 5.0) * 0.22)
        dr[:, -1] = dr[:, 0]
        q = np.stack((dr * np.sin(ang) + u * h * 0.14, u * h + 0.0 * dr, dr * np.cos(ang)), axis=2)
        m.add(q @ R.T + base, 21, seed=float(rng.uniform(0.2, 0.8)), uv=q)


def pine(m, origin, height=5.8, phase=0.0):
    """Lush 6-tier scalloped drooping alpine pine with soft snow pillows."""
    o = np.asarray(origin, dtype=float)
    R = rot(phase)
    m.shape(o, [0.24, 0.20, 0.14, 0.05], [-0.4, height * 0.20, height * 0.56, height * 0.90], 22, seed=phase, R=R, n=12)
    tiers = [
        (0.14, 0.36, 0.32),
        (0.28, 0.50, 0.28),
        (0.41, 0.63, 0.24),
        (0.54, 0.76, 0.19),
        (0.67, 0.89, 0.14),
        (0.79, 1.04, 0.095),
    ]
    ang = np.linspace(0.0, 2.0 * pi, 25)
    for idx, (y0_f, y1_f, r_f) in enumerate(tiers):
        y0 = height * y0_f
        y1 = height * y1_f
        r = height * r_f
        scallop = 1.0 + 0.18 * np.cos(7.0 * ang + idx * 0.9 + phase) + 0.07 * np.sin(14.0 * ang)
        droop = -0.10 * height * (0.5 + 0.5 * np.cos(7.0 * ang + idx * 0.9 + phase)) * 0.35
        q_needle = np.stack(
            (
                np.vstack((r * scallop * np.sin(ang), r * 0.52 * scallop * np.sin(ang), r * 0.04 * np.sin(ang))),
                np.vstack((y0 + droop, np.full_like(ang, y0 + (y1 - y0) * 0.52), np.full_like(ang, y1))),
                np.vstack((r * scallop * np.cos(ang), r * 0.52 * scallop * np.cos(ang), r * 0.04 * np.cos(ang))),
            ),
            axis=2,
        )
        m.add(q_needle @ R.T + o, 23, seed=phase + idx * 0.08, uv=q_needle)
        # Soft snow drape on top two-thirds of scalloped boughs
        q_snow = np.stack(
            (
                np.vstack((r * 0.84 * scallop * np.sin(ang), r * 0.44 * scallop * np.sin(ang), r * 0.04 * np.sin(ang))),
                np.vstack((y0 + (y1 - y0) * 0.28 + droop * 0.5, np.full_like(ang, y0 + (y1 - y0) * 0.64), np.full_like(ang, y1 + 0.09))),
                np.vstack((r * 0.84 * scallop * np.cos(ang), r * 0.44 * scallop * np.cos(ang), r * 0.04 * np.cos(ang))),
            ),
            axis=2,
        )
        m.add(q_snow @ R.T + o, 24, seed=float(idx) * 0.15 + 0.1, uv=q_snow)


def boulder(m, pos, radii=(1.1, 0.72, 0.95), seed=0.0):
    """Smooth high-resolution alpine boulder with soft snow cap (zero low-poly facets)."""
    R = rot(seed * 1.7) @ tilt(seed * 0.25)
    m.ball(pos, radii, 25, seed=seed, R=R, n=26, m=16)
    snow_pos = np.asarray(pos, dtype=float) + V(0.0, radii[1] * 0.54, 0.0)
    m.ball(snow_pos, (radii[0] * 0.78, radii[1] * 0.36, radii[2] * 0.76), 24, seed=seed, R=rot(seed * 1.7), n=20, m=12)


def lantern(m, pos, R=eye3):
    p = np.asarray(pos, dtype=float)
    m.box(p + R @ V(0.0, 0.23, 0.0), (0.32, 0.06, 0.32), 45, R=R)
    m.box(p, (0.20, 0.34, 0.20), 46, R=R)
    m.box(p + R @ V(0.0, -0.20, 0.0), (0.28, 0.05, 0.28), 45, R=R)


def _clock_disc(m, center, radius, R_face):
    """Add flat circular clock face dial (+Z local facing outward) with normalized uv in [-0.5, 0.5]."""
    n_ang = 32
    ang = np.linspace(0.0, 2.0 * pi, n_ang)
    inner = np.stack((np.zeros(n_ang), np.zeros(n_ang), np.zeros(n_ang)), axis=1)
    outer = np.stack((radius * np.sin(ang), radius * np.cos(ang), np.zeros(n_ang)), axis=1)
    q_loc = np.stack((inner, outer), axis=0)
    uv_loc = np.stack((inner * 0.0, np.stack((0.5 * np.sin(ang), 0.5 * np.cos(ang), np.zeros(n_ang)), axis=1)), axis=0)
    n_loc = np.broadcast_to(V(0.0, 0.0, 1.0), q_loc.shape).copy()
    m.add(q_loc @ R_face.T + center, 37, seed=0.0, n=n_loc @ R_face.T, uv=uv_loc, closed=False)


def clock_bell_tower(m, origin, yaw=0.0, bell_swing=0.0):
    """Hero stone clock tower with 2 procedural clock dials, spiral wooden stairs, deck, icicles, and swinging bell."""
    o = np.asarray(origin, dtype=float)
    R = rot(yaw)
    deck_y = DECK_TOP_Y - 0.16

    def box(lp, sz, mat, seed=0.0, lr=eye3):
        m.box(o + R @ V(*lp), sz, mat, seed=seed, R=R @ lr)

    # Smooth 28-sided warm golden-stone cylindrical tower deeply grounded
    m.shape(o, [2.42, 2.28, 2.12, 2.04], [-1.8, 0.0, 3.8, deck_y], 38, seed=0.3, R=R, n=29)
    # Stone cornice molding bands
    m.shape(o, [2.14, 2.22, 2.22, 2.12], [4.15, 4.22, 4.44, 4.50], 38, seed=0.5, R=R, n=29)

    # Two crisp recessed 3D clock faces proud of tower wall, clear of upper spiral stairs!
    for ang_deg in (-62.0, 52.0):
        wr = R @ rot(np.deg2rad(ang_deg))
        c_pos = o + wr @ V(0.0, 5.15, 2.22)
        # Circular timber frame bezel behind clock dial
        m.shape(c_pos - wr @ V(0.0, 0.0, 0.10), [1.16, 1.16, 1.02], [-0.08, 0.08, 0.10], 44, seed=0.35, R=wr @ tilt(pi * 0.5), n=33)
        _clock_disc(m, c_pos + wr @ V(0.0, 0.0, 0.02), 1.04, wr)

    # Proud warm glowing tower windows (ZERO clipping with curved wall!)
    for ang_deg in (-12.0, 88.0, -108.0, 172.0):
        wr = R @ rot(np.deg2rad(ang_deg))
        for wy in (2.35, 3.65):
            r_out = 2.28 if wy < 3.0 else 2.22
            m.box(o + wr @ V(0.0, wy, r_out), (0.68, 0.96, 0.18), 34, seed=0.1, R=wr)
            m.box(o + wr @ V(0.0, wy - 0.54, r_out + 0.06), (0.90, 0.16, 0.28), 44, seed=0.35, R=wr)
            m.box(o + wr @ V(0.0, wy + 0.52, r_out + 0.04), (0.88, 0.14, 0.22), 44, seed=0.25, R=wr)
            m.box(o + wr @ V(0.0, wy, r_out + 0.11), (0.07, 0.94, 0.06), 44, seed=0.45, R=wr)

    # Real 3D wraparound wooden spiral staircase (20 thick plank treads + posts + handrail)
    prev_rail = None
    for idx in range(STAIR_COUNT):
        th = STAIR_TH0 + float(idx) * STAIR_DTH
        tr = R @ rot(th)
        ty = STAIR_Y0 + float(idx) * STAIR_DY
        # Plank tread anchored into tower wall extending cleanly to outer edge
        m.box(o + tr @ V(0.0, ty, STAIR_R_MID), (0.56, 0.12, 1.18), 44, seed=0.15 + 0.35 * ((idx % 3) / 2.0), R=tr)
        # Outer handrail post every 2 steps
        if idx % 2 == 0 or idx == STAIR_COUNT - 1:
            p_bot = o + tr @ V(0.0, ty - 0.08, STAIR_R_MID + 0.54)
            p_top = o + tr @ V(0.0, ty + 0.92, STAIR_R_MID + 0.54)
            m.rod(p_bot, p_top, 0.055, 44, seed=0.2, n=8)
            if idx in (4, 10, 16):
                lantern(m, p_top + V(0.0, 0.24, 0.0), R=tr)
        rail_pt = o + tr @ V(0.0, ty + 0.94, STAIR_R_MID + 0.54)
        if prev_rail is not None:
            m.rod(prev_rail, rail_pt, 0.058, 44, seed=0.35, n=8)
        prev_rail = rail_pt

    # SOLID 36-sided circular dark-walnut timber lookout deck (closed top & bottom caps!)
    m.shape(
        o,
        [0.01, 2.72, 2.98, 2.98, 2.78, 0.01],
        [deck_y - 0.28, deck_y - 0.28, deck_y - 0.14, DECK_TOP_Y, DECK_TOP_Y, DECK_TOP_Y],
        44,
        seed=0.25,
        R=R,
        n=37,
    )
    # 4 heavy corner timber posts + diagonal knee braces supporting higher pitched roof
    roof_y = DECK_TOP_Y + 4.35
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            px, pz = sx * 2.10, sz * 2.10
            box((px, DECK_TOP_Y + 2.18, pz), (0.28, 4.38, 0.28), 44, 0.4)
            p0 = o + R @ V(px, roof_y - 1.05, pz)
            p1 = o + R @ V(px * 0.58, roof_y - 0.10, pz)
            p2 = o + R @ V(px, roof_y - 0.10, pz * 0.58)
            m.rod(p0, p1, 0.085, 44, seed=0.3, n=8)
            m.rod(p0, p2, 0.085, 44, seed=0.3, n=8)

    # Overhead crossbeams
    box((0.0, roof_y - 0.08, 0.0), (4.6, 0.26, 0.26), 44, 0.35)
    box((0.0, roof_y - 0.08, 0.0), (0.26, 0.26, 4.6), 44, 0.35)

    # Hanging amber lanterns on lookout deck
    lantern(m, o + R @ V(1.92, DECK_TOP_Y + 2.85, 2.22), R=R)
    lantern(m, o + R @ V(-1.92, DECK_TOP_Y + 2.85, 2.22), R=R)

    # Overhanging timber pyramid roof + thick sunlit snow cap
    m.shape(o, [4.05, 2.10, 0.12], [roof_y, roof_y + 1.52, roof_y + 2.96], 44, seed=0.45, R=R @ rot(pi / 4.0), n=5)
    m.shape(o, [3.95, 2.04, 0.08], [roof_y + 0.22, roof_y + 1.70, roof_y + 3.16], 24, seed=0.15, R=R @ rot(pi / 4.0), n=5)

    # Crystalline icicles ringing roof eave
    for ix in np.linspace(-2.7, 2.7, 11):
        for side_z in (-2.82, 2.82):
            ic_len = 0.42 + 0.28 * abs(sin(ix * 2.3 + side_z))
            m.shape(o + R @ V(float(ix), roof_y - 0.10 - ic_len * 0.5, side_z), [0.008, 0.068], [0.0, ic_len], 42, R=R, n=8)

    # Swinging sculpted brass bell suspended high above Watchman's head!
    pivot = o + R @ V(-0.35, roof_y - 0.18, -0.35)
    bR = R @ tilt(bell_swing)
    m.rod(pivot, pivot + bR @ V(0.0, -0.58, 0.0), 0.06, 45, n=8)
    bell_c = pivot + bR @ V(0.0, -0.82, 0.0)
    m.shape(bell_c, [0.54, 0.46, 0.30, 0.22, 0.04], [-0.46, -0.32, 0.0, 0.20, 0.30], 48, seed=0.0, R=bR, n=28)
    m.ball(bell_c + bR @ V(0.0, -0.46, 0.0), 0.10, 45, R=bR, n=12, m=8)
    return o + R @ V(0.0, DECK_TOP_Y, 0.0)


def brass_cannon(m, origin, yaw=0.0, pitch=0.22, recoil=0.0):
    """Spoked crimson wooden carriage + recoiling sculpted brass cannon barrel. Returns (muzzle_pos, fuse_pos)."""
    o = np.asarray(origin, dtype=float)
    R = rot(yaw)
    fwd = R @ V(0.0, 0.0, 1.0)
    slide = -fwd * float(recoil)
    c = o + slide

    # Crimson wooden carriage cheeks & cross-beams
    for sx in (-0.30, 0.30):
        m.box(c + R @ V(sx, 0.52, -0.10), (0.14, 0.52, 1.28), 32, seed=0.2, R=R)
        m.box(c + R @ V(sx, 0.36, -0.62), (0.14, 0.28, 0.62), 32, seed=0.2, R=R)
    m.box(c + R @ V(0.0, 0.30, 0.0), (0.64, 0.18, 0.96), 32, seed=0.3, R=R)

    # Two 8-spoke wooden wheels + dark iron tires
    for sx in (-0.42, 0.42):
        wc = c + R @ V(sx, 0.42, 0.08)
        wR = R @ rot(pi * 0.5)
        # Hub & axle
        m.shape(wc, [0.12, 0.12], [-0.08, 0.08], 45, R=wR @ tilt(pi * 0.5), n=12)
        for sp in range(8):
            a = sp * (pi / 4.0)
            p_end = wc + R @ V(0.0, 0.38 * sin(a), 0.38 * cos(a))
            m.rod(wc, p_end, 0.032, 32, n=8)
        # Rim ring
        segs = 20
        for sp in range(segs):
            a0 = sp * (2.0 * pi / segs)
            a1 = (sp + 1) * (2.0 * pi / segs)
            p0 = wc + R @ V(0.0, 0.40 * sin(a0), 0.40 * cos(a0))
            p1 = wc + R @ V(0.0, 0.40 * sin(a1), 0.40 * cos(a1))
            m.rod(p0, p1, 0.048, 45, n=8)

    # Sculpted multi-ring burnished brass cannon barrel pitching around trunnion
    trun = c + R @ V(0.0, 0.78, 0.02)
    bR = R @ tilt(pi * 0.5 - pitch)  # +Y local of lathe aims forward & upward
    barrel_r = [0.04, 0.14, 0.25, 0.28, 0.25, 0.26, 0.22, 0.21, 0.19, 0.23, 0.20, 0.12]
    barrel_y = [-0.88, -0.78, -0.68, -0.45, -0.18, -0.10, 0.08, 0.56, 0.86, 0.94, 1.04, 1.06]
    m.shape(trun, barrel_r, barrel_y, 48, seed=0.0, R=bR, n=28)
    # Dark bore recess at mouth
    m.shape(trun, [0.11, 0.11, 0.01], [1.04, 1.07, 1.07], 45, seed=0.0, R=bR, n=18)

    muzzle_pos = trun + bR @ V(0.0, 1.12, 0.0)
    fuse_pos = trun + bR @ V(0.0, -0.58, -0.28)
    # Short twisted fuse cord stub sticking upward off breech
    m.rod(fuse_pos, fuse_pos + V(0.04, 0.18, 0.0), 0.022, 45, n=8)
    return muzzle_pos, fuse_pos + V(0.04, 0.18, 0.0)


def chalet(m, origin, w=6.8, h=5.0, d=5.6, yaw=0.0):
    o = np.asarray(origin, dtype=float)
    R = rot(yaw)

    def box(lp, sz, mat, seed=0.0, lr=eye3):
        m.box(o + R @ V(*lp), sz, mat, seed=seed, R=R @ lr)

    box((0.0, 0.1, 0.0), (w + 0.35, 2.4, d + 0.35), 38, 0.1)
    box((0.0, 1.2 + h * 0.5, 0.0), (w, h, d), 31, 0.2)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            box((sx * (w * 0.5 + 0.04), 1.2 + h * 0.5, sz * (d * 0.5 + 0.04)), (0.32, h + 0.1, 0.32), 44, 0.25)
    for sx in (-1.0, 1.0):
        box((sx * w * 0.26, 2.75, d * 0.5 + 0.08), (1.18, 1.48, 0.14), 34, 0.1)
        box((sx * w * 0.26, 2.75, d * 0.5 + 0.15), (1.38, 0.14, 0.20), 44, 0.4)
        box((sx * (w * 0.5 + 0.08), 2.75, 0.0), (0.14, 1.38, 1.25), 34, 0.2)
    box((0.0, 2.20, d * 0.5 + 0.08), (1.28, 2.15, 0.16), 44, 0.55)
    lantern(m, o + R @ V(1.05, 3.0, d * 0.5 + 0.55), R=R)

    roof_y = 1.2 + h
    slope = 0.52
    for side in (-1.0, 1.0):
        lr = rot(0.0) @ tilt(side * slope)
        off_z = side * (d * 0.31)
        box((0.0, roof_y + 0.72, off_z), (w + 1.25, 0.36, d * 0.78), 44, 0.4, lr=lr)
        box((0.0, roof_y + 1.02, off_z), (w + 1.35, 0.36, d * 0.80), 24, 0.2, lr=lr)
    box((0.0, roof_y + 1.70, 0.0), (w + 1.4, 0.46, 0.78), 24, 0.35)
    ch_x, ch_z = -w * 0.28, -d * 0.18
    box((ch_x, roof_y + 1.65, ch_z), (1.15, 3.2, 1.15), 38, 0.45)
    box((ch_x, roof_y + 3.22, ch_z), (1.36, 0.22, 1.36), 24, 0.2)
    return o + R @ V(ch_x, roof_y + 3.45, ch_z)


def grand_hotel(m, origin, w=16.0, h=14.0, d=9.0, yaw=0.0):
    """Multi-story burgundy & cream alpine Grand Hotel with glowing marquee, balconies, bulbs & snow roof."""
    o = np.asarray(origin, dtype=float)
    R = rot(yaw)

    def box(lp, sz, mat, seed=0.0, lr=eye3):
        m.box(o + R @ V(*lp), sz, mat, seed=seed, R=R @ lr)

    # Stone plinth grounded deep into snow slope
    box((0.0, -0.8, 0.0), (w + 0.8, 3.6, d + 0.8), 38, 0.2)
    # Main burgundy-crimson Grand Hotel facade + cream corner pilasters
    box((0.0, 1.0 + h * 0.5, 0.0), (w, h, d), 32, 0.2)
    for sx in (-1.0, 0.0, 1.0):
        box((sx * (w * 0.49), 1.0 + h * 0.5, d * 0.5 + 0.06), (0.65, h + 0.2, 0.26), 31, 0.2)
    # Glowing upper & lower hotel windows
    for wy in (3.5, 7.6, 11.4):
        for wx in (-5.6, -2.0, 2.0, 5.6):
            box((wx, wy, d * 0.5 + 0.06), (1.85, 2.35, 0.14), 34, 0.1)
            box((wx, wy - 1.25, d * 0.5 + 0.16), (2.15, 0.18, 0.28), 31, 0.2)
            box((wx, wy + 1.25, d * 0.5 + 0.16), (2.15, 0.22, 0.26), 31, 0.2)
            box((wx, wy, d * 0.5 + 0.14), (0.10, 2.30, 0.08), 44, 0.4)
    # Prominent carved dark balcony ledge + balustrade on floor 2 (guest stands here!)
    balc_y = 6.2
    box((0.0, balc_y, d * 0.5 + 1.25), (w + 0.6, 0.34, 2.45), 44, 0.25)
    box((0.0, balc_y + 1.12, d * 0.5 + 2.35), (w + 0.6, 0.18, 0.18), 45, 0.2)
    for bx in np.linspace(-w * 0.48, w * 0.48, 25):
        box((float(bx), balc_y + 0.58, d * 0.5 + 2.35), (0.10, 1.02, 0.10), 45, 0.2)
    # Grand marquee sign board ("GRAND HOTEL", mat_id=50) + warm golden marquee bulbs!
    box((0.0, 13.6, d * 0.5 + 0.48), (11.2, 1.85, 0.36), 50, 0.0)
    for bx in np.linspace(-5.4, 5.4, 15):
        m.ball(o + R @ V(float(bx), 12.60, d * 0.5 + 0.62), 0.16, 46, seed=0.9, n=12, m=8)
        m.ball(o + R @ V(float(bx), 14.60, d * 0.5 + 0.62), 0.16, 46, seed=0.9, n=12, m=8)
    # Snow-covered roof + icicles
    box((0.0, 1.0 + h + 0.45, 0.0), (w + 1.4, 0.90, d + 1.4), 44, 0.4)
    box((0.0, 1.0 + h + 1.05, 0.0), (w + 1.6, 0.65, d + 1.6), 24, 0.2)
    for ix in np.linspace(-w * 0.48, w * 0.48, 17):
        ic_l = 0.55 + 0.35 * abs(sin(ix * 1.9))
        m.shape(o + R @ V(float(ix), 1.0 + h - ic_l * 0.5, d * 0.5 + 0.72), [0.008, 0.075], [0.0, ic_l], 42, R=R, n=8)
    # Return exact balcony standing spot for the guest
    return o + R @ V(0.0, balc_y + 0.17, d * 0.5 + 1.25)


def grand_hotel_resort(m, base_y):
    """Side-corridor burgundy Grand Hotel facing -X with 2 balcony floors, marquee, awning & chimney."""
    b_y = float(base_y)

    def box(x, h, z, w, y, d, mat, seed=0.0, lr=eye3):
        m.box(V(x, b_y + h, z), (w, y, d), mat, seed=seed, R=lr)

    # Main burgundy-crimson hotel block along right edge of corridor (front facade at x = 6.5)
    box(13.0, 5.4, 67.0, 13.0, 14.4, 26.0, 32, 0.2)
    # Horizontal cream cornice bands + wood under-trim
    for h in (1.72, 6.06, 10.47, 12.37):
        box(13.0, h, 67.0, 13.43, 0.235, 26.35, 31, 0.15)
        box(13.0, h - 0.17, 67.0, 13.32, 0.132, 26.22, 44, 0.35)
    # Vertical cream pilasters along front wall
    for z in np.arange(56.5, 80.0, 4.0):
        box(6.43, 6.0, float(z), 0.36, 12.0, 0.357, 31, 0.2)
        for y in np.arange(0.3, 12.0, 0.56):
            box(6.36, float(y), float(z), 0.33, 0.49, 0.50, 31, 0.22)

    # Seven bays with glowing amber windows, shutters & two protruding balcony floors
    for z in np.arange(54.5, 79.0, 4.0):
        zf = float(z)
        for y in (1.83, 6.18):
            box(6.39, y + 1.81, zf, 0.38, 3.76, 2.31, 31, 0.15)
            box(6.175, y + 1.78, zf, 0.09, 3.48, 2.03, 34, 0.1)
            for d in (-1.0, 1.0):
                box(6.13, y + 1.80, zf + d * 1.38, 0.22, 3.44, 0.52, 32, 0.25)
                for k_l in range(9):
                    box(6.02, y + 0.27 + k_l * 0.369, zf + d * 1.38, 0.053, 0.17, 0.485, 45, 0.2)
                box(6.05, y + 1.76, zf + d * 0.49, 0.14, 3.49, 0.044, 31, 0.2)
            box(6.02, y + 1.76, zf, 0.15, 3.49, 0.094, 31, 0.2)
            for h in (1.32, 2.67):
                box(6.02, y + h, zf, 0.15, 0.076, 2.10, 31, 0.2)
            box(6.07, y + 3.58, zf, 0.69, 0.19, 2.66, 31, 0.2)
            # Protruding balcony deck (top at y + 0.11 -> 1.94 lower, 6.29 upper)
            box(5.50, y, zf, 2.44, 0.22, 3.86, 44, 0.3)
            box(5.50, y - 0.133, zf, 2.23, 0.12, 3.68, 32, 0.25)
            # Front dark-iron railing bars + finials
            for j2 in range(17):
                zz = zf - 1.8 + j2 * 0.225
                box(4.41, y + 0.676, zz, 0.049, 1.17, 0.049, 45, 0.2)
                m.ball(V(4.41, b_y + y + 0.80, zz), (0.059, 0.114, 0.059), 45, seed=0.2, n=7, m=6)
            for d in (-1.0, 1.0):
                for i2 in range(9):
                    box(4.42 + i2 * 0.224, y + 0.676, zf + d * 1.8, 0.048, 1.17, 0.048, 45, 0.2)
                box(5.33, y + 1.27, zf + d * 1.8, 2.0, 0.096, 0.116, 45, 0.2)
                m.ball(V(4.41, b_y + y + 1.399, zf + d * 1.8), 0.142, 48, seed=0.5, n=10, m=8)
            box(4.41, y + 1.252, zf, 0.147, 0.117, 3.84, 45, 0.2)
            box(4.41, y + 1.322, zf, 0.16, 0.038, 3.84, 48, 0.5)
            # Soft snow pillows draped along balcony railing & window hood
            for i2 in range(5):
                m.ball(
                    V(4.41, b_y + y + 1.35, zf + (0.755 * i2 - 1.51)),
                    (0.123, 0.067 + 0.033 * sin(i2 + zf), 0.519),
                    24,
                    seed=0.1,
                    n=10,
                    m=6,
                )
            m.ball(V(6.02, b_y + y + 3.696, zf), (0.424, 0.128, 1.35), 24, seed=0.1, n=14, m=7)
            for i2 in (-1.0, 1.0):
                ic_l = 0.28 + 0.17 * abs(sin(zf + i2))
                m.shape(V(5.77, b_y + y + 3.599 - ic_l * 0.5, zf + i2 * 1.17), [0.008, 0.056], [0.0, ic_l], 42, n=8)

    # Rear/front end glowing windows for 3/4 angles
    for y in (1.87, 6.22):
        for x in (8.0, 11.0, 14.0, 17.0):
            box(x, y + 1.66, 80.14, 2.27, 3.52, 0.31, 31, 0.15)
            box(x, y + 1.66, 80.35, 1.91, 3.23, 0.21, 34, 0.1)
            box(x, y + 1.66, 80.48, 0.117, 3.24, 0.12, 31, 0.2)
            box(x, y + 1.91, 80.48, 1.91, 0.094, 0.12, 31, 0.2)
            box(x, y + 0.02, 80.63, 2.7, 0.18, 0.81, 24, 0.15)
    for y in (2.0, 6.3):
        for x in (8.0, 11.0, 14.0, 17.0):
            box(x, y + 1.66, 53.90, 2.0, 3.31, 0.42, 31, 0.15)
            box(x, y + 1.66, 53.63, 1.74, 2.94, 0.18, 34, 0.1)
            box(x, y + 1.66, 53.52, 0.083, 2.94, 0.09, 31, 0.2)

    # Striped red-and-cream coffee gallery awning along corridor facade
    for i in range(78):
        z_a = 54.0 + i / 3.0
        stripe_mat = 32 if (i % 2 == 0) else 31
        m.box(V(5.48, b_y + 10.51, z_a), (2.42, 0.09, 0.34), stripe_mat, seed=0.2, R=roll(0.24))
        m.ball(V(4.31, b_y + 10.22, z_a), (0.114, 0.175, 0.146), stripe_mat, seed=0.2, n=10, m=7)

    # Snow-draped cornice roof + icicles along x = 5.62
    for h, w, d, mat in ((12.55, 14.3, 27.0, 32), (12.79, 14.75, 27.26, 45), (13.06, 15.0, 27.65, 24)):
        box(13.0, h, 67.0, w, 0.34, d, mat, 0.2)
    for i in range(81):
        ic_l = 0.28 + 0.51 * (sin(i * 1.18) ** 4)
        m.shape(V(5.62, b_y + 13.04 - ic_l * 0.5, 53.42 + 0.337 * i), [0.008, 0.062], [0.0, ic_l], 42, n=8)
    for z_d in (55.9, 77.96):
        o_d = V(9.0, b_y + 12.69, z_d)
        m.shape(o_d, [3.19, 3.08, 2.97, 2.75, 1.93, 0.11], [0.0, 0.14, 0.27, 0.51, 1.36, 1.75], 45, n=9)
        m.shape(o_d, [3.11, 3.15, 2.91, 2.18, 0.01], [0.29, 0.38, 0.63, 1.39, 1.89], 24, n=9)

    # Gilded "•   G R A N D   H O T E L   •" sign rotated -pi/2 so local +X -> +Z (left-to-right from -X)
    sign_R = rot(-pi * 0.5)
    m.box(V(6.16, b_y + 11.58, 66.5), (14.55, 1.44, 0.26), 48, seed=0.0, R=sign_R)
    m.box(V(5.93, b_y + 11.58, 66.5), (14.20, 1.24, 0.16), 50, seed=0.0, R=sign_R)
    for bz in np.linspace(59.6, 73.4, 15):
        m.ball(V(5.84, b_y + 10.92, float(bz)), 0.11, 46, seed=0.9, n=10, m=8)
        m.ball(V(5.84, b_y + 12.24, float(bz)), 0.11, 46, seed=0.9, n=10, m=8)

    # Hero masonry chimney stack, stepped cornice, terracotta-red pot & snow collar at (9.6, base+16.35, 74.0)
    def cap(h, w, y, mat):
        box(9.6, h, 74.0, w, y, w, mat, 0.3)

    cap(14.98, 1.36, 4.35, 38)
    cap(16.74, 1.49, 0.117, 32)
    cap(16.87, 1.57, 0.14, 38)
    cap(17.02, 1.73, 0.19, 45)
    cap(17.145, 1.76, 0.116, 24)
    pot = V(9.6, b_y + 17.15, 74.0)
    m.shape(
        pot,
        [0.48, 0.438, 0.36, 0.359, 0.414, 0.42, 0.396, 0.292, 0.28, 0.272, 0.01],
        [0.0, 0.16, 0.21, 0.56, 0.58, 0.699, 0.73, 0.73, 0.65, 0.25, 0.24],
        32,
        seed=0.45,
        n=17,
    )
    m.ball(pot + V(0.0, 0.50, 0.0), (0.281, 0.017, 0.281), 45, n=21, m=8)
    for i in range(22):
        a = i * 2.4
        m.ball(
            pot + V(0.76 * sin(a), 0.037, 0.76 * cos(a)),
            (0.31, 0.091 + 0.058 * cos(i), 0.267),
            24,
            seed=0.1,
            n=12,
            m=7,
        )
    for z_i, d_i in ((73.51, 0.19), (74.45, 0.32), (74.27, 0.14)):
        m.shape(V(8.81, b_y + 17.15 - d_i * 0.5, z_i), [0.008, 0.068], [0.0, d_i], 42, n=8)

    return dict(
        chimney=V(9.6, b_y + 16.35, 74.0),
        chimney_top=V(9.6, b_y + 17.88, 74.0),
        upper_z=[58.5, 62.5, 66.5, 70.5, 74.5],
        lower_z=[62.5, 66.5, 70.5],
        upper_y=b_y + 6.29,
        lower_y=b_y + 1.94,
    )
