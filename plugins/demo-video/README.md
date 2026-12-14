# demo-video

Makes a short narrated demo video of a web app feature from real screens of a test or staging
environment. Claude asks you questions first (audience, message, length, voices, test data), finds out who
asked for the feature and why, sends a storyboard of real screenshots with voice samples, and after one
approval builds the whole video: framed stills with zooms and rings, real cursor clips, an optional animated
story intro, AI voices from Deepgram, music, captions, a master and a share copy. It can also write a
presenter kit for meetings. It never changes production and never sends messages.

Install in Claude Code:

```
/plugin install demo-video --marketplace benluiux/demo-video
```

Setup: ffmpeg, uv and jq; a browser tool such as Claude in Chrome signed in to your test environment; and
your own `DEEPGRAM_API_KEY`. See the repository README for the full guide.
