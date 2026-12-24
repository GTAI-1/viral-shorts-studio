"""The street landing: one unbroken camera shot, built around a true story from 1956.

What to learn from it: the plane, the cars, the people and the camera are all functions of the time t, so the landing,
the braking taxi and the jumping crowd always meet at the same moment. The whole shot is 14.4 seconds long;
project.json uses the part from 4.0 s ("scene_from"), where the wheels touch the ground on the word "landed"."""

from functools import lru_cache
from math import atan2, cos, exp, pi, sin
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent

from toon.camera import Shot
from toon.characters import pose
from toon.core import V, ease, eye3, lerp, roll, rot, smooth, tilt, unit
from toon.lighting import LIGHT_PRESETS
from toon.scene import Scene
import machines
import people
import street
from people import CABBIE, COP, DOT, GUS, SAL, TOMMY

LENGTH = 14.4
MOON = unit(V(.058, .452, .890))
LIGHT_PRESETS["bar_bet_night"] = (tuple(MOON), 0.0, 0.72)

# --------------------------------------------------------------- flight path (main wheels, world space)
TOUCH, STOP = 8.90, 11.20
PATH = smooth([
    (-0.6, 0.2, 43.0, 214.0), (0.0, 0.5, 32.0, 192.0), (0.8, 1.6, 15.6, 162.0), (1.62, 2.2, 5.1, 134.0), (2.4, 1.1, 3.9, 118.5), (3.2, -0.9, 4.5, 105.5),
    (4.2, 0.5, 3.45, 90.0), (5.5, 0.9, 3.7, 69.5), (7.0, 0.3, 2.75, 46.0), (8.0, 0.6, 1.05, 31.2), (8.55, 0.7, 0.18, 23.4), (TOUCH, 0.7, 0.0, 18.6),
    (9.08, 0.65, 0.20, 16.3), (9.30, 0.6, 0.0, 13.6), (9.6, 0.4, 0.0, 10.2), (10.1, -0.6, 0.0, 5.3), (10.7, -2.55, 0.0, 1.3), (STOP, -3.50, 0.0, 0.0),
    (11.45, -3.38, 0.0, 0.0), (15.5, -3.38, 0.0, 0.0)], .075)
TURN = smooth([(8.0, 0.0), (9.45, 0.0), (9.9, .34), (10.4, 1.05), (10.85, 1.66), (11.2, 1.64), (11.55, pi / 2), (15.5, pi / 2)], .09)
TAIL = smooth([(7.4, 0.0), (8.6, -.055), (9.3, -.02), (10.0, -.06), (10.7, -.142), (11.05, -.085), (11.28, -.02), (11.62, -.142), (15.5, -.142)], .06)


@lru_cache(4096)
def flight(t):
    p = PATH(t)
    v, a = PATH(t, 1), PATH(t, 2)
    p = V(p[0], max(0.0, p[1]), p[2])
    air = 1.0 - ease(TOUCH - .25, TOUCH + .15, t)
    head = atan2(v[0], v[2]) % (2 * pi) if air > 0 else pi
    yaw = pi + (head - pi) * air * .8 + float(TURN(t)[0]) * (t > 8.0)
    climb = atan2(v[1], max(6.0, float(np.hypot(v[0], v[2]))))
    pitch = -climb * .80 * air - .05 * air + (float(TAIL(t)[0]) if t > 7.4 else 0.0)
    bank = float(np.clip(a[0] * .060, -.36, .36)) * air + .02 * sin(t * 5.1) * air
    if t > 9.3:                                                                    # leans out of the drift, then rocks to rest
        bank += -.085 * ease(9.6, 10.2, t) * (1 - ease(10.7, 11.15, t))
        if t > STOP:
            bank += .035 * sin((t - STOP) * 11.0) * exp(-(t - STOP) * 3.2)
    squat = 0.0
    for t0, k in ((TOUCH, .10), (9.30, .13), (STOP - .05, .06)):
        if t > t0:
            squat += k * sin((t - t0) * 15.0) * exp(-(t - t0) * 6.0)
    return p, yaw, pitch, bank, squat


REVS = 16.5                    # on camera; the engine note is built from the same turns, pitched up
_ts = np.arange(-1.0, 16.0, .002)
_rev = np.where(_ts < 11.15, REVS, np.where(_ts < 13.0, REVS * np.clip(1 - (_ts - 11.15) / 1.45, 0, 1) ** 1.7, 0.0))
_prop = np.cumsum(_rev) * .002 * 2 * pi
_vz = np.linalg.norm(PATH(_ts, 1)[:, [0, 2]], axis=1)
_roll = np.cumsum(np.where(_ts < TOUCH, 0, _vz) * .002) / .42
prop_angle = lambda t: float(np.interp(t, _ts, _prop)) + .6
wheel_angle = lambda t: float(np.interp(t, _ts, _roll))


