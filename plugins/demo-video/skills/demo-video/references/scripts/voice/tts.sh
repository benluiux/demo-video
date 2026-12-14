#!/usr/bin/env bash
# usage: bash tts.sh <out.mp3> <text>
# Deepgram speech. Voice: $DG_VOICE (default aura-2-delia-en). Key via dg_key.sh; never echoed.
# $DG_SPEED: optional speaking rate from 0.7 to 1.5, for example 0.9 for a little slower (Deepgram's speed parameter).
set -euo pipefail
. "$(dirname "$0")/dg_key.sh"
OUT="${1:?usage: tts.sh <out.mp3> <text>}"; TEXT="${2:?usage: tts.sh <out.mp3> <text>}"
VOICE="${DG_VOICE:-aura-2-delia-en}"
case "$VOICE" in *[!a-z0-9-]*) echo "bad voice name: $VOICE" >&2; exit 2 ;; esac
SPEED="${DG_SPEED:-1.0}"  # 1.0 = natural pace; the intake asks each person for theirs
if [ -n "$SPEED" ]; then
  case "$SPEED" in *[!0-9.]*|.*|*.|*.*.*) echo "bad DG_SPEED: $SPEED (a number from 0.7 to 1.5)" >&2; exit 2 ;; esac
  awk -v s="$SPEED" 'BEGIN { exit !(s + 0 >= 0.7 && s + 0 <= 1.5) }' ||
    { echo "bad DG_SPEED: $SPEED (a number from 0.7 to 1.5)" >&2; exit 2; }
fi
BODY=$(jq -n --arg t "$TEXT" '{text: $t}')
mkdir -p "$(dirname "$OUT")"
dg_auth | curl -sS -f -K - -H "Content-Type: application/json" -d "$BODY" -o "$OUT" \
  "https://api.deepgram.com/v1/speak?model=${VOICE}&encoding=mp3&mip_opt_out=true${SPEED:+&speed=$SPEED}"
echo "$OUT"
