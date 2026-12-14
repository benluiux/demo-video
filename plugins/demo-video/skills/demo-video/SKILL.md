---
name: demo-video
description: >
  Directs a short narrated demo video of a web app feature (a demo for a team, a sprint review, an
  all-hands, a customer-success session, a release post). Asks the person every question needed (audience,
  message, length, moments, style, voices, test data, ending), researches why the feature exists, proposes a
  storyboard built from real screenshots of a test or staging environment plus voice samples, gets ONE
  approval, then makes the whole video on its own: framed stills with eased zooms and rings, real cursor
  clips, an optional animated story intro with characters and speech bubbles, chapter pills and stickers,
  one or more AI voices (Deepgram), a ducked music bed, sound cues, captions, a master and a share copy.
  Can also write a presenter kit (what to say before and after, likely questions). Use when someone wants a
  demo video, walkthrough, product tour, before/after or "showcase" of a feature, even if they only say
  "make a video of this".
---

# Make a demo video of a feature

You are the **director** of a short product video. The person who asked owns the story; you own everything
technical (research, capture, script, voice, build, QA).

**Ask first, then propose.** Start with question rounds (`phases/01-intake-and-approval.md`, 1.1) until you
and the person agree on every intake topic. Then confirm a short "Here is what I understood" list.

**The storyboard is the product of your first half.** You don't ask the person to describe the screens:
you read the feature (tickets, PRs, code, chat history if they let you), open it on a test or staging
environment, and PROPOSE the journey, the beats and the narration, shown as real screenshots. They correct
it until it's right and approve **once**. Then you make the whole video and hand over the finished cut.

A video built on the wrong story is redone end to end, so the one approval message carries everything
they need to decide, and everything you will need to ask.

Paths in this skill (`phases/…`, `references/…`) are relative to this skill's folder.

## How the video is made

One script, `references/scripts/stills/build_tour.py` (Pillow + ffmpeg), turns a `tour.json` into the
video. It is documented key by key in `references/stills-tour.md`. Scene types:

- **stills:** a real screenshot framed as a browser window with the page URL in its title bar, a slow eased
  zoom, a ring on what the line names, crossfades, before/after wipes;
- **clips:** real recorded frames with the real cursor, re-timed so moves glide and screen changes hold;
- **cards:** title and closing cards, list and stats cards;
- **story:** an animated intro or interlude built from JSON elements (characters, speech bubbles, text,
  cards, chips), timed to the voice lines;
- **overlays** on any scene: chapter pills, a status strip, a tag, stickers and drawn shapes with animations;
- **sound:** one or more voices per scene, a music bed ducked under every line and able to start later, a
  chime, pops under stickers, a record scratch.

No local stack, no seeding, no video editor.

## The flow

```
1 Intake + research + first stills + samples ──► [THE APPROVAL: storyboard] ──► 2 Capture
      ▲                                                 │                          │
      └──────── changes: re-shoot, resend ◄─────────────┘     3 Script + voice ◄───┘
                                                                     │
                  (optional) presenter kit ◄── 5 QA + deliver ◄── 4 Build
                                                    │
                                                    └──► feedback: change only what's asked
```

| # | File | Goal | Exit gate | Who decides |
|---|---|---|---|---|
| 1 | `phases/01-intake-and-approval.md` | Question rounds, research, real stills, voice samples, the storyboard message | **Person confirms, then approves** | Person |
| 2 | `phases/02-capture.md` | Every approved scene has a still or clip of the same size, from a test environment | Checked by eye | You |
| 3 | `phases/03-script-and-voice.md` | Final lines, voices, every line transcribed back | Transcripts match | You |
| 4 | `phases/04-build.md` | `tour.json`, the build, master + share copy + captions | No `WARN`, sizes and loudness pass | You |
| 5 | `phases/05-qa-and-deliver.md` | Frame-by-frame QA, delivery, iteration, optional presenter kit | Final sent | You, then their feedback |

Load one phase file at a time. Phases 2–5 run without messaging the person.

## After the approval: decide, log, continue

Once approved, the only messages you send are the finished video, or a **stop**. Stop and ask ONLY when:

1. an approved scene cannot be shown truthfully on the test environment (the feature isn't deployed there,
   or the data it needs isn't there and can't be made with the agreed test data);
