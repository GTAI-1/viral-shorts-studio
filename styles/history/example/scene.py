"""A true story in six seconds, the Kettle War of 1784: an emperor who is sure of himself, a captain who is not impressed, and a soup.
Three shots with everything this look can do: people who stand on a map, arms that reach across it, a famous person who talks, a shout, a shot, a splash, and one little gag at the end."""
import numpy as np

from action import behind, bump, crown, drops, on_lens, sky, smoke, steam, sun, thrown, view
from atlas import MapTable
from cards import at, mix, shake, spring
from cast import Cast, beat, frame, on
from film import Pile
from lettering import Words, name_tag, shouted
from people import Person, Talk, reach
from room import Room
from vss.timing import Voice

A, say, talk = Cast(__file__), Voice(__file__), Talk(__file__)
w, CUT = say.at, say.cuts
SHIPS = [on(w(q)) for q in ("sends", "three", "ships")]                        # on(): what happens at once happens between two pictures, never while the shutter is open
LAUGH, SLAP, ORDER, BOOM, HIT = w("they would") - .1, on(w("shoot")), on(w("dare", 2)), on(w("one cannonball")), on(w("through") + .03)

# ------------------------------------------------------------------------------------------ "So he sends three ships. They would never dare to shoot!"
PALACE = Room(A("palace"), high=2500., mid=250., horizon=.485, line=.722, floor=-1000.)
MAP = MapTable(A, "map", wide=2000., top=-560., back=60.)
EMPEROR = Person(A, "emperor")
RIVER = [(4.40, 51.22), (4.32, 51.27), (4.27, 51.33), (4.20, 51.385), (4.08, 51.40), (4.00, 51.41)]                              # longitude, latitude: from Antwerp to the sea
GUARDS = [(Person(A, "guard-1"), 3.86, 51.425), (Person(A, "guard-2"), 3.71, 51.39), (Person(A, "guard-3"), 3.57, 51.45)]          # they stand in its mouth
PORT, HAND = [(4.10, 51.44), (4.20, 51.36), (4.32, 51.43)], (-1, 1, -1)        # where he puts his ships, and with which hand


def bring(t, i):
    """His hand fetches ship i from behind his back, swings it over the map, puts it down and lets go. -> where the hand is"""
    s, t0, p = HAND[i], SHIPS[i], MAP.at(*PORT[i], 170.)
    return at(t, (t0 - .34, (s * 240, -700, -70)), (t0 - .24, (s * 340, -120, -60), "o"), (t0 - .13, tuple(p + (0, 330, 0))), (t0, tuple(p), "i"), (t0 + .04, tuple(p)), (t0 + .16, (s * 320, -420, 90)))


def emperor(t):
    P, F = Pile(), frame(t)
    PALACE.put(P)
    MAP.put(P)
    MAP.route(P, RIVER, at(t, (SHIPS[0], 0.), (LAUGH + .3, 1.)), head=True)    # the way he wants to go
    eye = at(t, (0, (110, 900, 2690)), (SHIPS[2], (60, 860, 2700)), (SLAP, (-10, 760, 2620)), (CUT[0], (-10, 750, 2580), "l"))
    aim = at(t, (0, (40, -90, 340)), (SHIPS[2], (20, -70, 330)), (SLAP, (-5, -30, 260)), (CUT[0], (-5, -25, 260), "l"))
    # ---- first both hands are busy with ships, then he laughs: arms up, and on "shoot" down on the table
    busy = {HAND[i]: i for i, q in enumerate(SHIPS) if q - .34 <= F < q + .16}
    ha = np.sin(t * 34) * (F >= LAUGH)
    up = at(t, (LAUGH, .1), (w("never"), .35), (w("never") + .16, 1., "b"), (SLAP - .10, 1.), (SLAP, 0., "i"))
    arms = [] if F < LAUGH else [dict(side=s, hand=(s * mix(.52, .50, up) + .03 * np.sin(t * 21 + s), mix(-.30, .92, up) + .06 * np.sin(t * 25 + 2 * s)), pull=(s * mix(.30, .62, up), mix(-.42, .20, up))) for s in (-1, 1)]
    out = EMPEROR.put(P, 0, -890, 0, 1140, t, 1., face="emperor-laugh" if F >= LAUGH else None, open=.30 + .85 * talk(t), arms=arms, rest=[s for s in (-1, 1) if s not in busy and F < LAUGH],
                      nod=at(t, (0, 6.), (LAUGH - .1, 4.), (LAUGH + .2, -5., "o"), (w("dare"), 1.), (SLAP, 5., "o"), (CUT[0], -4.)) + 1.2 * ha, rot=.5 * ha, tall=beat(t, LAUGH, .05))
    for s, i in busy.items():
        reach(P, out, s, bring(t, i), eye)
    for i, q in enumerate(SHIPS):
        if F >= q - .34:                                                       # it hangs from his hand until it stands, then it sails
            x, y, z = MAP.at(*PORT[i]) - (at(t, (q + .1, 0.), (q + 1.3, 40.)), 0, 0) if t >= q else np.array(bring(t, i)) - (0, 170, 0)
            A.picture(P, "ship", x, y, z + 5 * i, 205, rot=3.5 * np.sin(t * 6 + i * 2) * (t > q) + 5 * spring(t - q, 3, 6), anchor=(.5, 0.))
    # ---- the guards hop when he hits the table, and look up at him
    for i, (who, lon, lat) in enumerate(GUARDS):
        x, y, z = MAP.at(lon, lat, 60 * (1 + .3 * i) * bump(t, SLAP))
        who.put(P, x, y, z + 7 * i, 330, t, 2 + 1.7 * i, tall=beat(t, SLAP, .05), look=(at(t, (0, .1), (SHIPS[0], .35, "o")), .1), brow=(16., .5), arms=[dict(side=1, hand=(.16, -.10), bow=.14)])
    thud = sum(shake(t, q, 8., .22)[1] for q in SHIPS)
    jx, jy = shake(t, SLAP, 16, .3)
    return dict(pile=P, cam=view(eye, aim, at(t, (0, -1.5), (CUT[0], 1.5)), 9., jolt=(jx, jy + thud)), lamps=[sun(.84, tint=(1.03, 1., .95)), sky(.52)])


