"""What happens in a scene: hops, splashes, drops on the lens, steam, smoke, two lamps, and a camera that looks where you tell it to.
A: the cast, Cast(__file__). P: the pile of this picture. t: the time. t0: when it happens. name: a painted thing in art/."""
import numpy as np

from cards import at, clamp, mix, smooth
from cast import frame
from film import FAR


# ------------------------------------------------------------------------------------------ camera and light
def view(eye, aim, roll=0., ap=8., focus=None, jolt=(0., 0.), **kw):
    """A camera that stands at eye and looks at aim, sharp there (or focus units away). ap: how soft everything else gets. jolt: from shake()."""
    d = np.asarray(aim, float) - np.asarray(eye, float)
    return dict(x=eye[0] + jolt[0], y=eye[1] + jolt[1], z=eye[2], yaw=np.degrees(np.arctan2(d[0], -d[2])), pitch=np.degrees(np.arctan2(d[1], np.hypot(d[0], d[2]))),
                focus=float(np.linalg.norm(d)) if focus is None else focus, ap=ap, roll=roll, **kw)


def behind(cam, point, z):
    """The spot at depth z that this camera sees exactly behind the point: whoever stands there looks through that hole, or stands in that window. -> x, y"""
    k = (cam["z"] - z) / (cam["z"] - point[2])
    return cam["x"] + (point[0] - cam["x"]) * k, cam["y"] + (point[1] - cam["y"]) * k


def sun(power=.66, side=-1, tint=(1.05, 1., .92), aim=(0, -250, -100), cover=2100., size=130.):
    """The big lamp from one side, side -1 left or 1 right: it gives the soft shadows. Evening: power .6, tint (1.12, .84, .58)."""
    return dict(at=(aim[0] + 1500 * side, 2300, aim[2] + 2400), aim=aim, size=size, power=power, tint=tint, wide=80., cover=cover, share=1.2)


def sky(power=.47, tint=(1, 1, 1), aim=(0, -200, 0), cover=2600.):
    """A little light from everywhere. Every shot needs both: lamps=[sun(), sky()]"""
    return dict(dome=True, aim=aim, power=power, tint=tint, cover=cover, share=.8)


# ------------------------------------------------------------------------------------------ movement
def bump(t, t0, long=.24):
    """0, up, and back to 0: one hop that starts at t0. y + 60 * bump(t, HIT)"""
    return max(0., float(np.sin(np.pi * clamp((t - t0) / long))))


# ------------------------------------------------------------------------------------------ what flies, splashes and smokes
def crown(A, P, t, t0, name, x, y, z, tall, anchor=(.5, .04), up=.10, hold=.17, gone=.33, flip=False, to=None, **kw):
    """Something wet shoots up and falls back: paint never fades, it drops. to: (x, y) of the hole it goes back into."""
    u = t - t0
    if 0 <= frame(t) - t0 < gone:
        down = smooth((u - hold) / (gone - hold)) ** 1.4
        v = 1 - .96 * down
        wide = 1. if to is not None else (1 + .10 * down) / v
        x, y = (x, y) if to is None else (mix(x, to[0], down), mix(y, to[1], down))
        A.picture(P, name, x, y, z, tall * at(u, (0, .25), (up, 1., "o"), (hold, 1.05)) * v, sx=-wide if flip else wide, anchor=anchor, **kw)


def bits(A, name):
    """The single drops that lay around a painted splash: `cut` saves each of them as its own picture."""
    return [n for n in (f"{name}-bit-{i}" for i in range(1, 25)) if A.has(n)]


