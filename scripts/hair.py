"""Sculpted hair: shells + layered locks + coiled buns, beards and mustaches.

Locks are tapered, flattened sweeps whose paths follow the skull along
meridians d(alpha, beta): alpha runs front -> over the top -> nape, beta tilts
the meridian toward the sides.  Every lock carries UVs so the hair material
cuts fine grooves *along* the lock (directional strands, no horizontal bands).
"""
import math
import random
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

from .core import TAU, catmull, sweep, smooth, gauss, spline_pw, frames
from . import materials as MT


class Scalp:
    def __init__(self, head):
        self.head = head
        skin = set(head._gv['skin'])
        bm = bmesh.new()
        # skull-only copy (no ears/lids) for ray casting
        vmap = {}
        for v in skin:
            vmap[v] = bm.verts.new(v.co)
        for f in head.bm.faces:
            if all(v in skin for v in f.verts):
                try:
                    bm.faces.new([vmap[v] for v in f.verts])
                except ValueError:
                    pass
        bm.normal_update()
        self.bvh = BVHTree.FromBMesh(bm)
        self.bm = bm
        f = head.f
        self.c = Vector((0, (head.depth_back(0.5) - head.depth_front(0.5)) * 0.5, 0.5))

    def dirv(self, a, b):
        a, b = math.radians(a), math.radians(b)
        return Vector((math.sin(a) * math.sin(b), -math.cos(a), math.sin(a) * math.cos(b)))

    def at(self, a, b, h=0.0):
        d = self.dirv(a, b)
        o = self.c + d * 2.0
        hit = self.bvh.ray_cast(o, -d)
        if hit[0] is None:
            return self.c + d * 0.4, d
        n = hit[1]
        if n.dot(d) < 0:
            n = -n
        return hit[0] + n * h, n


def lock(bm, scalp, ctrl, width, thick, mat, n=28, segs=10, taper=None, curl=None, sharp_tip=True):
    """ctrl: [(alpha, beta, height)] control points; width/thick head units.
    taper(t) -> scale; curl = (turns, radius, axis_sign) adds a hooked curl."""
    pts, nrm = [], []
    for a, b, h in ctrl:
        p, nn = scalp.at(a, b, h)
        pts.append(p)
        nrm.append(nn)
    path = catmull(pts, n)
    # interpolate normals by nearest control
    norms = []
    for i, p in enumerate(path):
        k = min(int(i / (n - 1) * (len(nrm) - 1) + 0.5), len(nrm) - 1)
        norms.append(nrm[k])
    if curl:
        turns, rad, sgn = curl
        T = (path[-1] - path[-2]).normalized()
        N = norms[-1]
        B = T.cross(N) * sgn
        c0 = path[-1] + N * rad
        extra = []
        m = 14
        for k in range(1, m + 1):
            th = turns * TAU * k / m
            rr = rad * (1 - 0.45 * k / m)
            extra.append(c0 - N * math.cos(th) * rr + T * math.sin(th) * rr + B * 0.002 * k)
            norms.append(N)
        path = path + extra
    tp = taper or (lambda t: (0.55 + 0.45 * math.sin(math.pi * min(1, t * 1.6) * 0.5)) *
                   (1 - smooth(0.6, 1.0, t) * (0.85 if sharp_tip else 0.4)))

    def rad(t):
        s = tp(t)
        return (thick * 0.5 * max(s, 0.25), width * 0.5 * max(s, 0.08))
    return sweep_n(bm, path, norms, rad, segs, mat)


def sweep_n(bm, path, norms, rad, segs, mat):
    """Sweep with an explicit outward-normal per sample (N = outward)."""
    uvl = bm.loops.layers.uv.verify()
    n = len(path)
    rings = []
    for i, p in enumerate(path):
        a = path[max(i - 1, 0)]
        b = path[min(i + 1, n - 1)]
        T = (b - a).normalized()
        N = norms[i] - T * norms[i].dot(T)
        if N.length < 1e-6:
            N = T.orthogonal()
        N.normalize()
        B = T.cross(N)
        t = i / (n - 1)
        ra, rb = rad(t)
        ring = []
        for j in range(segs):
            th = TAU * j / segs
            # lens cross-section: flatter underside so locks sit on the skull
            y = math.sin(th)
            x = math.cos(th)
            off = ra * (0.8 if x > 0 else 0.35)
            ring.append(bm.verts.new(p + N * (x * off) + B * (rb * y)))
        rings.append(ring)
    L = [0.0]
    for i in range(1, n):
        L.append(L[-1] + (path[i] - path[i - 1]).length)
    tot = L[-1] or 1
    for i in range(n - 1):
        for j in range(segs):
            j1 = (j + 1) % segs
            f = bm.faces.new((rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]))
            f.material_index = mat
            for lp, (uu, vv) in zip(f.loops, ((j / segs, L[i]), ((j + 1) / segs, L[i]),
                                              ((j + 1) / segs, L[i + 1]), (j / segs, L[i + 1]))):
                lp[uvl].uv = (uu, vv / tot * 4.0)
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        c = sum((v.co for v in ring), Vector()) / segs
        cv = bm.verts.new(c)
        for j in range(segs):
            j1 = (j + 1) % segs
            f = bm.faces.new((ring[j1], ring[j], cv) if rev else (ring[j], ring[j1], cv))
            f.material_index = mat
    return rings


