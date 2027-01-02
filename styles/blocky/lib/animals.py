# SPDX-License-Identifier: GPL-3.0-or-later
"""Blocky animals with the same printed faces as the people. Both kinds work with `audit` and have .hide() like a Person.

    cat = Animal("cat")                                        # also "dog", "bear", "bunny", "mouse", "pig", "fox"
    cow = Animal("cow", fur="#FFFFFF", dark="#3A2A2A", ears="round", tail="long", nose="#FF9DB5")
    cat.pose((0, 0, 0), yaw=30, face="smug", hands=(None, (1.6, -.8, 1.1)), feet=stand((0, 0, 0), 30))
    turtle = Crawler("turtle")                                 # on four legs, low and wide. shell=None for no shell

At yaw 0 they look towards -Y. An Animal is about 4.4 high, a Crawler about 2.6, a Person 5.2."""
from block import *

KIND = {  # fur, dark, belly, ears, tail, nose, whiskers
    "cat": ("#F4811F", "#B9500E", "#FFF1DC", "pointy", "long", "#FF7F9C", True), "fox": ("#E8622A", "#5A2D1C", "#FFFFFF", "pointy", "bushy", "#2A1B18", False),
    "dog": ("#C98B4E", "#7A4A24", "#FBE6C8", "floppy", "long", "#2A1B18", False), "bear": ("#8A5A36", "#5F3B20", "#D9B48A", "round", "puff", "#2A1B18", False),
    "bunny": ("#EDE6F2", "#C9BBD6", "#FFFFFF", "long", "puff", "#FF7F9C", True), "mouse": ("#A9AEBB", "#767C8C", "#E9EBF2", "round", "long", "#FF7F9C", True),
    "pig": ("#FF9DB5", "#E8708F", "#FFC4D2", "floppy", "puff", "#E8708F", False)}
R = lambda a, ax: M4.Rotation(rad(a), 4, ax)
T_ = M4.Translation


def _ears(kind):
    """(ears, the lighter inside) for a head of 0.63 radius."""
    a, b = [], []
    for x in (-1, 1):
        if kind == "pointy":
            a.append(mv(rot(g_cyl(.27, .52, .05, 4, r2=.05), (0, x * 16, 45)), (x * .37, .02, .76)))
            b.append(mv(rot(g_cyl(.15, .34, .03, 4, r2=.03), (0, x * 16, 45)), (x * .37, -.13, .74)))
        elif kind == "round":
            a.append(mv(g_cyl(.27, .16, .06, 28, axis=1), (x * .46, .02, .62)))
            b.append(mv(g_cyl(.17, .06, .02, 24, axis=1), (x * .46, -.08, .62)))
        elif kind == "long":
            a.append(mv(rot(g_rbox((.27, .17, .98), .08, 3), (0, x * 9, 0)), (x * .27, .02, 1.02)))
            b.append(mv(rot(g_rbox((.14, .06, .72), .03, 2), (0, x * 9, 0)), (x * .27, -.08, 1.02)))
        elif kind == "floppy":
            a.append(mv(rot(g_rbox((.16, .40, .70), .07, 3), (0, -x * 14, 0)), (x * .70, .02, .20)))
    return a, b


class _Beast:
    def _add(s, name, parts):
        PEOPLE.append(s)
        s.name, s.props = name, {}
        s.o = {n: ob(f"{name}_{n}", p) for n, p in parts.items()}

    def _place(s, face, gaze):
        for n, w in s.W.items():
            s.o[n].matrix_world = w
        s.o["head"].color = (KINDS.index(face) / 32, .5 + gaze[0] * .5, .5 + gaze[1] * .5, 1)

    def hide(s, h=True):
        for o in list(s.o.values()) + list(s.props.values()):
            o.hide_render = h

    def at(s, part, p=(0, 0, 0)):
        return s.W[part] @ V(p)


