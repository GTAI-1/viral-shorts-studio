"""The avenue: brick walk-ups with rooms behind the glass, fire escapes, shops, crook lamps, the bar."""

from math import cos, pi, sin

import numpy as np

from toon.core import V, _CUBE_FACES, _CUBE_IDX, _CUBE_NORMS, _CUBE_VERTS, eye3, rot, tilt, roll

SIGNS = ("BAR & GRILL", "LIQUORS", "DELICATESSEN", "BARBER", "DRUGS", "LAUNDRY", "BAKERY", "TAXI",
         "N1956T", "ST NICHOLAS AV", "NO PARKING", "SHOES", "HARDWARE", "LUNCHEONETTE", "$100", "W 191 ST", "HOTEL", "SUMMONS")
ROW = {s: i for i, s in enumerate(SIGNS)}
FACADE = 11.5
ROAD = 7.0
CROSS = (84.0, 98.0)
Z_MIN, Z_MAX = -120.0, 206.0
BAR_Z = (-6.0, 6.0)
LAMP_Z = [8.0 + 24.0 * k for k in range(-5, 9) if not CROSS[0] - 2 < 8.0 + 24.0 * k < CROSS[1] + 2]


def boxes(m, C, S, mat, seed=0.0, R=eye3):
    """Vectorised box batch: C (N,3) centres, S (N,3) sizes, seed scalar or (N,)."""
    C, S = np.atleast_2d(np.asarray(C, float)), np.atleast_2d(np.asarray(S, float))
    n = len(C)
    q = _CUBE_VERTS[None] * S[:, None]
    a = np.empty((n, 24, 11), np.float32)
    a[:, :, :3] = q @ R.T + C[:, None]
    a[:, :, 3:6] = (_CUBE_NORMS @ R.T)[None]
    a[:, :, 6:9] = q
    a[:, :, 9] = mat
    a[:, :, 10] = np.broadcast_to(np.asarray(seed, float), (n,))[:, None]
    m.v.append(a.reshape(-1, 11))
    m.i.append(((_CUBE_IDX[None] + (np.arange(n) * 24)[:, None]).ravel() + m.count).astype(np.int32))
    m.count += 24 * n


def quad(m, centre, right, upv, w, h, mat, seed=0.0, normal=None, uv_scale=(1.0, 1.0)):
    """Flat panel; uv = (0..1, 0..1, aspect)."""
    c, r, u = (np.asarray(x, float) for x in (centre, right, upv))
    nrm = np.cross(r, u) if normal is None else np.asarray(normal, float)
    p = np.array([[c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2], [c - r * w / 2 + u * h / 2, c + r * w / 2 + u * h / 2]])
    a = w / h
    uv = np.array([[[0, 0, a], [uv_scale[0], 0, a]], [[0, uv_scale[1], a], [uv_scale[0], uv_scale[1], a]]], float)
    m.add(p, mat, seed=seed, n=np.broadcast_to(nrm / np.linalg.norm(nrm), p.shape), uv=uv, closed=False)


class Face:
    """Facade-local helper: u runs along +z, y up, d out of the wall towards the road."""

    def __init__(self, m, side, z0):
        self.m, self.s, self.z0 = m, side, z0

    def P(self, u, y, d):
        return V(self.s * (FACADE - d), y, self.z0 + u)

    def box(self, u, y, d, w, h, t, mat, seed=0.0):
        """Batch box, d = centre distance from the wall, t = thickness."""
        u, y, d, w, h, t = np.broadcast_arrays(*(np.atleast_1d(np.asarray(x, float)) for x in (u, y, d, w, h, t)))
        C = np.stack([self.s * (FACADE - d), y, self.z0 + u], 1)
        boxes(self.m, C, np.stack([t, h, w], 1), mat, seed)

    def pane(self, u, y, d, w, h, mat, seed):
        # right vector so that right x up = outward normal (-s, 0, 0)
        quad(self.m, self.P(u, y, d), V(0, 0, self.s), V(0, 1, 0), w, h, mat, seed)

    def rod(self, a, b, r, mat, seed=0.0, n=8):
        self.m.rod(self.P(*a), self.P(*b), r, mat, seed=seed, n=n)


