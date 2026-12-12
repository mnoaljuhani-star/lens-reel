"""Synthesised vintage swing-jazz bed for the film (no samples needed).

120 BPM = one beat every 12 frames at 24 fps, so every puppet footstep in
the film lands on a beat. Walking bass, brushed snare + ride, Rhodes-like
piano comping, a celesta/vibes melody and vinyl crackle.

    python3 jazz.py out.wav [seconds]
"""
import sys
import math
import wave
import numpy as np

SR = 44100
BPM = 120.0
BEAT = 60.0 / BPM
SWING = 0.62  # long-short eighths

rng = np.random.default_rng(7)


def note_hz(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def env(n, a=0.005, d=0.3, s=0.0, r=0.05, length=None):
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(a, 1e-4))
    e *= np.exp(-t / d) * (1 - s) + s
    if length is not None:
        rel = np.clip((t - length) / r, 0, 1)
        e *= 1 - rel
    return e


def tone(freq, dur, partials=((1, 1.0),), a=0.005, d=0.4, s=0.0, vib=0.0, detune=0.0):
    n = int(SR * (dur + 0.4))
    t = np.arange(n) / SR
    out = np.zeros(n)
    ph_mod = vib * np.sin(2 * np.pi * 5.2 * t)
    for k, amp in partials:
        f = freq * k * (1 + detune * (k - 1))
        out += amp * np.sin(2 * np.pi * f * t + ph_mod * k) * np.exp(-t * (k - 1) * 1.5)
    return out * env(n, a, d, s, 0.08, dur)


def noise_hit(dur, hp=0.6, decay=0.08):
    n = int(SR * dur)
    x = rng.standard_normal(n)
    # crude high-pass via differencing
    y = x - hp * np.concatenate(([0], x[:-1]))
    return y * np.exp(-np.arange(n) / SR / decay)


# chord tones (midi) for a ii-V-I-VI loop in F, plus a bridge
CH = {
    'F6': [53, 57, 60, 62], 'Fmaj7': [53, 57, 60, 64], 'D7': [50, 54, 57, 60], 'Gm7': [55, 58, 62, 65],
    'C7': [48, 52, 55, 58], 'Am7': [57, 60, 64, 67], 'Bbmaj7': [58, 62, 65, 69], 'Bdim': [59, 62, 65, 68],
    'C9': [48, 52, 58, 62], 'Dm7': [50, 53, 57, 60], 'G7': [55, 59, 62, 65],
}
A = ['Fmaj7', 'D7', 'Gm7', 'C7', 'Am7', 'D7', 'Gm7', 'C7']
B = ['Bbmaj7', 'Bdim', 'Fmaj7', 'D7', 'G7', 'G7', 'Gm7', 'C9']
FORM = A + A + B + A + A + ['Fmaj7', 'D7', 'Gm7', 'C7', 'F6', 'F6']

MEL_A = [(0, 72, 1), (1, 74, .5), (1.5, 76, .5), (2, 77, 1.5), (4, 81, 1), (5, 79, .5), (5.5, 77, .5), (6, 74, 2),
         (8, 72, .5), (8.5, 74, .5), (9, 77, 1), (10, 76, 1), (11, 74, 1), (12, 72, 3)]
MEL_B = [(0, 77, 1), (1, 74, .5), (1.5, 77, .5), (2, 81, 2), (4, 80, 1), (5, 77, 1), (6, 74, 2), (8, 72, 1),
         (9, 76, 1), (10, 79, 1), (11, 83, 1), (12, 81, 1), (13, 79, 1), (14, 77, 2)]


