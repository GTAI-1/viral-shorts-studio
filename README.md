# Viral Shorts Studio

Make animated vertical Shorts on your own computer. Free, without AI video and without credits.

![Six looks: cartoon3d, blocky, ink, ketchup, poster and history, and a place for your own](docs/looks.jpg)

You have the idea. An AI assistant writes it with you, and the studio speaks it, times every word, draws every picture, adds
captions, music and sound effects, and hands you a 1080x1920 video.

## Start here

Tell your AI assistant (Claude Code, Codex, Antigravity or another one that can work on your computer):

> Install https://github.com/GTAI-1/viral-shorts-studio for me.

That's all. It makes the folder, installs everything, and then asks: **What do you want to build?**

- **A Short.** Tell it your idea, or let it suggest three.
- **A new style from channels you like.** Give it one to three names, like @channel. It studies how they are made, tells you which kind of
  animation that is, and mixes them into a new style of your own.
- **A new style from research.** Say what your channel is about. It looks at what people watch, and comes back with three new art styles as
  moving pictures. You pick one.

You say yes to the script and to a small preview, and get the finished video. No code, no commands.

Next time, just ask, in any chat: "Make me a new Short with Viral Shorts Studio." It remembers your channel, your style and your voice.

**You need** a Mac with an Apple chip or a Windows PC, about 3 GB of disk space, and an AI assistant. The studio is free. The assistant
is a separate product and may need a paid plan of its own.

## For the AI assistant that installs this

"Install it" is the person's yes to everything below. All of it is free.

1. Put it in the home folder, not in Desktop, Documents, Downloads or a synced folder:
   `git clone https://github.com/GTAI-1/viral-shorts-studio ~/viral-shorts-studio`
   - Already there? Run `git pull` in it instead.
   - No git (on a Mac, `xcode-select -p` fails)? Download `https://github.com/GTAI-1/viral-shorts-studio/archive/refs/heads/main.zip`,
     unzip it, and rename the folder to `viral-shorts-studio`.
2. Look at what is missing: `bash ~/viral-shorts-studio/install.sh --check`
   (Windows: `powershell -ExecutionPolicy Bypass -File "$HOME\viral-shorts-studio\install.ps1" -Check`).
   Tell the person in one sentence what you are installing and how big it is, up to about 2 GB of downloads, and that you will ask what they want to build when
   it is ready. Mention that it also leaves one small text file for each AI assistant on this computer, so they can ask for a Short in any chat.
3. Run the same command with `--yes` (Windows: `-Yes`) in the background. It can take a while, and carries on where it stopped if you run it again.
4. **READY:** read `docs/START.md` in that folder and go on **in this same chat**: ask "What do you want to build?" Don't tell the person to open a
   folder, start a new chat or type a command. **NOT READY:** run it once more, then say plainly what is missing.

## The looks

| Look | What it is | Speed |
|---|---|---|
| **blocky** | Toy-like block people in a brick world, with real light and shadows, made in Blender | Slow, the most realistic |
| **cartoon3d** | Rounded 3D people, big sets, a flying camera | Fast |
| **ink** | Comic drawings standing at different depths, with a camera moving between them | Fast |
| **ketchup** | People squeezed out of a ketchup bottle, on paper napkins at a diner counter. Everything they want is mustard | Fast |
| **poster** | Painted cut-outs like the opening titles of a 1960s film, on a set with real light, shadows and a flying camera | Fast |
| **history** | Round-headed people without hands, sharp caricatures of the famous ones, a glowing map they stand on, and fat white words that pop in. For true and absurd stories | Fast |

Each look is its own folder in `styles/`, so more can be added without touching the others.

## Voices

