"""A test picture for one idea: a hero, a place, a light. Change everything until nobody could name the channel it came from.
The pictures are in art/. Paint your own, put them in sheets/, cut them out with styles/poster/lib/cut.py. Second 1.0 is the one people see."""
from cards import at
from cast import Cast, beat, dust
from film import Pile
from room import Room

A = Cast(__file__, feet={"hero": (420, 1524), "hero-2": (420, 1524)})           # the shoe that carries him, on his sheet
PLACE = Room(A("place"), high=2200., mid=110., horizon=.48, line=.78, floor=-640.)


def shot(t):
    P = Pile()
    PLACE.put(P)
    turn = .60                                                                  # one change of pose is already acting
    A.stand(P, "hero" if t < turn else "hero-2", -50, PLACE.floor, -160, .94, t=t, tall=beat(t, turn, .1), joints=[(384, 900, at(t, (turn, -4.), (turn + .4, 1.), (3., 3.)), .08)])
    dust(P, t, turn, -50, PLACE.floor, -150, seed=2, tint=(.93, .8, .55), reach=300, n=12, size=30, up=.35)
    cam = dict(x=at(t, (0, -50.), (3, 50.)), y=at(t, (0, -30.), (3, 10.)), z=at(t, (0, 2300.), (3, 1950.)), roll=at(t, (0, -2.), (3, 1.)), ap=16.)
    cam["focus"] = cam["z"] + 160                                               # sharp where he stands
    lamps = [dict(at=(1100, 1300, 1900), aim=(0, 0, -150), size=110., power=.66, tint=(1.02, 1., .97), wide=80., cover=2300., share=1.2),   # one big lamp from the side
             dict(dome=True, aim=(0, 0, 0), power=.46, cover=2300., share=.8)]                                                            # a little light from everywhere
    return dict(pile=P, cam=cam, lamps=lamps)