def coil_bun(bm, center, axis, R, turns, tube, mat, squash=0.6):
    """Spiral 'snail' bun facing along axis."""
    axis = axis.normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    pts, norms = [], []
    m = int(30 * turns)
    for k in range(m + 1):
        t = k / m
        th = TAU * turns * t
        r = R * (1 - 0.82 * t)
        h = R * squash * (0.15 + 0.85 * math.sin(math.pi * (0.25 + 0.75 * t)) * 0.6) * (0.3 + 0.7 * t)
        p = center + (u * math.cos(th) + v * math.sin(th)) * r + axis * h
        pts.append(p)
        norms.append((p - center + axis * R * 0.3).normalized())

    def rad(t):
        s = (1 - 0.65 * t) * smooth(0.0, 0.08, t) ** 0.5
        return (tube * 0.75 * max(s, 0.3), tube * max(s, 0.2))
    return sweep_n(bm, pts, norms, rad, 12, mat)


def set_uv(bm, faces, fn):
    uvl = bm.loops.layers.uv.verify()
    for f in faces:
        for lp in f.loops:
            lp[uvl].uv = fn(lp.vert.co)


# --------------------------------------------------------------------- styles
def _hairline_field(hl, thick, sink=0.012, band=None, front_boost=0.0):
    """Shell thickness field from a hairline z(|theta deg|) table."""
    def field(co, n=None):
        x, y, z = co
        th = abs(math.degrees(math.atan2(x, -(y - 0.02))))
        zh = spline_pw(th, hl)
        s = smooth(zh - 0.012, zh + 0.012, z)
        if band:
            s *= 1 - smooth(band[0] - 0.012, band[0] + 0.012, z)
        t = spline_pw(z, thick)
        if front_boost:
            # pompadour mass: thick at the front top, thinning to the crown
            t += front_boost * gauss(th, 45) * smooth(zh, zh + 0.07, z) * (1 - smooth(0.0, 0.25, y + 0.1))
        return t * s - sink * (1 - s)
    return field


def build_hair(head, spec, coll):
    """Returns (hair BMesh owned by the head object, material list)"""
    style = spec['hair']['style']
    col = spec['hair']['color']
    grey = spec['hair'].get('grey', False)
    shell_m = MT.hair('%s_hair_shell' % spec['id'], col, freq=70.0, grey=grey)
    lock_m = MT.hair('%s_hair_lock' % spec['id'], col, freq=95.0, grey=grey)
    si = head.mi('hair_shell', shell_m)
    li = head.mi('hair_lock', lock_m)
    sc = Scalp(head)
    bm = head.bm
    rnd = random.Random(spec['id'])
    before = set(bm.verts)
    fn = globals()['_style_' + style]
    fn(head, spec, sc, bm, si, li, rnd)
    head.tag('hair', [v for v in bm.verts if v not in before])


def _shell_uv_swept(head, faces):
    c = Vector((0, 0.05, 0.25))
    set_uv(head.bm, faces, lambda co: (math.atan2(co.x, co.z - c.z), co.y * 2))


def _shell_uv_bun(head, faces, bun):
    axis = (bun - Vector((0, 0.04, 0.55))).normalized()
    u0 = axis.orthogonal().normalized()
    v0 = axis.cross(u0)

    def fn(co):
        d = (co - bun)
        return (math.atan2(d.dot(v0), d.dot(u0)), d.length)
    set_uv(head.bm, faces, fn)


def _faces_of(head, name):
    vs = set(head._gv.get(name, []))
    return [f for f in head.bm.faces if all(v in vs for v in f.verts)]


