# Movie poster: how to write a scene

Every person, thing and place is one painted picture. The code never draws: it stands the pictures on a set, bends them, lights them and films
them. `example/` is a small finished film that uses everything on this page. Read its `scene.py` first.

## 1. The pictures decide everything
Make them with the best image tool you can reach (Google Flow paints them for free, through the Flow MCP), or let the person bring them. No way to
make pictures? Say so and offer another look. Never draw a person or a place in code here: it looks cheap at once.

**The same style words in every request**, for example:
> Style: 1960s film title design, painted as matte gouache: bold angular hand-cut shapes, flat planes of colour split into a light and a dark side,
> visible dry-brush texture, no black outlines. No text.

and one palette of five colours for the whole film: vermilion red, deep teal, mustard gold, warm cream, ink black.

- **A person:** 9:16, whole body, "alone on a perfectly flat even pure green #00FF00 background: no floor, no shadow on the background, wide margin on
  every side, clearly separate fingers". Say what makes the shape funny: a huge moustache, an egg-shaped head, a belly.
- **Every other pose of that person:** hand the first picture in as the reference and say "exactly the same man". Poses are the acting. A lead needs
  8 to 12: every verb in the script is a pose (digs, throws, sneaks, shrugs), never one pose used again.
- **One small change** (eyes, a hat, the other leg): "Edit this exact picture. Change ONLY ... Everything else stays exactly the same, pixel for pixel".
- **A place:** 9:16, empty, seen straight on, a back wall and a floor. Bold light: a beam, a lamp, a window.
- **Words on a sign, numbers:** ask for the letters once as an alphabet on green; the captions can use it too (`letters` in `project.json`).

Ask for them in one go, 10 to 20 at a time. Put them in `videos/<name>/sheets/`, named as the scene calls them, then
`./vss.sh cut <name>`. It cuts people and things out, takes the margin off places, and saves `art/`. **Look at `art/check.jpg`:** everything stands on pink, so a green rim or a hole in a white shirt shows at once.

## 2. A scene
`shot(t)` returns `dict(pile=..., cam=..., lamps=[...])` for second `t`. No memory from picture to picture. One unit is one pixel of the finished
picture at depth 0; the camera stands 2400 in front of it; z grows towards the camera; y 0 is the middle, -960 the bottom edge.

| Tool | What it does |
|---|---|
| `A = Cast(__file__)` | every picture in `art/`. `A.has("sneak-2")` tells whether it was painted |
| `A.stand(P, "hero", x, y, z, k, ...)` | a person, shoes at x, y, z. The same `k` keeps the same size in every pose. `flip` turns them round |
| `joints=[(px, py, degrees, soft)]` | everything above that pixel turns: a nod, a bow. Small: 2 to 8 degrees |
| `limbs=[(corners, px, py, degrees)]` | one arm turns around its shoulder |
| `tall=beat(t, t0)` | crouch, stretch and settle around a change of pose. **Every change of pose gets one**, it is what makes it alive |
| `t=t` | breath, so nobody is a statue |
| `steps(...)`, `A.next_step(name, foot)` | a walk in hops with two painted steps |
| `lob(t, (time, x, y, degrees, high), ...)` | something thrown, with bounces |
| `A.spot(name, px, py, ...)` | where one pixel of a person is right now: put a hat, a shoe, a bird on it |
| `A.picture(...)` | a hand, a letter, a thing in the air. `bends=` for cloth |
| `dust(...)` | scraps of paper when something lands |
| `Room(A("museum"), horizon=, line=)` | a painted place with a real wall and a real floor: people walk into it and throw shadows on it |
| `at(t, (0, 5), (1, 8, "o"))` | values over time. s soft, o fast then soft, i slow then fast, b lands with too much, l even |
| `shake`, `spring` | the camera feels every thud; what was hit rings out |
| `P.put(mesh, place(...), picture, ...)` | anything else. `sees=False` is only a shadow, `own=1` shines by itself, `proj=` throws a picture on it |

**Lamps:** one big lamp from the side (its shadows make the depth) and one `dome` that fills. Three at most.
**Camera:** `x, y, z, roll, focus, ap` (how soft the rest is). It moves in every shot: a push, a drift, a dive through a window into the next place.

## 3. What makes it good
- One action on one word: `say.at("coat")`. The pose changes on the first sound of the word, not after it.
- Decide poses with `frame(t)`, or a pose changes while the shutter is open and both show. Let hits and landings start `on(the word)`: the first picture after it.
- Things that are gone fall, fly off or hide behind something. A painted thing that fades away leaves a ghost over whatever is behind it.
- What somebody brings into the picture hangs from their hand from the first moment. Nothing pops up in the air.
- A hat that flies off starts exactly where the painted one sat, just as big, in the same picture in which the head without a hat comes in.
- What the last shot leaves behind opens the next: a red thumb becomes a balloon, a drop of ink becomes a page.
- Something thrown stays where it lands. Something that is held touches the hand.
- Portraits, animals and neighbours watch. Eyes are the cheapest joke: paint them looking left, right and shocked.
- Nothing important below 76 % of the height, that is where the captions are.
- Very bright things near a lamp burn out: give them `tint=(.6, .6, .6)`.

- A crowd: give everybody a little `z` of their own. Two cards at exactly the same depth flicker where they overlap, and in a small picture you will not see it.

## 4. Check it
`audit` draws the video tiny and finds four things: cards that will flicker, places where nothing is painted, poses that change while the shutter is open, and things that snap to another place in the middle of a picture. It takes
about a second for three seconds of video. It cannot judge a drawing: `still` one moment of every shot, then every change of pose, and look at faces, hands, feet and edges.
A finished video of 15 seconds takes about three minutes.
