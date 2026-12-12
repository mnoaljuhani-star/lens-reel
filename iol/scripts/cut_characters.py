"""Crop the FRONT pose from each character sheet and remove the background with rembg (isnet).

Writes assets/char_<type>.png (trimmed, transparent), its position on the sheet in src/chars.json,
and a clean plate assets/plates/<type>.png: the sheet with only the front pose painted out
(operating room, glass case, lighting and the shelf reflection are kept as they are), so the
animated cutout can move on its original spot without a second copy showing behind it.
Characters are only cut out, never redrawn.
"""
import json
import os

import cv2
import numpy as np
from PIL import Image
from rembg import new_session, remove
from scipy import ndimage

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SHEETS = os.path.join(ROOT, "assets", "sheets")
OUT = os.path.join(ROOT, "assets")

# (left, top, right, bottom) of the FRONT pose on each 1672x941 sheet; bottom stops at the shoe soles
CROPS = {
    "monofocal": (60, 120, 590, 705),
    "multifocal": (90, 110, 560, 730),
    "edof": (80, 120, 590, 690),
    "toric": (110, 140, 590, 705),
    "bluelight": (50, 100, 500, 720),
    "lal": (120, 160, 560, 725),
}

# the "Front" label pill under the front pose (sheet px) — painted out of the plate; the other
# poses and their labels sit outside the 1080-wide crop
LABELS = {
    "monofocal": (228, 742, 406, 810),
    "multifocal": (178, 782, 390, 850),
    "edof": (210, 722, 388, 780),
    "toric": (240, 764, 410, 822),
    "bluelight": (180, 776, 380, 842),
    "lal": (212, 779, 396, 842),
}

session = new_session("isnet-general-use")
os.makedirs(os.path.join(OUT, "plates"), exist_ok=True)
pos = {}
for name, box in CROPS.items():
    src = Image.open(os.path.join(SHEETS, f"{name}.png")).convert("RGB").crop(box)
    cut = remove(src, session=session, post_process_mask=True)
    a = np.array(cut)
    alpha = a[..., 3]
    # keep the main body plus any sizeable part attached to it (drop stray bits of shelf / neighbours)
    lab, n = ndimage.label(alpha > 40)
    if n > 1:
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        keep = [i + 1 for i, s in enumerate(sizes) if s >= max(sizes) * 0.02]
        a[..., 3] = np.where(np.isin(lab, keep), alpha, 0)
    img = Image.fromarray(a)
    bb = img.getbbox()
    img = img.crop(bb)
    img.save(os.path.join(OUT, f"char_{name}.png"))
    x, y = box[0] + bb[0], box[1] + bb[1]
    pos[name] = {"x": x, "y": y, "w": img.width, "h": img.height}

    sheet = cv2.imread(os.path.join(SHEETS, f"{name}.png"))
    mask = np.zeros(sheet.shape[:2], np.uint8)
    mask[box[1]:box[3], box[0]:box[2]] = (a[..., 3] > 8).astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((15, 15), np.uint8))
    lx0, ly0, lx1, ly1 = LABELS[name]
    mask[ly0:ly1, lx0:lx1] = 255
    plate = cv2.inpaint(sheet, mask, 9, cv2.INPAINT_TELEA)
    cv2.imwrite(os.path.join(OUT, "plates", f"{name}.png"), plate)
    print(name, pos[name])

with open(os.path.join(ROOT, "src", "chars.json"), "w") as f:
    json.dump(pos, f, indent=2)
