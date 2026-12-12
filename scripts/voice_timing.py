"""Measure the voice lines in assets/voice/01.mp3 … 07.mp3 and write src/voice-timing.json.

For each line: total duration, where speech starts/ends, and the silent gaps inside it
(ffmpeg silencedetect). The reel uses this to size each scene (voice + 0.4s) and to pop
on-screen words in sync with the voice. Missing files get a default length so the
project still renders without audio.
"""
import json
import os
import re
import subprocess

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VOICE = os.path.join(ROOT, "assets", "voice")
OUT = os.path.join(ROOT, "src", "voice-timing.json")
DEFAULTS = [2.6, 3.6, 4.6, 3.6, 4.6, 3.6, 4.6]  # seconds (+0.4 each = 30s)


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


scenes = []
for i in range(1, 8):
    name = f"{i:02d}.mp3"
    path = os.path.join(VOICE, name)
    if not os.path.exists(path):
        d = DEFAULTS[i - 1]
        scenes.append({"file": None, "duration": d, "speech": [0.15, d - 0.1], "silences": []})
        continue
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
    scenes.append({"file": f"voice/{name}", "duration": round(d, 3), "speech": [round(start, 3), round(end, 3)], "silences": inner})
    print(f"{name}: {d:.2f}s speech {start:.2f}-{end:.2f} gaps {inner}")

with open(OUT, "w") as f:
    json.dump({"scenes": scenes}, f, indent=2, ensure_ascii=False)
print("wrote", os.path.relpath(OUT, ROOT))
