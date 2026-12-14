# The stills tour

A narrated video built from real stills of the feature on a test or staging environment. Each still is framed
as an app window with the page's URL in its title bar, with a slow eased zoom towards what the line talks
about and a ring that fades in around it. Scenes join with crossfades or before/after wipes. Recorded clips,
title cards, list and stats cards and drawn "story" scenes (people, speech bubbles, cards, stamps) go in the
same timeline. Stickers and pills go on top of any scene. The audio is the narration, small sound effects
and a music bed ducked under the narration. The output is a master, a share copy and captions. One script
does it all: `scripts/stills/build_tour.py` (Python with Pillow, and ffmpeg).

## Steps

1. **Shot list.** One row per scene: the page (URL), the one thing the line says about it, and the box of
   that thing. Read the product's own labels; the narration uses them.
2. **Capture** the stills (below) as `stills/NN-name.jpg`, and note each still's URL.
3. **Before/after** (optional): the same screens from an environment or build with the old screen, as
   `before/BNN-name.jpg`.
4. **Script.** `script/lines.json`, one key per line: `{"S01": "Now every order list…"}`. Each line names
   only what its still shows.
5. **Voice.** `bash scripts/voice/tts.sh voice/<key>.mp3 "<line>"`, then `bash scripts/voice/stt.sh
   voice/<key>.mp3` and compare (`voice-deepgram.md`).
6. **Build.** Write `tour.json` (copy `scripts/stills/tour.example.json`), then
   `uv run --with pillow python scripts/stills/build_tour.py tour.json`.
7. **Check** (below), fix, rebuild.

## Capturing with Claude in Chrome

Use the person's own Chrome, already signed in to the environment. Never type a password. On a test or
staging environment you may create only the test data the approval listed; never save or change anything
in production.

- **Size.** Every still must be the same size; the build stops if one is not. Take all stills in one
  session without resizing the window, and set `still_size` in `tour.json` to that size (the screenshot
  result prints it, for example 1568×678).
- **One shot.** One `browser_batch`: navigate, wait until the page has loaded (check for a known element
  with `find`, or wait), click the tab or row, scroll the detail into view, hover the bottom-right corner
  (it parks the cursor where the build paints it out), screenshot with `save_to_disk`. Copy the saved file
  to `stills/NN-name.jpg` straight away, before the next shot.
- **The URL.** Note the tab's URL (the Tab Context line after the batch) and put it in the scene's `url`.
  The build shows it in the window's title bar.
- **Look at every still** before moving on: a toast, an open menu, a spinner, an error banner, a feedback
  button over the detail, or a browser dialog means a re-shoot or a `paint` box in `tour.json`.