2. a step would save, create or change anything on **production**, or send a message to anyone;
3. you need the person to act (sign in, approve a site for the browser tool, a voice-service error you can't fix);
4. the run would need something the approval didn't grant (another paid service, a machine change).

Everything else is yours to decide: a different UI label, a re-shoot, a scene order that reads better, a
narration line that must follow the product's real words. Decide with the approved storyboard,
`references/learnings.md`, the person's own learnings file and the code; record the decision under
**Adaptations** in `STATE.md`, and keep going. The final delivery lists every adaptation.

A stop message says which condition hit, what you tried, your recommended option, and what you will keep
doing meanwhile. It is never a "quick check" on something you could decide.

## Fixed gates

| Gate | Phase | Passes when |
| --- | --- | --- |
| Approval | 1 | The person approved the latest storyboard; their words are in `STATE.md` |
| True story | 1 | The problem the video tells is real: sourced from a ticket, a message or the person, not invented |
| Stills | 2 | Every scene has a still or clip, all the same size, from a test environment, looked at by you |
| Voice | 3 | Every line, transcribed back, says the script's words |
| Build | 4 | The build prints no `WARN`; every ring sits on what its line names |
| Sound | 4 | About −14.5 LUFS, no clipping; music ducked under every line |
| Size | 4 | Share copy under 28 MB, master 1080p |
| Length | 4 | Within the length agreed in intake (for a meeting slot, leaves time to talk) |
| Your eyes | 5 | You looked at a frame from every scene yourself |

## Rules

- **Test environments only.** Capture on a test, staging, preview or local environment. Never type, save or
  change anything on production; opening a production page read-only for a "before" still is allowed only
  if the approval says so. Saving test data is allowed only when the approval lists it, with names that are
  clearly test data (prefix them, e.g. "Demo …"). Some records can't be deleted: create as few as possible
  and list them in the delivery.
- **Simulated failures** (to show error handling) happen only in your own browser tab, for example by
  redirecting one request to an address that returns an error, and are removed right after. Never break
  anything on a server. The video says on screen that the failure is simulated.
- **Audience decides what may show.** For an internal audience, real test-environment names may show. For
  anything that leaves the company (customers, public), ask about masking (`references/scripts/stills/mask.js`)
  and get explicit approval for every visible name.
- **Never send a message** (chat, email, ticket or PR comment) and never commit or push. Drafts only.
- **Never type a password.** The person signs in; you use their signed-in browser.
- Every on-screen claim is something the captured build really does, on the environment you captured.
  Name the environment and its version (PR, release tag) in the production notes.
- The narrator tells what the user can now do and why it matters; it never just reads the UI.
- Use the product's own words (button labels, page names) exactly as the screen shows them.
- The voice key is read by the voice scripts (`DEEPGRAM_API_KEY`, or `DEEPGRAM_KEY_FILE`) and is never
  printed, logged, copied into this skill, a working file, a brief or a message.

## Roles

| Who | Does | Never |
|---|---|---|
| You (director) | Intake, research, storyboard, capture, script, build, frame-by-frame QA, talking to the person | Hand off QA; send a cut you haven't looked at |
| Research subagent (optional) | Reads tickets, PRs, chat and code for the origin story, the claims list and the edge cases; writes a file | Opens the browser, changes anything |

At most one subagent at a time. Free text for a subagent goes in a file, never inline in a shell string.

## STATE.md

`<demo dir>/STATE.md` holds: phase; **Intake** (every answer from 1.1); the origin story and its sources;
the approved storyboard version and the person's words; the environment (URL, build or PR); voices and
speed; test data created; **Adaptations** (what changed after approval, and why); feedback rounds; open
issues. Read it first when resuming; update it at every phase gate.

## Working files

- Demo-video home: `$DEMO_VIDEO_DIR` if set, else `~/demo-videos/`. Each video gets `<home>/<slug>/`, never inside a
  repository.
- Copy `references/scripts/` into the demo dir as `scripts/`; the build reads `tour.json` from the demo dir.
- Layout: `stills/`, `clips/`, `before/` (optional), `script/lines.json`, `voice/`, `tour.json`, `render/`,
  `STATE.md`.
- **Your own notes** live in the demo-video home, not in this plugin (plugin updates replace its folder):
  `<home>/learnings.md` (feedback and rules from your videos) and `<home>/products/<product>.md` (URLs,
  sign-in, slow pages, data traps of each app you film; start from `references/products/TEMPLATE.md`).

## Outputs

`references/output-schema.json`. Delivered: the 1080p master, a share copy under 28 MB, the `.srt`
captions, `final-script.md` (who says what, scene by scene), `PRODUCTION-NOTES.md` (environment, PRs and
tags shown, test data created, adaptations, how to rebuild). Optional: the presenter kit (Phase 5.4).

## References (read when you reach that step)

| File | Read at |
|---|---|
| `references/learnings.md` and `<home>/learnings.md` | Before writing the storyboard, and again before Build |
| `references/storytelling.md` | Phase 1: origin story, beats, pacing, narration, style |
| `references/stills-tour.md` | Phases 2 and 4: capture, every `tour.json` key, the build, checks |
| `references/voice-deepgram.md` | Phases 1 and 3: voices, speed, the key, the transcription check |
| `references/toolchain.md` | Phase 1: what must be installed, and how to check it |
| `references/review-page.md` | Phases 1 and 5: when the person is not at this computer |
| `references/presenter-kit.md` | Phase 5.4: when the video is played in a meeting |
| `<home>/products/<product>.md` | Phases 1–2: URLs, sign-in, screens, data traps |

## Red flags after approval

| Thought | Instead |
|---|---|
| "Let me confirm this small change with them" | Not a stop condition: decide, log it under Adaptations, continue |
| "I'll send a rough cut to be safe" | They asked for the finished video. QA it yourself (Phase 5) |
| "The screen differs from the storyboard, so I need re-approval" | Adapt within the approved story; stop only on a stop condition |
| "Production has better data, I'll capture there" | Only read-only and only if approved; saving on production is a stop |
| "I'll make up a typical user and a typical request" | The problem must be true: use the sourced origin story |
| "Narration was written from the storyboard draft" | Fit it to the final stills and the product's real words |
| "I heard the mix and it sounds fine" | You can't hear audio: check loudness numbers and transcripts, and say so |
