"""Cast, costumes and hand props. Everything is drawn in the actor's own frame, so it can ride in a car or a plane."""

from math import cos, pi, sin

import numpy as np

from toon.characters import CharacterSpec, pose
from toon.core import Mesh, V, align, ease, eye3, lathe, lerp, normals, roll, rot, smooth_profile, tilt, unit
from street import ROW, quad


def _spec(name, style, skin, body, clothes, hair, **k):
    return CharacterSpec(name=name, style=style, skin=skin, body=body, clothes=clothes, hair=hair, hat=k.pop("hat", hair),
                         cheek="#ec8278", eyes="#151020", mouth="#281224", ratio=1.06, band=(1.02, 1.12), **k)


TOMMY = _spec("Tommy", "swept", "#fde3cd", "#5a3a24", "#b5622a", "#d2571c", expression="smile")
SAL = _spec("Sal", "plain", "#f9d9bf", "#2c7a57", "#f0c24a", "#2a1a14", expression="smug")
GUS = _spec("Gus", "plain", "#fbdcc6", "#b8323a", "#f7f1e2", "#5a3420", expression="worried")
DOT = _spec("Dot", "plain", "#fde6d6", "#d6336c", "#ffd9e4", "#f0b83a", expression="surprised")
COP = _spec("Cop", "plain", "#f3cdb0", "#1f3a78", "#e9c04f", "#2b1c16", expression="determined")
CABBIE = _spec("Cabbie", "plain", "#f4d2b6", "#7c5a3a", "#e8dcc2", "#3a271d", expression="surprised")


def ride(m, T, M, s, fn):
    """Run fn on a private mesh in local space, then carry the result into the world with T + M * s."""
    tmp = Mesh()
    tmp.materials = m.materials
    tmp.eye = np.asarray(M).T @ (np.asarray(m.eye, float) - T) / s
    out = fn(tmp)
    M32, T32 = np.asarray(M, np.float32), np.asarray(T, np.float32)
    base = m.count
    for a in tmp.v:
        a[:, :3] = (a[:, :3] * np.float32(s)) @ M32.T + T32
        a[:, 3:6] = a[:, 3:6] @ M32.T
        m.v.append(a)
    for i in tmp.i:
        m.i.append((i + base).astype(np.int32))
    m.count += tmp.count
    for nm, hip, B, sh, el, ha, ft in tmp.limbs:
        g = lambda p: (T + np.asarray(M) @ (np.asarray(p, float) * s)).tolist()
        m.limbs.append((nm, g(hip), (np.asarray(M) @ np.asarray(B)).tolist(), [g(p) for p in sh], [g(p) for p in el], [g(p) for p in ha], [g(p) for p in ft]))
    return out


def inked(m, pos, rad, y, mat, seed, R=eye3, n=40, depth=1.0, w=.020, rings=0):
    if rings:
        rad, y = smooth_profile(rad, y, rings=rings)
    q = lathe(rad, y, n)
    q[:, :, 2] *= depth
    p = q @ np.asarray(R).T + pos
    nn = normals(p)
    m.add(p, mat, seed=seed, n=nn, uv=q)
    m.add(p + w * nn, 3, n=nn)


def iball(m, pos, size, mat, seed, R=eye3, w=.018, n=20, k=12):
    sz = np.broadcast_to(np.asarray(size, float), (3,))
    m.ball(pos, sz, mat, seed=seed, R=R, n=n, m=k)
    m.ball(pos, sz + w, 3, R=R, n=n, m=k)


# -- costume pieces -----------------------------------------------------------

def moustache(m, head, H, seed=5.0, s=1.0):
    for d in (-1, 1):
        m.ball(head + H @ V(d * .10 * s, -.115, .475), (.125 * s, .047 * s, .05), 110, seed=seed, R=H @ roll(-d * .25), n=14, m=10)


def fedora(m, head, H, band=1.0, felt=3.0):
    p = head + H @ V(0, .235, -.02)
    R = H @ tilt(-.10) @ roll(.06)
    inked(m, p, [.02, .50, .74, .775, .75, .50, .02], [.0, -.005, .03, .055, .075, .035, .03], 110, felt, R, depth=1.06)
    inked(m, p, [.50, .505, .49, .455, .40, .20, .02], [.03, .10, .25, .40, .455, .435, .40], 110, felt, R, depth=1.08)
    m.shape(p, [.508, .516, .508, .500], [.045, .05, .135, .14], 110, seed=band, R=R, n=40, depth=1.08)


def flat_cap(m, head, H, seed=5.0):
    p = head + H @ V(0, .27, -.03)
    R = H @ tilt(.14)
    inked(m, p, [.50, .535, .56, .50, .33, .02], [-.05, .0, .08, .17, .225, .24], 110, seed, R, depth=1.05)
    iball(m, p + R @ V(0, -.03, .44), (.34, .035, .22), 110, seed, R @ tilt(.12))


