# Phase 5: QA, delivery and iteration

**Goal:** the person gets the finished video without having been asked anything since the approval, plus
what changed after approval and a clear way to change it.

## Entry gate

- [ ] Master and share copy exist; your Phase 4 checks were clean.

## 5.1 Your frame-by-frame QA

- A contact sheet of the whole video: `ffmpeg -i render/<name>.mp4 -vf "fps=1/2,scale=480:-1,tile=6x5" render/sheet-%02d.jpg`.
  Look for: a ring on the wrong element, a wrong URL in the title bar, a toast or spinner, an error banner,
  a typo in a card, black frames, overlapping overlays, a scene that holds still too long.
- Full-resolution frames at every scene's middle.
- Audio you can't hear: transcripts against the script, the loudness number. Say plainly in the delivery
  that you haven't heard the mix.

## 5.2 Deliver (one message)

- The master path and the share copy path, and 4–6 key frames inline. If the person is not at this
  computer, use a review page (`references/review-page.md`).
- **What's shown:** environment URL, release or PR, the test data created, any simulated failure.
- **Adapted after approval:** a short table from `STATE.md` (scene · what changed · why). Empty is fine.
- Deliverables: `.srt`, `final-script.md`, `PRODUCTION-NOTES.md`.
- End with: "What notes do you have on the cut?"

## 5.3 Iterate (only on feedback)

- Change only what was asked. Regenerate only changed voice lines; re-shoot only changed stills.
- Keep the previous `lines.json` and `tour.json` as `.v1`, `.v2`, … before changing them.
- Add each new piece of feedback and the rule it implies to `<home>/learnings.md` (not the plugin's file).

## 5.4 Presenter kit (only if agreed)

When the video plays in a meeting, write `presenter-kit.md` in the demo dir (`references/presenter-kit.md`):
the run of show with cues, short lines to say before and after, likely questions with answers, and a
knowledge file the presenter can give a meeting assistant. Every fact comes from `STATE.md` and the research,
never invented.

## Exit gate

- [ ] QA clean; delivery message sent with Adaptations and test data
- [ ] New feedback, if any, added to `<home>/learnings.md`; `STATE.md` updated

**NEXT:** Done. On feedback, return to 5.3.
