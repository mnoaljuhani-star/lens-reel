"""Cut the Gemini source clips (16:9, 1280x720, with burned-in captions) into one vertical
3:4 clip per scene for the reel: assets/clips/01.mp4 … 07.mp4 (1080x1440, 30fps, silent).

Per segment: pick a time range and a crop window that follows the character (placed so the
burned-in caption falls outside it where possible). What is left of the caption is painted out
and softened, and everything below the character's feet melts into a foreground blur (depth of
field). Then upscale with Lanczos + light sharpening.
The reel shows each clip under the text area with a blurred extension above it.

    python3 scripts/prep_clips.py            # build all clips
    python3 scripts/prep_clips.py --preview  # also write a debug frame per segment to out/stills/
"""
import os
import subprocess
import sys

import cv2
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "assets", "source")
OUT = os.path.join(ROOT, "assets", "clips")
FPS = 30
OUT_W, OUT_H = 1080, 1440
WIN_W, WIN_H = 540, 720  # 3:4 window in source pixels (x2 upscale)

# Burned-in caption card per source (x0, y0, x1, y1 in source pixels, union of all its captions)
CARDS = {
    "solution.mp4": (645, 548, 1230, 680),
    "solution-long.mp4": (645, 548, 1230, 680),
    "wash-hands.mp4": (370, 584, 915, 694),
    "granite-bedroom.mp4": (375, 564, 915, 684),
}

# Scene -> segments: (source, t0, t1, crop-centre x at start, at end, focus line y)
# The focus line sits just below the character's feet: below it the frame melts into a soft
# foreground blur (depth of field), which also hides the cleaned-up caption area.
# Scene lengths follow the voice lines (see scene_needs).
SCENES = [
    [("solution.mp4", 0.1, 4.75, 400, 400, 615)],  # 1 intro: "أنا عدستك!"
    [("wash-hands.mp4", 2.5, 6.9, 530, 530, 580)],  # 2 rubbing hands, bubbles, running tap
    [("solution-long.mp4", 1.3, 4.0, 400, 400, 615), ("solution-long.mp4", 5.6, 8.3, 390, 390, 615)],  # 3 drops / "no tap water"
    [("solution-long.mp4", 10.2, 12.4, 690, 830, 572), ("solution-long.mp4", 14.8, 17.0, 560, 700, 688)],  # 4 old out / fresh in
    [("granite-bedroom.mp4", 5.05, 10.0, 610, 610, 548)],  # 5 night, warm lamp
    [("solution.mp4", 5.3, 9.98, 400, 400, 615)],  # 6 calendar overlay
    [("granite-bedroom.mp4", 0.0, 4.97, 560, 560, 556)],  # 7 outro
]
def scene_needs():
    """Frames each scene clip must cover — same rule as src/timeline.ts (30s total, scenes sized
    by their voice line + 0.4s, plus the 10-frame transition overlap)."""
    import json
    with open(os.path.join(ROOT, "src", "voice-timing.json")) as f:
        durs = [s["duration"] for s in json.load(f)["scenes"]]
    rate = max(1.0, sum(durs) / (900 / FPS - len(durs) * 0.4))
    need = [(d / rate + 0.4) * FPS for d in durs]
    k = 900 / sum(need)
    lens = [round(n * k) for n in need]
    lens[-1] += 900 - sum(lens)
    return [l + (10 if i < len(lens) - 1 else 0) for i, l in enumerate(lens)]


NEED = scene_needs()


def read_frames(path, t0, t1):
    """Decode [t0, t1) resampled to 30fps as BGR frames."""
    w, h = 1280, 720
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", path,
           "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw[: n * w * h * 3], np.uint8).reshape(n, h, w, 3)


