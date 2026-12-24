"""The Yellow Thief. He is squeezed out of the bottle, steals everything that is mustard, and the bottle has the last word.
Two shots: the drawing board (seen from above), then one long shot on the counter."""
import numpy as np

from people import Who
from sauce import KETCHUP
from table import *
from vss.timing import Voice

say = Voice(__file__)
STEALS, ALL, YELLOW = say.at("steals"), say.at("everything"), say.at("yellow")
CROWN, BUN, EVEN, SUN = say.at("crown"), say.at("bun"), say.at("even"), say.at("sun")
SO, HOME = say.at("so"), say.at("home")

THIEF = Who(body="stripes", hat="beanie", mask=True)
KING = Who(body="robe", head="round", hat="crown", beard=True)
ROBBED = Who(body="robe", head="round", hair="three", beard=True)
COOK = Who(body="coat", hat="cook", brows=True)


def cell(c):
    c.line(KETCHUP, "top", [(-70, 20), (310, 6), (690, 22)], 36)
    for i, x in enumerate((-38, 194, 426, 658)):
        c.line(KETCHUP, f"bar{i}", [(x, 26), (x + 8, 500), (x, 966)], 36)
    c.line(KETCHUP, "bottom", [(690, 972), (310, 984), (-70, 970)], 36)


def between(q, *keys):
    """keys: (time, value), (time, value) ... -> the value now, eased from one to the next"""
    out = keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if q > a:
            k = ease(part_of(q, a, b), 2.2)
            out = tuple(mix(i, j, k) for i, j in zip(u, v)) if isinstance(u, tuple) else mix(u, v, k)
    return out