def police_cap(m, head, H):
    p = head + H @ V(0, .23, -.01)
    R = H @ tilt(-.06)
    inked(m, p, [.505, .52, .52, .505], [-.03, -.02, .13, .14], 110, 4.0, R)
    inked(m, p, [.50, .60, .665, .64, .45, .02], [.12, .20, .30, .345, .375, .385], 110, 8.0, R, depth=1.02)
    iball(m, p + R @ V(0, -.02, .43), (.36, .032, .23), 110, 4.0, R @ tilt(.20))
    m.ball(p + R @ V(0, .20, .575), (.085, .10, .035), 110, seed=9.0, R=R, n=12, m=8)


def curls(m, head, H, t=0.0):
    pts = [(0, .50, -.02, .22), (-.24, .44, .12, .19), (.24, .44, .12, .19), (-.02, .43, .26, .17), (-.42, .26, .06, .19), (.42, .26, .06, .19),
           (-.50, .02, -.02, .18), (.50, .02, -.02, .18), (-.48, -.20, -.06, .16), (.48, -.20, -.06, .16), (-.30, .36, -.28, .22), (.30, .36, -.28, .22),
           (0, .22, -.42, .24), (-.28, .02, -.40, .22), (.28, .02, -.40, .22), (0, -.12, -.44, .2)]
    for x, y, z, r in pts:
        m.ball(head + H @ V(x, y, z), r + .02, 3, R=H, n=16, m=10)
    for x, y, z, r in pts:
        m.ball(head + H @ V(x, y, z), r, 110, seed=2.0, R=H, n=16, m=10)
    for d in (-1, 1):                                     # hair ribbon and earrings
        iball(m, head + H @ V(.24 + d * .10, .60, .16), (.10, .07, .05), 110, 1.0, H @ roll(d * .4))


def apron(m, hip, B):
    a = np.linspace(-1.15, 1.15, 22)
    ys = np.linspace(.02, .74, 14)
    rt, yt = smooth_profile(.388 * np.array([0.01, .58, .82, .97, 1.06, 1.02, .95, .88, .64, .01]), [0, .004, .028, .072, .26, .55, .90, 1.02, 1.10, 1.14], rings=60)
    r = np.interp(ys, yt[:58], rt[:58]) + .026
    w = np.where(ys > .50, .62, 1.0)
    p = np.stack([np.stack([r[k] * np.sin(a * w[k]), np.full(22, ys[k]), r[k] * np.cos(a * w[k]) * .85], 1) for k in range(14)])
    m.add(p @ B.T + hip, 110, seed=0.0, closed=False)


def mug(m, hand, B, level=.8):
    p = hand + B @ V(0, -.10, .10)
    inked(m, p, [.02, .105, .115, .115, .02], [0, 0, .03, .26 * level + .03, .26 * level + .031], 111, 0.0, B, n=22, w=.014)
    for q in range(5):
        a = q * 1.257
        m.ball(p + B @ V(.055 * cos(a), .27 * level + .03, .055 * sin(a)), .068, 110, seed=10.0, n=10, m=8)
    m.ball(p + B @ V(0, .30 * level + .03, 0), .080, 110, seed=10.0, n=10, m=8)


def ticket(m, centre, right, upv, w=.80, h=.50):
    n = np.cross(right, upv)
    for s in (1, -1):
        quad(m, centre + n * s * .006, right * s, upv, w, h, 106, ROW["$100"] + 224.0)


# -- seated riders ------------------------------------------------------------

def driver(m, bp, B, scale, t, look=0.0, nod=0.0, bounce=0.0, expression="surprised", wheel=0.0, name="Cabbie"):
    k = .66 * scale
    T = bp + B @ (V(.34, .12 + bounce, -.36) * scale)

    def draw(q):
        hd, H = pose(q, t, CABBIE, V(0, 0, 0), posture="sit", idle_sway=.05, turn=look, nod=nod, lean=.06,
                     local_feet=[(-.16, .35, .55, None), (.16, .35, .55, None)],
                     local_hands=[(-.26, 1.42 + .10 * sin(wheel), .72), (.26, 1.42 - .10 * sin(wheel), .72)], elbow_out=(.22, .22), expression=expression, actor_id=name)
        flat_cap(q, hd, H)
    ride(m, T, B, k, draw)
    c = bp + B @ (V(.34, 1.02, .20) * scale)              # steering wheel
    R = B @ tilt(1.05)
    a = np.linspace(0, 2 * pi, 17)
    for a0, a1 in zip(a[:-1], a[1:]):
        m.rod(c + R @ V(.22 * cos(a0), 0, .22 * sin(a0)), c + R @ V(.22 * cos(a1), 0, .22 * sin(a1)), .022, 110, seed=4.0, n=6)
