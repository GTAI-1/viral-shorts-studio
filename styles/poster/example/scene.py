"""How to steal the Mona Lisa, in two steps. Every person, thing and place is one painted picture; this file only stands them up, bends them and films them.
Shot one: a hand steals her out of the picture. Shot two, in one take: a poster, he pops up, the coat hits him, the poster drops, and behind it is the museum."""
import numpy as np

from cards import at, card, flat, mix, shake, sheet, spring
from cast import Cast, beat, dust, frame, steps
from film import Pile, place
from room import Room
from vss.timing import Voice

say = Voice(__file__)
SNATCH, ONE, OWN, WHITE, COAT = say.at("mona"), say.at("one"), say.at("own"), say.at("white"), say.at("coat")
DROP, TWO, TAKE, OFF, WALL = say.at("step", 2) - .05, say.at("two"), say.at("take"), say.at("off"), say.at("the", 2)

# where a pose stands on its sheet, when its lowest shoe is not the one that carries him
A = Cast(__file__, feet={"suit": (420, 1524), "catch": (420, 1524), "coat": (420, 1524), "coat-lapels": (420, 1524), "sneak": (322, 1513), "sneak-2": (322, 1513),
                         "reach": (444, 1531), "carry": (506, 1525), "carry-2": (506, 1525)})
K = .833                                                                       # units per pixel of the sheets: everybody in the same scale
MUSEUM = Room(A("gallery"), high=2200., mid=110., horizon=.48, line=.78, floor=-640.)
HANG = (30., 372., 580.)                                                       # where she hangs: x, y, height

SPOT = dict(at=(900, 900, 1900), aim=(0, 40, 0), size=110., power=.62, tint=(1.02, 1., .97), wide=80., cover=2300., share=1.2)   # one big lamp from the right
SOFT = dict(dome=True, aim=(0, 0, 0), power=.46, cover=2300., share=.8)                                                            # and a little light from everywhere


def framed(P, face, x, y, z, high, rot=0., turn=0., tint=(1., 1., 1.), old=1.):
    """A portrait in the golden frame. The opening of the frame is not in its middle. old: how dark the gold is"""
    c = place(x, y, z, rot, turn=turn)
    P.put(card(A(face), high * .666, (.5, .5)), c @ place(.0017 * high, .0008 * high, 2), A(face), face=1., tint=tint)
    P.put(card(A("frame"), high, (.5, .5)), c @ place(0, 0, 11), A("frame"), face=1., tint=tuple(old * np.array(tint)))


def theft(t):
    """Her eyes. A shadow. A hand. Gone."""
    P = Pile()
    pull = at(t, (SNATCH + .40, 0.), (SNATCH + .50, -.05, "o"), (SNATCH + .86, 1., "i"))                  # back a little first, then away
    knock = spring(t - SNATCH, 3.2, 9.) * 3.4
    dx, dy = shake(t, SNATCH, 16., .3)
    x, y, z = pull * 1750 + dx, 60 + dy + pull * 60, pull * 300
    P.put(sheet(4200, 4200), place(0, 0, -70), tint=(.60, .045, .020), face=1.)
    if pull > .001:                                                            # she drags the next scene in behind her
        P.put(flat([(-3600, -1900), (0, -1900), (90, -400), (-60, 500), (70, 1900), (-3600, 1900)]), place(x - 330 - 420 * (1 - min(pull * 7, 1)), 0, -40 + pull * 120, pull * -3), tint=(.86, .44, .012), face=1.)
    framed(P, "mona" if frame(t) < .40 else "mona-right" if frame(t) < SNATCH else "mona-fright", x, y, z, 1180, knock - pull * 16, pull * -24)
    if t >= SNATCH:
        dust(P, t, SNATCH, 330, 60, -62, seed=4, up=0, reach=330, size=34, n=14)
        A.picture(P, "hand-grip", 402 + x + 24 * spring(t - SNATCH, 3, 9), y - 20, 66 + z, 470, rot=-4 + knock * .6 - pull * 12, anchor=(.17, .5))
    else:
        q = at(t, (.10, 0.), (.52, .30), (.80, .42), (.90, .36), (SNATCH, 1., "i"))
        fingers = [lambda a, b, u, v: (a, b + .035 * np.sin(t * 22 + u * .02) * np.clip(1 - u / 372, 0, 1))]
        A.picture(P, "hand-open", mix(1240, 402, q), mix(300, 44, q) + 14 * np.sin(t * 9), mix(330, 80, q), 455, rot=mix(-24, -2, q) + 5 * np.sin(t * 13), anchor=(.05, .5), bends=fingers)
        if t < .8:                                                             # its shadow gets there first: sees=False throws a shadow and is not in the picture
            A.picture(P, "hand-open", at(t, (0, 420), (.34, 40, "o"), (.42, 70), (.7, 900, "i")), 330, 170, 420, rot=16 + 5 * np.sin(t * 11), anchor=(.05, .5), bends=fingers, sees=False)
    z = at(t, (0., 660), (.40, 590, "l"), (.98, 2700, "s"), (1.40, 2600, "s"), (1.86, 2400, "s"))
    x, y = at(t, (0., (-18, 296)), (.40, (-14, 292)), (.98, (40, 20), "s"), (1.86, (0, 0), "s"))
    return dict(pile=P, cam=dict(x=x, y=y, z=z, focus=z, ap=at(t, (0, 6.), (.5, 14.), (1., 22.)), roll=at(t, (0, -4.), (.4, -2.5), (1., 1.4, "s"), (1.86, 0.))), lamps=[SPOT, SOFT])