# --------------------------------------------------------------- one-take camera
# (t, eye rel. to plane, aim rel. to plane) while chasing; world keys at both ends; w blends between them.
REL_EYE = smooth([(1.2, -1.2, 3.4, 12.5), (2.4, -1.1, 3.9, 12.6), (3.0, -1.5, 4.7, 11.6), (3.7, -1.4, 4.5, 10.2), (4.25, -1.4, 3.3, 8.6), (4.75, -2.9, 2.2, 6.3), (5.25, -4.3, 1.75, 2.8), (5.75, -4.1, 1.8, -.4),
                  (6.3, -3.55, 1.95, -1.55), (6.85, -3.35, 1.80, -2.4), (7.3, -2.6, .85, -5.4), (7.75, -.5, .30, -8.6), (8.25, 1.35, 1.60, -9.9), (8.50, 1.10, 1.35, -9.0), (8.85, .10, .50, -6.1), (9.25, -.15, .48, -5.9), (9.65, .9, .95, -8.6), (10.0, 1.3, 1.35, -9.9), (16, 1.3, 1.10, -10.2)], .11)
REL_AIM = smooth([(-1, 0, -4.8, 0), (0, 0, -4.8, 0), (.9, 0, -1.2, 0), (1.45, 0, 1.6, 0), (2.4, .1, 1.3, -2.8), (3.1, .7, .4, -4.0), (3.8, .7, .1, -4.0), (4.75, -.1, 2.0, -.9), (5.25, -.2, 2.2, .3), (6.85, -.2, 2.18, .1),
                  (7.4, .1, 1.7, .4), (7.9, .9, 1.5, .6), (8.45, 1.15, 1.30, .6), (8.85, .15, 1.02, .6), (9.25, .05, 1.05, .6), (9.7, .3, 1.6, .4), (16, .4, 1.6, .4)], .10)
W_EYE = smooth([(-1, -2.3, .75, 122.5), (0, -2.1, .85, 125.4), (1.3, -1.6, 1.30, 130.9), (2.0, -1.4, 1.75, 130.5), (3, -1.0, 2.4, 127), (9.4, 1.6, 1.15, 2.6), (10.1, 2.3, 1.25, -5.2), (10.7, 3.1, 1.45, -8.3), (11.25, 3.2, 1.65, -9.2),
                (11.75, 2.2, 1.70, -9.1), (12.2, .3, 1.62, -8.4), (12.65, -1.05, 1.56, -7.7), (13.3, -1.38, 1.55, -7.15), (LENGTH + .2, -1.50, 1.58, -6.75)], .15)
W_AIM = smooth([(9.4, .3, 1.7, 11), (10.1, -1.2, 2.4, 5), (10.7, -4.6, 3.5, 1.2), (11.25, -6.3, 4.1, 0.2), (11.75, -5.0, 3.3, -.4), (12.2, -2.6, 2.70, -1.0), (12.65, -1.92, 2.56, -1.2), (13.3, -1.72, 2.52, -1.2), (LENGTH + .2, -1.74, 2.46, -1.2)], .13)
LENS = smooth([(-1, 57), (0, 57), (1.2, 62), (2.2, 64), (3.6, 60), (4.8, 54), (5.8, 43), (6.8, 42), (7.6, 52), (9.0, 54), (10.0, 56), (11.2, 58), (11.9, 54), (12.6, 46), (13.4, 43.5), (LENGTH + .2, 39)], .14)
BANK = smooth([(-1, 0), (1.2, 0), (2.0, -5), (2.8, 3), (3.6, -3), (4.6, 4), (5.6, 2), (7.0, -1.5), (8.2, 1.5), (9.7, 2.5), (10.6, -3), (11.6, 1.5), (12.5, 0), (15, 0)], .16)


def glide(a, b, x):
    """Blend with no sudden change of speed, push or jerk at either end."""
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u ** 4 * (35 - 84 * u + 70 * u * u - 20 * u ** 3)


def _eye(t):
    P = PATH(t)
    P = V(P[0], max(0.0, P[1]), P[2])
    return lerp(W_EYE(t), P + REL_EYE(t), glide(1.10, 2.95, t) * (1 - glide(9.05, 10.55, t)))


_et = np.arange(-.6, LENGTH + .6, .01)
EYE = smooth([(float(t), *_eye(float(t))) for t in _et], .085)


def _aim(t):
    P = PATH(t)
    P = V(P[0], max(0.0, P[1]), P[2])
    return lerp(W_AIM(max(t, 9.4)), P + REL_AIM(t), 1 - glide(9.40, 10.70, t))


AIM = smooth([(float(t), *_aim(float(t))) for t in _et], .07)


def camera_at(t):
    eye, aim = EYE(t), AIM(t)
    # touchdown and stop kick the camera a little
    for t0, k in ((TOUCH, .075), (9.30, .075), (STOP, .055)):
        if t > t0:
            aim = aim + V(0, k * sin((t - t0) * 22.0) * exp(-(t - t0) * 6.0), 0)
    return eye, aim, float(LENS(t)[0]), float(BANK(t)[0])


def _keys():
    ts = np.arange(-.3, LENGTH + .3, .02).round(4)
    return [(float(t), *camera_at(float(t))) for t in ts]


# --------------------------------------------------------------- traffic
def _cab_a(t):
    """Crosses W 191st ahead of the plane and stands on its brakes."""
    k = smooth([(1.0, -46.0), (2.2, -23.0), (2.9, -9.0), (3.35, -1.4), (3.75, 1.5), (4.05, 1.85), (16, 1.85)], .06)
    x, v, a = float(k(t)[0]), float(k(t, 1)[0]), float(k(t, 2)[0])
    s = ease(3.05, 3.9, t)
    return V(x, 0, 90.8 + .9 * s), pi / 2 - .34 * s, float(np.clip(-a * .0035, -.02, .085)), v, x


