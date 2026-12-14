# Phase 1: Intake, research and the approval

**Goal:** one approval message the person can say yes to, holding everything you will need for the rest
of the run. After it, you do not ask again except on a stop condition (`SKILL.md`).

## Entry gate

- If `<demo dir>/STATE.md` exists, read it and resume from the phase it names.
- Pick a slug (`labels-bulk-edit`, `checkout-redesign`), create the demo dir and `STATE.md`.
- Read `<home>/learnings.md` and `<home>/products/<product>.md` if they exist.

## 1.1 Intake: ask until you are on the same page

The person wants to be asked, not guessed for. Ask in rounds with `AskUserQuestion` (up to 4 questions per
round, your recommendation first and marked "(Recommended)"), as many rounds as it takes, until no topic
below is open. A rich brief only means fewer questions, never none: confirm what it implies.

Before each round, look up what you can (tickets, PRs, the screen) so the options are real choices, not
questions the person has to research. Never ask what the code or the screen can answer.

| # | Topic | Ask (recommendation first) | Why it matters |
|---|---|---|---|
| 1 | Feature | "Which feature: a ticket key, a PR or one sentence?" Then: "the whole feature, or one part?" | The scope of the story |
| 2 | Audience | "Who watches: your team, other teams, the whole company, customers?" | Jargon, names, credits, masking |
| 3 | Where it plays | "A chat post, a demo meeting (which one, how long is the slot, is there a live part), a release page?" | Length, ending, sound on or off |
| 4 | The one message | "What is the one thing they should remember?" Offer 2–3 lines drafted from the ticket | Every scene earns its place against it |
| 5 | Origin | "Who asked for this, and why? May I read the ticket and chat history to find out?" | The opening problem must be true |
| 6 | Length | "About how long: 45 s, 60–90 s, 2–3 min?" For a meeting slot, leave time to talk and for questions | The number of scenes |
| 7 | Environment | "Which test environment (staging, QA, a preview, local)?" Say which one has the feature today | Where the stills come from; never production |
| 8 | Must-show moments | "Which moments must be in it?" Offer the edge cases found in research | The beats |
| 9 | Motion | "Real cursor clips for the actions, stills with zoom and ring, or a mix?" | Capture plan |
| 10 | Style | "Clean and modern with few emojis, or playful with stickers? An animated story intro with characters?" | Overlays, story scene |
| 11 | Before/after | "Is it a change to an existing screen? Show a before/after wipe?" | An extra capture |
| 12 | Test data | "These names on the test environment, OK?" List the exact records you would create; say if they can't be deleted | Nothing is created that wasn't agreed |
| 13 | Simulated failure | If error handling is a moment: "May I make one request fail on purpose, in my own tab only, labelled as simulated?" | Honest failure scenes |
| 14 | Voices | Make 2–3 samples of the same line, play them in order, ask "Which one, or more?" Offer a second voice for a character (a user asking a question). Ask the speed (0.9–1.0 for new viewers) | Picked by ear |
| 15 | Numbers | "Mention counts (sites, tickets, PRs) or keep it number-free?" | Wide audiences often prefer no internal counts |
| 16 | Opening and closing | "Title card with a chime only, or spoken? Closing: feature name and impact, 'Thanks for watching' or who to ask?" | The ending holds a beat |
| 17 | Credits and jokes | "Thank anyone by name (only for your own team)? One light line, or none?" | Tone |
| 18 | Deadline | "When do you need it, and is there a dry run?" | How much polish |
| 19 | Presenter kit | If it plays in a meeting: "Want lines to say before and after, and likely questions?" | Phase 5.4 |

Then send a short **"Here is what I understood"** list (one line per topic) and ask "Right, or what should I
change?" Start research and stills only after they confirm. Record every answer in `STATE.md` under
**Intake**.

A new question that comes up later (the screen differs from what they expect, a name already exists)
goes into the next round or into the approval message, never into a silent guess.

## 1.2 Research

- **The origin story** (the "True story" gate): who asked for the feature, when, and in what words. Read the
  ticket and its parent, the linked chat threads, meeting notes if the person allows. Write it down with
  sources in `STATE.md`: the role of who asked, the pain in their words, one or two real examples. The video's
  opening problem comes from here, never from an invented "typical user".
- Tickets: acceptance criteria. Code host (read-only): the PRs, their review threads, the merged state, and
  the release that reached the test environment.
- List each capability the video will claim, with the file or PR that proves it. Collect the edge cases the
  work covers, and who found them.
- The product's own labels and page names: read them on the screen, not from memory.
- If the video plays in a recurring meeting and recordings or notes of earlier ones are available, look at
  how long talks usually run and what gets reactions (Phase 5.4 uses it too).
- Long research goes to one subagent that writes a file; you read the file.

## 1.3 Check the machine

`references/toolchain.md`: ffmpeg with libx264 and ebur128, `uv`, `jq`, a browser tool that can take
screenshots and record (Claude in Chrome), signed in to the environment, a Deepgram key. Anything missing
goes in the approval as a question.

## 1.4 First stills and the voice samples

- Open the feature on the chosen environment and take one real screenshot per beat. Mock nothing; if a
  screen can't be captured yet, say so.
- Make ONE sample per chosen voice, speaking a line from the draft script at the chosen speed
  (`references/voice-deepgram.md`). Play it if the person is at this computer (`afplay` on macOS), and give
  the path.

## 1.5 The approval message

Read `references/learnings.md`, `<home>/learnings.md` and `references/storytelling.md` first. Then send ONE
message with these parts, in this order:

1. **What the product does today:** 3–6 bullets that change the story, including anything the brief
   assumed that isn't true on the environment.
2. **The origin:** who asked and why, in one or two sentences, with the source.
3. **The story** in 3 sentences: who has the problem, what they can now do, why it matters.
4. **Scene table:** time · scene · screen (URL) · who speaks · line · ring or overlay.
5. **Stills inline**, one per scene (a sketch of the story intro if there is one).
6. **Voices:** sample paths, voice names, speed.
7. **Test data and simulated failures:** anything you will create, change or fail on purpose, with exact
   names. "None" is fine. Never on production.
8. **Defaults:** length, 1080p 16:9, music on, captions file, deliverables, presenter kit yes/no.
9. **Closing line:** "Approve, or tell me what to change. Once you approve, I'll make the whole video and
   send you the finished cut. I'll only come back early if a scene can't be shown truthfully, a step would
   touch production, or I need you to sign in."

## 1.6 Changes before approval

Apply any change they ask for, re-shoot the affected stills, and send the revised parts with a one-line
diff. Approval covers the version they last saw. "Approved, but change X" means: apply X and send the
changed stills as you start Phase 2. That needs no reply, unless X changes the story: then wait.

## Exit gate

- [ ] Every intake topic (1.1) has an answer in `STATE.md`, and the person confirmed the "Here is what I understood" list
- [ ] The origin story is in `STATE.md` with its sources
- [ ] The person approved the latest version (their words quoted in `STATE.md`)
- [ ] `STATE.md` records: storyboard version, environment, voices and speed, test data allowed
- [ ] Nothing is left that you would need to ask during Phases 2–5

**NEXT:** Read `phases/02-capture.md`.
