"""Lip-sync the lens character in assets/clips/0N.mp4 to its voice line assets/voice/0N.mp3.

For each frame: find the two pupils (dark round blobs) -> eye line (scale + tilt), then find the
character's own mouth below them (dark/red spot) and paint it out, and draw a new cartoon mouth whose
opening follows the loudness of the voice (and its width the brightness of the sound).
Writes assets/clips/talk/0N.mp4 (clipFor() prefers it). Usage: python3 scripts/lipsync.py [N ...]
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

ROOT = os.path.join(os.path.dirname(__file__), "..")
FPS = 30
SR = 16000
DEBUG = os.environ.get("LIPSYNC_DEBUG")


# ---------- audio -> mouth curves ----------
def voice_curves(n_frames, path):
    if not os.path.exists(path):
        return np.zeros(n_frames), np.zeros(n_frames)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop = SR // FPS
    rms = np.zeros(n_frames)
    bright = np.zeros(n_frames)
    for i in range(n_frames):
        seg = x[max(0, i * hop - hop // 2): i * hop + hop + hop // 2]  # ~50ms window centred on the frame
        if len(seg) < 64:
            continue
        rms[i] = np.sqrt(np.mean(seg ** 2))
        sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        fr = np.fft.rfftfreq(len(seg), 1 / SR)
        bright[i] = np.sum(sp * fr) / (np.sum(sp) + 1e-9)
    ref = np.percentile(rms[rms > 0.01], 90) if np.any(rms > 0.01) else 1
    o = np.clip((rms / ref - 0.12) / 0.88, 0, 1) ** 0.8
    # fast attack, softer release — mouths snap open and relax closed
    sm = np.zeros_like(o)
    for i in range(len(o)):
        p = sm[i - 1] if i else 0
        sm[i] = p + (o[i] - p) * (0.75 if o[i] > p else 0.45)
    w = np.clip((bright - 900) / 1800, 0, 1)  # bright sounds (i/s) -> wider, dark (u/o) -> rounder
    w = np.convolve(w, np.ones(3) / 3, mode="same")
    return sm, w


# ---------- tracking ----------
def pupils(img):
    """Irises: dark or blue (eyebrows are brown, lashes are thin lines -> removed by an opening)."""
    h, w = img.shape[:2]
    f = cv2.GaussianBlur(img, (5, 5), 0).astype(np.int16)
    B, G, R = f[..., 0], f[..., 1], f[..., 2]
    V = f.max(axis=2)
    cand = ((V < 85) | ((V < 150) & (B - R > 30))) & (R - B < 8)
    m = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    blobs = []
    for i in range(1, n):
        x, y, bw, bh, a = st[i]
        if not (1200 < a < 30000) or bw > 2.0 * bh or bh > 2.6 * bw or cen[i][1] > h * 0.72:
            continue
        blobs.append((cen[i][0], cen[i][1], a))
    best = None
    for i in range(len(blobs)):
        for j in range(len(blobs)):
            a, b = blobs[i], blobs[j]
            dx, dy = b[0] - a[0], b[1] - a[1]
            if not (120 < dx < 450) or abs(dy) > 0.3 * dx:
                continue
            ratio = min(a[2], b[2]) / max(a[2], b[2])
            if ratio < 0.15:
                continue
            score = ratio - abs(dy) / dx + min(a[2], b[2]) / 8000
            if best is None or score > best[0]:
                best = (score, np.array(a[:2]), np.array(b[:2]))
    return None if best is None else (best[1], best[2])


def find_mouth(img, eyes):
    """Original mouth below the eyes: dark-on-light spot (black-hat), slightly red. Returns centre, w, h."""
    a, b = eyes
    d = np.linalg.norm(b - a)
    mid = (a + b) / 2
    x0, x1 = int(mid[0] - 0.7 * d), int(mid[0] + 0.7 * d)
    y0, y1 = int(mid[1] + 0.3 * d), int(mid[1] + 1.05 * d)
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 - x0 < 20 or y1 - y0 < 20:
        return None
    roi = img[y0:y1, x0:x1].astype(np.int16)
    g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    k = max(9, int(d * 0.12) | 1)
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    red = (roi[..., 2] - roi[..., 0]) > 4
    m = ((bh > 22) & red).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    best = None
    for i in range(1, n):
        x, y, bw, bhh, ar = st[i]
        if ar < d * 0.15 or bw < 0.12 * d or bw > 0.9 * d:
            continue
        cx = cen[i][0] + x0
        score = ar - 3 * abs(cx - mid[0])
        if best is None or score > best[0]:
            best = (score, np.array([x + x0 + bw / 2, y + y0 + bhh / 2]), bw, bhh)
    return None if best is None else best[1:]


def smooth(arr, valid, win=7):
    """Fill gaps by interpolation, then a centred moving average."""
    arr = np.array(arr, dtype=np.float64)
    idx = np.arange(len(arr))
    ok = np.array(valid)
    if ok.sum() == 0:
        return None
    for c in range(arr.shape[1]):
        arr[:, c] = np.interp(idx, idx[ok], arr[ok, c])
    pad = win // 2
    p = np.pad(arr, ((pad, pad), (0, 0)), mode="edge")
    k = np.ones(win) / win
    return np.stack([np.convolve(p[:, c], k, mode="valid") for c in range(arr.shape[1])], 1)


def track(frames):
    # pass 1: eyes where visible, interpolated through blinks / turned heads
    eyes, ok = [], []
    for f in frames:
        e = pupils(f)
        ok.append(e is not None)
        eyes.append([*e[0], *e[1]] if e is not None else [0, 0, 0, 0])
    ok = np.array(ok)
    E = smooth(eyes, ok, 5)
    if E is None:
        return None, None, ok
    # pass 2: the clip's own mouth, searched in every frame from the (interpolated) eyes
    rows, found = [], []
    for f, e in zip(frames, E):
        a, b = e[:2], e[2:]
        d = np.linalg.norm(b - a)
        ang = np.arctan2(b[1] - a[1], b[0] - a[0])
        mo = find_mouth(f, (a, b))
        if mo is None:
            c = (a + b) / 2 + np.array([-np.sin(ang), np.cos(ang)]) * 0.62 * d
            rows.append([c[0], c[1], d, ang, 0.42 * d, 0.1 * d])
            found.append(False)
        else:
            rows.append([mo[0][0], mo[0][1], d, ang, mo[1], mo[2]])
            found.append(True)
    rows = np.array(rows)
    found = np.array(found)
    # position: detected mouths where present (else eye-based), smoothed
    pos = smooth(rows[:, :2], found if found.sum() >= 3 else np.ones(len(rows), bool), 7)
    geo = smooth(rows[:, 2:4], np.ones(len(rows), bool), 7)
    # erase size: biggest original mouth within +-3 frames, so a laugh never peeks out
    sz = rows[:, 4:6].copy()
    big = np.array([sz[max(0, i - 3): i + 4].max(0) for i in range(len(sz))])
    return np.hstack([pos, geo]), big, ok


# ---------- drawing ----------
def draw_mouth(img, c, d, ang, open_, width, orig_w, orig_h):
    SS = 4
    R = int(d * 0.9)
    cx, cy = int(c[0]), int(c[1])
    H, W = img.shape[:2]
    x0, y0, x1, y1 = cx - R, cy - R, cx + R, cy + R
    if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
        return img
    patch = img[y0:y1, x0:x1].copy()

    # 1) erase the original mouth (generous ellipse) with inpainting
    er = np.zeros(patch.shape[:2], np.uint8)
    ew = max(orig_w * 0.62, d * 0.3) + d * 0.04
    eh = max(orig_h * 0.62, d * 0.09) + d * 0.04
    cv2.ellipse(er, (R, R), (int(ew), int(eh)), np.degrees(ang), 0, 360, 255, -1)
    small = cv2.resize(patch, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    sm_mask = cv2.resize(er, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST)
    fill = cv2.inpaint(small, sm_mask, 6, cv2.INPAINT_NS)
    fill = cv2.GaussianBlur(cv2.resize(fill, (patch.shape[1], patch.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), 3)
    feather = cv2.GaussianBlur(cv2.dilate(er, np.ones((5, 5), np.uint8)).astype(np.float32) / 255, (0, 0), d * 0.025 + 1)[..., None]
    patch = (patch * (1 - feather) + fill * feather).astype(np.uint8)

    # 2) new mouth, drawn supersampled in the face's own frame
    S = 2 * R * SS
    lay = np.zeros((S, S, 3), np.uint8)
    alpha = np.zeros((S, S), np.uint8)
    u = d * SS
    mw = u * (0.34 + 0.14 * width - 0.06 * open_)  # half... full width
    hw = mw / 2
    top_y = R * SS - u * 0.02  # upper lip line sits a touch above the old mouth centre
    smile = u * 0.035  # corners lift
    hgt = u * (0.03 + 0.30 * open_)
    xs = np.linspace(-hw, hw, 60)
    t = xs / hw
    upper = top_y - smile * (t ** 2) + u * 0.012 * (1 - t ** 2) * open_  # slight bow when open
    lower = top_y + (hgt + smile * 0.5) * (1 - t ** 2) ** 0.85 - smile * (t ** 2)
    rot = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
    ctr = np.array([R * SS, R * SS])

    def P(xx, yy):
        pts = np.stack([xx, yy - R * SS], 1) @ rot.T + ctr
        return np.round(pts).astype(np.int32)

    lip_col = (70, 58, 150)  # BGR: soft rose-brown line like the original
    if open_ < 0.06:
        pts = P(xs, top_y - smile * (t ** 2) + u * 0.03 * (1 - t ** 2))
        th = max(2, int(u * 0.022))
        cv2.polylines(lay, [pts], False, lip_col, th, cv2.LINE_AA)
        cv2.polylines(alpha, [pts], False, 235, th, cv2.LINE_AA)
    else:
        outline = np.concatenate([P(xs, upper), P(xs[::-1], lower[::-1])])
        cv2.fillPoly(lay, [outline], (40, 22, 75), cv2.LINE_AA)  # dark mouth inside
        cv2.fillPoly(alpha, [outline], 250, cv2.LINE_AA)
        # tongue: a pink ellipse at the bottom, clipped to the mouth
        tg = np.zeros((S, S), np.uint8)
        tc = P(np.array([0.0]), np.array([top_y + hgt * 0.95]))[0]
        cv2.ellipse(tg, tuple(int(v) for v in tc), (int(hw * 0.62), int(max(2, hgt * 0.55))), np.degrees(ang), 0, 360, 255, -1, cv2.LINE_AA)
        inside = np.zeros((S, S), np.uint8)
        cv2.fillPoly(inside, [outline], 255, cv2.LINE_AA)
        tg = (tg.astype(np.float32) * inside / 255 / 255)[..., None]
        lay = (lay * (1 - tg) + np.array([105, 100, 225]) * tg).astype(np.uint8)
        # upper teeth hint when wide open
        if open_ > 0.45:
            teeth = np.zeros((S, S), np.uint8)
            tt = P(xs * 0.7, upper * 0 + top_y + u * 0.01)
            cv2.polylines(teeth, [tt], False, 255, max(2, int(hgt * 0.16)), cv2.LINE_AA)
            tm = (teeth.astype(np.float32) * inside / 255 / 255 * 0.8)[..., None]
            lay = (lay * (1 - tm) + np.array([235, 238, 245]) * tm).astype(np.uint8)
        cv2.polylines(lay, [outline], True, lip_col, max(2, int(u * 0.014)), cv2.LINE_AA)
        cv2.polylines(alpha, [outline], True, 250, max(2, int(u * 0.014)), cv2.LINE_AA)
    lay = cv2.resize(lay, (2 * R, 2 * R), interpolation=cv2.INTER_AREA)
    al = cv2.resize(alpha, (2 * R, 2 * R), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    al = cv2.GaussianBlur(al, (0, 0), 0.6)[..., None] if al.ndim == 2 else cv2.GaussianBlur(al[..., 0], (0, 0), 0.6)[..., None]
    patch = (patch * (1 - al) + lay * al).astype(np.uint8)
    img[y0:y1, x0:x1] = patch
    return img


def process(n):
    src = os.path.join(ROOT, "assets", "clips", f"{n:02d}.mp4")
    voice = os.path.join(ROOT, "assets", "voice", f"{n:02d}.mp3")
    cap = cv2.VideoCapture(src)
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    sm, ext, ok = track(frames)
    open_, width = voice_curves(len(frames), voice)
    os.makedirs(os.path.join(ROOT, "assets", "clips", "talk"), exist_ok=True)
    out = os.path.join(ROOT, "assets", "clips", "talk", f"{n:02d}.mp4")
    H, W = frames[0].shape[:2]
    ff = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", out],
                          stdin=subprocess.PIPE)
    for i, f in enumerate(frames):
        if sm is not None:
            cx, cy, d, ang = sm[i]
            f = draw_mouth(f, (cx, cy), d, ang, open_[i], width[i], ext[i][0], ext[i][1])
            if DEBUG:
                cv2.putText(f, f"{i} ok={int(ok[i])} o={open_[i]:.2f}", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
        ff.stdin.write(f.tobytes())
    ff.stdin.close()
    ff.wait()
    print(f"{out}: {len(frames)} frames, eyes found in {ok.mean() * 100:.0f}%, speaking in {(open_ > 0.06).mean() * 100:.0f}%")


if __name__ == "__main__":
    which = [int(a) for a in sys.argv[1:]] or list(range(1, 8))
    for n in which:
        process(n)