def _cab_b(t):
    """Same lane, same direction: a yellow cab finds a plane overhead, brakes and dives for the kerb."""
    k = smooth([(5.8, 58.0), (7.4, 38.4), (8.0, 31.6), (8.45, 27.4), (8.9, 24.2), (9.35, 21.9), (9.8, 20.9), (10.2, 20.6), (16, 20.6)], .09)
    sx = smooth([(5.8, 3.3), (7.9, 3.35), (8.35, 3.75), (8.9, 4.75), (9.5, 5.35), (16, 5.4)], .12)
    z, x = float(k(t)[0]), float(sx(t)[0])
    vz, vx = float(k(t, 1)[0]), float(sx(t, 1)[0])
    az, ax = float(k(t, 2)[0]), float(sx(t, 2)[0])
    h = .30 * exp(-((t - 8.75) / .42) ** 2)
    rock = .035 * sin((t - 10.1) * 12) * exp(-(t - 10.1) * 4) if t > 10.1 else 0.0
    return V(x, 0, z), pi - h, float(np.clip(ax * .012, -.09, .09)), float(np.clip(az * .0045, -.02, .08)) + rock, -z


def _sedan_c(t):
    k = smooth([(0, 146.0), (1.6, 128.0), (3.2, 113.0), (4.2, 106.6), (4.8, 105.2), (16, 105.2)], .1)
    sx = smooth([(0, 2.7), (2.3, 2.7), (3.3, 3.10), (16, 3.15)], .15)
    z = float(k(t)[0])
    return V(float(sx(t)[0]), 0, z), pi + .9 * float(sx(t, 1)[0]) / 9.0, z


def _traffic(m, t):
    if t < 6.5:
        p, yaw, pitch, v, dist = _cab_a(t)
        bp, B = machines.car(m, p, yaw, 0, roll_angle=dist / .45, pitch=pitch, taxi=True, steer=.3 * ease(3.05, 3.8, t))
        people.driver(m, bp, B, 1.12, t, look=.1 + .7 * ease(2.8, 3.2, t), nod=-.30 * ease(2.8, 3.2, t), expression="surprised" if t > 2.8 else "smile", wheel=t * 3, name="CabbieA")
        for s in (-1, 1):
            m.lights.append(((p + rot(yaw) @ V(s * .8, 1.0, 3.6)).tolist(), (1.1, .92, .58), 9.0))
        pz, py, z = _sedan_c(t)
        bp, B = machines.car(m, pz, py, 2, roll_angle=-z / .45, pitch=.02 * ease(2.8, 3.4, t))
        people.driver(m, bp, B, 1.12, t, look=.3 * sin(t * 2), nod=-.35 * ease(2.2, 2.6, t), expression="surprised", name="CabbieC")
    if t > 6.3:
        p, yaw, lean, pitch, dist = _cab_b(t)
        bp, B = machines.car(m, p, yaw, 0, roll_angle=dist / .45, lean=lean, pitch=pitch, taxi=True, steer=1.1 * (yaw - pi))
        people.driver(m, bp, B, 1.12, t, look=.75 * ease(7.3, 7.6, t), nod=-.22 * ease(7.3, 7.6, t) * (1 - ease(8.3, 8.6, t)), expression="smile" if t < 7.4 else "surprised", wheel=(yaw - pi) * 6, name="CabbieB")
        for s in (-1, 1):
            m.lights.append(((p + rot(yaw) @ V(s * .8, 1.0, 3.8)).tolist(), (1.25, 1.02, .62), 10.0))


