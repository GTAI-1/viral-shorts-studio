# Ink layers: how to write a scene

Start from `starter/`: a small scene, and `make_art.py`, which draws its pictures in code. `example/` is a big one. Every person, animal and place is one flat drawing. The camera moves between them.

**Drawings first.** They go in the video's `art/` folder as PNG files; the file name is the name you use. Three ways to get them: draw them
in code (`make_art.py`: shapes, brush lines, shade), draw them by hand, or take any image tool: one figure per
picture, plain green background (#00FF00), the same words for the style every time. `cut_out(path)` in `lib/kit.py` removes the green.
Draw a second version of a face (eyes shut, looking up, shouting) and switch between them. That reads as acting.

**Space.** y is up, the floor is 0, the camera looks towards -z. A grown-up is about 1.7 high.

**A scene** is `setup(stage)`: prepare, then return `frame(t, hold)`, which returns `(layers, camera, samples)`. `t` runs inside a picture, use it
for the camera. `hold` stands still for one picture, use it for the drawings. Neither may remember anything.

**A layer** is a dictionary: `tex` the drawing, `x, y, z` where, `h` how high, `flip`, `rot` degrees, `lit` how much the sun reaches it,
`a` see-through, `ord` a fixed place in the order, `blur`, `warp=alive(...)` for breathing, a leaning head or wind.
`card()` lays a drawing on a floor or wall, `tiles()` repeats one, `shadow()` puts a soft shadow under somebody.

**The camera:** `x, y, z, pan, tilt, roll, fov`, `focus` the sharp distance, `ap` how strong the blur is, `sun`, `cool` the colour of the shade,
`warm` the colour of the light. 4 samples are enough, 18 for a fast move.

**What makes it feel deep:** something close and blurred, the actor, something far. Move the camera, not the drawings. Drawings change on
twos (`twos(t)`), like a hand-drawn film.

Tie moments to words: `from vss.timing import Voice`, `say = Voice(__file__)`, `say.at("dinner")`.

There is no `audit` for this look. Look at a `still` of every shot instead.
