# Cartoon 3D: how to write a scene

Start from `starter/scene.py`, a small scene without any graphics code. `example/` is a big one with its own shader.

**Space.** Units are metres. y is up. A person is about 2.9 high and looks towards +z at `yaw=0`. Angles are radians.

**A scene** is `Scene(length, shots, world, animate, cast, shader)`. `world(m)` draws what never moves, `animate(m, t)` draws what does, at
second t. `animate` must not remember anything.

## Things and colours
```python
from toon.plain import SHADER, flat, glow, paint, shader, shiny
m.box(V(0, 1, 0), (2, 2, 2), *paint("#E8262F"))     # place, size, colour. R=rot(.3) turns it, tilt() and roll() lean it
m.ball(V(0, 3, 0), (.5, .5, .5), *shiny("#FFD23F"))
m.rod(V(0, 0, 0), V(0, 4, 0), .1, *paint("#333344"))
beveled_box(m, V(0, 1, 0), (2, 2, 2), *paint("#4A63D8"), bevel=.1)
```
More shapes. `[...]` are lists of the same length, `R=` turns them:
```python
m.shape(V(0, 0, 0), np.array([1, 1.2, .8, .01]), np.array([0, .1, 2, 2.3]), *paint("#FFFFFF"))      # anything round: how wide, at which height
m.limb(V(0, 0, 0), V(0, 1, .5), V(1, 1, 1), paint("#5E8B2A")[1], r=.05, mat_id=100)                 # a bent tube: start, bend, end
m.add(points, *paint("#F6C65B"))                                                                    # your own surface: points[row][column] = (x, y, z)
```
A flat or bowl-like `shape`, such as a plate, is listed from the outside in. The other way round its light comes from below.

`paint` is matte, `shiny` plastic or metal, `glow` a lamp, `flat` exactly that colour with no light on it.
`shader=SHADER`, or `shader(shade="#8A86C8", light="#FFF1DC", hands_and_shoes="#17141f")` with your own light. The colour of the shade does
more for a look than anything else, and people stand in it too. Lamps reach faces only a little, so turn faces towards the sun. Material 3 is an ink line: draw the same shape a little bigger with it.
Real light: `m.lights.append(((x, y, z), (r, g, b), reach))`. Smoke, sparks, rain: `m.air.smoke`, `m.air.sparks`, `m.air.rain`.

## People
```python
HERO = CharacterSpec(name="Hero", style="plain", skin="#fde3cd", body="#e8262f", clothes="#f7f1e2", hair="#2a1a14", hat="#2a1a14")
pose(m, t, HERO, V(0, 0, 0), yaw=.2, lean=.1, turn=-.2, nod=0, hands=[left, right], feet=None, expression="surprised", idle_sway=.08)
```
- `style` is the head: beanie, swept, cap, plain, skier. `expression`: neutral, smile, surprised, squint, determined, blink, sad, smug, worried.
- `hands` are two places in the world. Without them they hang by themselves. `posture`: stand, sit, lounge, dive, swim.
- `feet` are not plain places. Each foot is `(place, step number, rot(yaw))`. The number stays the same while the foot stands on one spot, and
  is `None` while it is in the air. You rarely need it, because walking is ready made:
  ```python
  from toon.motion import walk
  walk(m, t, HERO, V(-3, 0, 0), yaw=pi / 2, stride=.82, cadence=2.3, running=False, expression="smile", idle_sway=.08)   # starts there, goes where it looks
  ```
  `cadence` is steps a second. The feet never slide. `wave=1` waves, `point_target=V(...)` reaches for something.
- `idle_sway` between .05 and .10. More looks like a metronome.
- Turning a standing person: use `torso_yaw` and `turn`. Changing `yaw` drags the feet over the floor.
- A thing in a hand: draw it at `m.limbs[-1]`, straight after `pose`.

## Camera and light
`Shot("name", start, [(second, eye, target, fov, bank), ...], light="golden_bay", shadow=((x, y, z), half_size))`. The first shot starts at 0.
Lights: dawn, noon, dusk, alpine, bay_sun, vivid_day, golden_bay, manhattan_day, manhattan_night, paper_day, vault, typhoon, night, storm.
Keep the target close to the person, because the blur follows it.

## What `audit` looks for
Feet that slide and cameras that jerk. Everything else is up to your eyes: hidden faces, people walking through walls, hands that don't hold what they
hold, things that go through a head or a hat. Take a full-size `still` of every shot and go through *Up close* in `docs/PLAYBOOK.md`.