**Kokoro** runs on your computer, is free and never runs out. **Google AI Studio** has thirty more voices that can act: angry,
whispering, laughing. They are free too, but only for a few recordings a day (people report about ten), and you need your own key. Say
"I want to add my Google key": a small window opens, shows you where to get the key, and saves it on your computer only. From then on Google reads your script, and when the free
limit is used up, Kokoro takes over by itself. Your script is sent to Google for this, and on the free plan Google may use it
to improve its products. `./vss.sh key --remove` takes the key out again.

## An art style of your own

> Mix @channel-one, @channel-two and @channel-three into a new style. My channel is about grumpy animals.

The assistant measures the pace, camera, colours and lines of each one, and shows them side by side. It takes one thing from each, adds something
none of them has, and draws three proposals. The one you pick becomes your own look, for every video from then on. No channel in mind?
Ask it to do the research.

It learns the craft, not the content: your characters, places and jokes are always your own. If none of the looks can draw what you want, it
tells you. How it works is in `docs/MAKE-YOUR-LOOK.md`.

Reading a channel uses the free program [yt-dlp](https://github.com/yt-dlp/yt-dlp). A few Shorts are downloaded, measured and deleted again.
Check first whether the site's rules and your country's law allow it. You can also use videos you saved or recorded yourself.

## Without an assistant

You can do everything yourself, but step 3 is Python code.

Press the green **Code** button, then **Download ZIP**, unzip it, and run `bash install.sh` (Mac) or
`powershell -ExecutionPolicy Bypass -File install.ps1` (Windows) in the folder. It is safe to run them again.

It shows what is missing, asks once, and installs it: Python, the free Kokoro voice, Whisper for word timing, yt-dlp for reading
channels, ffmpeg and Blender. Everything stays inside this folder, except one small text file for each AI assistant on your
computer, which tells it where the studio is (`./vss.sh connect --remove` takes it away).

**Make a video.** On Windows, type `.\vss` instead of `./vss.sh`.

```bash
./vss.sh new my-first --style ink
```

```bash
./vss.sh draft my-first
```

That gives you a finished example in `videos/my-first/out/`. Now make it yours:

1. Write your story in `script.txt`.
2. `./vss.sh audition my-first` lets you hear three voices, `./vss.sh voice my-first` records it and times every word.
3. Change what happens in `scene.py`.
4. `./vss.sh still my-first 1 2.5 4` shows full-size pictures at those seconds.
5. `./vss.sh draft my-first` makes a small, quick version of the whole video.
6. `./vss.sh render my-first` makes the real one.

## How long does it take?

Measured on an Apple M5, for one second of finished video:

| Look | Draft | Final |
|---|---|---|
| ink | about 3 s | about 10 s |
| ketchup | about 2 s | about 10 s |
| poster | about 2 s | about 8 s |
| history | about 2 s | about 7 s |
| cartoon3d | about 7 s | about 10 s |
| blocky | about 30 s | 3 to 8 minutes |

Blocky is slow because Blender follows light as it bounces around the room, for every picture. On a slower computer, add
`--fast` to `render`: simpler light, many times quicker.

## Good to know

- Tested on a Mac with an Apple chip. The Windows version is written but has not been tried on a real PC yet.
- Characters and brands belong to their owners. Make your own characters.
- Never paste your Google key into a chat. Ask your assistant for the key window and paste it there.
- `THIRD-PARTY.md` lists the parts other people made, each under its own licence.

## License

Viral Shorts Studio is free to use, also for your business. You may not sell it.

**Allowed:** Make as many Shorts as you like. They are yours: post them, earn money with them, make them for clients.
Change the studio for yourself, or share it for free with this license.

**Not allowed:** Selling the studio or a changed version of it. Putting it into a paid app, course, membership or service.
Removing this license or presenting the studio as your own work.

The full terms are in [LICENSE](LICENSE). The code of the blocky 3D look is under the [GPL](styles/blocky/LICENSE). Parts
made by others keep their own licenses, see [THIRD-PARTY.md](THIRD-PARTY.md).

Copyright © 2026 GTAI-1
