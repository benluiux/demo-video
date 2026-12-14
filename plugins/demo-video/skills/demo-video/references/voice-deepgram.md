# Voice: Deepgram

Last verified: 2026-12 (`GET /v1/models` lists the TTS voices; `aura-2-*-en` voices used in real videos).

## Key

Each person uses their own Deepgram key (deepgram.com); never share one. The scripts read it at run time
(`scripts/voice/dg_key.sh`): `DEEPGRAM_API_KEY` if set (export it in your shell profile), else the
`KEY="…"` line of the file named by `DEEPGRAM_KEY_FILE`. Never print it, never copy it into this skill, a
working file, a brief, a log or a message. It goes to curl through stdin (`-K -`), so it never shows in `ps`.
If neither is set, that is stop condition 3: ask the person to set `DEEPGRAM_API_KEY`.

The text sent to Deepgram is the spoken lines only. `mip_opt_out=true` is set on every call (Deepgram's
opt-out from using the data to improve its models).

## Voices

- Default narrator: **`aura-2-delia-en`** (American, casual, friendly). Other voices people liked:
  `aura-2-andromeda-en` (expressive), `aura-2-phoebe-en` (warm), `aura-2-thalia-en` (clear, good for a second
  character), `aura-2-apollo-en`, `aura-2-arcas-en` (male). List all with `GET /v1/models`.
- Make one sample per candidate with the same line and let the person pick by ear; you can't hear audio.
- A second voice for a character (the user who has the problem) makes a story intro feel real. Keep it to
  2–4 short lines.
- Per run: `DG_VOICE=aura-2-thalia-en bash scripts/voice/tts.sh …`.

## Speed

`DG_SPEED` (0.7–1.5, default 1.0) sets Deepgram's `speed`. 0.9 helps a first-time audience follow; many
people find 1.0 the most natural. Use one speed for every line of a voice, and regenerate all lines of that
voice if it changes.

## Calls

| Need | Call | Script |
|---|---|---|
| Speech | `POST https://api.deepgram.com/v1/speak?model=<voice>&encoding=mp3&mip_opt_out=true[&speed=<x>]`, body `{"text": "…"}` | `scripts/voice/tts.sh <out.mp3> "<line>"` |
| Transcribe back | `POST https://api.deepgram.com/v1/listen?model=nova-3&smart_format=true&mip_opt_out=true`, body = the audio | `scripts/voice/stt.sh <file.mp3>` (`--words` for word timestamps as JSON) |
| Voice list | `GET https://api.deepgram.com/v1/models` (`tts[]` with `metadata.accent` and `tags`) | — |

## Lines that read well

- One sentence or two short ones per call, 8–25 words. Long text sounds flat; split it.
- Write names the way they sound if the model says them wrong ("A and E" for A&E, "sequel" for SQL if that is how your team says it).
- Commas give short pauses; a full stop gives a longer one; an ellipsis gives a hesitant beat.
- A very short line can make the model add words: transcribe every line back.
