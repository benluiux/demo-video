# Storytelling

## Start from a true problem

The opening is the reason the feature exists, from the origin research (Phase 1.2): who asked, the pain in
their words, a real example. Show it as people and work, not as a feature list: a person who needs an
answer the tool can't give, the spreadsheet or chat thread where the knowledge really lives, the waiting.
Then the turn: "So now, we solve it ourselves, with …". Never invent a requester, a team or a request.

## Beat library (pick 5–9, propose in the approval)

| Beat | Job | Typical length |
|---|---|---|
| Title card | Feature name and a one-line promise; a chime, speech only if agreed | 2–4 s |
| The problem | A short story intro (`story` scene): who struggles, where the knowledge lives today, a question nobody can answer, the slow workaround | 15–35 s |
| The turn | One line that names the feature as the answer | 3–5 s |
| Where it lives | The screen, full window first, then a gentle push towards the feature | 5–8 s |
| How it works | The main action, one still or clip per step, a ring on what each line names | 15–60 s |
| We tried to break it | Edge cases as a short playful run ("All capitals? Still the same one."), with a strip counting tries | 10–30 s |
| When things fail | A simulated failure, what the user sees, how to recover (tagged "Simulated failure") | 10–20 s |
| Proof | The result somewhere else: the change log, another page that now shows it | 6–10 s |
| Payoff | The character from the intro, now done in seconds ("Done. By myself."), and a one-line contrast | 4–8 s |
| Before/after | Only for a change to an existing screen | 6–12 s |
| Close | A card with the feature name and "Thanks for watching" or who to ask; the voice says it and the card holds a second | 4–8 s |

## Rules

- One message per video. Every beat earns its place against it; cut the rest.
- The narrator tells what the user can now do and why it matters, never the clicks ("here I click Save").
- A surprise or a turn keeps attention: a problem, a "what if", a failure handled well, a payoff.
- Readability beats speed: a label or line of UI text needs about 1.5 s + 0.3 s per 5 words on screen.
  Cursor moves and typing must be slow enough for someone who has never seen the app.
- Use the product's own words (button labels, page names) exactly as the UI shows them.
- If the brief's line conflicts with what the product does, follow the product and say so in the approval.
- Who watches decides credits: for the person's own team, a credit by name where their work shows is
  welcome (once per person). For other teams or the whole company, no personal names; close with "Thanks for
  watching" or who to ask.
- For wide audiences, avoid internal counts (tickets, PRs, repos, records) unless asked: they mean little
  outside the team and date fast.
- Humour: light, about the work, never about a person. Style follows intake: "clean and modern" means drawn
  shapes and pills with few emojis; "playful" allows stickers and bigger animations.
- Numbers as people say them: "three sites", "a hundred characters".
- For a meeting slot, the video leaves time to talk: a 5-minute slot fits about 3 minutes of video.

The approval message's shape is in `phases/01-intake-and-approval.md` (1.5).