def _style_pompadour(head, spec, sc, bm, si, li, rnd):
    hl = [(0, 0.79), (25, 0.78), (45, 0.71), (62, 0.65), (74, 0.54), (84, 0.50), (91, 0.60),
          (118, 0.60), (135, 0.44), (160, 0.33), (180, 0.31)]
    head.shell('hair_shell_tmp', None, _hairline_field(
        hl, [(0.3, 0.016), (0.6, 0.034), (0.85, 0.06), (1, 0.07)], front_boost=0.08))
    faces = _faces_of(head, 'hair_shell_tmp')
    for f in faces:
        f.material_index = si
    _shell_uv_swept(head, faces)
    # pompadour: broad overlapping waves rising off the hairline, swept back and
    # slightly to the character's left, riding on the shell mass
    for b0 in range(-50, 54, 9):
        ph = rnd.uniform(0, TAU)
        def sway(a, b0=b0, ph=ph):
            return b0 * (1 - 0.25 * smooth(40, 140, a)) + 5 * math.sin(a / 24 + ph) + 8 * smooth(45, 90, a)
        lift = 0.085 * gauss(b0, 38) + 0.05
        ctrl = [(40, sway(40), -0.012), (52, sway(52), lift * 0.95), (72, sway(72), lift + 0.012),
                (98, sway(98), lift * 0.85), (128, sway(128), 0.06), (160, sway(160), 0.045)]
        lock(bm, sc, ctrl, 0.19 - 0.03 * abs(b0) / 50, 0.04, li)
    # crown and back layer converging toward the nape
    for b0 in range(-72, 76, 12):
        ph = rnd.uniform(0, TAU)
        ctrl = [(100, b0 * 0.6, 0.058), (130, b0 * 0.75 + 4 * math.sin(ph), 0.055),
                (165, b0 * 0.8, 0.042), (200, b0 * 0.55, 0.024), (222, b0 * 0.35, 0.008)]
        lock(bm, sc, ctrl, 0.15, 0.036, li)
    # short sides swept back above the ears
    for s_ in (1, -1):
        for k, b in enumerate((64, 73, 82)):
            ctrl = [(64 + k * 4, s_ * b, -0.01), (84, s_ * (b + 3), 0.034), (115, s_ * (b + 2), 0.036),
                    (150, s_ * (b - 8), 0.026), (178, s_ * (b - 22), 0.01)]
            lock(bm, sc, ctrl, 0.13, 0.032, li)
    # the forelock wave that curls down at the character's right temple
    ctrl = [(46, -30, 0.09), (50, -46, 0.1), (49, -58, 0.075), (46, -64, 0.045)]
    lock(bm, sc, ctrl, 0.12, 0.04, li, curl=(0.45, 0.03, -1))


def _style_curly(head, spec, sc, bm, si, li, rnd):
    hl = [(0, 0.80), (25, 0.79), (45, 0.72), (62, 0.66), (74, 0.55), (84, 0.50), (91, 0.62),
          (118, 0.60), (135, 0.42), (160, 0.30), (180, 0.28)]
    head.shell('hair_shell_tmp', None, _hairline_field(hl, [(0.3, 0.012), (0.6, 0.022), (0.85, 0.035), (1, 0.04)]))
    faces = _faces_of(head, 'hair_shell_tmp')
    for f in faces:
        f.material_index = si
    _shell_uv_swept(head, faces)
    # tousled top: short locks ending in curls, several layers
    for layer, (a0, h0) in enumerate(((45, 0.05), (70, 0.065), (100, 0.05), (135, 0.035))):
        for b0 in range(-60, 64, 13):
            b = b0 + rnd.uniform(-6, 6)
            a = a0 + rnd.uniform(-6, 6)
            ln = rnd.uniform(28, 40)
            ctrl = [(a, b, h0 * 0.4), (a + ln * 0.4, b + rnd.uniform(-8, 8), h0), (a + ln, b + rnd.uniform(-10, 10), h0 * 0.8)]
            lock(bm, sc, ctrl, rnd.uniform(0.07, 0.095), 0.04, li,
                 curl=(rnd.uniform(0.5, 0.9), rnd.uniform(0.022, 0.03), rnd.choice((-1, 1))))
    # back of head: shorter wavy locks toward the nape
    for b0 in range(-80, 84, 16):
        ctrl = [(150, b0, 0.03), (180, b0 * 0.9 + rnd.uniform(-5, 5), 0.025), (210, b0 * 0.7, 0.012)]
        lock(bm, sc, ctrl, 0.09, 0.03, li, curl=(0.4, 0.018, rnd.choice((-1, 1))))
    # forelock curl dropping onto the forehead
    ctrl = [(62, 14, 0.07), (48, 22, 0.06), (36, 26, 0.03)]
    lock(bm, sc, ctrl, 0.075, 0.035, li, curl=(0.8, 0.028, 1))
    for s in (1, -1):
        for b in (68, 78):
            ctrl = [(55, s * b, 0.012), (85, s * (b + 3), 0.025), (125, s * (b - 4), 0.02), (160, s * (b - 15), 0.01)]
            lock(bm, sc, ctrl, 0.08, 0.03, li, curl=(0.35, 0.015, s))


