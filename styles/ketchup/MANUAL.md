# The Ketchup King: how to write a scene

Read `LOOK.md` first, it has the rules. **Look at `parts.jpg`:** every head, hat, face, mustard thing and prop with its name. `starter/` is one
small scene, `example/` is a six second story with almost everything in it. No drawings are needed: the sauce is drawn while you render.

```python
from people import Who
from table import *                                      # Table, the moves, the timing helpers

ADA = Who(body="coat", hair="bun", glasses=True)         # who somebody is. Never changes

def setup(stage):
    T = Table(stage)

    def frame(t, hold):                                  # t for the camera, twos(hold) for the acting. No memory, no randomness without a seed
        q = twos(hold)
        cam = dict(x=0, y=.8, z=3.2, tilt=-.05)
        T.start(t, hold, cam, "evening")                 # always first
        up = T.person(ADA, x=-.3, eyes="happy", mouth="grin", hands=(None, (560, 480)), holds=(None, ("coin", .45)), **walk(q))
        up += T.prop("dispenser", x=.6, z=-.4, h=.5)
        return T.done(up), cam, 8                        # always last, with the same cam. 8 samples, 16 while something is fast or a bottle draws
    return frame
```

**Space.** Metres. y is up, the counter is 0, the camera looks towards -z. A napkin is .62 wide and 1 high, and everything stands on `y`.
Three people side by side need z = 4 or more. Better: one in front (z .6), the others behind left and right, one of them on a prop.

**Time.** `part_of(q, 1.2, 1.5)` goes from 0 to 1 between two seconds, `mix(a, b, k)` from a to b. In between, `ease(k, 3)`, `ease_in(k, 2)` and
`ease_out(k, 3)` bend the way, the second number says how hard. `spring(seconds since the start)` shoots over and settles.
`say = Voice(__file__)` (`from vss.timing import Voice`) and `say.at("crown")` give the second of a word. Paper and camera follow `t`, sauce follows `twos(hold)`.

**On a napkin** you count in napkin units: 620 wide, 1000 high, y goes **down**. (310, 446) is the middle of a round face, (182, 690) and (438, 690)
are the shoulders. `on(px, py, x, y, z, size)` turns such a place into metres, for example to put a crown on a head.

**Camera.** `x, y, z` is where it is, and it looks straight ahead. `tilt` and `pan` are slopes: `tilt=-.05` looks 5 cm lower for every metre.
`roll` is in degrees, `fov` is 40. From 1 m away it sees .73 m high and .41 m wide, from 3 m three times as much. The example's captions sit at 82 % of the
height: the foot of a napkin stays above them as long as `y + tilt * distance` is less than a fifth of the distance.

## People: `T.person(who, x, y, z, size, ...)`
- **How the napkin is held:** `lean` (degrees back, minus is a bow), `turn`, `roll` (plus tips to the left), `pivot=(x, y)` (what it rolls around, in metres
  from the middle of the foot; without it, a corner), `sit=1` (folds over a seat), `curl`, `paper=False` (sauce only).
- **What they do:** `eyes`, `mouth`, `wide` (how far "open" opens), `look=(1, -1)` (right and up, best with `eyes="big"`), `brow`, `angry` (minus is worried),
  `puff`, `red` (0..1, the head fills with ketchup from the chin: shame, rage), `fat`, `nod=(x, y)`.
- **Hands:** `hands=(left, right)`, each a place on the napkin or None. They may leave the paper. `fingers=(degrees, None)` spreads them: 0 to the right,
  90 down, -90 up. None is a fist. `holds=(None, ("bag", .5, 20))` puts a mustard thing into the hand: name, size, turn. It stands on the hand;
  `grip=(None, (0, 90))` is where its middle is instead, here hanging below.
- **`T.reach(place, x, y, z, size)`** gives the hand's place for something in front or far behind, so the hand covers it in the picture. When they
  touch, stop drawing the thing and let the hand hold it. `T.eyes_on(place, x, y, z, size)` gives the `look` for it.
- **`T.arms(who, x, y, z, size, hands=...)`**: only the arms, on top of what somebody else holds, or of the bars of a cell. Then draw the person without `hands`.
  On top of a bottle: `ord=3, dof=0`, and into `T.done(up, over)`.
- **`drawn=(0, .6)`**: the bottles squeeze the person out between these seconds. They come, draw and leave by themselves. Begin before 0 for a first picture
  that is already half there. The order is always the same: body, face, beard, hair, hat, arms, hands.
- **Moves:** `**walk(q)`, `y=hop(t, 1.2)`, `lean=fall(t, 2.0)`, `lean=rise(t, .5)`, `x, y, z = fly(a, b, k, up)`.
- **A crowd:** `T.crowd(rows=8, z=-1, eyes="happy", hops=.05)`. `kind="court"` for wigs and uniforms, or a list of your own people, five or more.
  `watch=(x, y, z)`: all eyes follow that place. `pose=lambda n, d: dict(...)` gives number n, d metres away, a face, a `lean` or a `y` of their own.

## Mustard: `T.gold(name, x, y, z, h)` and props: `T.prop(name, x, y, z, h)`
`h` is the height in metres: a crown on a head .19, a coin .16. Both take `rot`, `turn`, `lean`, `pivot` (0 turns around the foot, .5 around the middle).
A plate lies down with `lean=-90, pivot=0, y=.01`.

