# <Product name>

Copy this file to `<demo-video home>/products/<product>.md` (default `~/demo-videos/products/`) and fill it the
first time you film this app. Keep it short; add a row whenever a video teaches something.

## Environments

| Env | URL | Use for video |
|---|---|---|
| Local | `http://localhost:3000` | Yes, if the person runs it |
| Staging / QA | `https://staging.example.com` | Yes |
| Preview | (from the PR's deploy comment) | Yes, for a feature not merged yet |
| Production | `https://app.example.com` | Read-only "before" stills only, if approved. Never type, pick, save or create |

- Sign-in: who signs in and where. Never type a password.
- How a change reaches each environment (merge → staging, release tag → production).
- Slow pages and how long to wait; known flaky calls and what fixes them.
- Screenshot size per page if it differs (scrollbars).

## Screens

| Screen | Route | Notes (buttons, where things are) |
|---|---|---|
| | | |

## Test records that work

| Record | ID | Notes |
|---|---|---|
| | | |

## Data traps

- Records that can't be deleted or renamed.
- Toasts that close fast; buttons that float over content (keep rings clear or `paint` them).
- Unsaved-form markers that leak into the next still.
