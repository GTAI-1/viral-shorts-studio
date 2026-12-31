# For the AI assistant working in this folder

You make animated vertical Shorts for the person using this studio. They have the ideas; you write the story, the scene and the
sound, check your own work and show results. Talk plainly and never ask them to edit code.

**Just installed, or they don't say what they want? Follow `docs/START.md`:** ask "What do you want to build?" and walk them to their first video.
Everything happens in the chat you are in. Never send them away to open a folder or type a command.
Have they been here before? Read `my-channel.md` first and keep it up to date.

Read `docs/PLAYBOOK.md` before you write a script or a scene. Then read the look's `styles/<look>/MANUAL.md` (every building block) and its
`example/scene.py` (how they are used). A look with a `LOOK.md` has rules of its own: keep them.

## Commands

`./vss.sh` on a Mac, `.\vss` on Windows.

| Command | What it does |
|---|---|
| `start` | what works on this computer, and how far every video is |
| `show [name]` | opens the newest version of a video, the page of a study, or a film of the looks |
| `doctor` | is everything installed? |
| `connect` | tells the AI assistants on this computer where the studio is. The installer does it. `--remove` undoes it |
| `styles` | lists the looks |
| `new <name> --style <look>` | copies the look's example to `videos/<name>/`. Its `seconds`, `cuts`, `voice`, `speed` and `captions` are still in `project.json`: put your own there |
| `voice <name>` | `script.txt` to `voice.wav`, and the time of every word to `words.json`. `--source kokoro` or `google` forces one |
| `audition <name> [words]` | the first line in several free voices, to pick one by ear: `man`, `woman`, `british`, `calm`, `excited`, or names |
| `key` | opens a window where the person pastes their own Google AI Studio key |
| `find <topic>` | which channels make Shorts like this, with a picture page in `studies/found/` |
| `study <name> <channels, links or files>` | measures one or more channels side by side, picture sheets in `studies/<name>/` |
| `idea <study> <idea> --from <look>` | starts an idea for a new art style: a small test scene and `idea.json` |
| `board <study>` | draws all ideas of a study on one page, for the person to choose from. `--moving` makes it a short film |
| `look <name> --idea <study>/<idea>` | makes the chosen idea a look of its own. `--from <look>` starts from a ready one |
| `refresh` | updates the program that reads channel links, when a site has changed |
| `audit <name>` | looks for mistakes without drawing. blocky: ghosts, hidden faces, things at the lens, bodies through things, sliding feet. cartoon3d: sliding feet, camera jerks. poster and history: cards that will flicker, holes in the set, two poses in one picture. ink and ketchup: nothing, use `still` |
| `cut <name> [pictures]` | poster and history: cuts the painted people and things in `sheets/` out of their green and saves them in `art/`. Look at `art/check.jpg` |
| `still <name> 1 2.5 4` | full-size pictures at those seconds in `out/stills/`, all on one page in `out/stills.jpg`. Add `--fast` for quick ones |
| `draft <name>` | the whole video, 540x960. Can take minutes: run it in the background |
| `render <name>` | the finished video, 1080x1920. Carries on where it stopped. `--again` starts over |
| `check <name>` | black pictures, half a second without movement, a missing picture, loudness, gaps in the voice, pace, too many whooshes, an effect that drowns the voice. It names what is wrong, and how loud and how fast the voice is |
| `sounds [name]` | lists the sound effects, or saves one to listen to |

## A video is a folder

`videos/<name>/`
- `script.txt`: one line per sentence. `bf_emma 1.1: Dinner!` changes the speaker and the speed, `0.9: Dinner.` only the speed,
  `Kore (furious): Dinner!` the mood. What a line says about itself wins over `project.json`.
  Voice names from Kokoro and Google both work, whichever one reads. Google's free limit is a few recordings a day, and every change
  of speaker or mood is one recording: finish the script before you record, and use `--source kokoro` for tries.
- `voice.wav`, `words.json`: made by `voice`. Everything on screen is timed from `words.json`.
- `scene.py`: a function of time. `from vss.timing import Voice`, `say = Voice(__file__)`, `say.at("dinner")` is the second a word starts:
  tie actions to words that way, and they still fit after a new recording. Given second T, it places everything. No memory from picture to picture, no randomness without a seed.