**Bottles.** `T.standing("yellow", x, z, size=.82)` stands on the counter. `T.bottle("red", tip, way, size, squeeze)` acts: `tip` is where the nozzle is, `way`
where the rest of it is, seen from the tip. While they draw, the yellow one comes from the upper left and the red one from the lower right, so put
yellow things to the left of a person. Or turn one around: `drawn=(0, .6), way=dict(yellow=(.42, .62, .5))`.

## Anything else: draw it with the bottle
```python
from sauce import KETCHUP, MUSTARD, ROBE

def boat(c, tilt):                                       # points in napkin units, 3 to 10 are enough: they are joined into a soft curve
    hull = [(60, 700), (110, 860), (310, 900), (510, 860), (560, 700)]
    c.fill(ROBE, hull, .6)                               # a thin smear inside, k: how much. It waits until the line around it is nearly closed
    c.line(KETCHUP, "hull", hull, 28, closed=True)       # colour, a name of its own, points, how thick
    c.line(KETCHUP, "mast", [(310, 700), (310 + tilt, 200)], 24)      # two points: a straight line. A box needs four of them
    c.dot(MUSTARD, 310 + tilt, 170, 30)
    c.lift()                                             # what comes next lies on top

up += T.drawing(boat, x=.2, size=.9, args=(round(20 * np.sin(q * 3)),), drawn=(1.0, 1.5))
```
- Everything that changes the drawing goes into `args`, rounded. The same `args` are not drawn twice, that is what keeps this look fast.
- Bigger than a napkin? `box=(x0, y0, x1, y1)` is the piece of canvas it needs. `paper="napkin0"` draws it on a napkin (also `napkin1`, `napkin2`, or `napkin_wide` with `wide=1000`).
- A country's flag: copy `flag()` from `make_art.py` into your video, save it into the video's `art/`, then `T.prop("sweden", ...)`.

**A mustard thing or a hat of your own**, in your own `scene.py`:
```python
from people import HAT, part                             # also BODY, HAIR and TASH
from sauce import GOLD, KETCHUP, MUSTARD, ROBE, turned
from treasure import THINGS

def spade(c, x=0, y=0, k=1., turn=0):                    # about 400 units big around (0, 0). Every thickness times k
    o = lambda points: turned(np.array(points, float) * k, (0, 0), turn) + (x, y)
    blade = [(-90, 60), (-60, 190), (0, 214), (60, 190), (90, 60), (50, -10), (0, -20), (-50, -10)]
    c.fill(GOLD, o(blade), 1., "gold")
    c.line(MUSTARD, "blade", o(blade), 34 * k, closed=True)
    c.line(MUSTARD, "handle", o([(0, -20), (0, -200)]), 40 * k)
    c.lift()
THINGS["spade"] = spade                                  # now T.gold("spade", ...) and holds=(None, ("spade", .5)) know it

@part(HAT, "helmet")                                     # now Who(hat="helmet") knows it
def _(c, h, w):                                          # draw it for the round head: middle (310, 446), 126 to each side, 122 up and down
    dome = h([(170, 380), (176, 250), (310, 176), (444, 250), (450, 380), (310, 350)])      # h() fits the points to every other head
    c.fill(ROBE, dome, .85, "helmet")
    c.line(KETCHUP, "helmet", dome, 25 * w, closed=True)                                    # every thickness times w
```
Hair works the same way; `@part(HAIR, "mane", behind=True)` lies behind the face, and what comes after a `yield` in it lies in front. A body gets `(c, fat)`.

## Light, lens and what lies on what
- `T.start(t, hold, cam, "evening", ...)`: `flat=True` looks down on the counter (for drawing), `to="night", k=0..1` changes the time of day,
  `sharp=z` is in focus, `far=True` is a bigger room for a high camera (`y=2.4, z=4.4, tilt=-.4`) over a crowd.
- `T.done(up, over)`: `over` is what sticks to the lens. `T.splat(hit, wipe)` covers everything with ketchup, and at `wipe` a napkin wipes it off in .46 s: cut to
  the next shot underneath. `T.slap(t0)` covers the picture with a fresh napkin, .18 s after t0 it is closed.
- `T.burst(t0, (x, y, z), "ketchup", n=20)`: drops, also `mustard`, `cream` and `paper`.
- Mustard in the dark: `add=(.1, .08, 0)` makes it glow, and `T.shine(x, y, z + .006)` lets its light fall on the napkin that stands at z.
- What is nearer covers what is behind it. `ord` changes that: 1 is normal, 2.5 a bottle that draws, 3 on top of everything. Every call takes it, and also
  `shade` (the dark patch on the counter, 0 for things that fly), `dof=0` (always sharp), `blur` (more pixels of blur), `a` (see-through).
- Drawings also take `lift` (metres in front of the paper), `boils` (how many versions take turns, 1 stands still) and `fine` (pixels for one unit, it finds that by itself).

## Mistakes that were made
- A hand, a hat or a face behind somebody else's napkin: napkins are wide. Lift one, or put them further apart. What stands behind a napkin
  must be recognised by its top alone.
- Acting from `t` instead of `twos(hold)`: every picture becomes a new drawing. Slow, and it trembles. A small mustard thing that flies fast is the exception:
  on `t` with 8 samples it turns into see-through copies, so let it fly on `twos(hold)` too, or take 16 samples.
- A bottle in front of the face for longer than half a second. Draw fast, or begin before 0.
- Two people without a different outline on top of the head look the same on a phone.
- `tash="curl"` over `mouth="grin"` is a red knot. Take `smile`.
- A hat that comes off: from then on draw a second `Who`, the same one without a hat.
- Mustard on something that nobody wants. Then the colour means nothing.

There is no `audit` for this look. Look at a `still` of every shot.
