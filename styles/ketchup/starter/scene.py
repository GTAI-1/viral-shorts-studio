"""A test picture for one idea: a hero, a place, a light. Change everything until nothing of this is left.
Metres, y is up, a napkin is 1 high. Places on a napkin: 620 wide, 1000 high, y goes down. Second 1.0 is the one people see."""
import numpy as np

from people import Who
from table import *

HERO = Who(body="coat", hair="bun", glasses=True)


def setup(stage):
    T = Table(stage)

    def frame(t, hold):
        """t drives the camera, twos(hold) the acting."""
        q, go = twos(hold), ease((t + .4) / 2.6, 2.2)
        cam = dict(x=mix(-.25, .10, go), y=mix(.95, .74, go), z=mix(3.6, 2.6, go), tilt=mix(-.09, -.03, go), roll=mix(-2, 1, go))
        T.start(t, hold, cam, "evening", sharp=0)
        blink = 1.7 < hold < 1.85
        up = T.person(HERO, 0, 0, 0, eyes="shut" if blink else "dot", mouth="smile", look=(.8, -.4), roll=1.5 * np.sin(q * 3), hands=(None, (560, 500 + 14 * np.sin(q * 6))), holds=(None, ("star", .5)))
        up += T.prop("shaker", -.72, 0, -.9, 1.15) + T.prop("dispenser", .85, 0, -1.1, .62) + T.prop("mug", .62, 0, .75, .36)
        return T.done(up), cam, 6

    return frame