def _style_bald_sides(head, spec, sc, bm, si, li, rnd):
    # horseshoe band of silver hair from temple to temple around the back
    hl = [(0, 2.0), (55, 2.0), (66, 0.56), (80, 0.48), (92, 0.55), (120, 0.48), (150, 0.36), (180, 0.33)]
    top = [(0, 2.0), (60, 2.0), (70, 0.70), (100, 0.70), (140, 0.70), (180, 0.68)]

    def field(co, n=None):
        x, y, z = co
        th = abs(math.degrees(math.atan2(x, -(y - 0.02))))
        zl = spline_pw(th, hl)
        zt = spline_pw(th, top)
        s = smooth(zl - 0.012, zl + 0.012, z) * (1 - smooth(zt - 0.03, zt + 0.01, z))
        return 0.03 * s - 0.012 * (1 - s)
    head.shell('hair_shell_tmp', None, field)
    faces = _faces_of(head, 'hair_shell_tmp')
    for f in faces:
        f.material_index = si
    set_uv(bm, faces, lambda co: (co.z * 9.0, math.atan2(co.x, co.y)))
    # rolled wings over the ears, combed straight back to a centre line
    for s in (1, -1):
        for k, (b, h) in enumerate(((66, 0.075), (74, 0.085), (82, 0.075), (90, 0.055), (98, 0.04))):
            ctrl = [(62 + k * 3, s * b, 0.01), (82, s * (b + 2), h), (118, s * (b + 2), h * 0.95),
                    (150, s * (b - 6), h * 0.6), (176, s * (b - 30) * 0.4, 0.02)]
            lock(bm, sc, ctrl, 0.085, 0.05, li, n=30)
    # sideburn tufts
    for s in (1, -1):
        ctrl = [(62, s * 84, 0.01), (66, s * 88, 0.018), (70, s * 92, 0.01)]
        lock(bm, sc, ctrl, 0.05, 0.03, li)


def _bun_point(head, sc, a, b, h):
    p, n = sc.at(a, b, h)
    return p, n


def _style_bun_center(head, spec, sc, bm, si, li, rnd):
    """Young patient: centre part, smooth hair over the ears into a low bun,
    light-blue headband."""
    hl = [(0, 0.82), (18, 0.80), (40, 0.74), (62, 0.62), (78, 0.48), (95, 0.40), (130, 0.30), (180, 0.24)]
    head.shell('hair_shell_tmp', None, _hairline_field(hl, [(0.2, 0.02), (0.6, 0.028), (1, 0.03)]))
    faces = _faces_of(head, 'hair_shell_tmp')
    for f in faces:
        f.material_index = si
    bun, bn = _bun_point(head, sc, 205, 0, 0.08)
    _shell_uv_bun(head, faces, bun)
    _part_and_waves(head, spec, sc, bm, li, rnd, bun_ab=(205, 0), depth=0.012)
    coil_bun(bm, bun, bn, 0.10, 2.2, 0.07, li, squash=0.7)
    hb = spec['hair'].get('headband')
    if hb:
        _headband(head, spec, sc, bm, hb)


def _style_bun_swirl(head, spec, sc, bm, si, li, rnd):
    """Doctor: centre part, volume over the upper ears, snail bun at the nape."""
    hl = [(0, 0.80), (18, 0.79), (40, 0.73), (62, 0.60), (78, 0.50), (95, 0.44), (130, 0.30), (180, 0.25)]
    head.shell('hair_shell_tmp', None, _hairline_field(hl, [(0.2, 0.02), (0.5, 0.04), (0.75, 0.035), (1, 0.03)]))
    faces = _faces_of(head, 'hair_shell_tmp')
    for f in faces:
        f.material_index = si
    bun, bn = _bun_point(head, sc, 200, 18, 0.09)
    _shell_uv_bun(head, faces, bun)
    _part_and_waves(head, spec, sc, bm, li, rnd, bun_ab=(200, 18), depth=0.02, side_volume=0.035)
    coil_bun(bm, bun, bn, 0.12, 2.6, 0.075, li, squash=0.75)