def render(seconds):
    n = int(SR * (seconds + 2))
    mix = {k: np.zeros(n) for k in ('bass', 'drums', 'piano', 'mel', 'vinyl')}

    def add(track, sig, t):
        i = int(t * SR)
        if i >= n:
            return
        j = min(n, i + len(sig))
        mix[track][i:j] += sig[:j - i]

    bar = 4 * BEAT
    bars = int(math.ceil(seconds / bar))
    for b in range(bars):
        cname = FORM[b % len(FORM)]
        nxt = CH[FORM[(b + 1) % len(FORM)]]
        ch = CH[cname]
        t0 = b * bar
        # walking bass: root, 3rd/5th, approach tone
        root = ch[0] - 12
        line = [root, ch[1] - 12 if b % 2 else ch[2] - 12, ch[2] - 12 if b % 2 else ch[3] - 12, nxt[0] - 12 + (1 if b % 3 else -1)]
        for k, mn in enumerate(line):
            sig = tone(note_hz(mn), BEAT * 0.9, ((1, 1.0), (2, 0.45), (3, 0.15)), a=0.004, d=0.45)
            add('bass', sig * (0.9 if k == 0 else 0.75), t0 + k * BEAT)
        # drums: ride ding-ding-a-ding, brushes on 2 & 4, feathered kick
        for k in range(4):
            tb = t0 + k * BEAT
            add('drums', noise_hit(0.35, 0.95, 0.12) * 0.11, tb)
            if k in (1, 3):
                add('drums', noise_hit(0.3, 0.97, 0.16) * 0.16, tb + BEAT * SWING)
                add('drums', noise_hit(0.25, 0.5, 0.09) * 0.2, tb)  # brush snare
            kick = tone(55, 0.15, ((1, 1.0),), a=0.002, d=0.07) * 0.25
            add('drums', kick, tb)
        # piano comp (Charleston rhythm: 1 and the "and" of 2)
        for off, dur in ((0, 0.5), (1 + SWING, 0.4)) if b % 2 == 0 else ((SWING, 0.4), (2, 0.6)):
            for mn in ch:
                sig = tone(note_hz(mn), BEAT * dur, ((1, 1.0), (2, 0.3), (3, 0.08)), a=0.003, d=0.6, detune=0.001)
                add('piano', sig * 0.11, t0 + off * BEAT)
        # vibes / celesta melody over 4-bar phrases
        sec = (b // 8) % 5
        mel = MEL_B if sec == 2 else MEL_A
        phase = b % 4
        if b < bars - 2:
            for (beat, mn, dur) in mel:
                if int(beat // 4) == phase:
                    bt = beat % 4
                    # swing the offbeats
                    frac = bt - math.floor(bt)
                    if abs(frac - 0.5) < 1e-6:
                        bt = math.floor(bt) + SWING
                    tr = 12 if sec in (3,) else 0
                    sig = tone(note_hz(mn + tr), BEAT * dur, ((1, 1.0), (4, 0.25), (10, 0.05)), a=0.002, d=0.9, vib=0.004)
                    add('mel', sig * 0.16, t0 + bt * BEAT)
    # final F6 chord ring-out
    tend = bars * bar - 2 * bar
    for mn in [41, 53, 57, 60, 62, 65, 69, 74]:
        add('piano', tone(note_hz(mn), 3.0, ((1, 1.0), (2, 0.3)), d=1.6) * 0.09, tend)
    # vinyl crackle + hiss
    crack = np.zeros(n)
    idx = rng.integers(0, n, int(seconds * 18))
    crack[idx] = rng.uniform(-1, 1, len(idx))
    mix['vinyl'] = crack * 0.12 + rng.standard_normal(n) * 0.004
    out = (mix['bass'] * 1.0 + mix['drums'] * 1.0 + mix['piano'] * 1.0 + mix['mel'] * 1.0 + mix['vinyl'])
    # gentle "old record" band-limit: one-pole low-pass
    y = np.zeros_like(out)
    a = 0.35
    acc = 0.0
    for i in range(0, len(out)):
        acc += a * (out[i] - acc)
        y[i] = acc
    y = y[: int(SR * seconds)]
    fade = int(SR * 2.5)
    y[-fade:] *= np.linspace(1, 0, fade)
    y[: int(SR * 0.3)] *= np.linspace(0, 1, int(SR * 0.3))
    y /= np.max(np.abs(y)) + 1e-9
    return (y * 0.85 * 32767).astype(np.int16)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'jazz.wav'
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 79.0
    pcm = render(secs)
    with wave.open(out, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('wrote', out, len(pcm) / SR, 's')
