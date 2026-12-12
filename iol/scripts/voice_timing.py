"""Measure the voice lines in voice/00.mp3 … 07.mp3 and write src/voice-timing.json.

00 = host intro, 01–04 = monofocal, multifocal, EDOF, toric speaking about themselves, 07 = host outro.
For each line: duration, where speech starts/ends, the silent gaps inside it (ffmpeg
silencedetect) and a per-frame loudness curve (30 fps, 0–1) that drives the talking
animation. Each file is loudness-normalised to -15 LUFS into assets/voice/ (what Remotion plays),
so every voice sits well above the music (music 10% between lines, 5% under the voices).
Missing files get the default scene length (scene = line + 0.4s) and no audio.
"""
import json
import os
import re
import subprocess

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VOICE = os.path.join(ROOT, "voice")
PUBLIC = os.path.join(ROOT, "assets", "voice")
OUT = os.path.join(ROOT, "src", "voice-timing.json")
FPS = 30
SR = 16000
# default scene lengths 6, 7.5 x6, 9 s (= 60 s) minus the 0.4 s tail
# scenes: host intro, monofocal, multifocal, EDOF, toric, host outro
# (05 blue-light filter and 06 light adjustable are no longer in the reel)
VOICES = ["00", "01", "02", "03", "04", "07"]
DEFAULTS = [5.6, 7.1, 7.1, 7.1, 7.1, 8.6]


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(out.strip())


def silences(path):
    err = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-af", "silencedetect=noise=-35dB:d=0.12", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def envelope(path):
    """Per-frame RMS, normalised to the line's loud level, lightly smoothed (0–1)."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    hop = SR // FPS
    n = int(np.ceil(len(x) / hop))
    rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    ref = np.percentile(rms[rms > 0.005], 90) if np.any(rms > 0.005) else 1
    env = np.clip(rms / ref, 0, 1)
    sm = np.zeros_like(env)
    acc = 0.0
    for i, v in enumerate(env):  # fast attack, slower release
        acc += (0.7 if v > acc else 0.3) * (v - acc)
        sm[i] = acc
    return [round(float(v), 3) for v in sm]


os.makedirs(PUBLIC, exist_ok=True)
scenes = []
for i, v in enumerate(VOICES):
    name = f"{v}.mp3"
    path = os.path.join(VOICE, name)
    if not os.path.exists(path):
        d = DEFAULTS[i]
        scenes.append({"file": None, "duration": d, "speech": [0.2, d - 0.2], "silences": [], "amp": []})
        print(f"{name}: missing, default {d + 0.4:.1f}s scene")
        continue
    src = path
    path = os.path.join(PUBLIC, name)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", src, "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "44100", "-b:a", "192k", path],
        check=True,
    )
    d = probe_duration(path)
    sil = [(s, e if e is not None else d) for s, e in silences(path)]
    start, end = 0.0, d
    inner = []
    for s, e in sil:
        if s <= 0.1:
            start = e
        elif e >= d - 0.1:
            end = s
        else:
            inner.append([round(s, 3), round(e, 3)])
    scenes.append({
        "file": f"voice/{name}", "duration": round(d, 3), "speech": [round(start, 3), round(end, 3)],
        "silences": inner, "amp": envelope(path),
    })
    print(f"{name}: {d:.2f}s speech {start:.2f}-{end:.2f} gaps {inner}")

with open(OUT, "w") as f:
    json.dump({"scenes": scenes}, f, ensure_ascii=False)
print("wrote", os.path.relpath(OUT, ROOT))
