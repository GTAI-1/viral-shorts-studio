# SPDX-License-Identifier: GPL-3.0-or-later
"""One Job: a kid, three jumps, one bad brick. One shot, about six seconds.

What to learn from it: one action per line of the voice, a face that changes on the word, and a camera that is always
going somewhere. He runs towards -Y. A person is 5.2 units tall. The bricks' tops are at z = 0, the lava at z = -2.4."""
import random

from block import *

LOOK = dict(exposure=.05)
HIDDEN_ON_PURPOSE = ("lava", "puff", "crate")                         # allowed to touch people: he is meant to kick the crate
BRICKS = [(0, "#2F7FE8", (6.5, 6.5)), (-7, "#FFB400", (4.6, 4.6)), (-14, "#18A957", (4.6, 4.6)), (-21, "#E8352B", (4.8, 4.8))]
JUMPS = [(between(a), between(b), i, lean) for a, b, i, lean in ((2.48, 2.92, 0, -1), (2.96, 3.36, 1, 0), (3.86, 4.30, 2, 1))]    # seconds, first brick, lean
KICK, CRACK, LAVA = between(1.44), between(4.70), -2.4


def kid():
    skin, shirt, navy = "#F2B48C", mat("#19B5A5", .45), mat("#2B3570", .5)
    hat, white = mat("#FFD21F", .3, coat=.3), mat("#FFFFFF", .4)
    dome = [(1e-4, .74, 0, 1)] + [(.76 * sin(q), .22 + .52 * cos(q), sin(q), cos(q)) for q in [i * pi / 16 for i in range(1, 9)]] + [(.76, .16, 0, -1)]
    brim = [(1e-4, .13, 0, -1), (.84, .13, 0, -1), (.88, .17, 1, 0), (.84, .21, 0, 1), (.74, .21, 0, 1)]
    head = [([mv(g, (0, 0, .13)) for g in (g_lathe(dome[::-1], 40), g_lathe(brim, 40), g_rbox((.26, 1.16, .20), .08, 3, (0, 0, .70)), g_rbox((.80, .30, .08), .04, 3, (0, -.74, .17)))], hat)]
    body = [(g_rbox((2.03, 1.03, .34), .04, 2, (0, 0, .12)), white), (g_rbox((1.3, .42, .5), .18, 3, (0, .46, .86)), shirt)]
    return Person("kid", skin, shirt, navy, sleeves=shirt, extras={"head": head, "torso": body}, shoes=white)


def sunk(T):
    """How far the last brick has gone down."""
    u = max(0, T - CRACK)
    return -.35 * oc(u, 0, .14) - 1.75 * ss(u, .24, 1.25)


def where(T):
    """The kid's place on the path and how high the jump is."""
    y, h = BRICKS[0][0] - .2 - 1.2 * ss(T, 1.25, 1.5), 0
    for a, b, i, _ in JUMPS:
        if T >= a:
            u = seg(T, a, b)
            y, h = lerp(BRICKS[i][0] - (1.4 if i == 0 else 0), BRICKS[i + 1][0], u), 3.0 * 4 * u * (1 - u)
    return y, h