def _fire_escape(f, u, floors, y1, fh, seed=0.0):
    W, D = 3.5, 1.20
    for k in range(floors):
        y = y1 + k * fh - 0.10
        f.box(u, y, np.linspace(0.12, D, 9), W, 0.045, 0.075, 93, seed)                   # slats
        f.box([u - W / 2, u + W / 2], y - 0.05, D / 2, 0.06, 0.12, D, 93, seed)
        f.box(u, y - 0.05, D + 0.02, W, 0.14, 0.05, 93, seed)
        for yy in (0.52, 1.0):                                                            # rails
            f.box(u, y + yy, D, W, 0.045, 0.045, 93, seed)
            f.box([u - W / 2, u + W / 2], y + yy, D / 2, 0.045, 0.045, D, 93, seed)
        f.box(np.linspace(u - W / 2, u + W / 2, 13), y + 0.5, D, 0.028, 1.0, 0.028, 93, seed)
        f.box([u - W / 2, u + W / 2] * 3, y + 0.5, np.repeat([0.3, 0.6, 0.9], 2), 0.028, 1.0, 0.028, 93, seed)
        for sg in (-1, 1):                                                                # brackets
            f.rod((u + sg * (W / 2 - 0.1), y - 0.65, 0.02), (u + sg * (W / 2 - 0.1), y - 0.06, D - 0.1), 0.028, 93, seed, n=6)
        if k < floors - 1:                                                                # stair to the next floor
            sg = 1 if k % 2 else -1
            a, b = (u - sg * 1.25, y + 0.02, 0.80), (u + sg * 0.95, y + fh - 0.02, 0.80)
            for dd in (-0.24, 0.24):
                f.rod((a[0], a[1], a[2] + dd), (b[0], b[1], b[2] + dd), 0.032, 93, seed, n=6)
                f.rod((a[0], a[1] + 0.75, a[2] + dd), (b[0], b[1] + 0.75, b[2] + dd), 0.018, 93, seed, n=6)
            t = np.linspace(0.05, 0.95, 11)
            f.box(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.80, 0.20, 0.03, 0.50, 93, seed)
    y = y1 - 0.15                                                                         # drop ladder
    for dd in (-0.2, 0.2):
        f.rod((u + 1.1 + dd, y - 1.5, D + 0.05), (u + 1.1 + dd, y + 0.9, D + 0.05), 0.022, 93, seed, n=6)
    f.box(u + 1.1, y - 1.4 + np.arange(7) * 0.33, D + 0.05, 0.40, 0.028, 0.028, 93, seed)


def _window(f, u, y, w, h, seed, trim, lintel=True):
    f.pane(u, y, 0.012, w, h, 92, seed)
    f.box([u - w / 2 - 0.05, u + w / 2 + 0.05], y, 0.06, 0.10, h + 0.12, 0.14, 91, 3.0)
    f.box(u, [y + h / 2 + 0.02, y, y - h / 2], [0.06, 0.05, 0.06], w, [0.09, 0.07, 0.09], [0.14, 0.09, 0.14], 91, 3.0)
    f.box(u, y - h / 2 - 0.13, 0.12, w + 0.42, 0.15, 0.30, 91, trim)
    if lintel:
        f.box(u, y + h / 2 + 0.21, 0.07, w + 0.40, 0.28, 0.18, 91, trim)
        f.box(u, y + h / 2 + 0.22, 0.10, 0.20, 0.36, 0.20, 91, trim)


def _awning(f, u, y, w, seed, drop=0.75, out=1.45):
    s = f.s
    a0, a1 = f.P(u - w / 2, y, 0.06), f.P(u + w / 2, y, 0.06)
    b0, b1 = f.P(u - w / 2, y - drop, out), f.P(u + w / 2, y - drop, out)
    p = np.array([[a0, a1], [b0, b1], [b0 - V(0, .28, 0), b1 - V(0, .28, 0)]])
    nr = V(-s * drop, out, 0) / np.hypot(drop, out)
    nn = np.array([[nr, nr], [nr, nr], [V(-s, 0, 0), V(-s, 0, 0)]])
    # split the valance so its normal stays crisp
    uv = np.array([[[0, 0, 0], [w, 0, 0]], [[0, 1, 0], [w, 1, 0]], [[0, 1.2, 0], [w, 1.2, 0]]], float)
    f.m.add(p[:2], 104, seed=seed, n=nn[:2], uv=uv[:2], closed=False)
    f.m.add(p[1:], 104, seed=seed, n=np.broadcast_to(V(-s, 0, 0), (2, 2, 3)), uv=uv[1:], closed=False)
    for uu in (u - w / 2, u + w / 2):
        f.rod((uu, y - drop, out), (uu, y - drop - 0.1, 0.05), 0.018, 93, n=6)


