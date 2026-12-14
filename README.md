# demo-video

A Claude Code plugin that makes a short **narrated demo video** of a web app feature, from real screens
of your test or staging environment.

![Sample: find posts by tag in Conduit](samples/conduit-tags/conduit-tags.gif)

**Sample video with sound (56 s):**

https://github.com/user-attachments/assets/28d6a7b8-5419-46a5-be24-be9565636bee

Download: [samples/conduit-tags/conduit-tags.mp4](samples/conduit-tags/conduit-tags.mp4). It shows tag filtering in [Conduit](https://demo.realworld.show), the RealWorld demo app (MIT).
It was made with this plugin from one prompt and a few answers. Its [`tour.json`](samples/conduit-tags/tour.json)
is a full example.

You say "make a demo video of the new export button on staging". Claude asks you questions until it
understands the audience, the message and the length, finds out who asked for the feature and why, sends you
a storyboard of real screenshots with voice samples, and after one "approve" makes the whole video on its own:

- real screenshots framed as a browser window with the page URL, eased zooms, rings on what each line names
- real cursor clips of the actions, re-timed so new viewers can follow
- an optional animated story intro: characters, speech bubbles, the spreadsheet where the knowledge used to live
- chapter pills, tags ("Simulated failure"), stickers and drawn shapes with animations
- one or more AI voices (Deepgram), a music bed ducked under every line, a chime and sound cues
- captions (`.srt`), a 1080p master and a share copy small enough for chat apps
- optionally a **presenter kit**: what to say before and after the video, and the questions people will ask

It never saves anything on production and never sends messages for you.

## Install

In Claude Code:

```
/plugin install demo-video --marketplace benluiux/demo-video
```

On older Claude Code versions, use two steps:

```
/plugin marketplace add benluiux/demo-video
/plugin install demo-video@demo-video
```

Then on your computer (skip what you have):

1. **ffmpeg, uv and jq:** `brew install ffmpeg uv jq` (macOS) or your package manager.
2. **A browser tool** Claude can drive, signed in to your test environment. Claude in Chrome works well: it
   takes screenshots and records the clips.
3. **A Deepgram API key** of your own (deepgram.com, there is a free tier). Add it to your shell profile and
   open a new terminal:

   ```
   export DEEPGRAM_API_KEY="<your key>"
   ```

4. Optional: where videos go (default `~/demo-videos/`): `export DEMO_VIDEO_DIR="$HOME/Videos/demo-videos"`

## Use

Ask Claude Code, for example:

```
make a demo video of the bulk edit feature on staging, 2 minutes, for the all-hands
```

What happens:

1. **Questions** in rounds: audience, where it plays, the one message, who asked for it, length,
   environment, must-show moments, style, test data, voices (you pick by ear), ending.
2. **A storyboard**: the true origin story, a scene table with real screenshots, voice samples, and the
   exact test data it will create. You correct it until it's right, then approve once.
3. **The video**, made without more questions: capture, voices (each line transcribed back to check it),
   build, frame-by-frame QA. You get the master, the share copy, captions, the final script and production notes.
4. **Your notes** on the cut: it changes only what you ask, and keeps the lesson in `~/demo-videos/learnings.md`
   for your next video.

## Good to know

- **Your product notes:** the first time you film an app, Claude fills `~/demo-videos/products/<app>.md` (URLs,
  sign-in, slow pages, data traps). The next video starts from it.
- **Test data:** anything it creates is listed in the storyboard first. Some records can't be deleted, so it
  uses clearly test names, and as few as possible.
- **Failures on screen** are simulated only in Claude's own browser tab, and tagged as simulated.
- **Cost:** Deepgram charges per character spoken and per minute transcribed; a 3-minute video is a few
  hundred words.
- **Time:** a 1-minute video takes about an hour, mostly without you; a 3-minute video with a story intro
  takes a few hours over several feedback rounds.
- Works best on macOS (fonts and emoji). On Linux, set `FONT`/`FONT_BOLD` if needed.

## Layout

```
.claude-plugin/marketplace.json
plugins/demo-video/
  .claude-plugin/plugin.json
  skills/demo-video/
    SKILL.md                      the director's instructions
    phases/01..05                 intake → capture → voice → build → QA and delivery
    references/                   storytelling, learnings, tour.json docs, voice, toolchain, presenter kit
    references/scripts/           build_tour.py (Pillow + ffmpeg), music, pairs, mask, Deepgram voice scripts
samples/conduit-tags/             a sample video, its GIF, captions, tour.json and script
```

## License

MIT
