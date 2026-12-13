"""sound.py - synthesizes the engine track from timeline.json (written by animate.py). No samples used."""
import json, os, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(os.path.join(HERE, "timeline.json")))
FPS, NF = tl["fps"], tl["frames"]
SR = 44100
N = int(SR * NF / FPS)
t = np.arange(N) / SR
rng = np.random.default_rng(3)

# rpm per sample (frame 1 starts at t=0), smoothed
fr_t = (np.arange(NF)) / FPS
rpm = np.interp(t, fr_t, np.array(tl["rpm"], dtype=float))
k = int(SR * 0.02); rpm = np.convolve(rpm, np.ones(k) / k, mode="same")
drpm = np.gradient(rpm) * SR                         # rpm per second -> throttle
throttle = np.clip(drpm / 20000.0, 0, 1)
throttle = np.convolve(throttle, np.ones(2000) / 2000, mode="same")

def lowpass(x, a):
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y

# ---- engine: V8 firing frequency = rpm/60 * 4, with a lumpy half-order
running = (rpm > 400).astype(float)
running = np.convolve(running, np.ones(800) / 800, mode="same")
f_fire = rpm / 60.0 * 4.0
phase = 2 * np.pi * np.cumsum(f_fire) / SR
eng = np.zeros(N)
for h, amp in ((0.5, 0.5), (1, 1.0), (1.5, 0.35), (2, 0.55), (3, 0.3), (4, 0.18), (6, 0.08)):
    eng += amp * np.sin(h * phase + rng.uniform(0, 6.28))
noise = lowpass(rng.standard_normal(N), 0.08)
eng = eng * (1 + 0.35 * noise) + 0.6 * noise * (rpm / 8000.0)
load = 0.35 + 0.45 * (rpm / 8000.0) + 0.5 * throttle
eng = np.tanh(eng * (0.8 + 2.2 * load)) * load * running

# ---- starter motor (frames 46-52)
st = ((t >= 45 / FPS) & (t < 52 / FPS)).astype(float)
st = np.convolve(st, np.ones(400) / 400, mode="same")
starter = st * (0.25 * np.sign(np.sin(2 * np.pi * 9 * t)) * 0.3 + 0.3) * np.sin(2 * np.pi * (180 + 40 * np.sin(2 * np.pi * 9 * t)) * t)

# ---- studio light clunks + DRL ticks
clicks = np.zeros(N)
for i, f in enumerate(tl["clicks"]):
    s0 = int((f - 1) / FPS * SR); L = int(0.25 * SR)
    env = np.exp(-np.arange(L) / (0.035 * SR))
    big = f < 30
    thump = np.sin(2 * np.pi * (55 if big else 900) * np.arange(L) / SR)
    burst = rng.standard_normal(L) * (0.6 if big else 0.2)
    seg = (thump + burst) * env * (0.9 if big else 0.25)
    clicks[s0:s0 + L] += seg[: max(0, min(L, N - s0))]

# ---- launch: tyre squeal + rising wind, then the car drives away
launch_t = (tl["launch"] - 1) / FPS
sq_env = np.clip((t - launch_t) / 0.05, 0, 1) * np.exp(-np.clip(t - launch_t, 0, None) / 0.5)
squeal = lowpass(rng.standard_normal(N), 0.25) * np.sin(2 * np.pi * 1700 * t) * sq_env * 0.35
away = np.where(t > launch_t + 0.9, np.exp(-(t - launch_t - 0.9) / 0.7), 1.0)

mix = 0.75 * eng * away + starter + clicks + squeal
mix = lowpass(mix, 0.6)
mix /= np.max(np.abs(mix)) + 1e-9
mix *= 0.9
fade = np.clip((N - np.arange(N)) / (0.3 * SR), 0, 1)
mix *= fade
pcm = (mix * 32767).astype(np.int16)
with wave.open(os.path.join(HERE, "engine.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote engine.wav", N / SR, "s")
