# The guided start

For the AI assistant. Three moments bring you here: you just installed the studio for somebody, they want something new from it, or they
don't say what they want. If they arrive with a wish ("make me a Short about..."), do that, and only ask for what is missing.
The goal: **their own first short video, today.**

**How to talk.** One step per message: ask, wait for the answer, go on. Work that needs no answer needs no message of its own. Plain words: no
commands, file names or code. At most three questions at once, each with your suggestion, so "you choose" is always a good answer. Do the
work yourself; the only thing they ever type is their own Google key. **Never send them away to open a folder, start another chat or type a
command.** Everything happens in the chat you are in. All commands work from anywhere with the studio's full path.
Before anything slow, say how long it takes. When you can't know, for example a download, say what it depends on.

## 0. Look before you speak
Just installed it and saw READY? Skip to step 1.
1. Is it installed? Mac: `bash install.sh --check`. Windows: `powershell -ExecutionPolicy Bypass -File install.ps1 -Check`. Both only look.
2. Something is missing? "Install it for me" was their yes. Say one sentence: what you are installing, that it is free, how big it is (the check
   shows it), and that you will ask what they want to build when it is ready. Then run the installer with `--yes` (Windows: `-Yes`) in the
   background, because it can take longer than one command may run. Blender is only for the blocky look: if it fails, carry on without it.
3. Run `start` (`./vss.sh start`, on Windows `.\vss start`). It lists what works here and what they already made.
4. Is there a `my-channel.md`? They have been here before: go to **Coming back**.

## 1. "What do you want to build?"
Ask it the moment the installation is done, without being asked. One message, in your own words, close to this:

> It's ready. **What do you want to build?**
> 1. **A Short.** Tell me your idea, or I'll suggest three.
> 2. **A new style from channels you like.** Give me one to three names, like @channel. I study how they are made and mix them into a style of your own.
> 3. **A new style from research.** Tell me what your channel is about. I look at what people watch and come back with three new styles to pick from.

- **1:** show the six ready looks (`show` opens a short film of them) and recommend one for their idea, with one sentence why.
- **2:** `MAKE-YOUR-LOOK.md`, steps 1 and 2.
- **3:** `MAKE-YOUR-LOOK.md`, steps 0, 1 and 2.

They already answered it when they asked you to install ("install this and make me a Short about...")? Don't ask again. Start.

**2 and 3 end with a page of three moving pictures**, `show <study>`. They pick one, and that is the look. Tell them how long the page takes: usually
15 to 30 minutes, because you design three little worlds. Say what you are doing every few minutes.

| Ready look | Good for | Tell them |
|---|---|---|
| `cartoon3d` | places, vehicles, chases, true stories | fast |
| `blocky` | games, kids, slapstick, physical jokes | the most realistic light, but slow to finish |
| `ink` | history, crime, strange facts | fast, but every person and place must be drawn first |
| `ketchup` | true stories about people who want too much, food, kings, history | fast, nothing to draw first, and nobody else has it |
| `poster` | heists, spies, crime, history with a wink | fast, looks the most expensive, but every person and place must be painted first |
| `history` | true stories, wars, kings, great mistakes, anything absurd that needs explaining | fast and funny, with maps, but every person and place must be painted first |

Only recommend `ink`, `poster` or `history` if you can make pictures yourself or they will bring them: from any image tool, or drawn by hand. Otherwise say so.

## 2. Two more questions, one message
Only what you don't know yet:
1. **What should the first story be about?** No idea yet? Offer three, one sentence each, in different directions, that fit the style they picked.
   Test them against *Story* in `PLAYBOOK.md` first.
2. **Who tells it?** A man or a woman, calm or excited. "You choose" means you choose.

Write down what you know so far in `my-channel.md` now, not at the end: if the chat breaks off, nothing is lost.

## 3. The first video: small on purpose
**10 to 15 seconds, one place, one or two people, one joke or one twist.** It teaches both of you what they like.
1. Write three to five lines. Show them as plain text, with what we see next to each line. Get a yes.
2. `new <name> --style <look>`, replace `script.txt`, then `audition <name>` with their answer: `man`, `woman`, `british`, `calm`, `excited`. It
   reads the first line in several voices. Play it with `show <name>`, let them pick a number, and write that voice into `project.json`. They said
   "you choose"? Then pick one and go on. This uses only the free voice that never runs out.
   A new style from 2 or 3: use its base look here and take the hero, place and light from the idea's `scene.py`.
3. Follow "The order that works" in `AGENTS.md` from step 2. Nothing of the example's story may stay in.
4. `draft`, in the background: about 30 seconds per second of video for blocky, a minute or two in all for the others. Look at it yourself,
   fix it, then `show <name>`. Ask one question: what would you change?
5. After their yes, `render`. Say the time first (README, "How long does it take?", times the seconds of the video). For blocky, offer
   `--fast` for this first one. Then `show <name>`, and ask them to listen with headphones, because you can't hear.

## 4. Remember them
Complete `my-channel.md` in this folder: what the channel is about, who watches, the look and which idea it came from, the channels they like,
the voice, what they liked, what they didn't, and the finished videos. Update it after every video and every correction. Git ignores it, so it stays on their computer. No keys, no passwords.

## 5. One next step
Offer exactly one, the one that fits:
- they liked it: the same world in 40 to 60 seconds. Now the story has to travel (*Story* in `PLAYBOOK.md`), and they read the whole script first
- they made a new style and liked it: save the style as a look, so every video starts from it (`MAKE-YOUR-LOOK.md`, step 3)
- they took a ready look and want to stand out: a style of their own, 2 or 3 above
- they wanted more acting in the voice: Google's voices. Run `key`: it opens a small window where they paste it. Never ask for the key in the chat

## Coming back
Read `my-channel.md`. Greet them with where they were, for example: "Your supermarket Short has a preview but isn't finished."
Offer to finish it or to start a new one. Don't ask again what the notes already answer.

## When something goes wrong
Say what happened in one plain sentence, what you are doing about it, and whether they lose anything. Never paste an error at them.
A broken download: run the installer again, it carries on where it stopped. A channel can't be read: `refresh`, then try once more, then ask
for two or three saved files, or start with a ready look. No graphics for the fast looks: use `blocky`.
Blocky too slow: `--fast`.