def _shopfront(f, u0, u1, name, rng, awn, style):
    """One shop between u0 and u1 (ground floor, sign band to 4.3 m)."""
    w = u1 - u0
    paintc = int(rng.integers(0, 3))
    f.box([u0 + 0.22, u1 - 0.22], 2.05, 0.13, 0.44, 4.1, 0.26, 91, float(rng.integers(0, 2)))
    dw = 1.25
    door_left = rng.random() < 0.5
    ud = u0 + 0.44 + dw / 2 if door_left else u1 - 0.44 - dw / 2
    a, b = (u0 + 0.44 + dw, u1 - 0.44) if door_left else (u0 + 0.44, u1 - 0.44 - dw)
    seed = float(rng.uniform(1, 30))
    f.pane((a + b) / 2, 2.02, 0.05, b - a, 2.55, 96, seed)
    f.box((a + b) / 2, 0.37, 0.10, b - a, 0.74, 0.20, 109, paintc)
    f.box((a + b) / 2, 0.76, 0.16, b - a, 0.09, 0.32, 109, paintc)
    f.box([a, b, (a + b) / 2], 2.02, 0.09, 0.08, 2.6, 0.12, 109, paintc)
    f.box((a + b) / 2, 2.78, 0.08, b - a, 0.06, 0.10, 109, paintc)
    # door
    f.pane(ud, 1.92, 0.035, dw - 0.34, 1.75, 96, seed + 0.31)
    f.box([ud - dw / 2 + 0.09, ud + dw / 2 - 0.09], 1.55, 0.07, 0.17, 3.0, 0.12, 109, paintc)
    f.box(ud, [0.45, 2.88], 0.07, dw, [0.90, 0.20], 0.12, 109, paintc)
    f.box(ud + 0.36, 1.45, 0.17, 0.04, 0.42, 0.05, 100)
    # sign band
    f.box((u0 + u1) / 2, 3.84, 0.14, w - 0.1, 0.98, 0.28, 109, paintc)
    f.pane((u0 + u1) / 2, 3.84, 0.29, min(w - 0.7, 5.2), 0.80, 106, ROW[name] + 32.0 * style)
    if awn is not None:
        _awning(f, (a + b) / 2, 3.32, b - a + 0.2, awn)
    if style == 0:
        for uu in np.linspace(u0 + 1.2, u1 - 1.2, 3):
            f.rod((uu, 4.38, 0.1), (uu, 4.62, 0.55), 0.022, 93, n=6)
            f.m.ball(f.P(uu, 4.52, 0.62), (.11, .09, .11), 103, seed=0.0, n=12, m=8)


def _cornice(f, W, H, trim, rng):
    f.box(W / 2, [H - 0.55, H - 0.05, H + 0.18], [0.12, 0.30, 0.42], [W, W, W + 0.10], [0.30, 0.34, 0.16], [0.24, 0.60, 0.84], 91, trim)
    nd = int(W / 0.42)
    f.box((np.arange(nd) + 0.5) * W / nd, H - 0.30, 0.26, 0.17, 0.22, 0.30, 91, trim)
    for uu in np.linspace(0.35, W - 0.35, 4):
        f.box(uu, H - 0.48, 0.24, 0.26, 0.72, 0.44, 91, trim)
    f.box(W / 2, H + 0.62, -0.15, W, 0.80, 0.30, 90, float(rng.random()))


