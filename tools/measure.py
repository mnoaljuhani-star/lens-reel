"""Silhouette measurements of the reference sheets (system python + PIL).

For each reference, the background colour is sampled at the corners, the
foreground mask is split into figures by empty columns, and for the FIRST
(front) figure a width profile is taken. All values are fractions of the
figure's pixel height (top of hair = 0, sole = 1 measured downward), so they
are resolution independent. Prints a Markdown table."""
import sys
from PIL import Image

REFS = [('doctor_male', 'references/ref_doctor_male.png'),
        ('doctor_female', 'references/ref_doctor_female.png'),
        ('patient_female_young', 'references/ref_patient_female_young.png'),
        ('patient_male_young', 'references/ref_patient_male_young.png'),
        ('patient_male_elderly', 'references/ref_patient_male_elderly.png')]


def mask(im):
    im = im.convert('RGB')
    w, h = im.size
    px = im.load()
    M = []
    for y in range(h):
        # per-row background (gradient backdrops): mean of the outer 3% at both edges
        e = max(2, w // 33)
        cs = [px[x, y] for x in list(range(e)) + list(range(w - e, w))]
        bg = tuple(sum(c[i] for c in cs) / len(cs) for i in range(3))
        M.append([max(abs(px[x, y][i] - bg[i]) for i in range(3)) > 40 for x in range(w)])
    return M, w, h


def figures(M, w, h):
    # split on columns that are empty in the upper 85% (floor shadows join the figures)
    cols = [sum(M[y][x] for y in range(int(h * 0.85))) > 3 for x in range(w)]
    out, x = [], 0
    while x < w:
        if cols[x]:
            x0 = x
            while x < w and cols[x]:
                x += 1
            if x - x0 > w * 0.05:
                out.append((x0, x))
        x += 1
    return out


def profile(M, x0, x1, h):
    rows = [y for y in range(h) if any(M[y][x0:x1])]
    top, bot = rows[0], rows[-1]
    H = bot - top
    widths = {}
    for f in [i / 100 for i in range(0, 101)]:
        y = min(bot, int(top + f * H))
        xs = [x for x in range(x0, x1) if M[y][x]]
        widths[round(f, 2)] = (xs[-1] - xs[0]) / H if xs else 0.0
    return H, widths


def main():
    print('| character | figure px | head width @0.08 | narrowest neck 0.14-0.24 (at) | shoulders @0.24 | hips @0.50 | width @0.70 | feet @0.97 |')
    print('|---|---|---|---|---|---|---|---|')
    for cid, path in REFS:
        im = Image.open(path)
        s = 600 / im.height
        im = im.resize((int(im.width * s), 600))
        M, w, h = mask(im)
        figs = figures(M, w, h)
        if not figs:
            continue
        H, W = profile(M, *figs[0], h)
        neck = min((W[f], f) for f in W if 0.14 <= f <= 0.24)
        print('| %s | %d | %.3f | %.3f (%.2f) | %.3f | %.3f | %.3f | %.3f |' % (
            cid, H, W[0.08], neck[0], neck[1], W[0.24], W[0.5], W[0.7], W[0.97]))


main()