# ------------------------------------------------------------------------------------------ "They dare."
GUNS = Room(A("gundeck"), high=2300., mid=40., horizon=.449, line=.7287, floor=-760.)
CAPTAIN = Person(A, "captain")


def captain(t):
    P = Pile()
    GUNS.put(P)
    T = CUT[0]
    shout = frame(t) > ORDER - .03                                            # another face from one picture to the next: always decided with frame(t)
    arm = at(t, (T, .15), (ORDER - .06, 0.), (ORDER + .08, 1., "b"), (BOOM - .10, 1.), (BOOM - .01, 0., "i"))
    rage = np.sin(t * 47) * (t > ORDER)
    CAPTAIN.put(P, -238 + 5 * rage, -790, 120, 920, t, 2., facing=1, face="captain-shout" if shout else None, open=.25 + .9 * at(t, (ORDER, 0.), (ORDER + .06, 1.), (BOOM - .05, .8), (BOOM + .1, .2)) if shout else None,
                nod=at(t, (T, 3.), (ORDER - .05, 6.), (ORDER + .06, -7., "o"), (BOOM, -5.), (BOOM + .05, 4., "o")) + .8 * rage, tall=beat(t, ORDER, .10), arms=[dict(side=1, hand=(mix(.42, .62, arm), mix(-.05, 1.62, arm)), bow=mix(-.10, .12, arm))])
    back = at(t, (BOOM, 0.), (BOOM + .05, -120., "o"), (BOOM + .3, -60.))    # the cannon kicks
    A.picture(P, "cannon", 112 + back, -800, 330, 370, rot=at(t, (BOOM, 0.), (BOOM + .05, 9., "o"), (BOOM + .22, 0.)), anchor=(.5, 0.))
    muzzle = np.array([382., -503., 330.])
    if BOOM <= frame(t) < BOOM + .10:
        A.picture(P, "flash", *(muzzle + (40, 10, 40)), 820, rot=20 + 300 * (t - BOOM), own=1.5, shadow=False)
    thrown(A, P, t, BOOM, BOOM + .2, "ball", muzzle, muzzle + (1040, 300, 660), 150)
    smoke(A, P, t, BOOM, "smoke", *(muzzle + (-160, 60, 90)))                # it swallows the picture
    jx, jy = np.add(shake(t, BOOM, 34, .4), shake(t, ORDER, 9, .3))
    cam = dict(x=at(t, (T, -70.), (BOOM, 10., "l"), (BOOM + .16, 60., "o")) + jx, y=20 + jy, z=at(t, (T, 2360.), (ORDER, 2280., "l"), (ORDER + .1, 2180., "o"), (BOOM, 2150., "l"), (BOOM + .16, 1900., "i")), focus=2080., ap=8., roll=at(t, (T, -2.), (ORDER, -2.), (ORDER + .1, 1.6, "o"), (BOOM + .1, 3.)))
    return dict(pile=P, cam=cam, lamps=[sun(side=1), sky()])


