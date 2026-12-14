# Phase 3: Script and voice (autonomous)

**Goal:** the final lines, spoken by the approved voices, every line checked by transcribing it back.

## Entry gate

- [ ] Phase 2 exit gate passed; Adaptations are logged.

## 3.1 Final lines

Write `script/lines.json`, one key per spoken line (`"S01": "…"`, `"I4": "…"`). A scene can have several
lines and several speakers (`voices` in `tour.json`). Keep the approved story and message, and fit each line
to its final still (`references/storytelling.md`):

- Each line names only what its still or clip shows, in the product's own words.
- One idea per line, 8–25 words. A scene lasts its lines plus about 1.2 s.
- Say why, not only what: "so a whole team can tag fifty sites in one save", not "this is the form".
- Numbers as people say them ("three sites"), or none if the audience asked for none.
- Keep a `script/speakers.json` (`{"I4": "user", "default": "narrator"}`) when there is more than one voice.

## 3.2 Voice

For each key: `DG_VOICE=<voice> DG_SPEED=<speed> bash scripts/voice/tts.sh voice/<key>.mp3 "<line>"`
(`references/voice-deepgram.md`). Regenerate only the lines whose text, voice or speed changed.

## 3.3 Transcribe back

`bash scripts/voice/stt.sh voice/<key>.mp3` and compare it with the line, ignoring case and punctuation.
A mismatch (a dropped word, a name said wrong, a run-on): regenerate, 3 tries at most; after that, rewrite
the line (spell a hard name the way it sounds) and log it under Adaptations. For story scenes timed to
words, keep the word timestamps (`stt.sh --words`) beside the line.

## Exit gate

- [ ] Every line key has `voice/<key>.mp3`
- [ ] Every transcript matches its line, or the rewrite is logged

**NEXT:** Read `phases/04-build.md`.