# --------------------------------------------------------------- Tommy at the controls
def _tommy(m, t, o, B, bank):
    leanout = ease(11.50, 11.95, t)
    take = ease(12.05, 12.40, t)
    show = ease(12.70, 13.05, t)
    wave = ease(5.95, 6.25, t) * (1 - ease(7.05, 7.35, t))
    fright = ease(8.45, 8.7, t) * (1 - ease(9.45, 9.7, t))
    jolt = sum(k * sin((t - t0) * 16) * exp(-(t - t0) * 6) for t0, k in ((TOUCH, .06), (9.3, .08), (STOP, .10)) if t > t0)
    turn = .95 * ease(5.2, 5.7, t) * (1 - ease(7.1, 7.5, t)) + .5 * ease(9.7, 10.2, t) * (1 - ease(10.9, 11.3, t))
    turn += -1.15 * leanout - .42 * take * (1 - show) + .04 * show + .12 * sin(t * 3.0) * (t < 5)
    nod = .05 - .10 * wave + .18 * ease(12.2, 12.45, t) * (1 - ease(12.75, 13.0, t)) - .12 * show + jolt
    expr = ("smile" if t < 8.5 else "surprised" if t < 9.75 else "determined" if t < 11.0 else "smile" if t < 12.35 else "surprised" if t < 13.0 else "smile")
    if 6.62 < t < 6.74 or 13.55 < t < 13.67:
        expr = "blink"
    seat = V(lerp(.12, -.12, leanout), .71 - .07 * leanout, lerp(-.18, .02, leanout))
    T = o + B @ seat
    yoke = .12 * sin(t * 4.3) + bank * .9
    hR = V(-.26, 1.40 - yoke * .5, .95)                                            # -x hand (his right)
    hL = V(.26, 1.40 + yoke * .5, .95)
    salute = V(1.12, 1.42 + .09 * abs(sin(t * 6.5)), 1.20)
    hL = lerp(hL, salute, wave)
    grip = V(.40, 1.30, .62)
    hL = lerp(hL, grip, leanout)
    # right hand: rest on the sill, meet the ticket, then hold it up
    loc = lambda x, y, z: B.T @ (V(x, y, z) - T) / .86
    sill, meet = V(-1.02, 1.46, .30), loc(-2.06, 2.08, -1.36)
    up = loc(-1.98, 2.12 + .025 * sin(t * 7), -1.45)
    hR = lerp(hR, sill, leanout)
    hR = lerp(hR, meet, take)
    hR = lerp(hR, up, show)

    def draw(q):
        limb = q.limb

        def over_the_sill(a, b, c, *rest, **kw):                                   # the ticket arm bends over the door, not through it
            if take > 0 and np.linalg.norm(np.asarray(c) - hR) < 1e-6:
                b = lerp(np.asarray(b, float), (V(-.97, 1.80, -.52) - seat) / .86, take)
            return limb(a, b, c, *rest, **kw)

        q.limb = over_the_sill
        hd, H = pose(q, t, TOMMY, V(0, 0, 0), posture="sit", idle_sway=.06, yaw=0.0, turn=turn, nod=nod, lean=.04 + jolt * .8 + .10 * fright, bank=-bank * .35 + .44 * leanout, bob=jolt * .4 - .03 * fright,
                     torso_yaw=-.45 * leanout, local_feet=[(-.18, .30, .60, None), (.18, .30, .60, None)], hands=[hR, hL], elbow_out=(.16, .20), expression=expr, actor_id="Tommy")
        _, hip, Bt, *_ = q.limbs[-1]
        hip, Bt = np.asarray(hip), np.asarray(Bt)
        for d in (-1, 1):                                                          # open collar and loosened tie
            q.ball(hip + Bt @ V(d * .13, 1.02, .30), (.15, .055, .07), 110, seed=0.0, R=Bt @ roll(d * .55), n=14, m=8)
        q.ball(hip + Bt @ V(.02, .92, .355), (.055, .06, .05), 110, seed=6.0, R=Bt, n=10, m=8)
        q.ball(hip + Bt @ V(.05, .72, .375), (.07, .17, .035), 110, seed=6.0, R=Bt @ roll(.12), n=12, m=8)
        return hd, H
    people.ride(m, T, B, .86, draw)
    hand = np.asarray(m.limbs[-1][5][0])
    # yoke
    c = o + B @ V(.12, 1.78, .60)
    R = B @ roll(yoke) @ tilt(pi / 2 - .15)
    a = np.linspace(-.55, pi + .55, 13)
    for a0, a1 in zip(a[:-1], a[1:]):
        m.rod(c + R @ V(.24 * cos(a0), 0, -.24 * sin(a0)), c + R @ V(.24 * cos(a1), 0, -.24 * sin(a1)), .024, 110, seed=4.0, n=8)
    return hand


# --------------------------------------------------------------- the people outside the bar
def _hop(t, t0, a, b, h=.34, d=.34):
    """Both feet leave the ground together, land together; plants stay locked before and after."""
    w = ease(t0, t0 + d, t)
    air = 0 < (t - t0) < d
    return lerp(a, b, w), (h * sin(pi * min(1, max(0, (t - t0) / d))) if air else 0.0), (None if air else (0 if t <= t0 else 1))


def _stand(m, t, spec, t_hop, a, b, yaw, hands, **kw):
    p, lift, plant = _hop(t, t_hop, np.asarray(a, float), np.asarray(b, float))
    R = rot(yaw)
    feet = [(p + R @ V(s * .20, 0, .02 * s) + V(0, lift, 0), None if plant is None else 2 * plant + (s > 0), R) for s in (-1, 1)]
    crouch = -.14 * ease(t_hop - .16, t_hop, t) * (1 - ease(t_hop, t_hop + .10, t)) - .12 * ease(t_hop + .26, t_hop + .36, t) * (1 - ease(t_hop + .36, t_hop + .62, t))
    hd, H = pose(m, t, spec, p, yaw=yaw, feet=feet, bob=lift + crouch, hands=[p + R @ np.asarray(h, float) + V(0, lift * .8, 0) for h in hands], idle_sway=.08, **kw)
    _, hip, B, _, _, hh, _ = m.limbs[-1]
    return hd, H, np.asarray(hip), np.asarray(B), np.asarray(hh[0]), np.asarray(hh[1])