def _style_waves_bun(head, spec, sc, bm, si, li, rnd):
    """Elderly lady (designed from the brief): soft silver waves, low bun."""
    hl = [(0, 0.80), (20, 0.79), (42, 0.72), (62, 0.60), (78, 0.50), (95, 0.44), (130, 0.30), (180, 0.25)]
    head.shell('hair_shell_tmp', None, _hairline_field(hl, [(0.2, 0.02), (0.5, 0.04), (0.8, 0.045), (1, 0.04)]))
    faces = _faces_of(head, 'hair_shell_tmp')
    for f in faces:
        f.material_index = si
    bun, bn = _bun_point(head, sc, 198, 0, 0.09)
    _shell_uv_bun(head, faces, bun)
    # side-parted marcel waves
    for s in (1, -1):
        for k in range(7):
            b = s * (8 + k * 11)
            ph = k * 0.9
            ctrl = [(44 + k * 2, b, 0.02)]
            for a in (60, 80, 100, 125, 150, 175, 195):
                ctrl.append((a, b * (1 - (a - 44) / 300) + 7 * math.sin(a / 14 + ph),
                             0.03 + 0.02 * math.sin(a / 14 + ph) ** 2))
            lock(bm, sc, ctrl, 0.1, 0.04, li, n=34)
    coil_bun(bm, bun, bn, 0.11, 2.4, 0.07, li, squash=0.7)


def _part_and_waves(head, spec, sc, bm, li, rnd, bun_ab, depth=0.015, side_volume=0.0):
    """Thin flattened locks from a centre part to the bun (sculpted strands)."""
    ab, bb = bun_ab
    for s in (1, -1):
        for k in range(9):
            b0 = s * (4 + k * 10)
            h_side = side_volume * gauss(abs(b0) - 75, 18)
            ctrl = [(40 + k * 1.5, b0 * 0.25, 0.006), (60, b0 * 0.7, depth + h_side * 0.5),
                    (95, b0, depth + h_side), (140, b0 * 0.85, depth + h_side * 0.6),
                    (175, (b0 * 0.55 + bb * 0.45), depth * 0.8), (ab - 6, bb + b0 * 0.12, depth * 0.4)]
            lock(bm, sc, ctrl, 0.075 + 0.02 * rnd.random(), 0.022, li, n=32, sharp_tip=False)


def _headband(head, spec, sc, bm, hb):
    mat = MT.fabric('%s_headband' % spec['id'], hb['color'], weave=1600, sheen=0.4, bump=0.25)
    mi = head.mi('headband', mat)
    # wide band hugging the hair from behind one ear over the crown to the other
    n = 36
    rows = []
    for i in range(n + 1):
        b = -100 + 200 * i / n
        row = []
        for j in range(7):
            a = hb['a0'] + (hb['a1'] - hb['a0']) * j / 6
            # band follows the front of the head, a touch lower at the sides
            aa = a + 12 * (abs(b) / 100) ** 2
            p, nn = sc.at(aa, b, 0.034 + 0.004 * math.sin(math.pi * j / 6))
            row.append(bm.verts.new(p))
        rows.append(row)
    uvl = bm.loops.layers.uv.verify()
    faces = []
    for i in range(n):
        for j in range(6):
            f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
            f.material_index = mi
            faces.append(f)
            for lp, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (u * 0.02, v * 0.02)
    # thickness: inner surface
    res = bmesh.ops.duplicate(bm, geom=faces)
    dv = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
    df = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
    for v in dv:
        d = (v.co - sc.c).normalized()
        v.co -= d * 0.012
    bmesh.ops.reverse_faces(bm, faces=df)
    head.tag('headband', [v for r in rows for v in r] + dv)