def poster(P, t, dy, rot):
    """The gold sheet, laid down piece by piece."""
    M = place(0, dy, 0, rot)
    P.put(sheet(3400, 3000), M @ place(0, 0, -160), A("ground"), face=1.)
    for name, x, y, z, high, deg, (sx, sy), t0 in (("light", 40, 70, -130, 1500, 14, (0, 1700), 1.88), ("wedge", -330, -170, -90, 1900, -12, (-900, 0), 1.95), ("bar", 40, -330, -56, 520, 9, (1500, 0), 2.06)):
        q = 1 - at(t, (t0, 0.), (t0 + .16, 1., "o"))
        P.put(card(A(name), high, (.5, .5)), M @ place(x + sx * q, y + sy * q, z, deg * q), A(name), face=1.)
    n = at(t, (ONE - .08, 0.), (ONE, 1., "i"))
    if n > 0:
        P.put(card(A("n1"), 760, (.5, .5)), M @ place(-318, 420, mix(900, -20, n), mix(30, 3, n) + 5 * spring(t - ONE, 3, 8), mix(1.5, 1, n)), A("n1"), face=1.)
        dust(P, t, ONE, -300, 60 + dy, -10, seed=8, tint=(.95, .55, .05), reach=260, n=12, size=34)


def museum(P, t):
    """The room behind the poster: her place on the wall, and two neighbours who see everything."""
    MUSEUM.put(P)
    P.put(card(A("patch"), HANG[2] * .97, (.5, .5)), place(HANG[0], HANG[1], MUSEUM.wall + 4), A("patch"), face=1.)
    look = lambda first: first if frame(t) < WALL else "" if frame(t) < WALL + .3 else "-right"
    knock = 1.5 * spring(t - OFF, 3, 5)
    for name, x, first, r in (("noble", -486, "-right", knock), ("duchess", 540, "-left", -knock)):
        framed(P, name + look(first), x, 330, MUSEUM.wall + 8, 520, r, old=.55)
    n = at(t, (TWO - .08, 0.), (TWO, 1., "i"))
    if n > 0:
        A.picture(P, "n2", -350, 700, mix(900, -330, n), 500, rot=mix(-30, -5, n) + 5 * spring(t - TWO, 3, 8))


