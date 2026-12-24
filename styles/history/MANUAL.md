# History cartoon: how to write a scene

For true and absurd stories. Painted people with round heads and no hands act on a set, small people stand on a glowing map, and fat white words pop
in one by one. The Movie poster's machine draws it, so read part 2 of `styles/poster/MANUAL.md` for the pile, the room, `at`, `beat`, the lamps and
the camera. This page is what is different. `example/` is a small finished film that uses everything here: read its `scene.py` before you write your
own.

## 1. The pictures decide everything
Paint them with the best image tool you can reach (Google Flow paints them for free, through the Flow MCP), or let the person bring them. No way to
make pictures? Say so and offer another look. Never draw a person in code: the look is in the drawing.

**Two kinds of people.** Both are one big head on one plain tube: no neck, no legs, no hands.

| | Face | Who |
|---|---|---|
| Simple | a perfectly round ball head with two black dots for eyes, nothing else | everybody: soldiers, cooks, crowds |
| Famous | the same body, but a sharp, slightly cruel, recognisable caricature with a real nose and a double chin | the two to five people the story is about |

The joke is in the difference between them. Clothes are rich, and right for the year, on both. Keep to people from history; nobody alive is made fun
of.

**What must not be painted, because the code draws it:** arms (one dark line each, things stick to the end of it), blinking, eyebrows, tears and small
mouths of the simple people.

### What to ask for
Hand in a plain figure from `styles/history/bodies/` as the reference picture with every person, so that all of them are built alike: `form-left`,
`form-right` (where they look), `form-lady` (a wide skirt), all 9:16; `row3-left`, `row3-right`, `row3-crowd` (man, lady, man) for three people on one
16:9 sheet. The tool can't read the file? Copy it to where the tool saves its own pictures. Take the largest size that is free (2K): a lead fills the
whole picture.

End **every** request with LOOK, and every request for a person or a thing with GREEN as well:

> LOOK: a modern digital history comedy cartoon, drawn by hand on a graphics tablet. Thin even pure black outline around every form, the same width
> everywhere. Flat colours. On cloth, leather and metal a soft airbrushed darker band just inside the outline, a faint woven texture, and a few thin
> black lines for seams, buttons and folds. Skin is one flat, very pale peach colour without any shading. Hair has no outline: one flat colour covered
> with many fine visible brush strokes and a ragged edge. Not 3D, not glossy, no white sticker border, no text.

> GREEN: Background: perfectly flat, even, pure green #00FF00, nothing else in the picture, no floor, no shadow. Wide empty margin on every side,
> everything is completely visible.