def drops(A, P, t, t0, name, x, y, z, n=22, reach=640., big=32., to_lens=1300., lens=2400., r0=100., keep_off=None, seed=1):
    """The drops of a painted splash fly, some of them straight at the lens. lens: the z of the camera. keep_off: (from, to), directions in radians
    where nothing flies because there is a face: 0 right, 1.57 up, 3.14 left."""
    seen, have = frame(t) - t0, bits(A, name)
    if not .06 < seen < .95 or not have:
        return
    r = np.random.default_rng(seed)
    for i in range(n):
        a, sp = r.uniform(.08, np.pi - .08), reach * r.uniform(.45, 1.2)
        fwd, s, spin, a0, who = r.uniform(-.1, 1.) * to_lens, big * r.uniform(1.1, 3.1), r.uniform(-500, 500), r.uniform(0, 360), have[int(r.integers(len(have)))]
        if keep_off and keep_off[0] < a < keep_off[1]:
            a = np.pi - a

        def where(u):
            return x + np.cos(a) * (r0 + sp * u * 1.5), y + np.sin(a) * (r0 * .7 + sp * u * 2.0) - 1500 * u * u, z + fwd * max(u - .12, 0) * 1.6 + i * 1.5
        X, Y, Z = where(seen)
        if lens - Z > 950 and np.hypot(X - x, Y - y) > .12 * reach:            # decided once for the whole picture
            A.picture(P, who, *where(t - t0), s, rot=spin * (t - t0) + a0)


def on_lens(A, P, t, t0, name, cam, hold=.13, own=.55, late=0., fling=1500.):
    """It hits the lens: blobs sit on the glass for a moment and are flung off to the sides. Hides a cut when t0 is a little before it. cam: the camera of this picture."""
    for i, (x, y, s, r, d) in enumerate(((-150, 210, 900, 12, .00), (240, -260, 760, 100, .035), (-230, -480, 560, 200, .06), (210, 560, 520, -40, .05), (330, 200, 480, 60, .02), (-330, -90, 420, 150, .03))):
        u, seen = t - t0 - d, frame(t) - t0 - d
        if -late < seen < hold + .32:
            v = max(u - hold, 0) / .20
            z, k = cam["z"] - 700 + i * 6, 700 / FAR
            n = np.array([x, y - 60]) / np.hypot(x, y - 60)
            X, Y = np.array([x, y]) + n * fling * v * v
            A.picture(P, name, cam["x"] + X * k, cam["y"] + Y * k, z, s * k * at(u, (0, .15), (.06, 1.08, "o"), (.12, 1.)), rot=r + 60 * v * v, shadow=False, own=own)


def steam(A, P, t, name, x, y, z, n=4, rate=.62, size=120., alpha=.62):
    """Little clouds that rise and thin out, all the time."""
    for i in range(n):
        u = (t * rate + i / n) % 1.
        A.picture(P, name, x + 46 * np.sin(u * 5 + i * 2) + 24 * np.sin(i * 7), y + 380 * u, z + i * 2., size * (.45 + .9 * u), rot=40 * u + 90 * i, alpha=alpha * np.sin(np.pi * u) ** .7, shadow=False, own=.35)


def smoke(A, P, t, t0, name, x, y, z, reach=330., size=1150., n=9, long=.17, gone=None):
    """A shot, a crash: clouds burst out of one point until they fill the picture. That hides a cut as well. gone: after how many seconds they have thinned out."""
    for i in range(n):
        u = (t - t0 - .012 * i) / long
        if u > 0 and not (gone and t - t0 >= gone):
            a, g = i * 2.4, 1 - (1 - min(u, 1)) ** 2
            fade = 1. if not gone else 1 - smooth((t - t0 - .4 * gone) / (.6 * gone))
            A.picture(P, name, x + np.cos(a) * reach * g, y + (np.sin(a) * 1.4 * reach + .3 * reach) * g, z + 14 * i + reach * g, size * (.12 + .88 * g), rot=i * 50 + 30 * min(u, 3), alpha=fade, shadow=False, own=.45)


def thrown(A, P, t, t0, t1, name, a, b, tall, up=0., spin=-500., **kw):
    """From a to b (points in the room), and out of sight afterwards. up: how high it goes on the way."""
    if t0 <= t < t1:
        u = (t - t0) / (t1 - t0)
        x, y, z = np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
        A.picture(P, name, x, y + 4 * up * u * (1 - u), z, tall, rot=spin * (t - t0), **kw)