class Animal(_Beast):
    """Stands on two legs and has hands, so it can push, grab and climb."""

    def __init__(s, name, fur=None, dark=None, belly=None, ears=None, tail=None, nose=None, whiskers=None):
        base = KIND.get(name, KIND["cat"])
        fur_, dark_, belly_, ears, tail, nose, whiskers = [b if a is None else a for a, b in zip((fur, dark, belly, ears, tail, nose, whiskers), base)]
        fur, dark, cream, pink = mat(fur_, .5), mat(dark_, .5), mat(belly_, .5), mat(nose, .45)
        e, inner = _ears(ears)
        head = [([g_cyl(.63, 1.22, .24, 40, k=6)], face_mat(fur_, .5)), (e, dark if ears == "floppy" else fur), (g_ball(.07 if whiskers else .10, (0, -.635, -.045), 16, 10, (1.25, .8, .8)), pink)]
        if inner:
            head.append((inner, pink if whiskers else cream))
        if whiskers:
            head.append(([mv(rot(g_rbox((.44, .025, .025), .01, 1), (0, a * -x, 0)), (x * .66, -.40, -.10 + a * .006)) for x in (-1, 1) for a in (-9, 9)], mat("#FFFFFF" if fur_ != "#FFFFFF" else "#8A8A9A", .5)))
        tails = {"long": [([g_torus(.85, .17, (0, 0, .85), 26, 14, 0, -pi / 2, .75)], fur), (g_ball(.21, (0, .85 * cos(.75), .85 + .85 * sin(.75)), 18, 12), cream)],
                 "bushy": [(g_ball(.42, (0, .80, .55), 24, 16, (.9, 1.0, 1.9)), fur), (g_ball(.30, (0, .92, 1.18), 20, 14, (.9, .9, 1.2)), cream)],
                 "puff": [(g_ball(.34, (0, .14, .25), 20, 14), cream)]}
        parts = {"torso": [(g_rbox((1.7, 1.35, 1.95), .30, 5), fur), (g_rbox((1.10, .20, 1.35), .09, 3, (0, -.62, -.08)), cream)], "head": head, "tail": tails[tail]}
        for n in ("armR", "armL"):
            parts[n] = [(g_rbox((.52, .52, 1.2), .17, 3, (0, 0, -.55)), fur), (g_rbox((.64, .68, .46), .18, 3, (0, 0, -1.10)), cream)]
        for n in ("footR", "footL"):
            parts[n] = [(g_rbox((.66, .72, .74), .14, 3, (0, .08, .40)), fur), (g_rbox((.70, .98, .36), .15, 3, (0, -.05, .18)), cream)]
        s._add(name, parts)

    def pose(s, pos=(0, 0, 0), yaw=0, pitch=0, roll=0, sq=1.0, hy=0, hp=0, hr=0, face="smug", gaze=(0, 0), hands=(None, None), feet=(None, None), wag=0, up=0):
        """pitch leans forward, roll sideways, sq squashes (under 1) or stretches. hy, hp, hr turn, nod and tilt the head. wag swings the tail.
        hands, feet: (right, left) points in the world to reach for or stand on; None lets them hang. up: how far hanging feet dangle."""
        P = T_(pos) @ R(yaw, "Z") @ T_((0, 0, .60)) @ R(roll, "Y") @ R(pitch, "X")
        k = 1 / math.sqrt(sq)
        s.W = {"torso": P @ M4.Diagonal((k, k, sq, 1)) @ T_((0, 0, .97)),
               "head": P @ T_((0, -.08, 1.86 * sq)) @ R(hy, "Z") @ R(hp, "X") @ R(hr, "Y") @ T_((0, 0, .97)) @ M4.Diagonal((1.6, 1.6, 1.6, 1)),
               "tail": P @ T_((0, .60, .25)) @ R(wag, "Y")}
        for n, sg, h in (("armR", -1, hands[0]), ("armL", 1, hands[1])):
            sh = P @ V((sg * .92, -.22, 1.45 * sq))
            h = V(h) if h is not None else P @ V((sg * 1.18, -.20, .32))
            s.W[n] = T_(sh) @ (h - sh).to_track_quat("-Z", "Y").to_matrix().to_4x4() @ M4.Diagonal((1, 1, (h - sh).length / 1.2, 1))
        for n, sg, f in (("footR", -1, feet[0]), ("footL", 1, feet[1])):
            s.W[n] = T_(f) @ R(yaw, "Z") if f is not None else P @ T_((sg * .46, 0, -.62 - up))
        s._place(face, gaze)