def _crowd(m, t):
    if t < 8.0:
        return
    k = .16
    P = flight(t)[0]
    cheer = ease(11.75, 12.1, t)
    beat = abs(sin((t - 11.75) * 5.4)) * cheer
    # Sal, who lost the bet
    look = atan2(P[0] + 8.7, P[2] - .4) - 1.35
    shock = ease(10.35, 10.65, t)
    drop = ease(11.3, 11.7, t)
    hd, H, hip, B, L, R = _stand(m, t, SAL, 10.62, (-8.15, k, -1.15), (-8.95, k, -1.25), 1.35,
                                 [lerp(V(-.52, 1.35, .30), V(-.62, 1.95, .52), shock * (1 - drop)) + V(0, -.05 * drop, 0), lerp(V(.46, 1.62, .46), V(.66, 2.05, .42), shock * (1 - .7 * drop))],
                                 turn=float(np.clip(look, -.9, .9)) * .8, lean=.05 - .20 * shock * (1 - drop), nod=-.06 * shock + .12 * drop,
                                 expression="smug" if t < 10.2 else ("surprised" if t < 12.5 else "worried"))
    people.fedora(m, hd + H @ V(0, .16 * sin(pi * ease(10.62, 11.0, t)), 0), H)
    people.moustache(m, hd, H, 4.0)
    people.mug(m, R, B @ tilt(-.2 * shock), .9)
    ca = hd + H @ V(.12, -.22, .50)                                                # the cigar gives up at 11.0
    fall = max(0.0, t - 11.0)
    if fall < .55:
        c = ca + V(.55 * fall, -4.6 * fall * fall, 0)
        d = H @ rot(.35) @ tilt(.1 + fall * 9) @ V(0, 0, 1)
        m.rod(c, c + d * .26, .034, 110, seed=5.0, n=10)
        m.ball(c + d * .27, .034, 103, seed=2.0, n=8, m=6)
    # Dot, delighted
    look = atan2(P[0] + 9.3, P[2] - 1.6) - 1.45
    hd, H, hip, B, L, R = _stand(m, t, DOT, 10.56, (-8.75, k, 1.45), (-9.45, k, 1.35), 1.45,
                                 [lerp(V(-.42, 1.55, .42), V(-.30, 2.02, .56), shock) + V(-.35, .85, -.1) * cheer + V(0, .12 * beat, 0),
                                  lerp(V(.44, 1.45, .42), V(.30, 2.02, .56), shock) + V(.35, .85, -.1) * cheer + V(0, .12 * beat, 0)],
                                 turn=float(np.clip(look, -.9, .9)) * .8, lean=-.12 * shock * (1 - cheer), expression="smile" if t > 11.8 or t < 9.9 else "surprised")
    people.curls(m, hd, H, t)
    # Gus the bartender in the doorway
    look = atan2(P[0] + 10.4, P[2] + .2) - 1.5
    hd, H, hip, B, L, R = _stand(m, t, GUS, 10.70, (-10.15, k + .1, .1), (-10.45, k + .1, .1), 1.5,
                                 [lerp(V(-.50, 1.30, .40), V(-.72, 2.72, .20), shock), lerp(V(.50, 1.30, .40), V(.72, 2.72, .20), shock)],
                                 turn=float(np.clip(look, -.9, .9)) * .8, lean=-.08 * shock, expression="neutral" if t < 10.1 else ("surprised" if t < 12.3 else "smile"))
    people.apron(m, hip, B)
    people.moustache(m, hd, H, 5.0, 1.25)
    q = L + V(0, -.02, 0)                                                          # bar towel
    s = np.linspace(0, 1, 9)
    g = np.stack([np.stack([q[0] + .03 * np.sin(s * 5 + t * 7), q[1] - .55 * s, q[2] + sg * (.10 + .05 * s) + .05 * np.sin(s * 4 + t * 9)], 1) for sg in (-1, 1)], 1)
    m.add(g, 110, seed=0.0, closed=False)


COP_A, COP_B = V(4.10, 0, -4.30), V(-.56, 0, -1.82)
COP_YAW = atan2(COP_B[0] - COP_A[0], COP_B[2] - COP_A[2])