def setup(stage):
    T = Table(stage)

    # ------------------------------------------------ 1. he is drawn, and steals the bottle
    def first(t, hold):
        q = twos(hold)
        cam = dict(x=.015, y=mix(.56, .53, smooth(t / 1.7)), z=mix(1.95, 1.82, smooth(t / 1.7)), roll=mix(-5, 2, smooth(t / 1.7)))
        T.start(t, hold, cam, "morning", flat=True)
        took, grab, yank = STEALS + .10, ALL + .22, YELLOW - .06
        hand = between(q, (STEALS - .08, (438, 700)), (took, (520, 330)), (took + .16, (430, 760)))
        reach = STEALS - .08 < q < took + .16
        up = T.person(THIEF, drawn=(-.36, .40), eyes="dot" if q < grab else "happy", mouth="grin", look=(1, -.6) if q < grab else (0, 0),
                      hands=(None, hand if reach else None), holds=(None, ("coin", .40) if q >= took else None))
        if q < took:                                                                             # a coin, squeezed out beside him
            up += T.gold("coin", .20, .60, .02, .16) if q > .56 else T.drawing(coin, drawn=(-.10, .50), shade=0)
        # the yellow bottle starts another one: he takes hold of it, and it is gone
        a = between(t, (took + .10, (.62, 1.35)), (grab - .06, (.17, .62)), (yank, (.17, .62)), (YELLOW + .24, (-.10, -.75)))
        shake = .012 * np.sin(t * 90) * (grab < t < yank)
        over = []
        if t > took + .10:
            tip = (a[0] + shake, a[1] + shake, .04)
            over += T.bottle("yellow", tip, (-.42 + .5 * part_of(t, yank, yank + .2), .62, .50), squeeze=.9 * (grab < t < yank + .2))
        if q > grab - .10:
            on_it = (310 + (a[0] - .10) * 1000, 1000 - (a[1] + .15) * 1000)
            k = ease_out(part_of(q, grab - .12, grab))
            hands = (mix(170, on_it[0] - 70, k), mix(760, on_it[1] - 10, k)), (mix(450, on_it[0] + 96, k), mix(760, on_it[1] + 50, k))
            over += T.arms(THIEF, hands=hands, ord=3, dof=0)                                     # on top of the bottle
        return T.done(up, over), cam, 16

    # ------------------------------------------------ 2. the crown, the bun, the sun, and a new home
    Z, FAR = .60, (-.88, 2.30, -6.9)                                                             # where he stands, where the sun hangs

    def second(t, hold):
        q = twos(hold)
        near, night = ease(part_of(t, SO - .02, SO + .85), 2.2), part_of(t, SUN + .02, SUN + .22)
        cam = dict(x=mix(0, .12, near), y=mix(.80, .60, near), z=mix(4.0, 3.12, near) - .12 * part_of(t, 1.74, SUN), tilt=mix(-.05, -.035, near), roll=mix(-1.5, 1.5, part_of(t, 1.74, 4.6)))
        T.start(t, hold, cam, "morning", to="night", k=night, sharp=mix(.25, Z, near))
        shut, drop = HOME + .12, HOME + .16                                                      # the cell is closed, he lets go of the sun
        up = []
        # the king on his napkin box, the cook with his bun
        lost = q > CROWN + .06
        up += T.prop("dispenser", .50, 0, -.22, .46)
        up += T.person(ROBBED if lost else KING, .50, .45 + hop(t, CROWN + .06, .10) + hop(t, SUN + .10, .08) + (hop(t % .3, 0, .06, .3) if t > shut else 0), -.25, .95, turn=-10,
                       eyes="big" if lost and t < shut else "smug" if t < shut else "happy", mouth="open" if lost and t < shut else "smile", wide=.6, look=(-1, .6) if q < SUN else (-1, -1))
        empty = q > BUN + .04
        jump = hop(t, BUN + .04, .10) + hop(t, SUN + .10, .08) + (hop((t + .14) % .3, 0, .06, .3) if t > shut else 0)
        up += T.person(COOK, -.54, jump, -.15, .95, turn=8, eyes="dot" if not empty else "big" if t < shut else "happy", mouth="smile" if not empty or t > shut else "open", wide=.9,
                       look=(.6, -1), hands=((196, 86), (424, 86)))
        if not empty:
            up += T.gold("bun", -.54, .90 + jump, -.12, .27, rot=3 * np.sin(q * 7), shade=0)
        if q < SUN:
            up += T.gold("sun", *FAR, 1.30, rot=6 * np.sin(q * 5), shade=0, blur=1, add=(.16, .12, .02))
        # what the thief's hands do. reach: the place on his napkin that lies, for us, on the thing far behind him
        at = lambda *place: T.reach(place, 0, 0, Z)
        crown, bun, sun = at(.50, 1.16, -.25), at(-.54, .97, -.12), at(FAR[0], FAR[1] + .3, FAR[2])
        right = between(q, (CROWN - .16, (440, 720)), (CROWN + .04, crown), (CROWN + .30, (330, 250)), (CROWN + .42, (330, 250)), (CROWN + .60, (450, 700)))
        left = between(q, (BUN - .16, (180, 720)), (BUN + .02, bun), (BUN + .20, (285, 560)), (EVEN + .02, (180, 700)), (EVEN + .46, sun), (SUN, sun), (SUN + .26, (262, 730)))
        worn = q > CROWN + .28
        hold_r = ("crown", mix(.62, .80, part_of(q, CROWN, CROWN + .28))) if CROWN + .03 < q and not worn else None
        hold_l = ("bun", .52) if BUN + .02 < q < BUN + .20 else None
        chew = BUN + .20 < q < EVEN + .34
        hug = SUN + .26 < q < drop
        face = dict(eyes="happy", mouth="grin", look=(0, 0))
        if q < CROWN - .02:
            face = dict(eyes="dot", mouth="grin", look=(1, -.5))
        elif CROWN + .30 < q < BUN + .02:
            face = dict(eyes="dot", mouth="grin", look=(-1, .2))
        elif BUN + .02 <= q < BUN + .20:
            face = dict(eyes="big", mouth="open", wide=1.4)
        elif chew:
            face = dict(eyes="happy", mouth="wave" if int(q * 12) % 2 else "flat", puff=1.1)
        elif EVEN + .34 <= q < SUN:
            face = dict(eyes="big", mouth="open", wide=.5, look=(-.8, -1))
        elif drop - .30 < q < drop:
            face = dict(eyes="dot", mouth="flat", look=(1 if int(q * 8) % 2 else -1, 0))
        elif q >= drop:
            face = dict(eyes="big", mouth="wave", look=(1, 1), brow=1, angry=-1, nod=(16 * part_of(q, drop + .4, drop + .9), 10 * part_of(q, drop + .4, drop + .9)))
        roll, y = 2.2 * np.sin(q * 6) * (q < SO), hop(t, 1.74, .10, .26) + hop(t, SUN + .02, .10) + hop(t, shut, .06)
        has_sun, out = SUN - .01 < q < drop, q > drop                                            # the sun is in his hands, his hands are on the bars
        up += T.person(THIEF, 0, y, Z, 1., roll=roll, pivot=(0, 0), hands=(None if out or has_sun else left, None if out or hug else right), holds=(hold_l, hold_r), **face)
        if worn:
            wob = 5 * np.exp(-(t - CROWN - .28) * 5) * np.sin((t - CROWN) * 30)
            up += T.gold("crown", *on(318, 236, 0, y, Z + .02), .185, rot=-7 + wob - roll, pivot=0, shade=0)
        if has_sun:                                                                              # it is the only light in the dark, and his arms go around it
            k, glow = mix(.94, .72, part_of(q, SUN, SUN + .26)), .10 + .05 * np.sin(t * 9)
            sx, sy, _ = on(left[0], left[1] - 150 * k, 0, y, Z)
            up += T.shine(sx, sy, Z + .006, 1.7 * k, .85 * night) + T.gold("sun", sx, sy - .21 * k, Z + .03, .42 * k, rot=4 * np.sin(q * 5), add=(glow, glow * .8, 0), shade=0)
            up += T.arms(THIEF, 0, y, Z, hands=(left, (372, 735) if hug else None), lift=.04)
        # the red bottle has the last word
        if t > SO:
            up += T.drawing(cell, 0, 0, Z, drawn=(SO + .16, HOME + .12), box=(-130, -40, 750, 1030), lift=.05, shade=0)
        if q > drop:                                                                             # the sun rolls out between the bars. He grabs twice, it hops away twice
            s, one, two = t - drop, .56, .90
            x = between(s, (.10, -.05), (.48, .29), (one, .29), (one + .20, .37), (two, .37), (two + .20, .45))
            y_sun = max(0, .27 - 5 * s * s) if s < .24 else .07 * abs(np.sin((s - .24) * 14)) * np.exp(-(s - .24) * 9) + hop(s, one, .13, .20) + hop(s, two, .13, .20)
            glow = .10 + .04 * np.sin(t * 9)
            up += T.shine(x, y_sun + .11, Z + .006, .95, .8) + T.gold("sun", x, y_sun, Z + .22, .215, rot=-420 * (x + .05), add=(glow, glow * .8, 0))
            s = q - drop
            hand = between(s, (0, (420, 700)), (.10, (438, 560)), (.32, (438, 560)), (one, (548, 852)), (one + .16, (500, 770)), (two, (598, 846)))
            strain = 16 * np.sin(q * 38) * (s > two + .10)
            fist = s < .32 or 0 <= s - one < .12 or 0 <= s - two < .12
            up += T.arms(THIEF, 0, y, Z, hands=((186, 560), (hand[0] + strain, hand[1])), fingers=(None, None if fist else 42), lift=.09)      # on top of the bars
        return T.done(up), cam, 16 if SO < t < HOME + .3 else 10

    def frame(t, hold):
        return (first, second)[say.shot(hold)](t, hold)
    return frame


def coin(c):
    from treasure import THINGS
    THINGS["coin"](c, 510, 322, .42)