def two_steps(t):
    P = Pile()
    drop = at(t, (DROP - .14, 0.), (DROP - .06, -.02, "o"), (DROP + .24, 1., "i"))
    if drop != 0:
        museum(P, t)
    if drop < 1:
        poster(P, t, -3000 * drop, -5 * drop)
    f, wall, F = -540., MUSEUM.wall, frame(t)                                  # F decides who is on, so nobody changes while the shutter is open
    if F < OWN:                                                                # he pops up from below
        u = at(t, (ONE + .08, 0.), (ONE + .28, 1.06, "o"), (ONE + .38, 1.))
        if u > 0:
            A.stand(P, "suit", 170, f - 1500 * (1 - u), 0, K, tall=beat(t, ONE + .28, .08), t=t, joints=[(470, 485, at(t, (ONE + .28, -6.), (ONE + .38, 3.)), .03)])
    elif F < WHITE:                                                     # something is coming
        A.stand(P, "catch", 170, f, 0, K, tall=beat(t, OWN, .11), t=t, joints=[(384, 900, at(t, (OWN, -3.), (OWN + .37, 1.), (WHITE, -7., "i")), .08)])
        u = at(t, (WHITE - .40, 0.), (WHITE, 1., "l"))
        flap = [lambda a, b, p, q: (a + .03 * np.sin(t * 24 + b * 9), b + .05 * np.sin(t * 27 + a * 8))]
        A.picture(P, "coat-empty", mix(1050, 215, u), mix(620, 60, u) + 620 * u * (1 - u), 60 + 1300 * u * (1 - u), 640, rot=mix(130, -6, u), bends=flap, turn=mix(50, 0, u))
    elif F < DROP + .07:
        A.stand(P, "coat" if F < COAT else "coat-lapels", 170, f - 100 * at(t, (DROP - .14, 0.), (DROP + .06, 1., "i")), 0, K, tall=beat(t, WHITE, .10) * (beat(t, COAT, .06) if t > WHITE + .1 else 1.), t=t,
                joints=[(470, 485, at(t, (COAT, 0.), (COAT + .1, 5., "o"), (COAT + .4, 3.)), .03)], rot=3 * spring(t - WHITE, 3, 7))
        dust(P, t, WHITE, 215, 60, 40, seed=3, tint=(.98, .93, .82), reach=420, n=16, size=40, up=0)
    elif F < TAKE - .18:                                                       # on tiptoe to the wall
        go = at(t, (DROP + .06, 0.), (TAKE - .17, 1., "s"))
        _, up, lean, foot = steps(t, DROP + .14, TAKE - .19, 2, 0, 1, 46.)
        A.stand(P, A.next_step("sneak", foot), mix(170, HANG[0] + 8, go), MUSEUM.floor + up, mix(0, wall + 105, go), K, tall=beat(t, DROP + .07, .14), t=t, rot=lean, flip=True)
    elif F < WALL - .03:                                                       # one, two, and off
        heave = at(t, (TAKE + .01, 0.), (TAKE + .15, 1.), (OFF - .08, .55), (OFF, 1.35, "i"), (OFF + .25, 1.7))
        A.stand(P, "reach", HANG[0] + 8, MUSEUM.floor + at(t, (OFF - .06, 0.), (OFF + .04, 40., "o"), (WALL + .06, 0., "i")), wall + 105 + at(t, (OFF - .06, 0.), (OFF + .25, 240)), K,
                tall=(.95 + .05 * at(t, (TAKE - .17, 0.), (TAKE, 1., "o"))) * beat(t, TAKE - .15, .08), t=t, joints=[(474, 900, heave * -5, .12)], rot=-heave * 1.6)
    else:
        x, up, lean, foot = steps(t, WALL + .2, WALL + .8, 4, HANG[0] - 10, 1000, 40.)
        A.stand(P, A.next_step("carry", foot), x, MUSEUM.floor + up, wall + 250, K, tall=beat(t, WALL - .03, .13), t=t, rot=lean)
    dust(P, t, DROP + .08, 170, MUSEUM.floor, 10, seed=5, tint=(.93, .8, .55), reach=300, n=14, size=30, up=.35)
    dust(P, t, OFF - .04, HANG[0], HANG[1], wall + 20, seed=6, tint=(.95, .75, .55), reach=420, n=18, size=30, up=0)
    if DROP - .14 < t and F < WALL - .03:                                            # she is on the wall until he has her
        q = at(t, (OFF - .06, 0.), (OFF + .25, 1.))
        j = 2.2 * np.sin(t * 60) * (TAKE < t < OFF - .05)
        framed(P, "mona-right" if F < TAKE else "mona-fright", HANG[0] + j, HANG[1] + j + 110 * np.sin(np.pi * q) - 330 * q ** 2, mix(wall + 10, wall + 300, q), HANG[2], j - 7 * q + 3 * spring(t - OFF + .06, 4, 8), old=.55)
    knocks = [shake(t, a, b, .3) for a, b in ((ONE, 26), (WHITE, 14), (DROP + .08, 14), (TWO, 14), (OFF - .06, 10))]
    z = at(t, (1.86, 2380.), (DROP - .16, 2250.), (DROP + .09, 2400.), (TAKE, 2160.), (OFF, 2200.), (WALL + .9, 2030.))
    cam = dict(x=at(t, (1.86, -20.), (DROP - .16, 24.), (WALL + .1, 24.), (WALL + .9, 120.)) + sum(k[0] for k in knocks), y=at(t, (1.86, -10.), (DROP - .16, -40.), (DROP + .09, -84.), (WALL + .9, -40.)) + sum(k[1] for k in knocks), z=z,
               roll=at(t, (1.86, 1.2), (DROP - .16, -1.), (DROP + .14, 0.)), ap=16., focus=z - at(t, (DROP + .06, 0.), (TAKE - .17, wall + 100)))
    return dict(pile=P, cam=cam, lamps=[dict(SPOT, at=(1100, 1300, 1900), aim=(0, 0, -150), power=.60), SOFT])


def shot(t):
    return (theft, two_steps)[say.shot(t)](t)