def _cop(m, t, tommy_hand, fwd):
    """Four locked steps to the cockpit, then the ticket changes hands."""
    if t < 8.0:
        return
    t0, dt, n = 10.60, .205, 7
    R = rot(COP_YAW)
    step = (COP_B - COP_A) / (n - .5)
    pos = {-1: COP_A.copy(), 1: COP_A.copy()}
    pid = {-1: 0, 1: 1}
    lift = {-1: 0.0, 1: 0.0}
    for q in range(n + 1):
        s = 1 if q % 2 == 0 else -1
        w = ease(t0 + q * dt, t0 + (q + 1) * dt, t)
        if w <= 0:
            break
        goal = COP_A + step * min(q + (1 if q else .5), n - .5)
        prev = pos[s]
        pos[s] = lerp(prev, goal, w)
        lift[s] = .20 * sin(pi * w)
        pid[s] = None if w < 1 else 2 * q + 2
    feet = [(pos[s] + R @ V(s * .19, 0, 0) + V(0, lift[s], 0), pid[s], R) for s in (-1, 1)]
    c = (pos[-1] + pos[1]) / 2
    walk = ease(t0, t0 + .2, t) * (1 - ease(t0 + 7.2 * dt, t0 + 8 * dt, t))
    give = ease(11.95, 12.32, t)
    rel = ease(12.50, 12.80, t)
    # writing on the pad before; then the hand meets Tommy's
    sw = sin((t - t0) / dt * pi) * walk
    hl = c + R @ V(-.40, 1.62, .46 - .10 * sw)
    hr = c + R @ V(.34 + .05 * sin(t * 21) * (1 - give), 1.72, .50 + .03 * cos(t * 17) * (1 - give) + .12 * sw)
    meet = tommy_hand + V(.34, .02, -.02)
    akimbo = c + R @ V(.60, 1.42, .16)
    hr = lerp(lerp(hr, meet, give), akimbo, rel)
    look = -.15 - .20 * ease(10, 10.6, t) - .45 * give - .16 * ease(12.75, 13.1, t) + .16 * sin((t - 13.2) * 9.5) * ease(13.2, 13.35, t) * (1 - ease(14.0, 14.25, t))
    hd, H = pose(m, t, COP, c, yaw=COP_YAW, feet=feet, bob=.05 * abs(sw), torso_yaw=-.30 * ease(11.9, 12.3, t), turn=look, nod=.05 + .12 * (t < 10) , lean=.04 + .10 * walk + .04 * give * (1 - rel),
                 hands=[hl, hr], idle_sway=.06, elbow_out=(.26, .30), expression="neutral" if t < 10.0 else ("surprised" if t < 11.0 else ("determined" if t < 12.95 else "smug")))
    _, hip, B, _, _, hh, _ = m.limbs[-1]
    hip, B, L, Rh = np.asarray(hip), np.asarray(B), np.asarray(hh[0]), np.asarray(hh[1])
    people.police_cap(m, hd, H)
    people.moustache(m, hd, H, 4.0, .85)
    m.ball(hip + B @ V(.17, .80, .33), (.075, .09, .03), 110, seed=9.0, R=B, n=10, m=8)
    pb = B @ tilt(-.55)
    from street import boxes
    boxes(m, [L + B @ V(.10, .06, .12)], [(.30, .40, .05)], 110, 4.0, pb)
    if t < 12.40:                                                                  # ticket: on the pad, then between two hands
        boxes(m, [L + B @ V(.10, .06, .12) + pb @ V(0, .0, .035)], [(.26, .34, .012)], 110, 10.0, pb)
    return Rh


def _ticket(m, t, cop_hand, tommy_hand):
    if cop_hand is None or t < 11.72:
        return
    held = ease(12.36, 12.52, t)                                                   # weight passes from cop to Tommy
    cen = lerp(cop_hand + V(-.17, .27, -.05), tommy_hand + V(.12, .33, -.09), held)
    up_ = ease(12.70, 13.05, t)
    to_eye = m.eye - cen
    n = unit(V(to_eye[0], .15 * to_eye[1], to_eye[2]))
    r = unit(np.cross(V(0, 1, 0), n))
    u = np.cross(n, r)
    sw = .10 * sin(t * 6) * (1 - up_) + .05 * sin(t * 3)
    r, u = r * cos(sw) + u * sin(sw), u * cos(sw) - r * sin(sw)
    s = ease(11.72, 11.95, t)
    people.ticket(m, cen, r, u, .84 * s + .01, .525 * s + .01)


# --------------------------------------------------------------- air, rubber, laundry, paper
def _wheel_tracks(t):
    p, yaw, *_ = flight(t)
    R = rot(yaw)
    return [p + R @ V(s * 1.42, 0, 0) for s in (-1, 1)], p + R @ V(0, 0, -6.0)


_TR = np.arange(TOUCH, STOP + .02, .04)
_TRACK = np.array([_wheel_tracks(float(a))[0] for a in _TR])
_TAILP = np.array([_wheel_tracks(float(a))[1] for a in _TR])


def _marks(m, t):
    n = int(np.searchsorted(_TR, t))
    if n < 3:
        return
    for s in range(2):
        for a, b in ((0, 5), (10, n)):
            q = _TRACK[a:min(b, n), s]
            if len(q) < 3:
                continue
            d = unit(np.gradient(q, axis=0) + 1e-9)
            side = np.stack([-d[:, 2], 0 * d[:, 0], d[:, 0]], 1) * .115
            g = np.stack([q - side, q + side], 1)
            g[:, :, 1] = .014
            m.add(g, 112, n=np.broadcast_to(V(0, 1, 0), g.shape), closed=False)