def act(k, T):
    y, h = where(T)
    base = sunk(T) if T > JUMPS[2][1] else 0
    arms, legs = dict(aR=(10 + 6 * sin(T * 5), 8), aL=(-6 - 6 * sin(T * 5), 8)), dict(lR=(0, 2), lL=(0, 2))
    pitch, roll, sq, hy, hp, gaze = 0, 0, 1 + .012 * sin(T * 9), 6 * sin(T * 2.2), 0, (0, 0)
    face = pick(T, [(0, "smug"), (.86, "joy"), (1.31, "shock"), (2.06, "dread"), (2.44, "focus"), (3.40, "smug"), (3.84, "tongue"), (4.34, "joy"), (4.74, "shock2"), (5.18, "scream")])
    if .30 < T < 1.25:                                                # "one job": both thumbs at himself
        w = ss(T, .34, .56) * (1 - ss(T, 1.0, 1.25))
        arms = dict(aR=(10 + 72 * w, 8 - 34 * w), aL=(-6 + 90 * w, 8 - 34 * w))
        sq += .06 * decay(T - .40, 3, 6)
    if 1.25 <= T < 2.48:                                              # "don't touch the lava": the kick, then the look down
        kick = ss(T, 1.40, 1.56) * (1 - ss(T, 1.62, 1.84))
        lean = ss(T, 1.80, 2.08) * (1 - ss(T, 2.30, 2.46))
        legs = dict(lR=(44 * kick - 24 * bump(T, 1.40, .09), 2), lL=(-4 * kick, 2))
        arms = dict(aR=(-34 * kick - 40 * lean, 12 + 46 * lean), aL=(40 * kick - 40 * lean, 12 + 46 * lean))
        pitch, hp, gaze = -8 * kick + 20 * lean, 6 + 16 * lean, (0, -.8 * ss(T, 1.6, 1.8))
        sq -= .16 * bump(T, 2.46, .07)
    for a, b, i, side in JUMPS:
        sq -= .20 * bump(T, a - .02, .06) + .24 * bump(T, b + .05, .07)
        if a <= T < b:
            u = seg(T, a, b)
            legs = dict(lR=(lerp(66, 26, u), 4), lL=(lerp(-46, 20, u), 4))
            arms = dict(aR=(lerp(-60, 130, ss(u, 0, .5)) - 60 * ss(u, .7, 1), 26), aL=(lerp(60, 150, ss(u, 0, .5)) - 80 * ss(u, .7, 1), 26))
            pitch, roll = lerp(16, -6, u), side * 7 * sin(pi * u)
    if JUMPS[1][1] <= T < JUMPS[2][0]:                                              # "easy": a shrug to the camera
        w = ss(T, 3.36, 3.50) * (1 - ss(T, 3.70, 3.86))
        arms, hy = dict(aR=(20 + 30 * w, 12 + 38 * w), aL=(20 + 30 * w, 12 + 38 * w)), 24 * w
    if JUMPS[2][1] <= T < CRACK:                                             # he thinks he has made it
        w = ss(T, 4.32, 4.44)
        arms = dict(aR=(172 * w, 24), aL=(172 * w, 24))
    if T >= CRACK:                                                    # windmill arms, then up on his toes away from the heat
        w, d = ss(T, CRACK, CRACK + .18), decay(T - CRACK, 1.7, .9)
        turn = 330 * (T - CRACK) * 2.1
        arms = dict(aR=(110 + 80 * sin(rad(turn)), 40 + 26 * w), aL=(110 + 80 * sin(rad(turn + 150)), 40 + 26 * w))
        legs = dict(lR=(8 + 16 * d, 5), lL=(-8 - 16 * d, 5))
        pitch, roll, hp, gaze = 16 * d, 9 * d + 3 * sin(T * 13), 14 * (1 - ss(T, 5.10, 5.25)), (0, -.9 * (1 - ss(T, 5.10, 5.20)))
        hop = bump(T, 5.70, .16)                                      # the lava bites, he jumps on the spot
        h, sq = 1.1 * hop, sq - .14 * bump(T, 5.48, .06) - .10 * bump(T, 5.92, .06)
    k.pose((0, y, 0), ground=base, hop=h, pitch=pitch, roll=roll, sq=sq, hy=hy, hp=hp, face=face, gaze=gaze, **arms, **legs)
    return y, h


def bump(t, at, w):
    return math.exp(-((t - at) / w) ** 2)


