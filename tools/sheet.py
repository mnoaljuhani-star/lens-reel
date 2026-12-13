"""Contact sheet: python3 tools/sheet.py OUT.png COLS IMG [IMG ...] (labels = file names)."""
import os
import sys
from PIL import Image, ImageDraw

out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ims = [Image.open(f).convert('RGB') for f in files]
w = min(i.width for i in ims)
ims = [i.resize((w, int(i.height * w / i.width))) for i in ims]
h = max(i.height for i in ims)
rows = (len(ims) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 22)), (30, 30, 30))
d = ImageDraw.Draw(S)
for k, (im, f) in enumerate(zip(ims, files)):
    x, y = (k % cols) * w, (k // cols) * (h + 22)
    S.paste(im, (x, y + 22))
    d.text((x + 4, y + 5), os.path.splitext(os.path.basename(f))[0], fill=(230, 230, 230))
S.save(out)
print(out)