def _air(m, t):
    rng = np.random.default_rng(7)
    e = m.eye
    # halos round lamps and neon
    zs = np.array([z for z in street.LAMP_Z if abs(z - e[2]) < 75])
    if len(zs):
        c = np.array([[s * 7.43, 6.2, z] for z in zs for s in (-1, 1)])
        d = np.linalg.norm(c - e, axis=1)
        m.air.emit(c, 1.55, .30 * np.clip(d / 7 - .3, 0, 1) * np.clip(1.5 - d / 60, .2, 1), 4, 0.0)
    if abs(e[2]) < 70:
        m.air.emit([[-10.05, 10.9, 0], [-10.05, 8.8, 0], [-10.05, 6.8, 0]], 3.2, .16, 4, 1.0)
        m.air.emit([[-11.0, 2.2, .6]], 3.0, .16, 4, 0.0)
    # steam from the manholes
    for k, z in enumerate((133.5, 71.5, 40.5, -21.5)):
        if abs(z - e[2]) < 60:
            push = 1.8 * exp(-((t - (1.7, 5.4, 7.3, 99)[k]) / .5) ** 2)
            for q in range(12):
                a = (t * .34 + k * .31 + q / 12) % 1.0
                m.air.emit(V(1.9 + (push + .5) * a + .10 * sin(t + q), .05 + 3.0 * a, z + .2 * cos(t * .7 + q * 1.7) * a), .22 + .75 * a, .34 * sin(a * pi), 5, q * .19)
    # tyre smoke: every puff is born under a wheel and keeps drifting
    if t > TOUCH:
        births = np.concatenate([rng.normal(TOUCH + .03, .03, 26), rng.normal(9.33, .03, 30), rng.uniform(9.55, 11.12, 230)])
        side = rng.integers(0, 2, len(births))
        rn = rng.normal(size=(len(births), 3))
        age = t - births
        life = 1.0 + .7 * rng.random(len(births))
        ok = (age > 0) & (age < life)
        if ok.any():
            b = births[ok]
            i = np.clip(np.searchsorted(_TR, b), 0, len(_TR) - 1)
            p = _TRACK[i, side[ok]]
            vel = np.gradient(_TRACK[:, 0], .04, axis=0)[i] * .22
            a = age[ok][:, None]
            u = age[ok] / life[ok]
            pos = p + vel * a + rn[ok] * V(.55, .20, .55) * a + V(0, .16, 0) + V(0, .85, 0) * a
            m.air.emit(pos, .20 + 1.05 * u ** .7, .46 * (1 - u) ** 1.2 * np.clip(age[ok] * 14, 0, 1), 5, rng.random(ok.sum()))
    # tail wheel sparks through the drift
    if 9.9 < t < 12.0:
        n = 420
        births = rng.uniform(9.95, 11.0, n)
        age = t - births
        life = .25 + .45 * rng.random(n)
        ok = (age > 0) & (age < life)
        if ok.any():
            i = np.clip(np.searchsorted(_TR, births[ok]), 1, len(_TR) - 1)
            v = (_TAILP[i] - _TAILP[i - 1]) / .04
            a = age[ok][:, None]
            rn = rng.normal(size=(n, 3))[ok]
            pos = _TAILP[i] + (v * .55 + rn * V(1.5, .9, 1.5) + V(0, 2.3, 0)) * a - V(0, 4.9, 0) * a * a + V(0, .08, 0)
            m.air.emit(pos[pos[:, 1] > 0], .030, .95 * (1 - (age[ok] / life[ok])[pos[:, 1] > 0]), 2, .5)
    # exhaust
    p, yaw, pitch, bank, sq = flight(t)
    if t > 7.0 and t < 12.4:
        for k in range(8):
            a = ((t * 3.1 + k / 8) % 1.0)
            q, y2, *_ = flight(max(0, t - a * .32))
            m.air.emit(q + rot(y2) @ V(.35, .62, .9) + V(0, .3 * a, 0), .08 + .30 * a, .16 * (1 - a), 3, k * .1)


def _laundry(m, t):
    """A line of washing over the street; the wash of the plane throws it up."""
    if t > 5.0:
        return
    z0, tp = 112.0, 2.80
    x = np.linspace(-10.0, 10.0, 41)
    sag = lambda x: 11.2 - 1.0 * (1 - (x / 10.0) ** 2)
    pts = np.stack([x, sag(x), np.full_like(x, z0)], 1)
    for a, b in zip(pts[:-1], pts[1:]):
        m.rod(a, b, .018, 110, seed=0.0, n=5)
    g = 1.35 * exp(-max(0, t - tp) * 1.5) * ease(tp - .12, tp + .12, t)
    SLEEVES = ((-.62, -.34, -.86, -.62, .02, .78), (.34, .62, .62, .86, .02, .78))
    LEGS = ((-.34, -.02, -.38, -.12, .80, 1.75), (.02, .34, .12, .38, .80, 1.75))
    kinds = dict(shirt=((-.42, .42, -.40, .40, 0, 1.15), *SLEEVES), johns=((-.36, .36, -.34, .34, 0, .85), *SLEEVES, *LEGS), pants=((-.34, .34, -.34, .34, 0, .82), *LEGS),
                 sheet=((-.80, .80, -.78, .78, 0, 1.65),), socks=((-.30, -.06, -.30, -.06, 0, .60), (.06, .30, .06, .30, 0, .60)))
    for k, (cx, kind, seed) in enumerate(((-8.2, "sheet", 0), (-6.0, "shirt", 6), (-4.1, "johns", 1), (-2.5, "socks", 9), (-.9, "shirt", 0), (1.0, "pants", 6), (3.1, "johns", 1), (5.0, "sheet", 10), (7.2, "shirt", 9))):
        d = np.linspace(0, 1.8, 19)
        s = d / 1.8
        ang = .10 * np.sin(t * 2.2 + k) * s + g * (.75 + .35 * sin(k * 2.1)) * (.55 + .45 * s) + g * .35 * np.sin(t * 19 + s * 5 + k)
        dy, dz = np.cumsum(np.cos(ang)) * .1 - .1 * np.cos(ang[0]), np.cumsum(np.sin(ang)) * .1 - .1 * np.sin(ang[0])
        for q, (a0, a1, b0, b1, d0, d1) in enumerate(kinds[kind]):
            r = np.linspace(d0, d1, 9)
            e = (r - d0) / (d1 - d0)
            L, W = a0 + (b0 - a0) * e, (a1 + (b1 - a1) * e) - (a0 + (b0 - a0) * e)
            grid = np.stack([np.stack([cx + L + W * c, sag(cx) - np.interp(r, d, dy), z0 - np.interp(r, d, dz) + .03 * np.sin(c * 7 + r * 6 + t * 5) + .012 * q], 1) for c in np.linspace(0, 1, 5)], 1)
            m.add(grid, 110, seed=float(seed), closed=False)


