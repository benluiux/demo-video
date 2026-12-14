# Changelog — demo-video

## 2.0.0 (2026-12-14)

- General purpose: any web app on a test, staging, preview or local environment; no company or product
  built in. Product notes are your own files (`<demo-video home>/products/`, from `references/products/TEMPLATE.md`)
- Published as a Claude Code plugin with its own marketplace
- Build: animated `story` scenes from JSON (characters, speech bubbles, text, cards, chips) timed to voice
  lines; several voices per scene; overlays (chapter pills, strip, tag, stickers, drawn shapes) with many
  animation kinds; list and stats cards; chime, pops and a record scratch; music that can start later;
  configurable theme colours
- Voice: `DG_SPEED`; `stt.sh --words` for word timestamps; key from `DEEPGRAM_API_KEY` or `DEEPGRAM_KEY_FILE`
- Intake: origin research (who asked and why), style, numbers policy, simulated failures, character voices,
  speed, title card, presenter kit
- New: presenter kit (run of show, lines, likely questions, meeting-assistant knowledge)
- Learnings from a 3-minute company-wide demo video; your own learnings go to `<demo-video home>/learnings.md`

## 1.3.0 (2026-12-07)

- Key from `DEEPGRAM_API_KEY`; demo folder from an env var; README

## 1.2.0 (2026-12-07)

- Intake asks in question rounds until the person and the director agree, then a "Here is what I understood" check
- Closing card is narrated and holds a second after the line

## 1.1.0 (2026-12-07)

- Clip scenes (`clip`, `drop`, `end`): real recorded frames with the real cursor, re-timed automatically

## 1.0.0 (2026-12-07)

- Intake, one storyboard approval, then the whole video in five phases with exit gates and `STATE.md`
- The stills tour: framed stills with the page URL, eased zooms, rings, crossfades, before/after wipes, a
  ducked music bed, captions; Deepgram voice with a transcription check
