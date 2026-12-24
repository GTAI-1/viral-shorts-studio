"""A test picture for one idea: a hero, a place, a light. Change everything until nobody could name the channel it came from.
Units are metres, y is up, a person is about 2.9 high. Second 1.0 is the one people see."""
from math import pi, sin

import numpy as np

from toon.camera import Shot
from toon.characters import CharacterSpec, pose
from toon.core import V, rot
from toon.plain import SHADER, glow, paint, shiny
from toon.props import beveled_box
from toon.scene import Scene

COLOURS = dict(ground="#E9A15B", far=("#7A4FD0", "#5B6BE8", "#C94F8A"), near="#2B2F77", light="#FFE27A")
HERO = CharacterSpec(name="Hero", style="plain", skin="#fde3cd", body="#e8262f", clothes="#f7f1e2", hair="#2a1a14", hat="#2a1a14", expression="surprised")


def world(m):
    """Everything that never moves."""
    m.box(V(0, -.1, 0), (160, .2, 160), *paint(COLOURS["ground"]))
    rng = np.random.default_rng(4)
    for i in range(22):                                                            # far: simple big shapes with lit windows
        x, h = -34 + 3.3 * i, rng.uniform(5, 17)
        beveled_box(m, V(x, h / 2, -20 + rng.uniform(-4, 4)), (2.8, h, 3), *paint(COLOURS["far"][i % 3]), bevel=.12)
        for k in range(int(h // 1.7)):
            if rng.random() < .6:
                m.box(V(x + rng.choice((-.6, .6)), 1 + 1.7 * k, -15.9 + 0 * k), (.6, .8, .1), *glow(COLOURS["light"]))
    m.ball(V(-2.6, .75, 3.6), (.9, .9, .9), *shiny(COLOURS["near"]))                # near: something close to the lens


def animate(m, t):
    """Everything that moves, at second t."""
    lean = .10 * sin(t * 4)
    pose(m, t, HERO, V(.3, 0, 0), yaw=.25, lean=.12, turn=-.2, nod=-.05, bob=.05 * abs(sin(t * 6)), idle_sway=.08,
         hands=[V(-.75, 2.5 + lean, .5), V(1.25, 2.2 - lean, .5)], expression="surprised")


scene = Scene(length=3.0, world=world, animate=animate, cast=(HERO,), shader=SHADER,
              shots=[Shot("test", 0.0, [(-.5, V(2.2, 1.1, 6.6), V(0, 1.75, 0), 40, -.04), (3.5, V(1.2, 1.3, 5.6), V(0, 1.85, 0), 38, .02)], light="golden_bay", shadow=((0, 0, 0), 26.0))])
