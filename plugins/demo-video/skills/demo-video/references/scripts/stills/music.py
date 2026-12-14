"""Composes an upbeat, royalty-free music bed for the edit, in plain Python (no numpy).

usage: python3 music.py <seconds> <out.wav>

Four chords (Am7, Fmaj7, C, G add9) at 104 bpm. The first two bars are pad only; then a soft kick,
off-beat hi-hats, a pulsing eighth-note bass and a sixteenth-note arpeggio come in, and light claps
join on the third chord. Reverb, stereo width and the final level are added with ffmpeg in build_tour.py.
"""
import array
import math
import random
import sys
import wave

SECONDS = float(sys.argv[1])
OUT = sys.argv[2]
SR = 24000
BPM = 104
BEAT = 60 / BPM
CHORD_LEN = 8 * BEAT  # two bars per chord
random.seed(11)


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


# (pad notes, bass root, arpeggio notes) as MIDI numbers
CHORDS = [
    ([57, 60, 64, 67], 45, [69, 72, 76, 79, 81, 79, 76, 72]),  # Am7
    ([53, 57, 60, 64], 41, [65, 69, 72, 76, 77, 76, 72, 69]),  # Fmaj7
    ([48, 55, 60, 64], 48, [67, 72, 76, 79, 84, 79, 76, 72]),  # C
    ([55, 59, 62, 69], 43, [67, 71, 74, 79, 81, 79, 74, 71]),  # G add9
]

n = int(SECONDS * SR)
buf = [0.0] * n


def put(j, v):
    if 0 <= j < n:
        buf[j] += v


def add_pad(start, length, freq, amp):
    s0 = int(start * SR)
    for i in range(int(length * SR)):
        t = i / SR
        env = min(1.0, t / 1.2) * min(1.0, (length - t) / 1.4)
        if env > 0:
            put(s0 + i, amp * env * (math.sin(2 * math.pi * freq * t) + 0.15 * math.sin(4 * math.pi * freq * t)))


def add_pluck(start, freq, amp, decay=0.35):
    s0 = int(start * SR)
    for i in range(int(decay * 3 * SR)):
        t = i / SR
        env = min(1.0, t / 0.005) * math.exp(-t / decay * 2.5)
        put(s0 + i, amp * env * (math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)))


def add_bass(start, freq, amp, length):
    s0 = int(start * SR)
    for i in range(int(length * SR)):
        t = i / SR
        env = min(1.0, t / 0.01) * math.exp(-t / length * 1.6)
        put(s0 + i, amp * env * (math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(4 * math.pi * freq * t)))


def add_kick(start, amp):
    s0 = int(start * SR)
    phase = 0.0
    for i in range(int(0.32 * SR)):
        t = i / SR
        f = 48 + 90 * math.exp(-t * 28)
        phase += 2 * math.pi * f / SR
        put(s0 + i, amp * math.exp(-t * 11) * math.sin(phase))


def add_noise(start, amp, decay, brightness):
    """Hi-hat (bright) or clap (darker): filtered noise with a fast decay."""
    s0 = int(start * SR)
    prev = 0.0
    low = 0.0
    for i in range(int(decay * 5 * SR)):
        t = i / SR
        x = random.uniform(-1, 1)
        high = x - prev  # first difference: a simple high-pass
        prev = x
        low += (high - low) * brightness  # one-pole low-pass sets how bright it is
        put(s0 + i, amp * math.exp(-t / decay) * low)


t0 = 0.0
k = 0
while t0 < SECONDS:
    pad, root, arp = CHORDS[k % len(CHORDS)]
    for note in pad:
        add_pad(t0, CHORD_LEN + 0.8, hz(note), 0.045)
    groove = k > 0  # the first chord is the calm intro
    for step in range(16):  # eighth notes over two bars
        at = t0 + step * BEAT / 2
        if groove:
            # Bass: roots on the beat, the octave on the off-beats, a passing fifth before the bar.
            note = root + (12 if step % 2 else 0) + (7 if step in (7, 15) else 0)
            add_bass(at, hz(note), 0.11 if step % 2 == 0 else 0.07, BEAT / 2 * 0.95)
            if step % 4 == 0 or step in (6, 14):
                add_kick(at, 0.32 if step % 4 == 0 else 0.2)
            add_noise(at, 0.05 if step % 2 else 0.025, 0.035, 0.85)
            if k > 1 and step % 4 == 2:
                add_noise(at, 0.09, 0.06, 0.35)
    if groove:
        for step in range(32):  # sixteenth-note arpeggio
            at = t0 + step * BEAT / 4
            add_pluck(at, hz(arp[step % len(arp)]), 0.03 if step % 4 else 0.042)
    t0 += CHORD_LEN
    k += 1

peak = max(abs(x) for x in buf) or 1.0
fade = int(3.0 * SR)
samples = array.array("h")
for i, x in enumerate(buf):
    g = min(1.0, i / (1.0 * SR))
    if i > n - fade:
        g = max(0.0, (n - i) / fade)
    samples.append(int(max(-1.0, min(1.0, x / peak * 0.85 * g)) * 32767))

with wave.open(OUT, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(samples.tobytes())
print(f"wrote {OUT}: {SECONDS:.1f}s")