# --------------------------------------------------------------------- facial hair
def beard(head, spec):
    bd = spec.get('beard')
    if not bd:
        return
    f = head.f
    mz, mw = f['mouth']['z'], f['mouth']['w']
    mat = MT.hair('%s_beard' % spec['id'], bd['color'], freq=160.0, rough=0.45,
                  grey=bd.get('grey', False))
    kind = bd['kind']

    def jaw_dist(co):
        # distance (head units) above the lower outline of the head (front view)
        x, y, z = co
        return z

    if kind == 'goatee_strap':
        # explicit jaw curve: chin -> under the ear, sampled on the skin
        jaw = []
        for i in range(25):
            t = i / 24
            zt = 0.03 + 0.33 * t ** 1.25
            th = math.radians(8 + 84 * t ** 0.8)
            for sd in (1, -1):
                p = head.section(zt, th * sd)
                p += head.features(p)
                jaw.append(p)

        def jd(co):
            q = min(jaw, key=lambda q: (co - q).length_squared)
            return (co - q).length, co.z - q.z

        def field(co, n):
            x, y, z = co
            if y > 0.12:
                return -0.01
            ax = abs(x)
            dd, dz = jd(co)
            w = 0.085 if dz > 0 else 0.03          # grows up onto the lower cheek, short under the jaw
            strap = 1 - smooth(w, w + 0.016, dd)
            strap *= 1 - smooth(0.36, 0.40, z)
            # keep the lips and the skin beside the mouth clear
            strap *= 1 - (1 - smooth(mw * 0.95, mw * 1.25, ax)) * smooth(mz - 0.045, mz - 0.025, z)
            # chin goatee: from just below the lower lip down over the chin
            wg = mw * (0.55 + 0.3 * smooth(0.02, mz - 0.05, z))
            ztop = mz - 0.032 - 0.025 * (ax / mw) ** 2
            goat = (1 - smooth(wg * 0.85, wg, ax)) * (1 - smooth(ztop - 0.01, ztop, z)) * (1 - smooth(-0.02, 0.05, y))
            # thin connectors from the mustache ends down to the goatee
            conn = (1 - smooth(0.006, 0.011, abs(ax - mw * 0.98))) * (1 - smooth(mz + 0.02, mz + 0.035, z)) * \
                smooth(-0.2, 0.2, -n.y)
            s = max(goat, strap, conn)
            return bd['thick'] * s - 0.008 * (1 - s)
    elif kind == 'full_short':
        def field(co, n=None):
            x, y, z = co
            if y > 0.1:
                return -0.01
            ax = abs(x)
            # covers cheeks below a soft cheek line, chin and jaw, leaves lips clear
            cheek_line = 0.36 - 0.12 * (1 - min(1, ax / 0.3))
            s = 1 - smooth(cheek_line - 0.01, cheek_line + 0.02, z)
            lips = gauss(ax / (mw * 1.3), 0.6) * gauss((z - mz) / 0.035, 0.7)
            s *= 1 - smooth(0.25, 0.55, lips)
            s *= smooth(-0.05, 0.05, -y + 0.06)
            return bd['thick'] * s - 0.008 * (1 - s)
    head.shell('beard', mat, field)
    faces = _faces_of(head, 'beard')
    set_uv(head.bm, faces, lambda co: (co.x * 40, co.z * 3))


def mustache(head, spec):
    ms = spec.get('mustache')
    if not ms:
        return
    f = head.f
    mz, mw = f['mouth']['z'], f['mouth']['w']
    mat = MT.hair('%s_mustache' % spec['id'], ms['color'], freq=120.0, rough=0.4,
                  grey=ms.get('grey', False))
    mi = head.mi('mustache', mat)
    bvh = BVHTree.FromBMesh(head.bm)
    before = set(head.bm.verts)
    for s in (1, -1):
        pts, nrm = [], []
        for i in range(16):
            t = i / 15
            x = s * (0.004 + t * mw * ms['span'])
            z = mz + ms['z'] + ms['droop'] * (t ** 2) * -1 + ms.get('flip', 0) * smooth(0.7, 1.0, t)
            hit = bvh.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))
            p = hit[0] if hit[0] else Vector((x, -0.3, z))
            n = hit[1] if hit[0] else Vector((0, -1, 0))
            if n.y > 0:
                n = -n
            pts.append(p)
            nrm.append(n)
        th = ms['thick']
        wd = ms['width']

        def rad(t, th=th, wd=wd):
            k = math.sin(math.pi * min(1.0, 0.15 + t * 0.95)) ** 0.6
            return (th * 0.5 * max(k, 0.2), wd * 0.5 * max(k, 0.15))
        rings = sweep_n(head.bm, pts, nrm, rad, 10, mi)
        if ms.get('curl'):
            pass
    head.tag('mustache', [v for v in head.bm.verts if v not in before])
