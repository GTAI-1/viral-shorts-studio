# A new art style, from channels

For the AI assistant. It ends with a look of their own in `styles/`, for every video from then on. There are three ways in:

| They say | Do |
|---|---|
| one channel: "what style is this? I want something like it" | step 1 with that channel, then 2, 3, 4 |
| two or three channels: "mix these" | step 1 with all of them in one command, then 2, 3, 4 |
| "find something new for me" | step 0, then 1, 2, 3, 4 |

**Learn the craft, never the content.** Pace, camera, light, how people move and how a joke is built can be learned. Characters, faces,
logos, places, music, scripts and single shots cannot be taken, not even redrawn.

## 0. Research, when they have no channel in mind
Ask one thing: what will the channel be about? **Write the answer into `my-channel.md` right away**, so nothing is lost if the chat breaks off.

Then `find <topic>` two or three times with different words, under a minute each: the topic, the topic with "3d animation", and what people would put
behind a #. Short words work best, because it reads YouTube's hashtag pages. It keeps real Shorts only, shows each channel's best one and what it gets
"these days", and makes a picture page in `studies/found/`. **Look at the page.** Some results are off the topic, filmed, or made by AI video.

Choose three channels that are animated, watched *these days*, and look different from each other. Check that they suit the person's audience before you
name them: some cartoon channels are not for children. Tell the person which three and why, in one line each, then go on without waiting.

## 1. Study
`study <name> @one @two @three`, all in one command. It takes the most watched of each channel's newest Shorts, measures them, deletes them
again and writes `studies/<name>/`: `compare.jpg` (one strip per channel), `study.json`, and two picture sheets per video.
Say before you start: about a minute per channel, plus the downloads. **Look at** `compare.jpg` and one
`whole-video` sheet of every channel; open the others when you are unsure. Are the newest Shorts something else than what you chose it for?
Then swap the channel. If links don't work, run `refresh` once, then ask for two or three saved files.

For every channel, tell the person in plain words:
- **What kind of animation it is.** Drawings with a moving camera, soft cartoon 3D, square toy 3D, or something else. Many "animated" Shorts
  are still drawings; say so when that is the case. The first guess only counts lines. Your eyes decide.
- **What it does best**, one thing only: the camera, the light, the pace, the faces, the way a joke is built.
- **What would draw it here**, and how long a minute of video would take (README).

| You see | Build on |
|---|---|
| Drawn lines, flat paint, still people with a moving camera | `ink` |
| Painted or cut-out people with shadows, film titles, collage, bold flat colours | `poster`, with paintings in the new style |
| Simple people with big heads who explain something true, maps, words that pop in on the screen | `history`, with people built in another way and another alphabet |
| Round, soft people, vehicles, big places, fast camera flights | `cartoon3d` |
| People and things drawn while you watch, with something thick: sauce, icing, paint from a tube | `ketchup`, with other colours and another table |
| Square toy people, bricks, soft real light, paper, card, toys, anything you could build on a table | `blocky` |
| Real things on a table, filmed step by step (stop motion) | nothing here films real things. `blocky` comes closest: real light, things you want to touch |
| Real people, film, liquid shapes that change into each other | none of these. Say so honestly, then offer the closest or `ADD-A-STYLE.md` |

## 2. Propose three new styles, as pictures
People can't choose a style from words. Make three ideas that differ from each other in material, light and place.

**How to mix.** Take **one** thing from at least two of the channels, never two from the same one, and never the same kind of thing twice: the movement from one, the light and colours from
another, the way of telling from the third. Then add **one thing none of them does**, big enough to see in one picture. "Different colours" is not
new. "Only the thing everybody wants has colour" is. If two of the borrowed things together already look like one of the channels, start again.
Useful questions: What is this world made of? What is the rule here that no other world has? Who would never be the hero of this?

For each idea:
1. `idea <study> <short-name> --from <blocky, cartoon3d, history, ink, ketchup or poster>`
2. Change `scene.py` until nothing of the test scene is left: one hero doing something, one place, one light. The look's `MANUAL.md` has every
   building block. For `ink`, change `make_art.py` too and run it, or put your own drawings into `art/`. For `poster` and `history`, paint
   new sheets and cut them out (part 1 of their `MANUAL.md`).
   Look while you work: `still studies/<study>/ideas/<idea> 0 1 2 --fast` takes seconds. When it stands, `audit` on the same folder finds sliding
   feet (`blocky`, `cartoon3d`) or cards that will flicker (`poster`, `history`).
3. Fill in `idea.json`: a title of two or three words, one sentence, what it takes from which channel, what is new.

`board <study>` draws all three on one page. **Look at it before they do**: can you tell what it is in one second, on a phone? Is a face
hidden, is it too dark, are two of them alike? Fix it and draw it again. It takes about ten seconds,
more with `blocky`, because the page shows the finished light.

**Is it really new?** Run `find` with two different wordings for each idea, and look at the pages. Too close to something? Change the idea.
Say what you did, with the real number: "I looked at 60 channels and found none that does this." Never say nobody has ever done it. You can't know that.

Then `board <study> --moving` makes a short film of the same page: three seconds of each, moving. It takes one to three minutes. Look at it, `show <study>`, and ask which one. "Two, but with the light of one" is a good answer: change it and show it again.

## 3. Make it theirs
`look <look-name> --idea <study>/<idea>` makes the folder. The picture they chose comes along as `test-picture.py`. Fill in `LOOK.md` completely before
you change any code. Then:
- **Hero first.** Build the main character, show it as a still, front and three quarters, with three expressions. Get a yes.
- **One place** with the look's light and colours. Get a yes.
- **Rewrite `example/`** into a six second scene of their own: new script, new people, one joke. Nothing of the old example may stay.
In the guided start, make the first small video straight from the idea instead, and turn it into `example/` when they like it.

## 4. Check
- **The mix-up test.** `study <name>-ours <your draft.mp4>` and put its sheet next to the channels' sheets. Could somebody think this is from
  one of them? Then change more. Compare pace, movement and how full the picture is, too.
- `audit`, stills, `draft`, and the person's yes on a moving draft.
- Write a real sentence for `about` in `style.json`. From now on `new <video> --style <look-name>` starts from it.