def _papers(m, t):
    """Yesterday's paper, caught in the propeller wash in front of the bar."""
    if t < 8.6:
        return
    rng = np.random.default_rng(31)
    for k in range(9):
        t0 = 10.0 + .09 * k
        a = max(0.0, t - t0)
        s0 = V(rng.uniform(-6.9, -4.6), .03, rng.uniform(-4.6, 2.6))
        d = V(rng.uniform(-.9, .2), 0, rng.uniform(-1.0, .6))
        ph = rng.uniform(0, 6)
        w = 1 - exp(-a * 1.1)
        p = s0 + d * 2.0 * w + V(.35 * sin(a * 2.3 + ph) * w, 0, .3 * cos(a * 1.9 + ph) * w)
        h = 2.4 * (.4 + rng.random()) * a * exp(-a * .95) * 1.6
        p[1] = max(.03, .03 + h)
        R = rot(ph + a * 1.7) @ tilt(a * 3.1 * min(1, h * 3)) @ roll(1.1 * sin(a * 2.7) * min(1, h * 3))
        g = np.array([[(-.20, 0, -.27), (0, .03, -.27), (.20, 0, -.27)], [(-.20, .04 * sin(a * 9), 0), (0, .07, 0), (.20, .04 * sin(a * 8), 0)], [(-.20, 0, .27), (0, .03, .27), (.20, 0, .27)]], float)
        uv = np.array([[(0, 0, 0), (.5, 0, 0), (1, 0, 0)], [(0, .5, 0), (.5, .5, 0), (1, .5, 0)], [(0, 1, 0), (.5, 1, 0), (1, 1, 0)]], float)
        m.add(g @ R.T + p, 114, uv=uv, closed=False)


PARKED = []
_r = np.random.default_rng(5)
for _s in (-1, 1):
    _z = -104.0
    while _z < 196:
        clear = (78 < _z < 105) or (_s < 0 and -13 < _z < 42) or (_s > 0 and (104 <= _z < 110 or 8 < _z < 50))
        if not clear and _r.random() < .70:
            PARKED.append((_s * 5.88, _z, pi if _s > 0 else 0.0, int(_r.integers(1, 7))))
        _z += 6.5


def world(m):
    street.build(m)
    for x, z, yaw, c in PARKED:
        machines.car(m, V(x, 0, z), yaw, c, lights=False)


def animate(m, t):
    hit = sum(exp(-((t - t0) / .05) ** 2) for t0 in (10.72, 10.90, 11.24))
    m.uniforms.update(vivid_sky=2.0, fog_scale=.34, grade_sat=1.10, grade_contrast=1.05, bloom_thresh=.88, u_dof_soft=.42, ao_gain=1.35,
                      u_neon=float(max(.15, 1 - .85 * hit)), u_moon=(*MOON, .118))
    p, yaw, pitch, bank, squat = flight(t)
    if t > 8.0:
        m.lights.append(((-9.4, 6.4, .8), (1.15, .22, .28), 9.5))
        m.lights.append(((-9.6, 2.7, .7), (1.05, .74, .40), 6.0))
        m.lights.append(((-1.9, 3.3, -5.4), (1.05, .86, .66), 8.0))                 # soft fill from the lamp across the road
    if 4.6 < t < 7.6:
        m.lights.append(((p + V(-3.0, 2.9, -2.4)).tolist(), (1.05, .84, .60), 5.5))  # passing shop light on Tommy's face
    o, B = machines.plane(m, p, yaw, pitch, bank, prop=prop_angle(t), wheel_spin=wheel_angle(t), squat=squat, aileron=-bank * 1.1, flap=.55 * ease(6.8, 7.8, t) * (1 - ease(11.0, 11.8, t)))
    hand = _tommy(m, t, o, B, bank)
    _traffic(m, t)
    _crowd(m, t)
    ch = _cop(m, t, hand, B[:, 2])
    _ticket(m, t, ch, hand)
    _marks(m, t)
    _laundry(m, t)
    _papers(m, t)
    _air(m, t)


SHOTS = [Shot("one_take", 0.0, _keys(), light="bar_bet_night", shadow=((0.0, 0.0, 50.0), 128.0), sd=.05,
              fast=((0.0, LENGTH),), rush=((.8, 5.7), (7.1, 11.3)), rim=.9, shutter_gain=1.55)]

scene = Scene(length=LENGTH, shots=SHOTS, world=world, animate=animate, cast=(TOMMY, COP), cues=(), music=0.0,
              shader=(HERE / "world.glsl").read_text(encoding="utf-8"), signs=street.SIGNS, reflect=True)
