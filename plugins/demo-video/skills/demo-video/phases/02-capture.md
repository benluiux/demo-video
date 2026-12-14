# Phase 2: Capture (autonomous)

**Goal:** one clean still or clip per approved scene, all the same size, from the test environment, each with
the box of what its line names and the page's real URL. No messages to the person, except a stop.

## Entry gate

- [ ] `STATE.md` records the approval, the environment and the test data allowed.
- [ ] The browser tool is connected and the environment opens signed in (`<home>/products/<product>.md`).

## 2.1 Prepare the environment

- Hard-reload every tab you will use: browsers can serve an old build from cache.
- Check the feature is really there (the form or field the story is about). If it isn't, that is stop
  condition 1.
- Check the data you need still exists: test environments change between days. Before a "create" scene,
  check the name doesn't exist yet.
- Create the test data the approval listed, with exactly those names, and nothing more. Log it in `STATE.md`.
- Fix the browser window size for the whole run, and write it in `STATE.md`.

## 2.2 Shoot stills

Follow `references/stills-tour.md` (Capturing). For each scene:

- One batch of browser actions: navigate (or click), wait for a known element (never a fixed sleep; slow
  pages can take 20–50 s), scroll the detail into view, park the cursor in a corner, screenshot.
- Copy the newest screenshot to `stills/NN-name.jpg` straight away, and write the page URL beside it in
  `stills/urls.json` (`{"NN-name": "https://staging.example.com/items/42/settings"}`).
- Write the ring box of what the line names in still pixels (`[x0, y0, x1, y1]`), read from the page's
  accessibility tree or the screenshot. Never guess it from memory.
- Look at every still before moving on: a toast, an open dropdown you didn't mean, a spinner, a dev badge or
  an error banner means a re-shoot or a `paint` box.
- Every still must be the same size. If the window changes, crop all to the smallest and re-check every box.

## 2.3 Clips (only for scenes the approval marks as clips)

Record each action scene as a real clip (`references/stills-tour.md`, Recording a clip). Recorders often
capture a frame only on an action, so add a small hover or wait step where you need a held frame. Record in
the order the data needs (a record must exist before a scene that picks it), not the video's order. After a
save that reloads the page, wait for the reload and check the saved state.

## 2.4 Simulated failure (only if approved)

In your own tab only: redirect the one request that should fail to an address that returns a real error
(for example the same endpoint with a record id that does not exist), record the scene, then remove the
redirect and reload. Log it in `STATE.md`. Add a "Simulated failure" tag overlay on the scene.

## 2.5 Before/after (only if approved)

Capture the "before" screens the same way, from an environment or build that still has the old screen
(read-only on production only if approved). Same window size, same rows where possible. Save as
`before/BNN-name.jpg` and check the pairs:
`uv run --with pillow python scripts/stills/pairs.py before stills sheet.jpg BNN-x:NN-x …`.

## 2.6 Making an approved scene true

If a scene needs a state the environment only reaches with some input, create it with test-data names and
log it under **Adaptations**. If the only way is production, or the feature isn't deployed, that is a stop.

## Exit gate

- [ ] Every scene has a still or clip, all the same size, looked at by you
- [ ] `stills/urls.json` has the URL of every still; every ringed scene has its box
- [ ] Test data created and simulated failures are listed in `STATE.md`

**NEXT:** Read `phases/03-script-and-voice.md`.
