"""Generate simple synthesized SFX into assets/sfx (pop, whoosh, boing, ding, slam, drip, sparkle)."""
import os
import wave
import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sfx")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def t(d):
    return np.linspace(0, d, int(SR * d), endpoint=False)


def sweep(f0, f1, d, curve=1.0):
    tt = t(d)
    f = f0 + (f1 - f0) * (tt / d) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def lowpass(x, a):
    y = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc)
        y[i] = acc
    return y


def save(name, x, gain=0.9):
    x = x / (np.max(np.abs(x)) + 1e-9) * gain
    fade = int(SR * 0.005)
    x[-fade:] *= np.linspace(1, 0, fade)
    data = (x * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


# pop: quick downward blip
d = 0.12
x = sweep(1100, 260, d, 0.5) * np.exp(-t(d) * 38)
x[:60] += rng.normal(0, 0.6, 60) * np.linspace(1, 0, 60)
save("pop", x, 0.8)

# whoosh: band-passed noise swell
d = 0.42
n = rng.normal(0, 1, len(t(d)))
env = np.sin(np.pi * (t(d) / d)) ** 2
cut = np.linspace(0.04, 0.35, len(n)) * env + 0.02
y = np.zeros_like(n)
acc = 0.0
for i, v in enumerate(n):
    acc += cut[i] * (v - acc)
    y[i] = acc
y = y - lowpass(y, 0.02)
save("whoosh", y * env, 0.7)

# boing: wobbly spring
d = 0.55
tt = t(d)
f = 160 + 180 * (1 - np.exp(-tt * 9)) + 35 * np.sin(2 * np.pi * 14 * tt) * np.exp(-tt * 5)
x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 6)
save("boing", x, 0.8)

# ding: bell
d = 1.4
tt = t(d)
x = sum(a * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * k) for fr, a, k in [(1318, 1, 3.2), (2637, 0.45, 5), (3951, 0.25, 7), (1980, 0.2, 4)])
save("ding", x, 0.65)

# slam: thump + crunch
d = 0.6
tt = t(d)
x = sweep(140, 40, d, 0.4) * np.exp(-tt * 7) * 1.2
nz = rng.normal(0, 1, len(tt)) * np.exp(-tt * 22)
x += lowpass(nz, 0.25) * 1.5
save("slam", np.tanh(x * 2.2), 0.9)

# drip: upward plip
d = 0.14
x = sweep(500, 1500, d, 0.6) * np.exp(-t(d) * 30)
save("drip", x, 0.7)

# sparkle: shimmering arpeggio
d = 0.9
tt = t(d)
x = np.zeros_like(tt)
for i, fr in enumerate([1568, 2093, 2637, 3136, 4186]):
    s = int(i * 0.06 * SR)
    seg = tt[: len(tt) - s]
    x[s:] += np.sin(2 * np.pi * fr * seg) * np.exp(-seg * 6) * 0.6
save("sparkle", x, 0.55)
print("ok", sorted(os.listdir(OUT)))
