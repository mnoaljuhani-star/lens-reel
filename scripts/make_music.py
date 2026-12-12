"""Synthesize a calm 30s background bed into assets/music.mp3: soft pads + a gentle
piano-like arpeggio, light reverb. Kept quiet and warm so the voice sits on top."""
import os
import subprocess
import wave
import numpy as np

SR = 44100
DUR = 30.5
BPM = 76
BEAT = 60 / BPM
ROOT = os.path.join(os.path.dirname(__file__), "..")
rng = np.random.default_rng(3)
N = int(SR * DUR)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


# two bars per chord (MIDI notes)
CHORDS = [
    [53, 60, 64, 69],  # Fmaj7
    [48, 55, 64, 67],  # C
    [45, 57, 60, 64],  # Am7
    [43, 55, 62, 67],  # G
    [53, 60, 65, 69],  # F
    [48, 55, 60, 64],  # C
]
BAR = 4 * BEAT


def pad(out_l, out_r, notes, t0, d):
    n = int(d * SR)
    s = int(t0 * SR)
    if s >= N:
        return
    tt = np.arange(n) / SR
    env = np.minimum(1, tt / 1.2) * np.minimum(1, (d - tt) / 1.0).clip(0)
    for k, m in enumerate(notes):
        f = hz(m)
        for det, side in ((-0.18, out_l), (0.18, out_r)):
            ph = rng.uniform(0, 2 * np.pi)
            w = np.sin(2 * np.pi * (f + det) * tt + ph) + 0.25 * np.sin(4 * np.pi * (f + det) * tt + ph)
            e = min(len(side) - s, n)
            side[s:s + e] += (w * env)[:e] * (0.5 if k == 0 else 0.32)


def pluck(out_l, out_r, m, t0, vel, pan):
    d = 2.6
    n = int(d * SR)
    s = int(t0 * SR)
    if s >= N:
        return
    tt = np.arange(n) / SR
    f = hz(m)
    w = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 3)
         + 0.12 * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 6))
    env = np.minimum(1, tt / 0.006) * np.exp(-tt * 1.7)
    x = w * env * vel
    e = min(N - s, n)
    out_l[s:s + e] += x[:e] * (1 - pan)
    out_r[s:s + e] += x[:e] * pan


def reverb(x, seed):
    r = np.random.default_rng(seed)
    n = int(SR * 2.2)
    tail = r.standard_normal(n) * np.exp(-np.arange(n) / SR * 2.6)
    tail[: int(SR * 0.02)] = 0
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(tail, L), L)[: len(x)]
    return y / (np.abs(y).max() + 1e-9)


L = np.zeros(N)
R = np.zeros(N)
pl = np.zeros(N)
pr = np.zeros(N)
for i, ch in enumerate(CHORDS):
    t0 = i * 2 * BAR
    pad(L, R, ch, max(0.0, t0 - 0.3), 2 * BAR + 1.3)
    arp = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12]
    for b in range(16):  # eighth notes over two bars, sparse
        if b % 4 == 3 and b != 15:
            continue
        m = arp[b % 4] + (12 if b in (6, 14) else 0)
        vel = 0.55 + 0.25 * (b % 2 == 0) + rng.uniform(-0.08, 0.08)
        pluck(pl, pr, m, t0 + b * BEAT / 2 + rng.uniform(0, 0.012), vel * 0.4, 0.35 + 0.3 * ((b % 4) / 3))

# gentle low bass on chord roots
for i, ch in enumerate(CHORDS):
    pluck(pl, pr, ch[0] - 12, i * 2 * BAR, 0.5, 0.5)
    pluck(pl, pr, ch[0] - 12, i * 2 * BAR + BAR, 0.35, 0.5)

wetL, wetR = reverb(pl + L * 0.3, 1), reverb(pr + R * 0.3, 2)
mixL = L * 0.55 + pl + wetL * np.abs(pl).max() * 0.7
mixR = R * 0.55 + pr + wetR * np.abs(pr).max() * 0.7
st = np.stack([mixL, mixR], 1)
fade = np.minimum(1, np.minimum(np.arange(N) / (SR * 1.5), (N - np.arange(N)) / (SR * 2.5)))
st *= fade[:, None]
st = st / np.abs(st).max() * 0.85

tmp = os.path.join(ROOT, "assets", "music.wav")
with wave.open(tmp, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", tmp, "-af", "loudnorm=I=-20:TP=-2",
                "-ar", "44100", "-b:a", "192k", os.path.join(ROOT, "assets", "music.mp3")], check=True)
os.remove(tmp)
print("assets/music.mp3")
