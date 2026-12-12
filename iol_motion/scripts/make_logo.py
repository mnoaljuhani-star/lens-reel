"""Turn the doctor's logo (grey on black JPEG) into a navy logo with a transparent background."""
import sys
import numpy as np
from PIL import Image

src = sys.argv[1] if len(sys.argv) > 1 else "assets/logo_source.jpg"
img = np.asarray(Image.open(src).convert("L")).astype(np.float32)
alpha = np.clip((img - 12) / (img.max() * 0.9 - 12), 0, 1)
navy = (28, 46, 94)
out = np.zeros((*img.shape, 4), np.uint8)
out[..., 0], out[..., 1], out[..., 2] = navy
out[..., 3] = (alpha * 255).astype(np.uint8)
im = Image.fromarray(out)
im = im.crop(im.getbbox())
im.save("assets/logo_navy.png")
print("assets/logo_navy.png", im.size)
