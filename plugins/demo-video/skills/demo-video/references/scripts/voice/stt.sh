#!/usr/bin/env bash
# usage: bash stt.sh [--words] <audio file>
#   prints the transcript, to check a generated line says the script's words;
#   --words prints the words with start/end seconds as JSON instead (to time story elements to speech).
# Deepgram nova-3. Key via dg_key.sh; never echoed.
set -euo pipefail
WORDS=0
if [ "${1:-}" = "--words" ]; then WORDS=1; shift; fi
[ -f "${1:-}" ] || { echo "usage: bash stt.sh [--words] <audio file> (no such file: ${1:-none given})" >&2; exit 2; }
. "$(dirname "$0")/dg_key.sh"
case "$1" in *.wav) CT=audio/wav ;; *.m4a) CT=audio/mp4 ;; *) CT=audio/mpeg ;; esac
R=$(dg_auth | curl -sS -f -K - -H "Content-Type: $CT" --data-binary @"$1" \
  "https://api.deepgram.com/v1/listen?model=nova-3&smart_format=true&mip_opt_out=true")
if [ "$WORDS" = 1 ]; then
  printf '%s' "$R" | jq -c '[.results.channels[0].alternatives[0].words[]? | {w: (.punctuated_word // .word), s: .start, e: .end}]'
  exit 0
fi
T=$(printf '%s' "$R" | jq -r '.results.channels[0].alternatives[0].transcript // empty')
[ -n "$T" ] || { echo "Transcription failed: $(printf '%s' "$R" | head -c 300)" >&2; exit 1; }
printf '%s\n' "$T"
