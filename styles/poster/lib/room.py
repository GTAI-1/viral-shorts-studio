"""Painted places with real depth. The picture stays exactly as it was painted, but its back wall and its floor stand where the painter saw them,
so people walk into it, throw shadows on it, and the camera can fly through."""
from cards import sheet
from film import FAR, place


class Room:
    """picture: a painted place, seen straight on, with a floor in front.
    high: how tall it is at depth 0 (2200 fills the picture with some room to move), mid: the height of its middle.
    horizon, line: how far down the picture the horizon and the foot of the back wall are, 0 top, 1 bottom. floor: the height people stand on."""
    def __init__(self, picture, high=2200., mid=60., horizon=.45, line=.70, floor=-640.):
        self.p, self.high, self.mid, self.floor = picture, high, mid, floor
        self.wide = high * picture.w / picture.h
        self.eye = mid + (.5 - horizon) * high
        self.wall = FAR - FAR * (floor - self.eye) / (mid + (.5 - line) * high - self.eye)      # how far back the wall is
        self.proj = (0., self.eye, FAR, self.wide, high, 0., mid, 0.)                             # the picture is thrown from where the painter stood
        self.side = max(9000., 1620. * self.big())                                                # the further back the wall is, the wider it has to be

    def put(self, P, picture=None, near=1100., **kw):
        """picture: the same place in another light, if there is one."""
        g = picture or self.p
        P.put(sheet(self.side, self.side), place(0, self.floor + self.side / 2, self.wall), g, face=1., proj=self.proj, mirror=True, **kw)
        P.put(sheet(self.side, 1), place(0, self.floor, (self.wall + near) / 2, sy=near - self.wall, lean=-90), g, face=1., proj=self.proj, mirror=True, **kw)

    def at(self, u, v, z=0.):
        """The point u, v of the picture (0..1 from its left and its top) -> x, y on the back wall, or on a sheet that stands z in front of it."""
        k = self.big(z)
        x, y = (u - .5) * self.wide, self.mid + (.5 - v) * self.high
        return x * k, self.eye + (y - self.eye) * k

    def big(self, z=0.):
        """How much bigger things have to be back there to look as big as at depth 0."""
        return (FAR - self.wall - z) / FAR
