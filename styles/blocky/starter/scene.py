# SPDX-License-Identifier: GPL-3.0-or-later
"""A test picture for one idea: a hero, a place, a light. Change everything until nobody could name the channel it came from.
1 unit is one brick stud, z is up, a person is 5.2 high. Second 1.0 is the one people see."""
from animals import *

COLOURS = dict(sky="#7F8CF5", glow="#FFE6CF", ground="#6FC36B", far="#4B57C4", near="#FF5FA8", hero="#F4811F")
LOOK = dict(exposure=.05)


def build(cam):
    c = COLOURS
    world(c["sky"], c["glow"], c["ground"], .60)
    light("SUN", e=(52, 0, 32), power=3.2, col="#FFEBD0", size=2)                   # e: how high and from which side
    ob("ground", [(g_rbox((120, 120, .4), .05, 1), mat(c["ground"], .6))], (0, 0, -.2))
    rng = random.Random(3)
    for i in range(16):                                                            # far: simple big shapes
        h = rng.uniform(5, 15)
        ob("far", [(g_rbox((rng.uniform(4, 7), 4, h), .3, 3), mat(c["far"], .6))], (-38 + 5.2 * i, rng.uniform(22, 34), h / 2))
    ob("near", [(g_stud((3.4, 3.4, 1.5), .12), mat(c["near"], .35, coat=.2))], (-3.6, -4.2, .75), (0, 0, 20))    # near: something close to the lens
    hero = Animal("cat", fur=c["hero"])

    def frame(T):
        hero.pose((.4, 0, 0), yaw=16 + 4 * sin(T * 2), pitch=8, sq=1 + .02 * sin(T * 7), hy=-10, face=pick(T, [(0, "smug"), (.8, "joy"), (2, "shock2")]),
                  hands=(V((-1.4, -1.0, 3.6 + .3 * sin(T * 5))), V((2.0, -1.2, 1.5))), feet=stand((.4, 0, 0), 16, stride=.2), wag=20 * sin(T * 5))
        cam.look((3.2 - .4 * T, -12.5, 2.1), (.2, 0, 2.6), 42, roll=-3, focus=hero.at("head"), fstop=2.0)
    return frame
