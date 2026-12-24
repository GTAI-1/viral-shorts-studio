"""A test picture for one idea: a hero, a place, a light. Change everything until nobody could name the channel it came from.
The drawings are in art/, made by make_art.py. y is up, a grown-up is about 1.7 high. Second 1.0 is the one people see."""
import numpy as np

from kit import alive, card, ease, mix, shadow, tiles, twos


def setup(stage):
    ratio = {k: t.extra for k, t in stage.tex.items()}                  # width / height of every drawing

    def frame(t, hold):
        """t drives the camera, hold drives the drawings: they move in steps, like a hand-drawn film."""
        go, step = ease((t + .4) / 2.6, 2.2), twos(hold)
        cam = dict(x=mix(-.55, .22, go), y=mix(1.30, 1.12, go), z=mix(3.5, 2.75, go), tilt=mix(-.05, .0, go), pan=mix(.10, -.05, go), roll=mix(-2, 1, go), fov=40, ap=16, focus=mix(3.5, 2.75, go),
                   sun=.2, cool=(.80, .74, .98), warm=(1.08, 1.0, .92))
        eyes = "hero_shut" if 1.7 < hold < 1.85 else "hero"             # a second drawing of the face reads as acting
        layers = [dict(tex="hills", ord=0, z=-9, pts=card(0, -2.4, -9, 8.6, 9.9, -.15, 1.15), mesh=(8, 8), blur=1)] + tiles("ground", 1.8, -5.4, -7.2, 6, 6)
        layers += [shadow(0, .05, 1.15, .42),
                   dict(tex=eyes, x=0, y=0, z=0, h=1.72, lit=.9, mesh=(48, 24), warp=alive(1.72, ratio["hero"], step, .64, tilt=3 * np.sin(step * 3), breath=.004)),
                   shadow(-1.15, -1.75, .7, .3), dict(tex="lamp", x=-1.15, y=0, z=-1.8, h=2.6),
                   dict(tex="lamp", x=.43, y=-.62, z=1.6, h=2.1, rot=2)]                          # something close and blurred
        return layers, cam, 4

    return frame