def _water_tower(m, x, y, z, s=1.0):
    for a in range(4):
        dx, dz = (1 if a & 1 else -1) * 0.85 * s, (1 if a & 2 else -1) * 0.85 * s
        m.rod(V(x + dx * 1.15, y, z + dz * 1.15), V(x + dx, y + 2.3 * s, z + dz), 0.07, 93, n=6)
    m.shape(V(x, y + 2.3 * s, z), [0.02, 1.25 * s, 1.28 * s, 1.24 * s, 1.24 * s], [0, 0, 0.1, 2.3 * s, 2.31 * s], 109, seed=4.0, n=40)
    m.shape(V(x, y + 4.6 * s, z), [1.42 * s, 0.75 * s, 0.03], [0, 0.55 * s, 1.0 * s], 93, seed=0.0, n=40)
    for yy in (0.4, 1.1, 1.8):
        m.shape(V(x, y + 2.3 * s + yy * s, z), [1.25 * s, 1.30 * s, 1.30 * s, 1.25 * s], [-0.04, -0.03, 0.03, 0.04], 93, n=40)


def _building(m, side, z0, W, rng, names):
    f = Face(m, side, z0)
    floors = int(rng.integers(3, 6))
    fh, base = 3.5, 4.4
    H = base + floors * fh + 0.9
    trim = float(rng.integers(0, 3))
    brick = float((rng.integers(0, 8) + 0.5) / 8.0)
    boxes(m, [V(side * (FACADE + 5.0), H / 2, z0 + W / 2)], [(10.0, H, W - 0.02)], 90, brick)
    nw = max(3, int(W // 2.75))
    us = (np.arange(nw) + 0.5) * W / nw
    fe = nw // 2 - 0.5 if nw % 2 == 0 else nw // 2 - 0.5 + (0 if rng.random() < .5 else 1)
    has_fe = rng.random() < 0.72
    for k in range(floors):
        for j, u in enumerate(us):
            _window(f, u, base + k * fh + 1.62, 1.28, 1.95, float(rng.uniform(0, 100)), trim, lintel=k < floors)
            if rng.random() < 0.10 and not (has_fe and abs(j - fe) < 1):
                f.box(u, base + k * fh + 0.66, 0.36, 1.1, 0.22, 0.24, 109, 3.0)         # flower box
                for q in range(6):
                    f.m.ball(f.P(u - 0.45 + 0.18 * q, base + k * fh + 0.86, 0.38), 0.11, 110, seed=float([1, 9, 1, 0, 9, 1][q]), n=8, m=6)
    f.box(W / 2, [base - 0.02, base + 0.16], [0.16, 0.10], W, [0.20, 0.16], [0.32, 0.20], 91, trim)
    if has_fe:
        _fire_escape(f, (fe + 0.5) * W / nw, floors, base + 0.62, fh, float(rng.integers(0, 2)))
    _cornice(f, W, H, trim, rng)
    n = 2 if W > 11 else 1
    for q in range(n):
        u0, u1 = W * q / n, W * (q + 1) / n
        style = int(rng.choice([0, 0, 0, 5, 1, 2]))
        _shopfront(f, u0, u1, names[int(rng.integers(0, len(names)))], rng, float(rng.integers(0, 4)) if rng.random() < 0.55 else None, style)
    if rng.random() < 0.45:
        _water_tower(m, side * (FACADE + rng.uniform(3, 5)), H, z0 + W * rng.uniform(.3, .7), rng.uniform(.9, 1.15))
    for _ in range(int(rng.integers(1, 4))):
        u = rng.uniform(1, W - 1)
        f.box(u, H + 0.9, -rng.uniform(1.5, 4), 0.8, 1.8, 0.8, 90, brick)
    if rng.random() < 0.35:                                                               # projecting neon
        nm, st = [("HOTEL", 1), ("DRUGS", 2), ("LIQUORS", 3), ("LUNCHEONETTE", 1), ("BAKERY", 3)][int(rng.integers(0, 5))]
        blade(m, side, z0 + W * rng.uniform(.1, .9), rng.uniform(5.4, 6.4), nm, st)


def blade(m, side, z, y, name, style, w=2.3, h=0.78):
    x = side * (FACADE - 0.35 - w / 2)
    boxes(m, [V(x, y, z)], [(w, h, 0.22)], 93, 0.0)
    for sz in (-1, 1):
        quad(m, V(x, y, z + sz * 0.125), V(sz, 0, 0), V(0, 1, 0), w - 0.04, h - 0.04, 106, ROW[name] + 32.0 * style)
    m.rod(V(side * FACADE, y + 0.6, z), V(x - side * w * .2, y + h / 2, z), 0.02, 93, n=6)


def lamp(m, x, z):
    """Bishop's-crook street lamp; its light is computed in world.glsl."""
    s = -np.sign(x)
    b = V(x, 0.16, z)
    m.shape(b, [.30, .30, .24, .20, .13, .11, .13, .09, .075, .07], [0, .22, .30, .75, .95, 1.10, 1.20, 1.35, 3.2, 5.6], 93, seed=1.0, n=20)
    pts = [b + V(0, 5.5, 0)]
    for a in np.linspace(pi, 0.05, 14):
        pts.append(b + V(s * (0.36 + 0.36 * cos(a)), 6.25 + 0.62 * sin(a), 0))
    for p, q in zip(pts[:-1], pts[1:]):
        m.rod(p, q, 0.05, 93, seed=1.0, n=10)
    for a0 in np.linspace(0, 1.6 * pi, 9)[:-1]:
        c = b + V(s * 0.34, 6.02, 0)
        f = lambda a: c + V(cos(a), sin(a), 0) * (0.28 - 0.024 * a)
        m.rod(f(a0), f(a0 + 0.2 * pi), 0.024, 93, seed=1.0, n=6)
    top = V(x + s * 0.72, 6.42, z)
    m.shape(top, [.03, .10, .20, .33, .34], [.16, .12, .06, -.10, -.12], 93, seed=1.0, n=24)
    m.ball(top + V(0, -.20, 0), (.20, .22, .20), 103, seed=0.0, n=20, m=14)


def hydrant(m, x, z):
    m.shape(V(x, .16, z), [.17, .17, .13, .13, .17, .17, .12, .03], [0, .05, .07, .52, .54, .60, .72, .78], 91, seed=4.0, n=20)
    for d in (V(1, 0, 0), V(-1, 0, 0), V(0, 0, 1)):
        m.rod(V(x, .58, z), V(x, .58, z) + d * .22, .065, 91, seed=4.0, n=10)


def ashcan(m, x, z, y=.16, R=eye3, lid=True):
    p = V(x, y, z)
    m.shape(p, [.02, .27, .30, .30, .33, .33], [0, 0, .04, .70, .72, .76], 100, R=R, n=22)
    if lid:
        m.shape(p + R @ V(0, .76, 0), [.35, .34, .20, .04], [0, .05, .12, .14], 100, R=R, n=22)


def mailbox(m, x, z, yaw):
    R = rot(yaw)
    p = V(x, .16, z)
    boxes(m, [p + R @ V(0, .85, 0)], [(.62, .95, .55)], 91, 5.0, R)
    a = np.linspace(0, pi, 14)
    arc = np.stack([np.stack([np.full(14, sx * .31), 1.32 + .275 * np.sin(a), .275 * np.cos(a)], 1) for sx in (-1, 1)], 0)
    m.add(arc @ R.T + p, 91, seed=4.0, closed=False)
    for dx in (-.24, .24):
        for dz in (-.2, .2):
            boxes(m, [p + R @ V(dx, .19, dz)], [(.07, .40, .07)], 93, 0.0, R)


def tube_letter(m, ch, centre, h, w, zoff, r, seed):
    """Neon stroke letters built from bent tubes in the x-y plane."""
    c = np.asarray(centre, float)
    def P(x, y):
        return c + V(x * w * zoff, y * h, 0.16 * zoff)
    arc = lambda cx, cy, rx, ry, a0, a1, n=12: [(cx + rx * cos(a), cy + ry * sin(a)) for a in np.linspace(a0, a1, n)]
    if ch == "B":
        strokes = [[(-.5, -.5), (-.5, .5)], [(-.5, .5), (0, .5)] + arc(0, .26, .42, .24, pi / 2, -pi / 2) + [(-.5, .02)],
                   [(-.5, .02), (.02, .02)] + arc(.02, -.24, .48, .26, pi / 2, -pi / 2) + [(-.5, -.5)]]
    elif ch == "A":
        strokes = [[(-.5, -.5), (0, .5), (.5, -.5)], [(-.30, -.13), (.30, -.13)]]
    else:
        strokes = [[(-.5, -.5), (-.5, .5)], [(-.5, .5), (0, .5)] + arc(0, .24, .44, .26, pi / 2, -pi / 2) + [(-.5, -.02)], [(-.05, -.02), (.48, -.5)]]
    for st in strokes:
        for a, b in zip(st[:-1], st[1:]):
            m.rod(P(*a), P(*b), r, 97, seed=seed, n=10)
            m.ball(P(*b), r, 97, seed=seed, n=8, m=6)
        m.ball(P(*st[0]), r, 97, seed=seed, n=8, m=6)


def the_bar(m):
    """Hero building at z = -6..6 on the left kerb: neon blade, amber windows, green doors."""
    rng = np.random.default_rng(191)
    f = Face(m, -1, BAR_Z[0])
    W, floors, fh, base = 12.0, 4, 3.5, 4.6
    H = base + floors * fh + .9
    boxes(m, [V(-(FACADE + 5), H / 2, 0)], [(10, H, W - .02)], 90, 0.07)
    for k in range(floors):
        for j, u in enumerate((1.5, 4.0, 8.0, 10.5)):
            _window(f, u, base + k * fh + 1.62, 1.28, 1.95, [12.4, 33.7, 51.2, 7.9][(j + k) % 4] + k * 3.3, 0.0)
    f.box(W / 2, [base - .02, base + .16], [.16, .10], W, [.20, .16], [.32, .20], 91, 0.0)
    _fire_escape(f, 9.25, floors, base + .62, fh)
    _cornice(f, W, H, 0.0, rng)
    _water_tower(m, -(FACADE + 4), H, -1.5, 1.1)
    # ground floor: green timber front, two big windows, double door in the middle (u = 6.6)
    f.box(W / 2, 3.98, .16, W, 1.02, .32, 109, 0)
    f.pane(W / 2 + 1.35, 3.98, .335, 7.4, .82, 106, ROW["BAR & GRILL"] + 32.0 * 3)
    f.box([.3, 4.95, 8.25, 11.7], 1.75, .15, .6, 3.5, .30, 109, 0)
    for a, b in ((.6, 4.65), (8.55, 11.4)):
        f.pane((a + b) / 2, 2.12, .05, b - a, 2.55, 96, 47.0)
        f.box((a + b) / 2, .42, .12, b - a, .84, .24, 109, 0)
        f.box((a + b) / 2, [.86, 2.75, 3.44], .10, b - a, [.10, .07, .12], .20, 109, 0)
        f.box(np.linspace(a, b, 4)[1:3], 3.1, .08, .06, .7, .10, 109, 0)
    # doors (propped open: warm room visible)
    f.pane(6.6, 1.72, .02, 2.7, 3.3, 96, 47.0)
    for sg in (-1, 1):
        hinge = f.P(6.6 + sg * 1.32, 0, .30)
        R = rot(sg * 0.35)
        c = hinge + R @ V(.62, 1.68, 0) * 1.0
        boxes(m, [c], [(1.18, 3.1, .09)], 109, 1.0, R)
        quad(m, c + R @ V(0, .55, sg * .05), R @ V(sg, 0, 0), V(0, 1, 0), .74, 1.35, 96, 47.0)
        quad(m, c + R @ V(0, .55, -sg * .05), R @ V(-sg, 0, 0), V(0, 1, 0), .74, 1.35, 96, 47.0)
        m.rod(c + R @ V(.42, -.35, sg * .10), c + R @ V(.42, .25, sg * .10), .03, 100, n=8)
    f.box(6.6, .10, .55, 2.9, .20, 1.1, 91, 0.0)
    # window neon: beer mug and OPEN bar
    for uu in (2.6,):
        c = f.P(uu, 2.05, .12)
        z = lambda a, b: c + V(0, a, b)
        for a, b in (((-.5, -.32), (.42, -.32)), ((-.5, .32), (.42, .32)), ((-.5, -.32), (-.5, .32))):
            m.rod(z(*a), z(*b), .035, 97, seed=2.0, n=8)
        for q in range(6):
            a0, a1 = pi * q / 6 - pi / 2, pi * (q + 1) / 6 - pi / 2
            m.rod(z(-.05 + .24 * sin(a0), .32 + .26 * cos(a0)), z(-.05 + .24 * sin(a1), .32 + .26 * cos(a1)), .035, 97, seed=2.0, n=8)
        for q in range(4):
            m.ball(z(.50 + .05 * (q % 2), -.27 + .18 * q), (.03, .12, .12), 97, seed=1.0, n=10, m=8)
    # the blade: B A R in double tubes, chaser bulbs, arrow to the door
    cx, cy, w, h = -10.05, 8.75, 1.95, 6.9
    boxes(m, [V(cx, cy, 0)], [(w, h, .26)], 93, 1.0)
    boxes(m, [V(cx, cy + sg * (h / 2), 0) for sg in (-1, 1)] , [(w + .16, .12, .36)] * 2, 93, 2.0)
    boxes(m, [V(cx + sg * (w / 2), cy, 0) for sg in (-1, 1)], [(.12, h + .12, .36)] * 2, 93, 2.0)
    for yy in (cy + 3.1, cy - 3.0):
        m.rod(V(-FACADE, yy, 0), V(cx - w / 2, yy, 0), .05, 93, n=8)
    for face in (-1, 1):
        for q, ch in enumerate("BAR"):
            c = V(cx, cy + 2.15 - q * 1.95, 0)
            tube_letter(m, ch, c, 1.45, 1.02, face, .062, 10.0)
            tube_letter(m, ch, c, 1.18, .74, face, .030, 14.0)
        n = 46
        for q in range(n):
            t = q / n * 2 * (w + h)
            if t < w: bx, by = -w / 2 + t, h / 2
            elif t < w + h: bx, by = w / 2, h / 2 - (t - w)
            elif t < 2 * w + h: bx, by = w / 2 - (t - w - h), -h / 2
            else: bx, by = -w / 2, -h / 2 + (t - 2 * w - h)
            m.ball(V(cx + bx * .955, cy + by * .985, face * .19), .062, 103, seed=3.0 + ((q * 4 / n * 2.5) % 1.0) * .999, n=8, m=6)
    m.rod(V(cx, cy - h / 2, 0), V(cx, cy - h / 2 - .5, 0), .05, 97, seed=12.0, n=8)
    for sg in (-1, 1):
        m.rod(V(cx + sg * .26, cy - h / 2 - .26, 0), V(cx, cy - h / 2 - .55, 0), .05, 97, seed=12.0, n=8)


def ground(m):
    def slab(x0, x1, z0, z1, y, mat, seed=0.0, nx=2, nz=40):
        xs, zs = np.linspace(x0, x1, nx), np.linspace(z1, z0, nz)
        p = np.stack(np.meshgrid(xs, zs), -1)
        q = np.stack([p[..., 0], np.full(p.shape[:2], y), p[..., 1]], -1)
        m.add(q, mat, seed=seed, n=np.broadcast_to(V(0, 1, 0), q.shape), closed=False)
    slab(-ROAD, ROAD, Z_MIN, Z_MAX, 0.0, 94)
    for s in (-1, 1):
        slab(min(s * ROAD, s * 60), max(s * ROAD, s * 60), CROSS[0], CROSS[1], 0.0, 94)
        for z0, z1 in ((Z_MIN, CROSS[0]), (CROSS[1], Z_MAX)):
            a, b = sorted((s * (ROAD + .30), s * (FACADE + .4)))
            slab(a, b, z0, z1, .16, 95)
            boxes(m, [V(s * (ROAD + .15), .08, (z0 + z1) / 2)], [(.30, .17, z1 - z0)], 95, 1.0)
            for ze in (z0, z1):
                if ze in CROSS:
                    boxes(m, [V(s * (ROAD + 26), .08, ze + (.15 if ze == CROSS[1] else -.15))], [(52, .17, .30)], 95, 1.0)


def traffic_light(m, x, z, yaw):
    R = rot(yaw)
    p = V(x, .16, z)
    m.shape(p, [.20, .20, .10, .08, .08], [0, .3, .4, .6, 3.6], 93, seed=1.0, n=16)
    boxes(m, [p + V(0, 4.15, 0)], [(.42, 1.15, .42)], 93, 1.0, R)
    m.shape(p + V(0, 4.72, 0), [.25, .20, .03], [0, .08, .2], 93, seed=1.0, n=16)
    for d in (0, pi):
        Q = R @ rot(d)
        for yy, sd in ((4.42, 2.0), (3.92, 3.0)):
            m.ball(p + V(0, yy, 0) + Q @ V(0, 0, .22), (.14, .14, .05), 103 if sd == 2.0 else 93, seed=sd if sd == 2.0 else 1.0, n=16, m=10)


def far_city(m):
    """Bridge tower and skyline closing both ends of the avenue."""
    z = 196.0
    for x, h, w in ((-9, 30, 9), (10, 26, 10), (-20, 40, 12), (21, 36, 12)):
        boxes(m, [V(x, h / 2, z + 26)], [(w, h, 8)], 113, abs(x) + .2)
    z = -118.0
    for x, h, w in ((-7, 34, 7), (1, 46, 8), (9, 30, 7), (-16, 40, 9), (17, 44, 9)):
        boxes(m, [V(x, h / 2, z - 14)], [(w, h, 8)], 113, abs(x) + .7)
    boxes(m, [V(1, 52, z - 14)], [(5, 12, 5)], 113, 3.0)
    boxes(m, [V(1, 62, z - 14)], [(2, 10, 2)], 113, 4.0)


def build(m):
    ground(m)
    names = [s for s in SIGNS if s not in ("BAR & GRILL", "TAXI", "N1956T", "ST NICHOLAS AV", "NO PARKING", "$100", "W 191 ST", "HOTEL", "SUMMONS")]
    for side in (-1, 1):
        rng = np.random.default_rng(1956 + side)
        z = CROSS[1]
        while z < Z_MAX - 4:
            w = float(rng.choice([12.0, 13.0, 14.0]))
            _building(m, side, z, w, rng, names)
            z += w
        widths = [14.0, 12.0, 13.0, 13.0, 12.0, 14.0]                                      # 84 -> 6
        z = CROSS[0]
        for w in widths:
            z -= w
            _building(m, side, z, w, rng, names)
        if side < 0:
            the_bar(m)
        else:
            _building(m, side, -6.0, 12.0, rng, names)
        z = -6.0
        while z > Z_MIN + 6:
            w = float(rng.choice([12.0, 13.0, 14.0]))
            z -= w
            _building(m, side, z, w, rng, names)
        # side-street corners
        for zc, sg in ((CROSS[0], -1), (CROSS[1], 1)):
            boxes(m, [V(side * (FACADE + 21), 9, zc + sg * 4.0)], [(22, 18, 8)], 90, .3 + .1 * side)
    for z in LAMP_Z:
        for s in (-1, 1):
            lamp(m, s * 8.15, z)
    for z, s in ((44, -1), (20, 1), (118, 1), (66, 1), (-12, -1)):
        hydrant(m, s * 7.75, z)
    for z, s in ((26, -1), (52, 1), (110, -1)):
        mailbox(m, s * 8.0, z, -s * pi / 2)
    for z, s, k in ((38, 1, 3), (62, -1, 2), (14, 1, 2), (124, 1, 3), (-22, -1, 2)):
        for q in range(k):
            ashcan(m, s * (10.6 - .1 * q), z + q * .85)
    for x, z in ((-8.2, 82.6), (8.2, 82.6), (-8.2, 99.4), (8.2, 99.4)):
        traffic_light(m, x, z, 0.0)
    for s, z in ((-1, 80.0), (1, 104.0)):
        for nm, y, yaw in (("ST NICHOLAS AV", 3.55, pi / 2), ("W 191 ST", 3.15, 0.0)):
            R = rot(yaw)
            for q in (-1, 1):
                quad(m, V(s * 8.15, y, z) + R @ V(0, 0, q * .10), R @ V(q, 0, 0), V(0, 1, 0), 1.75, .36, 106, ROW[nm] + 128.0)
    # NO PARKING right where the plane will stop
    m.rod(V(-7.75, .16, -4.6), V(-7.75, 3.0, -4.6), .045, 93, n=10)
    for q in (-1, 1):
        quad(m, V(-7.75, 2.85, -4.6 + q * .05), V(q, 0, 0), V(0, 1, 0), 1.35, .52, 106, ROW["NO PARKING"] + 160.0)
    far_city(m)
