#!/usr/bin/env bash
# Sourced by tts.sh and stt.sh. `dg_auth | curl -K - …` passes the Deepgram key to curl on stdin, so it
# never shows in `ps`, a log or a command line. Never echo the key.
# Where the key comes from, in order:
#   1. $DEEPGRAM_API_KEY (export it in your shell profile)
#   2. the KEY="…" line of the file named by $DEEPGRAM_KEY_FILE

dg_key() {
  if [ -n "${DEEPGRAM_API_KEY:-}" ]; then printf '%s' "$DEEPGRAM_API_KEY"; return 0; fi
  local k=""
  if [ -n "${DEEPGRAM_KEY_FILE:-}" ] && [ -f "$DEEPGRAM_KEY_FILE" ]; then
    k=$(sed -nE 's/^[[:space:]]*(export[[:space:]]+)?[A-Z_]*KEY="?([^"]+)"?[[:space:]]*$/\2/p' "$DEEPGRAM_KEY_FILE" | head -1)
  fi
  [ -n "$k" ] || { echo "NEEDS KEY: set DEEPGRAM_API_KEY, or DEEPGRAM_KEY_FILE to a file with KEY=\"…\"" >&2; return 2; }
  printf '%s' "$k"
}

dg_auth() {
  local k
  k=$(dg_key) || return $?
  printf 'header = "Authorization: Token %s"\n' "$k"
}