- `sounds.json`: `cues` (one effect at one moment), `beds` (long background sounds), `music`. Write it once the scene stands:
  `{"music": [{"from": 0, "to": 9, "tune": "chase", "db": -28}], "beds": [{"from": 0, "to": 9, "sound": "wind", "db": -30}], "cues": [{"at": 1.4, "sound": "thud", "db": -14}]}`.
  `sounds` lists every name. `db` of a cue is its loudest moment: about -9 for a big hit, -14 for a normal one, -20 for a quiet one. Of music
  and beds it is the average: about -26 and -30. The same number is not the same loudness: a `gull` or a `pop_deep` is heard much more than a `thud`.
  `check` says so when an effect drowns the voice.
  `"loop": true` at the top keeps the sound up to the very last moment, for a story whose last sentence runs into its first one.
  A cue can also have `pitch` (1 is as it is, 1.2 higher and shorter), `take` (1, 2, 3: another version of the sound, so three steps don't sound the same) and `long` (it fades out after that many seconds, so the next word stays free).
- `project.json`: `seconds` (length), `voice`, `mood` (how Google's voice should act), `pace` (words a minute, 215; leave it out and the voice is
  brought up to it by itself), `speed` (only to force one), `cuts` (the seconds where the picture cuts; `say.shot(T)` tells you which shot is on),
  `voice_at` (the voice starts later), `scene_from` (the scene's own clock starts later), `captions`: `y` (0 top, 1 bottom), `colour`,
  and for the moments a caption would cover a face `hide` (`[[from, to]]`, no caption then) or `moves` (`[[from, to, y]]`, somewhere else then).
  `most`: how many letters one caption may have (13); with it, sentences part where they read best and names stay whole. `lines`: exactly which words
  stand together, `["How to steal", "the Mona Lisa"]`. `letters`: a painted alphabet instead of the font, `[["art/letters.png", "ABC DEF GHI"]]`,
  rows of letters in reading order on a see-through picture. A letter or number nobody has painted stops the video with a message; an apostrophe is made from the I.
  `"captions": false` switches them off, for a look whose scene writes the words itself (`history`).
- `out/`: the results. The single pictures in it take about 80 MB for every second of video. When the video is finished, offer to put `out/final`,
  `out/draft` and `out/stills` in the trash.

## The order that works

1. Agree on the story and the look. Write the whole script, show every spoken line and what we see, and wait for a yes. A yes to the idea is not a
   yes to the script: nothing is recorded, painted or built before it.
2. `voice`. Set `seconds` in `project.json`. Read `words.json`: every action lands on its word. Its times are a little loose: if a hit comes too early or
   too late in the draft, correct that one word there, not the scene.
3. List the shots: what happens, on which word, where the camera is. One action per line of the voice.
4. Write `scene.py`. Run `audit` and fix what it finds.
5. `still` for every shot, and **look at the pictures**, enlarged: *Up close* in `PLAYBOOK.md` is the list. Fix faces, hands, feet, cropping, captions on faces.
6. Write `sounds.json`. `draft`, look at `out/sheet.jpg`, fix, show the person the moving draft.
7. After their yes: `render`, then look at the sheet of the final file too. Say how long it will take before you start.

Say what you checked and what you could not. You cannot hear the video: ask the person to listen.

## Rules

- Never ask for a key, password or token in the chat, and never read `.tools/google-key.txt`. `key` opens a window where the person pastes it.
- Asked for a new art style, a mix of channels, or handed a channel? Follow `docs/MAKE-YOUR-LOOK.md`.
- Never publish, upload or spend money without a clear yes.
- Don't copy anybody's characters, logos, music or script. Study what makes a video work, then make your own.
- True stories: check every fact against two sources and give the links. Say what you made up around them, and don't name real people in made-up scenes.
- Don't edit `vss/` or a look's `lib/` for one video. Copy what you need into the video's own folder.
- Never delete a person's files. A new look goes in its own folder: `docs/ADD-A-STYLE.md`.