**A simple person** (for three at once: "the three plain figures", "Left: ... Middle: ... Right: ...", "the three figures never touch each other"):
> Dress the plain figure in the reference picture as {a Dutch ship's cook of the year 1784}. The reference is the exact template: the same perfectly
> round ball head, the same size and place; the head sits directly on the body, no neck; the body is one simple straight tube, narrower than the head,
> slightly wider at the bottom, and ends in a flat, slightly curved hem. No legs, no feet, no shoes. No arms, no hands, no sleeves: the sides of the
> tube stay smooth. The face is only the two small solid black dot eyes, exactly where they are in the reference: no nose, no mouth, no ears, no
> eyebrows, no red cheeks. {Hat, hair, coat, belt, one funny thing hanging from it; the trousers are the lowest band of the tube.}

A beard or a moustache? Add: "one small bare spot of plain skin stays free right under the moustache". The code finds that spot and puts his `mouth` there.

**A famous person** (ask for two, take the better one):
> Cartoon character, full figure, alone. {Emperor Joseph the Second of Austria in 1784}, as a funny, sharp, recognisable caricature. The reference
> picture is the template for the construction only: one huge head, as tall as the whole body and much wider than it, sits directly on the body with
> no neck; the body is one simple straight tube, slightly wider at the bottom, and ends in a flat, slightly curved hem. No legs, no feet, no shoes. No
> arms, no hands, no sleeves: the sides of the tube stay smooth. The head is turned three quarters to the right. It is NOT a round ball like in the
> reference, it is {a long egg shape with a heavy soft jaw}. The face is drawn with thin black ink lines on flat pale skin: {eyes, eyebrows, a nose
> drawn with one line, the mouth, a fine line for the double chin, one soft pink airbrushed blush}. {Wig, hat, coat, sash, medals, breeches.}

**The same person with another face.** Hand in the finished picture, never the plain figure. A lead needs three to six: calm, laughing, shouting,
shocked, crying.
> Edit this exact picture. Change ONLY his face: {he laughs with his whole face, eyes squeezed shut, his mouth wide open with the upper teeth and the
> tongue showing}. Everything else stays exactly the same, pixel for pixel: same framing, same size, same head shape, same wig, same hat, same coat,
> same line drawing style, same flat pure green background.

Paint a mouth wide **open**: the scene can close it, but it cannot open a closed one. A laugh closes completely, a very wide shout about halfway: for
a calm face take the calm picture.

**A place,** 9:16, no people:
> Background picture for a modern digital history comedy cartoon, no people, seen straight from the front, tall vertical picture. {A palace room in
> Vienna in 1784: ...} The whole lower third of the picture is empty {parquet floor}. The corners are softly darker. The picture fills the whole frame
> up to every edge.

**Things,** six to eight on one 16:9 sheet: "Exactly eight things in two rows of four, with wide green gaps, nothing touches anything else, no
shadows. Top row: 1, a cannon, seen exactly from the side, the muzzle points to the right. 2, ..." A broken one next to a whole one: ask for both on
the same sheet. **What splashes** gets a sheet of its own: "a big splash of {thick orange soup} flying up, with fifteen single drops lying around it",
and "one thick wobbly blob" for the lens.

**A map** is not painted but written down: longitude and latitude, in `sheets/map.json` (`lib/atlas.py` says how, the example has one). It is a real
place, so look up 20 to 40 points of every coast and border. Two or three colours: one for each side, dark blue for the sea. Two coasts that nearly
touch run together on a phone: pull them apart a little, and draw rivers wider than they are.

**Letters** come with the look (A to Z, 0 to 9, ! ? , .). Another alphabet: ask for it on green, four rows, and call `letters(path, rows)`.

### From sheets to people
`new` brings the example's pictures along. Put everything that is in `art/` and `sheets/` in the trash before your own come in.

Ten to twenty requests in one go. **Look at every picture that comes back:** is it the one you asked for, or an older one? One is missing? It is often
painted all the same, only not saved: fetch it again instead of paying or waiting for a new one. Then put them in `videos/<name>/sheets/`, named as
the scene calls them. Several things on one sheet: `cannon+puff+flash.jpg`, row by row, left to right. Another face: the person's name, a dash, the
face, `king-shout`. Then `./vss.sh cut <name>`, and **look at `art/check.jpg`**:

- blue eyes exactly on the dots? The line under the head where the head sits on the body? The box around the mouth? Otherwise correct it in
  `art/faces.json`: the top of `lib/cut.py` says what each number there means.
- `cut` says "mouth shut" about a face with an open one? Write its six numbers in there yourself. "with a beard", and he has none, or the other way
  round? The same place.
- a simple man with a beard, and his `mouth` sits wrong in the finished picture? Give him `"lips": 8` in there: how far below his eyes it belongs, in
  eye radii (3.6 without a beard).
- a green rim, a hole, a pale disc behind a head, a painted arm or hand? Paint that one again and say what was wrong.
- a flag, a hat or a uniform from another century? Compare it with a real painting of that year. The first answer often has today's flag.

## 2. A scene
```python
A, say, talk = Cast(__file__), Voice(__file__), Talk(__file__)
KING = Person(A, "king")

KING.put(P, x, y, z, 1100, t, face="king-shout", open=.3 + .85 * talk(t), nod=6, arms=[dict(side=1, hand=(.6, .9))])
```

| Tool | What it does |
|---|---|
| `who.put(P, x, y, z, size, t, seed, ...)` | the hem stands at x, y, z. `size`: twice as high as the body, which is the hem to the top of a bare ball head; a long face stands out higher. 1100 fills the picture, 350 stands on a map. `seed`: another number for everybody, or they breathe and blink together |
| `facing=-1` or `1` | looks left or right, whichever way they were painted. All lefts and rights here are those of the finished picture |
| `nod, rot, tall` | the head forward or back; the whole person; squash from `beat(t, t0)` when something happens |
| `look=(x, y), shut, wide, brow, mouth, tears` | the simple people's faces. `brow=(16, .4)` angry, `(-18, .6)` sad. `mouth=("o", 1.4, 1.8)` shouts |
| `face="king-laugh", open=` | another painted face, and how far its mouth is open. Tied to `talk(t)` it speaks with the narrator |
| `arms=[dict(side, hand=(x, y))]` | in body widths from the shoulder, or `to=` a point in the room. `bow`, `pull`: how it bends |
| `out = who.put(...)` | `out[0]["at"]` is the end of the first arm: `A.picture(P, "sword", *(out[0]["at"] + (0, 0, 20)), 400, rot=...)`. Also `out["head"]` |
| `reach(P, out, side, to, eye)` | an arm right through the room: over the table, onto the map |
| `MapTable(A, "map")` | `.at(longitude, latitude)` is a place on the table: stand people and ships there. `.route(P, points, go)` draws a way that grows |
| `Words(say)` | everything the voice says. `shown={"seventeen eighty-four": "1784"}`; `moves=[(0, 2.7, .61)]` puts it somewhere else for a while; `big={"NO!": (260, .2)}` |
| `name_tag, shouted, counter, printed` | gold: who this is, what they shout, years that run by, letters on a crate |
| `view(eye, aim, roll, jolt=shake(...))` | a camera that looks where you tell it to |
| `sun(), sky()` | the two lamps every shot needs. `tint=` for evening or a cellar. Whoever stands close to the camera also stands close to the lamp, and a pale face burns out: `put(..., tint=(.94, .89, .83))` |
| `bump, thrown, crown, drops, on_lens, steam, smoke` | a hop, a cannonball, a splash with its drops, blobs on the lens, clouds. Smoke and blobs that fill the picture hide a cut |
| `behind(cam, hole, z)` | where somebody must stand to look through a hole or a window |

In which order, and what the numbers are:
```python
# as tall as 2500, its middle at 250; .42 of the way down is the horizon, .64 the far edge of the floor; people stand at -900
ROOM = Room(A("palace"), high=2500, mid=250, horizon=.42, line=.64, floor=-900)
# the table is 590 below the middle, its far edge at z 60: a lead stands right behind it, at z 0
MAP = MapTable(A, "map", wide=1760, top=-590, back=60)
# big: (height, how far down). moves: (from, to, how far down). 0 is the top of the picture, 1 the bottom
words = Words(say, shown={"seventeen eighty-four": "1784"}, big={"ONE SOUP": (230, .165)}, moves=[(0, 2.7, .61)], y=.80, high=152)
# from, to. shouted also: how far across, how far down, height
SIGNS = [name_tag("Joseph II", "Vienna, 1784", 0, 2.6), shouted("NO!", 4.1, 4.9, .7, .3, 200), counter(1784, 1792, 5, 6.2)]
# from one point in the room to another; up: how high it arches
thrown(A, P, t, from_, until, "letter", (x, y, z), (x, y, z), tall, up=200)
# lin() is in people.py. z: a little in front of the thing it is printed on
printed(P, "ROME 1", x, y, z, high, rot=3, tint=lin("#8E1F22"))
# how it gets there: s soft, o fast then soft, q faster still, i slow then fast, b a little too far, l even, h waits and jumps
x = at(t, (0, -40), (1.2, 60, "o"), (3, 60))
```

`"captions": false` stays in `project.json`: the scene writes the words itself, in `top(stage, pic, t)`.

## 3. What makes it good
- **Faces are big.** A lead fills half to nearly all of the height. Small people belong on a map, together, in front of a big face.
- **The picture takes the sentence at its word, or shows the opposite.** "They would never dare to shoot", he laughs. Next picture: they shoot.
- **Dry.** The voice never says that it is funny. The simple people look on with two dots while everything explodes.
- **Everybody does something with their arms:** puts ships on a map, slams the table, signs, throws, stirs. Nobody points.
- **A new picture every one to three seconds**, and something happens in every one: a face changes, something lands, somebody pops up.
- Something is thrown at the camera about every ten seconds: soup, a letter, smoke. It hides the cut.
- White words are the voice. Gold tells something new, and stays for 2.5 seconds or longer; only a shout may be shorter.
- Words never cover a face. Change `y` with `moves`, or `aim` the camera a little higher.
- The last picture leads back into the first.
- **It is true.** Every fact from two sources, the link in the first line of `script.txt`. Is a detail doubtful? Then the voice says "the story goes".

## 4. Check it
`audit` as in the Movie poster. Then `still` one moment of every shot and every change of face, and look: do things stick to the ends of the arms,
does the mouth close without tearing the chin, does anybody stand in the floor (`y` is the hem: use the room's `floor`), can you read every word on a
phone?
