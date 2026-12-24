"""A test picture for one idea: a person, a place, a thing. Change everything until nobody could name the channel it came from.
The pictures are in art/. Paint your own on plain green, put them in sheets/ and run `cut` (styles/history/MANUAL.md, part 1). Second 1.0 is the one people see."""
from action import sky, sun
from cards import at, spring
from cast import Cast, beat
from film import Pile
from lettering import name_tag
from people import Person
from room import Room

A = Cast(__file__)
PLACE = Room(A("place"), high=2300., mid=40., horizon=.524, line=.7205, floor=-700.)    # horizon: how far down the picture the far edge of the world is; line: where the floor begins
HERO = Person(A, "hero")


def shot(t):
    P = Pile()
    PLACE.put(P)
    go = .55                                                                   # one thing that happens is already acting
    arm = at(t, (go - .16, 0.), (go, -.12, "s"), (go + .14, 1., "b"), (3., .92))
    out = HERO.put(P, 90, PLACE.floor, 120, 1060, t, look=(at(t, (go, 0.), (go + .1, -.35, "o")), at(t, (go, 0.), (go + .1, .45, "o"))), nod=at(t, (go - .1, 3.), (go + .1, -4., "o"), (3., 0.)), tall=beat(t, go, .08),
                   arms=[dict(side=-1, hand=(-.60, -.30 + .95 * arm), bow=-.24)])
    A.picture(P, "thing", *(out[0]["at"] + (0, 0, 20)), 290, rot=at(t, (go - .16, 30.), (go + .14, -115., "b")) + 9 * spring(t - go, 3, 4), anchor=(.93, .94))     # it sticks to the end of his arm
    cam = dict(x=at(t, (0, -50.), (3, 40.)), y=at(t, (0, 60.), (3, 90.)), z=at(t, (0, 2480.), (3, 2280.)), roll=at(t, (0, -1.5), (3, 1.)), ap=8.)
    cam["focus"] = cam["z"] - 120                                              # sharp where he stands
    return dict(pile=P, cam=cam, lamps=[sun(), sky()])


SIGN = name_tag("Your hero", "and what he wants", .15, 9.)


def top(stage, pic, t):                                                        # everything that is written; in a real video: Words(Voice(__file__)).draw(pic, t, [SIGN])
    pic = pic.astype("float32")
    SIGN(pic, t)
    return (pic + .5).clip(0, 255).astype("uint8")
