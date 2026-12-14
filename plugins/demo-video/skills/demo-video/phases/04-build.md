# Phase 4: Build (autonomous)

**Goal:** the finished cut: master, share copy and captions, from one `tour.json`.

## Entry gate

- [ ] Phase 3 exit gate passed.
- [ ] Re-read `references/learnings.md` and `<home>/learnings.md` (most look and pacing rules apply here).

## 4.1 tour.json

Copy `scripts/stills/tour.example.json` to `tour.json` and fill it (`references/stills-tour.md` documents
every key):

- An opening card (feature name, one-line promise; a `chime`, speech only if agreed) and a closing card.
- The story intro or interlude, if approved, as a `story` scene timed to its voice lines.
- One scene per still or clip: `key` or `voices`, `url`, `ring`, a gentle zoom (`[1.0, 1.12]` to `[1.0, 1.2]`);
  zoom out on the closing shot.
- Overlays: chapter pills for the parts of the story, a tag on simulated scenes, few stickers unless the
  style is playful.
- `before`/`after` pairs where approved; `paint` boxes for anything the shot must not show.
- `music_start` on the scene where the music should begin (for example after a story intro).
- `theme` for the person's brand colours, if they want them (the default is a neutral dark theme).
- The build checks `tour.json` strictly: an unknown key stops it with the scene index and the key. Keys that
  start with `_` are comments. A scene must last longer than its transition.

## 4.2 Build

`uv run --with pillow python scripts/stills/build_tour.py tour.json`

It prints each scene's start and length and the output paths. Fix every `WARN` and rebuild.

## 4.3 Checks

- Grab a frame from the middle of every scene and look at it:
  `ffmpeg -ss <t> -i render/<name>.mp4 -frames:v 1 render/check-NN.jpg`.
  **The ring sits on exactly what the line names**, the title bar shows the right URL, overlays and story
  elements don't cover what the line talks about, nothing is cut off.
- Loudness: `ffmpeg -i render/<name>.mp4 -af ebur128 -f null -` gives about −14.5 LUFS integrated.
- The share copy is under 28 MB (the build warns); the `.srt` lines match `lines.json`.
- The total length fits what intake agreed.

## Exit gate

- [ ] Master, share copy and `.srt` exist; no `WARN` left
- [ ] A middle frame of every scene looked at; loudness and length checked

**NEXT:** Read `phases/05-qa-and-deliver.md`.