- **Masking** is optional for an internal video. Use `scripts/stills/mask.js` only when the person asks to
  hide something (an email, a person's name): fill its `NAMES`, keep the filled copy in the demo dir, and
  inject it with the browser's JavaScript tool after each navigation.

## Recording a clip (an action with a real cursor)

- `gif_creator` `start_recording`, then one batch of actions: 3–6 `hover` steps along the cursor's path,
  the `left_click`, `type` in words so typing shows, a `screenshot` after each screen change (during a save,
  2–3 quick screenshots catch the progress). Then `stop_recording` and `export` with `showActionLabels`,
  `showClickIndicators`, `showProgressBar` and `showWatermark` all false.
- The export lands in `~/Downloads`; move it to `clips/` and unpack:
  `ffmpeg -i clips/clip-S03.gif -vsync 0 -vf "crop=W:H:0:0" clips/S03/f%02d.png` (W×H = `still_size`).
- Tile the frames (`ffmpeg -i clips/S03/f%02d.png -vf "scale=300:-1,tile=6x4" t.jpg`), look, and list
  frames to `drop` (spinners, a blank page).
- Recordings capture at the page's screenshot size: check it matches `still_size`, crop if not.

## Before/after

- The "after" is the new screen on the test or staging environment. The "before" is the same screen where
  the old version still runs: production before the release, or the previous preview build. Capturing it
  in production is fine as long as you only open pages; nothing is typed or saved.
- Only pair screens whose data is comparable (same record, a similar number of rows). Check with a contact
  sheet: `uv run --with pillow python scripts/stills/pairs.py before stills sheet.jpg B01-x:01-x …`.

## tour.json reference

Paths are relative to `tour.json`. Positions of overlays and story elements are in output pixels
(1920×1080, origin top left). Boxes on stills (`ring`, `focus`, `paint`, `hide_below`) are in still pixels.
Any key that starts with `_` is a comment and is ignored. Any other unknown key, wrong type or missing
value stops the build with the scene index and the key, for example
`tour.json: scenes[3].overlays[1]: unknown anim 'spin' (one of …)`.

### Top-level keys

| Key | Default | Meaning |
| --- | --- | --- |
| `name` | `"tour"` | Output names: `<out>/<name>.mp4`, `<name>-share.mp4`, `<name>.srt` |
| `out` | `"render"` | Output folder; work files go in `<out>/work` |
| `stills` | `"stills"` | Folder of the stills (`.jpg`, `.jpeg` or `.png`; give the name without the extension) |
| `before_stills` | `"before"` | Folder of the "before" stills |
| `voice` | `"voice"` | Folder of the narration files, `<key>.mp3` |
| `lines` | `"script/lines.json"` | The text of each line, by key; used for the captions |
| `still_size` | `[1512, 753]` | Size every still and clip frame was captured at |
| `window_label` | `""` | Title-bar text for a scene without `url` |
| `theme` | see below | Colours |
| `accent`, `bg` | | Older names for `theme.accent` and `[theme.bg_top, theme.bg_bottom]` |
| `music` | none | A music file; without it `music.py` writes a quiet chord bed |
| `music_rel_lu` | `-13` | Music loudness relative to the narration, before ducking |
| `target_lufs` | `-14.5` | Loudness of the final mix |
| `wipe` | `0.9` | Length of the before/after wipe, in seconds |
| `share_max_mb` | `28` | The build warns when the share copy is larger |
| `clip_timing` | `[0.12, 0.5, 0.9, 1.5]` | Clip frame times: cursor-only frame, changed frame, last frame, and the change threshold (mean grey-level difference) |
| `corner_patch` | `true` | Paints the bottom-right 20×16 px of each still, where a parked cursor can show |
| `pop_db`, `chime_db`, `scratch_db` | `-9`, `-6`, `-4` | Sound effect levels |
| `before_label`, `after_label` | `"Before"`, `"After"` | Text of the before/after pills |
| `scenes` | required | The scenes, in order |

```json
{"name": "saved-filters", "still_size": [1568, 678], "window_label": "app.staging.example.com",
 "music_rel_lu": -15, "scenes": [ … ]}
```

### theme

Every colour is `[r, g, b]`. Story elements also accept a theme colour by name (`"color": "accent"`).

| Key | Default | Used for |
| --- | --- | --- |
| `bg_top`, `bg_bottom` | `[34, 36, 42]`, `[18, 19, 23]` | Background gradient |
| `fg`, `muted` | white, `[176, 180, 190]` | Text on the background, subtitles |
| `accent` | `[79, 110, 247]` | Pills, underlines, the After pill, default avatar shirt |
| `ring` | `accent` | Ring outline |
| `ring_dim` | `78` | How much a ring darkens the rest of the still (0–255) |
| `dark` | `[24, 25, 30]` | Dark pills and dark speech bubbles |
| `card`, `ink`, `card_muted` | light grey, near black, grey | Story cards and their text |
| `window_bar`, `window_text` | light grey, grey | The window's title bar |
| `good`, `bad`, `warn` | green, red, yellow | Check, cross and alert badges, stamps, card notes |
| `skin`, `hair` | | Default avatar colours |
| `confetti` | accent, teal, yellow, pink, white | Colours of `confetti2` pieces |

```json
"theme": {"accent": [230, 90, 60], "bg_top": [20, 30, 50], "bg_bottom": [8, 12, 24], "ring": [255, 200, 0]}
```

### Keys every scene accepts

| Key | Meaning |
| --- | --- |
| `key` | One narration line: `voice/<key>.mp3` and `lines[key]` |
| `voices` | Several lines in turn: `["I1", "I2"]` or `[{"key": "I1", "gap": 0.4}, {"key": "I2"}]`; `gap` is the pause after that line (default 0.45 s). Use it for a narrator and a second voice |
| `dur` | Fixed length in seconds. Without it the scene lasts its lines plus a 0.45 s lead and a 0.75 s tail |
| `hold` | Extra seconds after the last line |
| `trans`, `xf` | Transition into this scene (`fade`, or any ffmpeg `xfade` name such as `wipeleft`, `slideup`) and its length (default 0.4 s). A longer transition starts the line later by the difference |
| `url` | Title-bar text for a still, before/after or clip scene |
| `paint` | Boxes on the still to paint over: `[[x0, y0, x1, y1]]`, or `[x0, y0, x1, y1, sx, sy]` to sample the colour at (sx, sy); by default the colour 15 px left of the box's middle |
| `overlays` | Stickers and pills on top of the scene (below) |
| `chime` | A soft two-note chime, seconds into the scene |
| `scratch` | A record scratch: seconds into the scene, `"end"` (0.25 s after the scene's last line) or a line key (0.25 s after that line) |
| `music_start` | `true` on the scene where the music starts; scenes before it have voices only |

```json
{"still": "01-filters", "voices": [{"key": "S01", "gap": 0.3}, {"key": "S01b"}], "hold": 0.5,
 "trans": "slideleft", "xf": 0.6, "chime": 0.2, "music_start": true}
```

### Scene types

Each scene has exactly one of these keys.

**`card`**: a title card, `[title]` or `[title, subtitle]`, with an optional `icon` (an emoji or a drawn
shape) above it. It zooms in very slightly.

```json
{"card": ["Saved filters", "Set them once"], "icon": "🔖", "dur": 3.0}
```

**`still`**: a framed still with an eased zoom and an optional ring.

| Key | Meaning |
| --- | --- |
| `still` | Name of the still in `stills` (no extension) |
| `dir` | Another folder for this one still |
| `z` | Zoom `[from, to]`, eased; default `[1.0, 1.15]`. `[1.12, 1.0]` zooms out for a closing shot |
| `ring` | `[x0, y0, x1, y1]` in still pixels: dims the rest and outlines the box, fading in at 0.9 s |
| `focus` | `[x, y]` zoom centre; default the ring's centre, else the still's centre |
| `hide_below` | A y in still pixels: the build warns if rows below it come into view |

```json
{"still": "01-filters", "key": "S01", "url": "https://app.staging.example.com/orders",
 "z": [1.0, 1.15], "ring": [116, 212, 1256, 260], "hide_below": 600}
```

**`before`** and **`after`**: a pair. The before still (from `before_stills`) eases out to the full window
(`z` default `[1.04, 1.0]`) and holds; the after scene wipes in from the left over `wipe` seconds and takes
the still keys (`z`, `ring`, `focus`, `hide_below`, `dir`). "Before"/"After" pills label them. An `after`
must follow a `before`.

```json
{"before": "B03-orders", "key": "B03", "url": "https://app.example.com/orders"},
{"after": "03-orders", "key": "S03", "url": "https://app.staging.example.com/orders", "ring": [116, 212, 1256, 260]}
```

**`clip`**: recorded frames in the same window: a folder of `f01.png`, `f02.png` …. Frames where only the
cursor moved last `clip_timing[0]`, frames where the screen changed `clip_timing[1]`, the last frame
`clip_timing[2]`, and it holds until the line ends. `drop` removes frames by number (1-based); `end` adds a
still as the last frame. No zoom or ring.

```json
{"clip": "clips/S02", "key": "S02", "url": "https://app.staging.example.com/orders", "drop": [9, 10],
 "end": "stills/02-saved.jpg"}
```

**`list`**: a title, then lines that appear one at a time with a pop. A line is `"text"` or
`[icon, "text"]`; `bullet` is the icon for plain lines. `list_at` is when the first line shows (default
1.0 s), `gap` the time between lines (default 1.6 s). Optional `icon` above the title.

```json
{"list": [[":check", "Saved per person"], "Shared with one click"], "bullet": ":circ:0",
 "title": "What you get", "key": "S04", "list_at": 1.2, "gap": 1.4}
```

**`stats`**: a title and a row of numbers that count up from zero. Each item is `[value, label]`; the digits
in the value count up and the rest stays (`"3 s"`). `count_at` (default 0.6 s) and `count` (default 1.4 s)
set when the count starts and how long it takes. Optional `icon`.

```json
{"stats": [["120", "orders"], ["0", "errors"], ["3 s", "per save"]], "title": "In numbers", "key": "S06"}
```

**`story`**: a drawn scene from a list of elements, timed to the scene's own lines. See below.

### Moments

A moment in a scene is given in one of two ways:

- seconds into the scene: `"at": 1.5`
- a line of the scene: `"at_line": "I2"`, plus `"at_offset": 0.3` seconds, counted from the line's start,
  or from its end with `"at_end": true`

The same pattern works for every moment key: `at`, `until`, `move_at`, `shake_at`, `frown_at`, `note_at`
(story elements), `freeze_at` (story scenes) and `at` (overlays). The line must be one of the scene's own
`key`/`voices`.

```json
{"type": "bubble", "text": "Not again…", "at_line": "I2", "at_offset": 0.2, "until_line": "I3", "until_end": true}
```

### Story scenes

```json
{"story": [ elements ], "voices": [{"key": "I1", "gap": 0.4}, {"key": "I2"}],
 "freeze_at_line": "I2", "freeze_at_end": true, "freeze_at_offset": 0.25, "freeze_dim": 120, "scratch": "I2"}
```

Elements draw in list order, later ones on top. `freeze_at` stops the picture at that moment and dims it
(`freeze_dim`, 0–255, default 120); elements whose `at` is at or after the freeze still play, over the dim.

Keys every element accepts:

| Key | Meaning |
| --- | --- |
| `type` | `avatar`, `bubble`, `text`, `title`, `card`, `chip`, `stamp`, `sticker` or `dim` |
| `x`, `y` | Position (default the screen centre). For most types this is the element's centre; for `avatar` the face centre; for `text` the line's left, centre or right edge by `align` |
| `at`, `until` | When it appears (default 0) and when it starts to leave (default never) |
| `fade` | Length of the entry and the exit, default 0.35 s |
| `enter` | `fade` (default), `slide` (from an offset `from: [dx, dy]`, default `[0, 40]`), `pop` (scales up with an overshoot; default for `sticker`), `stamp` (drops from big; default for `stamp`), `none` |
| `rot` | Turn in degrees, anticlockwise (default −8 for `stamp`) |
| `bob` | Gentle up-and-down float, in pixels |
| `move_to`, `move_at`, `move_for`, `scale_to` | Glide to `[x, y]` at a moment over `move_for` seconds (default 0.6), scaling to `scale_to` (default 1) |
| `shake_at` | A short sideways shake at a moment |

Element types:

| Type | Own keys | Example |
| --- | --- | --- |
| `avatar` | `scale` (1 = about 320 px tall), `name` (a dark name tag below), `shirt`, `hair`, `skin`, `stress` (0–1, a constant frown), `frown_at` + `frown_for` (the smile turns into a frown over that many seconds, default 3; a sweat drop past halfway), `blink` (default true) | `{"type": "avatar", "x": 430, "y": 430, "scale": 1.25, "name": "Dana  ·  Support", "frown_at_line": "I3"}` |
| `bubble` | `text`, `dark` (dark fill), `tail` (`left`, `right`, `none`), `size` (font, default 34) | `{"type": "bubble", "text": "Which ones?", "x": 560, "y": 170, "tail": "left"}` |
| `text` | `text` (`\n` for more lines), `size` (default 40), `bold`, `color`, `align` (`left`, `center`, `right`) | `{"type": "text", "text": "Three tools,\none answer", "size": 44, "bold": true, "color": "accent", "x": 1250, "y": 150}` |
| `title` | `text`, `sub` (a smaller line in a light accent), `size` (default 72), `sub_size` (default 40), `color`, `dim` (full-screen dim under it, 0–255, default 170) | `{"type": "title", "text": "There has to be a better way.", "sub": "Here it is", "at_line": "I3", "at_end": true}` |
| `card` | `title`, `subtitle`, `icon`, `rows` (`"text"` or `[label, value]`; they rise in one by one, `row_gap` seconds apart, default 0.35), `note` (bold line at the bottom), `note_color` (default `bad`), `note_at` (default with the card), `w` (width, default 760) | `{"type": "card", "x": 1250, "y": 430, "title": "Orders", "rows": [["Status", "Open"], ["Region", "EU"]], "note": "No field for this", "note_at_line": "I2"}` |
| `chip` | `text`, `icon`, `style` (`accent`, `dark`, `dashed`: a dashed outline, for something with nowhere to live), `size` (default 30) | `{"type": "chip", "text": "Needs follow-up", "style": "dashed", "x": 1250, "y": 820, "enter": "slide", "from": [0, 80], "bob": 6}` |
| `stamp` | `text`, `color` (default `bad`), `size` (default 56) | `{"type": "stamp", "text": "NO WAY TO TELL", "x": 1250, "y": 430, "at_line": "I3"}` |
| `sticker` | `emoji` (an emoji or a drawn shape), `size` (default 120) | `{"type": "sticker", "emoji": "☕", "size": 90, "x": 700, "y": 700, "at": 0.8}` |
| `dim` | `alpha` (0–255, default 160): a full-screen dark layer | `{"type": "dim", "alpha": 120, "at_line": "I3"}` |

### Overlays

Overlays are fixed to the screen (drawn after the zoom) and start at a moment of their scene: `at`,
`at_line`, or on a clip scene `at_frame` (1-based frame number, negative counts from the end; `at` is then
added). Each overlay has exactly one of these keys:

| Key | Meaning | Example |
| --- | --- | --- |
| `chapter` | A pill at the top left, optional `icon` | `{"chapter": "Save a filter", "icon": "🔖"}` |
| `strip` | A dark pill at the bottom centre | `{"strip": "Attempts 3  ·  Broken 0", "at": 0.3}` |
| `tag` | A dark pill at the top right | `{"tag": "Simulated failure"}` |
| `emoji` | A sticker: an emoji or a drawn shape, centred on `x`, `y`, `size` px wide (default 140), moved by `anim` | `{"emoji": ":check", "anim": "check", "x": 1500, "y": 830, "size": 70, "at_frame": -1}` |

Pills fade in. A sticker plays a soft pop unless `"sound": false`; a pill plays one only with
`"sound": true`.

**Drawn shapes** (no emoji font needed): `:check`, `:cross`, `:alert`, `:retry` (round badges), `:ring`
(`:ring:g` green, `:ring:r` red), `:spark` (a four-point star), `:rect:N` and `:circ:N` (confetti pieces in
`theme.confetti` colour N).

### Animations (`anim` on a sticker)

| `anim` | What it does | Extra keys |
| --- | --- | --- |
| `pop` (default) | Scales in with a small overshoot | |
| `stamp` | Drops from big and see-through, then a small thud | |
| `shake` | Pops in, then shakes its head | |
| `swing`, `wave`, `wiggle`, `twinkle` | Keeps moving for the rest of the scene | |
| `hammer` | Swings down twice | |
| `float` | Rises and fades, a few copies one after another, like meeting reactions | `n` (default 3) |
| `confetti` | The sticker pops and emoji pieces shoot up and fall | `pieces`, `count` (22), `main` |
| `burst` | Pieces shoot out in a ring | `pieces`, `count` (10), `main` |
| `snow` | Pieces fall across the screen | `pieces`, `count` (24), `dur` (3.6) |
| `sweep`, `crawl`, `zoom` | Moves from (x, y) to `to` (eased, steady, or speeding up with a trail) | `to: [x, y]`, `dur` (1.2) |
| `drop` | Falls from above and bounces | |
| `check`, `cross`, `alert` | A drawn badge scales in, the check stroke draws itself, a ring pulses out; cross and alert shake "no" | |
| `checks` | One check per point, one after another | `points: [[x, y], …]`, `gap` (0.3) |
| `pulse` | Rings pulse out from a point | `n` (2), `color` (`a`, `g`, `r`) |
| `retry` | The retry arrow spins once, then turns into a check | |
| `confetti2` | Theme-colour shapes burst up, spin and fall; set `size: 1` to show no centre sticker | `count` (34) |
| `sparkle` | Soft stars twinkle around (x, y) | `count` (5) or `points`, `dur` (2.4) |

`main` (true unless `size` is 1) shows the centre sticker with `confetti` and `burst`. Particle motion comes
from a fixed seed made from the overlay itself, so every rebuild draws the same frames.

```json
"overlays": [{"emoji": "🎉", "anim": "confetti", "x": 960, "y": 600, "size": 120, "at": 1.0},
             {"emoji": ":ring", "anim": "pulse", "color": "r", "x": 515, "y": 896, "size": 220, "at_frame": 19, "sound": false},
             {"emoji": "🚀", "anim": "zoom", "x": 200, "y": 900, "to": [1700, 200], "dur": 1.0, "at_line": "S03"}]
```

### Sound

- **Narration**: one file per line, `voice/<key>.mp3`, placed on the timeline.
- **Pop**: under every sticker (unless `"sound": false`), every pill with `"sound": true`, and every list
  line. Level `pop_db`.
- **Chime**: a scene's `chime` (seconds). Level `chime_db`.
- **Scratch**: a scene's `scratch`. Level `scratch_db`.
- **Music**: `music`, or a generated bed. Set `music_rel_lu` under the narration, ducked under each line,
  fades out over the last 2.5 s, starts at the scene with `music_start` (default the start).
- **Loudness**: the mix gets one fixed gain to `target_lufs`, then a limiter.

### Environment variables

| Variable | Meaning |
| --- | --- |
| `FFMPEG`, `FFPROBE` | ffmpeg and ffprobe to use; else `bin/` beside `tour.json`, else `PATH`. Needs libx264 and ebur128 |
| `FONT`, `FONT_BOLD` | Font files (`.ttf`/`.ttc`). Default Helvetica Neue on macOS, else DejaVu Sans or Liberation Sans on Linux; the build stops with a message if none is found |
| `EMOJI_FONT` | A colour emoji font. Default Apple Color Emoji on macOS, else Noto Color Emoji. Only needed for emoji; drawn shapes need none |
| `DG_VOICE`, `DG_SPEED` | For `tts.sh`: the Deepgram voice, and an optional speaking rate from 0.7 to 1.5 |

## Checks before delivering

- The build prints `WARN` when a ring leaves the view at either end of the zoom, `hide_below` rows show,
  or the share copy is too large. Fix every one.
- Grab a frame from the middle of every scene (`ffmpeg -ss <t> -i master.mp4 -frames:v 1 f.jpg`; the build
  prints each scene's start and length) and look at it: **the ring sits on exactly what the line names**,
  the title bar shows the right URL, no toast or spinner, no cursor. In story scenes, check each element
  shows on its line.
- Sound: the build sets the mix to `target_lufs` with a limiter, and ducks the music under each line. You
  can't hear it: check the loudness number and the transcripts, and say so.
- The share copy stays under `share_max_mb`; captions match the lines.