def clean(frame, card, x0):
    """Paint out the part of the caption card inside the crop window, then soften the patch."""
    cx0, cy0, cx1, cy1 = card
    ix0, ix1 = max(cx0, x0), min(cx1, x0 + WIN_W)
    if ix0 >= ix1:
        return frame
    pad = 40
    rx0, ry0 = max(0, ix0 - pad), max(0, cy0 - pad)
    rx1, ry1 = min(1280, ix1 + pad), min(720, cy1 + pad)
    region = frame[ry0:ry1, rx0:rx1].copy()
    mask = np.zeros(region.shape[:2], np.uint8)
    mask[cy0 - ry0 : cy1 - ry0, ix0 - rx0 : ix1 - rx0] = 255
    small = cv2.resize(region, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    msmall = cv2.resize(mask, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_NEAREST)
    filled = cv2.inpaint(small, msmall, 8, cv2.INPAINT_NS)
    filled = cv2.resize(filled, (region.shape[1], region.shape[0]), interpolation=cv2.INTER_CUBIC)
    filled = cv2.GaussianBlur(filled, (0, 0), 9)  # no streaks: a soft, defocused patch
    soft = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 14)[..., None]
    out = frame.copy()
    out[ry0:ry1, rx0:rx1] = (region * (1 - soft) + filled * soft).astype(np.uint8)
    return out


def focus(frame, y_focus):
    """Foreground depth of field: sharp down to y_focus, increasingly blurred below it."""
    y0 = max(0, y_focus - 10)
    part = frame[y0:]
    blurred = cv2.GaussianBlur(part, (0, 0), 14)
    ramp = np.clip((np.arange(part.shape[0]) - 10) / 45.0, 0, 1).astype(np.float32)[:, None, None]
    out = frame.copy()
    out[y0:] = (part * (1 - ramp) + blurred * ramp).astype(np.uint8)
    return out


def upscale(win):
    big = cv2.resize(win, (OUT_W, OUT_H), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(big, (0, 0), 1.6)
    return cv2.addWeighted(big, 1.45, blur, -0.45, 0)  # gentle unsharp mask


def build(i, segs, preview=False):
    frames = []
    for k, (src, t0, t1, c0, c1, yf) in enumerate(segs):
        fr = read_frames(os.path.join(SRC, src), t0, t1)
        n = len(fr)
        for j, f in enumerate(fr):
            c = c0 + (c1 - c0) * (j / max(1, n - 1))
            x0 = int(round(min(1280 - WIN_W, max(0, c - WIN_W / 2))))
            f = focus(clean(f, CARDS[src], x0), yf)
            frames.append(upscale(f[0:WIN_H, x0 : x0 + WIN_W]))
            if preview and j == n // 2:
                dbg = cv2.resize(fr[j], (640, 360))
                cv2.rectangle(dbg, (x0 // 2, 0), ((x0 + WIN_W) // 2, 359), (0, 0, 255), 2)
                cv2.imwrite(os.path.join(ROOT, "out", "stills", f"clip{i+1:02d}_{k}_src.jpg"), dbg)
                cv2.imwrite(os.path.join(ROOT, "out", "stills", f"clip{i+1:02d}_{k}_out.jpg"), cv2.resize(frames[-1], (540, 810)))
    need = NEED[i]
    if len(frames) < need:  # stretch a little (frame-blend) instead of freezing
        idx = np.linspace(0, len(frames) - 1, need)
        frames = [cv2.addWeighted(frames[int(np.floor(x))], 1 - (x % 1), frames[min(len(frames) - 1, int(np.floor(x)) + 1)], x % 1, 0) for x in idx]
    path = os.path.join(OUT, f"{i+1:02d}.mp4")
    enc = subprocess.Popen(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OUT_W}x{OUT_H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", path],
        stdin=subprocess.PIPE,
    )
    for f in frames:
        enc.stdin.write(f.tobytes())
    enc.stdin.close()
    enc.wait()
    print(f"{os.path.relpath(path, ROOT)}: {len(frames)} frames ({len(frames)/FPS:.2f}s, need {need})")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    preview = "--preview" in sys.argv
    if preview:
        os.makedirs(os.path.join(ROOT, "out", "stills"), exist_ok=True)
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    for i, segs in enumerate(SCENES):
        if not only or i + 1 in only:
            build(i, segs, preview)