def build(cam):
    world("#2A2F9E", "#B565C9", "#FF7A3C", .55)
    light("SUN", e=(58, 0, 24), power=3.4, col="#FFEBD0", size=2)
    ob("lava", [(g_rbox((260, 260, .2), .05, 1), lava(1.1, .17))], (0, -10, LAVA - .1)).color = (0, 0, 0, 1)
    pool = bpy.data.objects["lava"]
    bricks = [ob(f"brick{i}", [(g_stud((w, d, 1.3), .10), mat(c, .30, coat=.18))], (0, y, -.82)) for i, (y, c, (w, d)) in enumerate(BRICKS)]
    rng, rock = random.Random(4), mat("#3A2A3E", .8)
    for i in range(34):                                               # broken pillars to both sides, for depth
        a, r = rng.uniform(0, 2 * pi), rng.uniform(16, 80)
        x, y = r * cos(a), r * sin(a) - 12
        if abs(x) > 11:
            t = rng.uniform(4, 22)
            ob("pillar", [(g_stud((rng.choice((3, 4, 6)), rng.choice((3, 4)), t), .12), rock if i % 3 else mat(rng.choice(("#5B4B8A", "#2F6F8F", "#A8433A")), .5))], (x, y, LAVA + t / 2 - 1), (0, 0, rng.uniform(0, 90)))
    k = kid()
    crate = ob("crate", [(g_rbox((.95, .95, .95), .09, 3), mat("#FF5FA2", .35, coat=.2)), ([g_rbox((.99, .99, .16), .03, 1)], mat("#FFFFFF", .35))])
    puffs = [ob("puff", [(g_ball(.5, n=16, m=10), mat("#A58C9C", .95, .1))]) for _ in range(9)]
    bubbles = [ob("bubble", [(g_ball(.6, n=24, m=14), glow("#FFB03A", 2.2))], shadow=False) for _ in range(16)]
    embers = [ob("ember", [(g_ball(.05, n=8, m=6), glow("#FFC35A", 9))], shadow=False) for _ in range(60)]
    drops = [ob("splash", [(g_ball(.17, n=12, m=8), glow("#FF8A1E", 4))], shadow=False) for _ in range(26)]

    def frame(T):
        pool.color = (T / 20, 0, 0, 1)
        y, h = act(k, T)
        for i, (o, (by, _, _)) in enumerate(zip(bricks, BRICKS)):
            press = sum(bump(T, b + .06, .10) for _, b, j, _ in JUMPS if j + 1 == i)
            z = sunk(T) if i == 3 else 0
            wob = 2.2 * decay(T - CRACK, 2.6, 1.2) if i == 3 else 0
            o.matrix_world = TR((0, by, -.82 + z - .22 * press), (wob, wob * .7, 0))
        # the crate he kicks: it flies off the edge and melts
        u = max(0, T - KICK)
        fly = min(u, .80)
        crate.matrix_world = TR((-.5 - 4.6 * fly, -2.90 - 2.6 * fly, .48 + 4.2 * fly - 9.5 * fly * fly - 1.3 * max(0, u - .80)), (-420 * fly, 150 * fly, 12))
        spots = [(KICK + .80, V((-4.2, -4.8, LAVA)))] + [(CRACK + .02 + .02 * i, V((2.3 * (-1) ** i, -21 + 1.5 * (i - 1), LAVA))) for i in range(3)]
        for i, o in enumerate(drops):
            r = random.Random(i)
            t0, p = spots[0] if i < 11 else spots[1 + i % 3]
            t0 = between(t0 + .03 * r.random())
            q = T - t0
            life = r.choice((17, 20, 23)) / FPS
            o.hide_render = not 0 < q < life
            a = r.uniform(0, 2 * pi)
            o.matrix_world = TR(p + V((cos(a) * 1.8 * q, sin(a) * 1.8 * q, (5 + 3 * r.random()) * q - 11 * q * q)), s=max(.01, 1.2 * sin(pi * min(1, max(0, q / life))) ** .5))
        for i, o in enumerate(puffs):
            r = random.Random(50 + i)
            t0 = between((KICK + .85, 5.62)[i % 2] + .04 * i)
            q = T - t0
            o.hide_render = not 0 < q < 1.0
            at = V((-4.2, -4.8, LAVA)) if i % 2 == 0 else V((r.choice((-1, 1)) * r.uniform(2.6, 3.4), r.uniform(-22, -19.5), LAVA + .3))
            o.matrix_world = TR(at + V((r.uniform(-.5, .5), r.uniform(-.4, .4), 2.6 * max(0, q))), s=max(.01, (.3 + .45 * max(0, q)) * sin(pi * min(1, max(0, q))) ** .5))
        for i, o in enumerate(bubbles):
            r = random.Random(100 + i)
            span = r.uniform(1.0, 1.9)
            q = ((T + r.random() * span) % span) / span
            n = int((T + r.random()) / span)
            side = -1 if i % 2 else 1
            o.matrix_world = TR((side * r.uniform(3.6, 9), r.uniform(-30, 2), LAVA + .1), s=max(.01, (1.0 + .8 * r.random()) * q ** .5 * (1 - ss(q, .90, .99))))
        for i, o in enumerate(embers):
            r = random.Random(300 + i)
            q = (T * r.uniform(.22, .45) + r.random()) % 1
            o.matrix_world = TR((r.uniform(-9, 9) + sin(T * 2 + i) * .4, r.uniform(-34, 4), LAVA + 11 * q), s=max(.02, r.uniform(.6, 1.5) * sin(pi * q)))

        # one camera move: his face, the lava, the chase, the last brick
        eye = keys(T, [(0, (1.6, -6.4, 4.9)), (.95, (1.1, -5.9, 4.7)), (1.70, (4.4, -9.6, 1.5)), (2.35, (4.8, -10.2, 1.9)), (2.95, (5.6, -16.5, 4.4)), (3.36, (3.3, -21.0, 4.3)), (3.84, (3.0, -21.6, 4.2)), (4.32, (3.4, -29.4, 3.4)), (4.75, (3.0, -29.2, 1.0)), (5.4, (2.2, -28.8, -.6)), (5.85, (1.8, -28.4, -.6)), (6.4, (.8, -26.6, .7))])
        aim_ = V(keys(T, [(0, (0, -.2, 4.1)), (.95, (0, -.2, 4.2)), (1.70, (-.7, -2.4, 1.9)), (2.35, (-.5, -2.4, 2.0)), (2.95, (0, -8.0, 2.8)), (3.36, (0, -14, 3.4)), (3.84, (0, -14.2, 3.4)), (4.32, (0, -20.8, 2.6)), (4.75, (0, -21, 1.7)), (5.4, (0, -21, .5)), (5.85, (0, -21, .6)), (6.4, (0, -21, 1.7))]))
        aim_.z += .62 * h * (T < CRACK)
        fov = keys(T, [(0, 36), (.95, 34), (1.70, 56), (2.95, 60), (3.36, 50), (3.84, 48), (4.32, 54), (5.4, 60), (5.85, 60), (6.4, 50)])
        jolt = .10 * (decay(T - 2.92, 9, 11) + decay(T - 3.36, 9, 11) + 1.6 * decay(T - JUMPS[2][1], 9, 10) + 1.8 * decay(T - CRACK, 10, 8))
        cam.look(eye, aim_, fov, roll=keys(T, [(0, -3), (1.2, 0), (1.9, 7), (2.9, -5), (3.5, 2), (4.3, -2), (5.2, 7), (6.4, -4)]), focus=k.at("head", (0, -.6, 0)), fstop=2.2, shake=(0, 0, jolt))

    return frame