class Crawler(_Beast):
    """On four legs with a big head in front: a turtle, or with shell=None a dog, a cow, a dinosaur."""

    def __init__(s, name, skin="#B8DE62", shell=("#1E8F5A", "#27AE6B", "#43CC83"), belly="#F6E7B0", ears=None):
        sk, cream = mat(skin, .45), mat(belly, .5)
        body = [(g_rbox((2.7, 3.1, .30), .10, 3, (0, 0, -.42)), cream)]
        if shell:
            for c, size, r, at in zip(shell, ((3.0, 3.4, .70), (2.1, 2.4, .62), (1.15, 1.3, .52)), (.14, .13, .12), ((0, 0, .02), (0, .05, .66), (0, .08, 1.22))):
                body.append(([mv(g, at) for g in g_stud(size, r, h=.14)], mat(c, .32, coat=.2)))
        else:
            body.append((g_rbox((2.3, 3.3, 1.5), .30, 4, (0, 0, .30)), sk))
        body.append((g_rbox((.34, .6, .3), .12, 3, (0, 1.85, -.05 if not shell else -.35)), sk))
        head = [([g_cyl(.63, 1.22, .28, 40, k=6)], face_mat(skin, .45))]
        if ears:
            head.append((_ears(ears)[0], sk))
        s._add(name, {"shell": body, "head": head, "neck": [(g_cyl(.42, 1.0, .02, 24, axis=1), sk)], **{n: [(g_rbox((.82, .92, .80), .18, 3, (0, 0, .40)), sk)] for n in ("fR", "fL", "bR", "bL")}})

    def pose(s, pos=(0, 0, 0), yaw=0, ext=0, pitch=0, lift=0, hy=0, hp=0, hr=0, hz=0, face="chill", gaze=(0, 0), step=None):
        """ext: how far the neck comes out (-.55 pulled in, 1 long). hz lifts the head, lift the body.
        step: {"fR": (how far along the way it looks, how high)} for each leg, from walk(), so feet stay where they were put."""
        B = T_(pos) @ R(yaw, "Z")
        P = B @ T_((0, 0, .98 + lift)) @ R(pitch, "X")
        s.W = {"shell": P, "head": P @ T_((0, -2.15 - ext, .52 + hz)) @ R(hy, "Z") @ R(hp, "X") @ R(hr, "Y") @ M4.Diagonal((1.25, 1.25, 1.25, 1))}
        a, b = P @ V((0, -1.3, -.05)), s.W["head"] @ V((0, .1, -.25))
        s.W["neck"] = T_((a + b) / 2) @ (b - a).to_track_quat("-Y", "Z").to_matrix().to_4x4() @ M4.Diagonal((1, (b - a).length, 1, 1))
        for n, x, y in (("fR", -1.12, -.70), ("fL", 1.12, -.70), ("bR", -1.12, 1.15), ("bL", 1.12, 1.15)):
            along, h = (step or {}).get(n, (0, 0))
            s.W[n] = B @ T_((x, y - along, h))
        s._place(face, gaze)


def stand(pos, yaw=0, wide=.46, stride=0):
    """(right foot, left foot) on the ground at pos. stride puts one in front of the other."""
    a = rad(yaw)
    side, ahead = V((cos(a), sin(a), 0)), V((sin(a), -cos(a), 0))
    return V(pos) - side * wide + ahead * stride, V(pos) + side * wide - ahead * stride


def walk(t, a, b, far, n, first=0, high=.34):
    """Walk `far` in n steps between seconds a and b. Returns (how far the body is, [(place, height) of foot 0, foot 1]).
    A foot only moves during its own step and stands still the rest of the time, so nothing slides."""
    q, foot = (b - a) / n, [(0, 0), (0, 0)]
    for i in range(n):
        f, u = (i + first) % 2, seg(t, a + i * q, a + (i + 1) * q)
        if u > 0:
            foot[f] = (lerp(foot[f][0], far if i >= n - 2 else far * (i + 1.4) / n, ss(u, 0, 1)), high * sin(pi * u))
    return far * seg(t, a, b), foot
