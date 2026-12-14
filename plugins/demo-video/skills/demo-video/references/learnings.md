# Learnings

Each row is feedback a real video got, and the rule it left. Sources: product videos made with this skill
(Oct–Dec 2026), most of them for an internal admin tool's "labels" feature (tagging records one at a time
and in bulk). Add your own rows to `<demo-video home>/learnings.md`, not here: plugin updates replace this file.

## Story and script

| Feedback | Rule |
|---|---|
| "Always tell the story" | Narration tells what the user can now do and why, from the first second; never describes the UI |
| "Say why, not only what" | Every capability line answers "so what" |
| "Mention the small things too" | Collect every must-show capability and edge case in research, with a proof file each |
| "That's an internal detail" | Never narrate a field nothing acts on yet |
| "Is this scenario correct? Which team really asked?" (an invented requester and team) | Research the true origin (ticket reporter, chat threads) before writing the intro; never invent who asked |
| "It's not impressive: no surprise, no strong turn" | Give it a hook (the problem), a turn ("Can't I just… do it myself?"), and a payoff that answers the hook |
| "It starts badly; give context first" | Open with about 30 s of the real situation: who, what they need, where the knowledge lives today |
| "Explain it easily first, then show the proof" | Say the rule in plain words, then show it on screen (type all three spellings) |
| "Say good words for the reviewer" (team audience) | For the team: credit the reviewer whose catch is on screen, by name, once |
| "Thanking people by name isn't appropriate; other teams watch too" | For other teams or the whole company: no personal credits; close with "Thanks for watching" |
| "Don't mention tickets, PRs, repos or how many edge cases; no record counts" (company audience) | For wide audiences, no internal counts; say what people can do |
| "Remove 'Why it matters' and 'Next: …'" | No separate summary or roadmap cards; let the payoff carry the why, and keep "next" for the live talk |
| "Remove the quote and its pause" | A quoted sentence on screen slows the intro; keep the voice moving |
| "There is no end?" (a silent closing card) | Narrate the closing card and let it hold about a second after the line |
| "Explain why we can't rename in v1" | When a limit shows, give the reason in one example |
| A line said a cause and effect backwards | Read every cause-and-effect line twice |

## Look and pacing

| Feedback | Rule |
|---|---|
| "Show the full screen, highlight the thing, zoom when really needed" | Full window first; rings are moments; zooms are gentle and eased |
| "Zoom in and out feels off" | No snap zooms |
| "The first seconds look bland" | Moving from frame 1; no fade from black |
| A ring sat on the wrong rows for its line | Every ring sits on exactly what its line names; check a frame from every scene |
| "Record URLs too" | The window's title bar shows the real page URL of every scene |
| "Show cursor movements too" | Action scenes are real clips with the real cursor, re-timed glides |
| "The mouse, typing and clicking are too fast for new people" | Slow clip timing (longer glides and holds); read-time rule for every text on screen |
| "The emojis look like a child made them" | Default to a clean, modern look: drawn shapes, pills, few emojis; stickers only when the person asks for playful |
| "Remove the speech on the title card, just a sound" | Title card: a chime and the title; the first spoken line comes after it |
| "Speed is a little fast" then "make it 1.0" | Ask the speed; offer 0.9 for first-time viewers; keep one speed per voice |
| "At most 3 minutes" (a 5-minute meeting slot) | Fit the slot and leave time to talk and for questions |
| "Why don't you mention the difference from the old design?" | For a change to an existing screen, offer a before/after wipe; pair only comparable screens |
| "Add background music" | A quiet bed about 13 LU under the voices, ducked under each line; it can start after a story intro |
| A chat app shows a soft recompressed preview | Deliver a master for file storage plus a share copy under 28 MB |
| Overlay frames from an earlier build played in the new one | The build clears its overlay frames at start |
| A single-image overlay never showed (its fade ran on one frame) | Single-image overlays loop for their whole length |

## Capture

| What happened | Rule |
|---|---|
| A feature was missing until a hard reload (old build in cache) | Hard-reload every tab before capturing; check the feature's element exists |
| A list page took 30–50 s on a test environment | Wait for a known element, not a fixed sleep; never capture a spinner |
| Records created for a recording stayed for good (no delete in v1) | Create as few test records as possible, with clearly test names, and list them in the delivery |
| Test data changed between days, or did not reset when expected | Re-check the data on the day of capture; never trust yesterday's state |
| A name already existed, so the "create" option did not appear | Before a "create" scene, check the name doesn't exist yet |
| The browser extension draws a "working" frame around the page in a window capture | Use the tool's own screenshots for stills; they don't include the overlay |
| Screenshots came out at different heights on different pages, then the window size changed overnight | Fix the window size per run; crop all stills and clips to one size; re-check ring boxes after a crop |
| The recorder captured frames only on actions, so a held state was missing | Add a hover or a short wait step to get the frame you need |
| A save reloaded the page and the clip ended on a spinner | Wait for the reload; `drop` the spinner frames |
| A failure scene was needed without breaking anything | Redirect one request in your own tab to an address that returns a real error; tag the scene "Simulated failure"; remove the redirect right after |
| Typing into a document viewer went to the page and made copies of a file | Before typing anywhere, check the focus with one test character, and look |

## Voice

| What happened | Rule |
|---|---|
| A product name was heard wrong once; a retry fixed it | Transcribe every line back and retry up to 3 times |
| A model added words to a very short line, or ran two lines together | Transcribe back; reword or split the line |
| A second voice for the user made the intro feel real | Offer a character voice for 2–4 short lines; pick it by ear like the narrator |

## Process

| What happened | Rule |
|---|---|
| "Ask me as many questions as necessary so we are on the same page" | Intake is question rounds over every topic, then a "Here is what I understood" check, before research or capture |
| The person wants to approve once and get the finished video | One approval message holding the story, stills, voices and test data; then run to the end |
| Changes asked at approval went into production unseen | Re-shoot and resend changed stills before approval; approval covers only what they saw |
| On feedback, the whole video was regenerated | Change only what was asked; regenerate only changed voice lines |
| A background job sent nothing for an hour because of shell quoting | Free text goes to scripts through files or arguments, never inside `sh -c "…"` |
| "Does 3 minutes fit? How do others use their slot?" | For a recurring meeting, check how long past talks ran and how many questions came (Phase 5.4) |
| "What do I say when it's my turn, and after?" | Offer the presenter kit: cues, short lines, likely questions |
