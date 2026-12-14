# Toolchain

What the run needs on the computer, and how to check it in Phase 1. Missing pieces go in the approval as a
question; installing anything is a machine change the person approves.

| Need | Check | If missing |
|---|---|---|
| ffmpeg with libx264 and ebur128 | `ffmpeg -hide_banner -encoders \| grep -c libx264` ≥ 1 and `ffmpeg -hide_banner -filters \| grep -c ebur128` ≥ 1 | macOS `brew install ffmpeg`; Linux your package manager (ask first) |
| uv (runs the build with Pillow, nothing installed globally) | `uv --version` | `brew install uv` or the installer at docs.astral.sh/uv (ask first) |
| jq, curl | `command -v jq curl` | `brew install jq` / `apt install jq` (ask first) |
| A browser tool that screenshots and records | Claude in Chrome: `tabs_context_mcp`, open the environment, `find` a known element | Ask the person to connect it and sign in |
| Deepgram key | `bash scripts/voice/tts.sh /tmp/t.mp3 "Test."` makes a file | Ask the person to set `DEEPGRAM_API_KEY` (their own key) |
| Fonts | macOS: Helvetica Neue. Linux: DejaVu Sans or Liberation Sans | Set `FONT`/`FONT_BOLD` to a `.ttf`/`.ttc` (Pillow can't load `.woff2`) |
| Emoji (only for sticker overlays) | macOS: Apple Color Emoji. Linux: Noto Color Emoji | Use drawn shapes instead of emoji stickers |

`build_tour.py` finds ffmpeg from `$FFMPEG`/`$FFPROBE`, else `bin/ffmpeg` beside `tour.json`, else `PATH`.

## The scripts (copied into the demo dir as `scripts/`)

| Script | Does |
|---|---|
| `stills/build_tour.py` | Builds the video from `tour.json` (every key in `references/stills-tour.md`) |
| `stills/music.py` | A quiet chord bed when `tour.json` has no `music` file |
| `stills/pairs.py` | A contact sheet of before/after pairs, to check they compare |
| `stills/mask.js` | Optional name/email masking injected into the page before a still |
| `voice/tts.sh` | Deepgram speech (`DG_VOICE`, `DG_SPEED`) |
| `voice/stt.sh` | Deepgram transcription, to check every line (`--words` for timestamps) |
| `voice/dg_key.sh` | Reads the key from `DEEPGRAM_API_KEY` or `DEEPGRAM_KEY_FILE` and hands it to curl on stdin |

## Not used (and why)

| Tool | Why not |
|---|---|
| A video framework (e.g. Remotion) | Licences and a project per video; the stills tour needs one script |
| Several speech services | Deepgram covers speech and transcription with one key |
| Recorded takes on a local stack with seeded data | Test environments already have realistic data |