# ------------------------------------------------------------------------------------------ "One cannonball, straight through the soup kettle."
DECK = Room(A("deck"), high=2300., mid=40., horizon=.524, line=.7205, floor=-700.)
DRY, WET = Person(A, "cook"), Person(A, "cook-wet")
X, Y, Z, TALL = 0., -470., 260., 740.                                         # where the kettle stands, and how tall it is
HOLE, END = np.array([X, Y + .37 * TALL, Z]), say.seconds


def soup(t):
    P = Pile()
    DECK.put(P)
    T, hit, kick = CUT[1], frame(t) >= HIT, t - HIT
    cz = at(t, (T, 2560.), (HIT, 2330., "s"), (HIT + .06, 2470., "o"), (HIT + .24, 2300.), (END, 1450.))
    jx, jy = shake(t, HIT, 30, .4)
    peep = at(t, (HIT + .16, 0.), (HIT + .36, 1., "o"))                      # he looks through the hole
    cam = dict(x=jx, y=mix(40., HOLE[1] + 60, at(t, (HIT + .2, 0.), (END, 1.))) + jy, z=cz, focus=cz - Z, ap=7., roll=at(t, (T, -1.), (HIT, .6), (HIT + .05, 2.6, "o"), (HIT + .4, 0.)))
    # ---- the cook stirs, sees it coming, is gone, and comes back behind the hole
    who, size = WET if hit else DRY, 1080
    see = at(t, (HIT - .34, 0.), (HIT - .22, 1.))
    ex, ey = who.eye(size)
    top = 420. if not hit else at(t, (HIT, 420.), (HIT + .05, 470., "o"), (HIT + .16, -900., "i"))
    hx, hy = behind(cam, HOLE, Z - 660)
    stir = np.array([X + 60 * np.cos(t * 9) * (1 - see), Y + TALL * .80, Z - 60])
    out = who.put(P, (hx if peep > 0 else X + 40) - ex, (mix(top, hy, peep) if peep > 0 else top) - ey, Z - 330 - 330 * (peep > 0), size, t, 6., look=(0., 0.) if hit else (0., mix(-.3, .1, see)), wide=1.1 if hit else 1 + .35 * see,
                  shut=max(bump(t, HIT + .55, .11), bump(t, HIT + .72, .11)) if hit else None, arms=[] if hit else [dict(side=1, to=(stir[0] + 150, stir[1] + 190), bow=.2)])
    if not hit:
        A.picture(P, "ladle", *(out[0]["at"] + (0, 0, 20)), 330, rot=40 - 10 * np.cos(t * 9) * (1 - see), anchor=(.93, .94))
    # ---- the kettle, the ball, the soup
    A.picture(P, "stove", X, Y + 24, Z - 40, 760, anchor=(.5, .70))
    A.picture(P, "kettle-hole" if hit else "kettle", X, Y + 26 * bump(t, HIT, .16), Z + at(t, (HIT, 0.), (HIT + .05, -46., "o"), (HIT + .3, -20.)), TALL, rot=5 * spring(kick, 3.2, 5.5), anchor=(.5, 0.))
    thrown(A, P, t, HIT - .20, HIT, "ball", (120, -260, cz - 260), HOLE + (0, 0, 40), 150, up=30.)
    if not hit:
        steam(A, P, t, "smoke", X - 190, Y + TALL * .76, Z + 10, size=90, alpha=.5)
    crown(A, P, t, HIT, "splash", HOLE[0], HOLE[1] - 60, Z + 60, 1500, (.5, .32), up=.09, hold=.18, gone=.34, to=HOLE[:2], shadow=False)
    drops(A, P, t, HIT, "splash", *(HOLE + (0, 0, 20)), n=34, reach=760., lens=cz, r0=120., seed=15)
    on_lens(A, P, t, HIT + .02, "blob", cam)
    return dict(pile=P, cam=cam, lamps=[sun(), sky()])


# ------------------------------------------------------------------------------------------ what is written
words = Words(say, moves=[(0, CUT[0], .61)])                                  # on his chest: the people on the map need the lower part
SIGNS = [name_tag("Joseph II", "Holy Roman Emperor", .06, CUT[0]), shouted("Vuur!", ORDER, BOOM + .06, .60, .245)]


def shot(t):
    return [emperor, captain, soup][say.shot(t)](t)


def top(stage, pic, t):
    return words.draw(pic, t, SIGNS)
