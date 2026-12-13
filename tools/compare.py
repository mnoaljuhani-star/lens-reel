"""Side-by-side comparison strips: reference crop | our renders (system python + PIL).

usage: python3 tools/compare.py <char_id> <tag> [view ...]
"""
import os, sys
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = {  # file, crop box of the front + three-quarter + profile figures
    'doctor_male': ('ref_doctor_male.png', (0, 0, 760, 1024)),
    'doctor_female': ('ref_doctor_female.png', (0, 0, 640, 760)),
    'patient_female_young': ('ref_patient_female_young.png', (0, 0, 760, 1024)),
    'patient_male_young': ('ref_patient_male_young.png', (0, 0, 760, 680)),
    'patient_male_elderly': ('ref_patient_male_elderly.png', (0, 0, 700, 941)),
    'patient_female_elderly': (None, None),
}
cid, tag = sys.argv[1], sys.argv[2]
views = sys.argv[3:] or ['front', 'front_three_quarter', 'left_profile', 'face_closeup']
H = 960
tiles = []
f, box = REF[cid]
if f:
    im = Image.open(os.path.join(ROOT, 'references', f)).convert('RGB').crop(box)
    im = im.resize((int(im.width * H / im.height), H))
    tiles.append(('reference', im))
for v in views:
    p = os.path.join(ROOT, 'checks', cid, '%s_%s.png' % (tag, v))
    if os.path.exists(p):
        im = Image.open(p).convert('RGB')
        im = im.resize((int(im.width * H / im.height), H))
        tiles.append((v, im))
W = sum(t[1].width for t in tiles) + 10 * (len(tiles) - 1)
out = Image.new('RGB', (W, H + 30), (40, 40, 40))
x = 0
d = ImageDraw.Draw(out)
for name, im in tiles:
    out.paste(im, (x, 30))
    d.text((x + 6, 8), name, fill=(240, 240, 240))
    x += im.width + 10
dst = os.path.join(ROOT, 'checks', cid, '%s_compare.png' % tag)
out.save(dst)
print(dst)
