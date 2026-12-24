# Blocky: how to write a scene

Read `example/scene.py` next to this. `from block import *` gives you everything below, `from animals import *` adds the animals.

**Space.** 1 unit is one brick stud. z is up. A person is 5.2 high, looks towards -y at `yaw=0`, and their right hand is at -x. Angles are degrees.

**A scene** is `build(cam)`: make everything once, then return `frame(T)`, which places everything for the voice second T. `frame` must not
remember anything. `LOOK = dict(exposure=.1)` at the top makes the whole picture brighter or darker.

## People
```python
noob = Person("noob", "#FFD23F", mat("#1F6FEB"), mat("#4CB944"), extras={"head": [(geometry, material)]}, shoes=mat("#222222"))
noob.pose((0, 0, 0), yaw=20, ground=0, face="shock2", gaze=(.3, 0), aR=(90, 10), aL=(-20, 8), lR=(25, 2), lL=(-25, 2), pitch=8, hy=-10, hp=5, sq=1)
```
- `aR`, `aL`: arm forward, out, twist. 90 forward is straight ahead, 170 is up. `lR`, `lL`: leg forward, out.
- `pitch`, `roll`, `tw`: the body leans, tips, twists. `hy`, `hp`, `hr`: the head turns, nods, tips. `sq`: under 1 squashes, over 1 stretches.
- `ground=0` puts the lowest foot on that height, `hop=1` lifts them above it.
- `noob.hold("cup", cup, "armR", TR((0, -.2, -1.1)))` ties a thing to a hand. `noob.at("head", (0, 0, 0))` is where a part is now.
- `face`: one of the 24 in `faces.jpg`. Look at the picture before you choose. `gaze` moves the eyes, about -.6 to .6.

## Animals
`Animal("cat")`, also fox, dog, bear, bunny, mouse, pig. Own colours: `fur, dark, belly, ears, tail, nose, whiskers`.
`cat.pose(pos, yaw=, pitch=, face=, hands=(V(...), V(...)), feet=stand(pos, yaw), wag=20)`; hands and feet are places in the world.
A hat, a tie or a tray on an animal: move it every frame with `thing.matrix_world = cat.W["torso"] @ TR(place, angles, size)`. Parts are
`torso`, `head`, `tail`, the arms and the legs. `hold` is for `Person` only.
`Crawler("turtle", skin=, shell=, belly=)` goes on four legs. `walk(t, a, b, far, n)` gives feet that stay where they were put.

## Things
| Shape | What |
|---|---|
| `g_rbox((x, y, z), r, k, centre)` | box with round edges |
| `g_stud((x, y, z), r)` | brick with studs on top |
| `g_cyl(r, h, b, n, centre, axis)`, `g_ball(r, centre)`, `g_torus(R, r, centre)`, `g_lathe(profile)` | cylinder, ball, ring, anything round |
| `mv(shape, (x, y, z))`, `rot(shape, (x, y, z))` | move or turn a shape |

`ob("name", [(shape, material), ...], place, angles, size)` puts it in the world. Later: `thing.matrix_world = TR(place, angles, size)`.
Materials: `mat("#E8262F", rough, coat=, metal=)`, `glow("#FFD977", 2)`, `see_through("#7A1FB8", "#D9A2FF", clear=.66)` for jelly, glass and
ice (strong colour, bright colour), `wood()`, `lava()`, `image(name, path)`. Judge see-through things in a `still` without `--fast`.
Light: `world(top, horizon, below, strength)`, then `light("SUN", e=(50, 0, 30), power=3)`, or "AREA" and "SPOT" with a place and more power
(thousands). `aim(lamp, from, to)` points it.
Camera: `cam.look(from, at, fov, roll=, focus=, fstop=)`. A small `fstop` blurs more.

## Time
`ss(T, a, b)` goes from 0 to 1 between two seconds, softly. `oc` arrives gently, `ic` starts gently, `back` goes a bit too far, `spring(t)`
wobbles. `keys(T, [(second, value), ...])` runs through values, `pick(T, [(second, "face"), ...])` switches.
Tie moments to words, not to numbers: `from vss.timing import Voice`, `say = Voice(__file__)`, `say.at("dinner")`.
Something sudden: `between(t)` moves it between two pictures, otherwise motion blur draws a ghost.

## What `audit` looks for
Ghosts (a jump inside one picture), faces nobody can see, things pressed against the lens, bodies going through things, sliding feet.
It knows everybody made with `Person`, `Animal` and `Crawler`. Things that are allowed to touch people, such as a crate somebody
kicks, are named at the top of the scene: `HIDDEN_ON_PURPOSE = ("crate",)`.
