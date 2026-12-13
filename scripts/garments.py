"""Fitted garments, shoes and accessories.

Garments are lofted from the body radii plus ease, given real thickness with
Solidify, and skinned with the same bone segments as the body so they follow
every movement.  Small parts (buttons, pens, badge, stethoscope...) are
rigid-parented to the nearest bone.
"""
import math
import bmesh
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

from .core import (TAU, smooth, gauss, lerp, catmull, sweep, tube, obj_from_bm, solidify,
                   uv_sphere, grid_surface, _flat, spline_pw)
from . import materials as MT


# ------------------------------------------------------------------ torso profile
def torso_radii(spec, J):
    """Body (rx, ry) as a function of z (metres) from the skin graph."""
    H = spec['H']
    r = spec['body']['radii']
    pts = [(J['pelvis'].z, r['pelvis']), ((J['pelvis'].z + J['waist'].z) / 2, r['belly']),
           (J['waist'].z, r['waist']), (J['chest'].z, r['chest']), (J['chest_top'].z, r['chest_top'])]
    def f(z):
        rx = spline_pw(z, [(p[0], p[1][0] * H) for p in pts])
        ry = spline_pw(z, [(p[0], p[1][1] * H) for p in pts])
        return rx, ry
    return f


def loft(bm, sections, segs=64, mat=0, gap=None, uv_metric=True):
    """sections: [(z, rx, ry_front, ry_back, cy, gap_half_deg)] bottom->top.
    Angle 0 = front (-Y).  With a front gap the ring is open."""
    uvl = bm.loops.layers.uv.verify()
    # sleeve tag layers up front: adding a layer later would invalidate these verts
    bm.verts.layers.int.get('sleeve') or bm.verts.layers.int.new('sleeve')
    bm.verts.layers.float.get('sleeve_s') or bm.verts.layers.float.new('sleeve_s')
    uvl = bm.loops.layers.uv.verify()
    rows = []
    for (z, rx, ryf, ryb, cy, g) in sections:
        g = math.radians(g)
        row = []
        for j in range(segs + (1 if g > 0 else 0)):
            if g > 0:
                a = g + (TAU - 2 * g) * j / segs
            else:
                a = TAU * j / segs
            s_, c_ = math.sin(a), math.cos(a)
            ry = ryf if c_ > 0 else ryb
            # slightly squarer than an ellipse (garments hang off shoulders/hips)
            e = 0.85
            x = rx * math.copysign(abs(s_) ** e, s_)
            y = -ry * math.copysign(abs(c_) ** e, c_) + cy
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    open_ = sections[0][5] > 0
    n = len(rows[0])
    vlen = [0.0]
    for i in range(1, len(sections)):
        vlen.append(vlen[-1] + abs(sections[i][0] - sections[i - 1][0]))
    faces = []
    for i in range(len(rows) - 1):
        for j in range(n - 1 if open_ else n):
            j1 = (j + 1) % n
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mat
            faces.append(f)
            R = (sections[i][1] + sections[i][2]) * 0.5
            for lp, (jj, ii) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                lp[uvl].uv = (jj / segs * TAU * R, vlen[ii])
    return rows, faces


def limb_sleeve(bm, pts, radii, segs=24, mat=0, flare_end=1.0, side=0):
    """Sweep along joint points with per-point radius list."""
    path = catmull(pts, max(12, len(pts) * 6))
    if side:
        # layers must exist before verts are referenced (adding one invalidates refs)
        bm.verts.layers.int.get('sleeve') or bm.verts.layers.int.new('sleeve')
        bm.verts.layers.float.get('sleeve_s') or bm.verts.layers.float.new('sleeve_s')
    def rad(t):
        k = t * (len(radii) - 1)
        i = min(int(k), len(radii) - 2)
        rr = lerp(radii[i], radii[i + 1], k - i)
        return (rr, rr)
    rings = sweep(bm, path, rad, segs=segs, mat=mat, cap=False)
    uvl = bm.loops.layers.uv.verify()
    if side:
        # tag sleeve vertices: side (1 L / 2 R) and metres from the sleeve root
        lay = bm.verts.layers.int.get('sleeve') or bm.verts.layers.int.new('sleeve')
        lay_s = bm.verts.layers.float.get('sleeve_s') or bm.verts.layers.float.new('sleeve_s')
        L = [0.0]
        for i in range(1, len(path)):
            L.append(L[-1] + (path[i] - path[i - 1]).length)
        for i, ring in enumerate(rings):
            k = min(int(round(i / max(len(rings) - 1, 1) * (len(path) - 1))), len(path) - 1)
            for v in ring:
                v[lay] = side
                v[lay_s] = L[k]
    return rings


def stitch_line(bm, pts, mat, dash=0.006, gap=0.004, r=0.0007):
    """Visible top-stitching: short dashes along a polyline."""
    path = catmull(pts, max(8, len(pts) * 8))
    L = [0.0]
    for i in range(1, len(path)):
        L.append(L[-1] + (path[i] - path[i - 1]).length)
    s = 0.0
    total = L[-1]
    def at(d):
        for i in range(1, len(L)):
            if L[i] >= d:
                t = (d - L[i - 1]) / max(L[i] - L[i - 1], 1e-9)
                return path[i - 1].lerp(path[i], t)
        return path[-1]
    while s + dash < total:
        a, b = at(s), at(s + dash)
        tube(bm, [a, b], r, segs=4, mat=mat)
        s += dash + gap


def project(bvh, p, d, off):
    hit = bvh.ray_cast(p - d * 0.3, d)
    if hit[0] is None:
        # ray slipped through an opening: snap to the closest surface point
        q = p + d * (d.length * 0.45 / max(d.length, 1e-9))
        nh = bvh.find_nearest(q)
        if nh[0] is None:
            return p, -d
        n = nh[1] if nh[1].dot(d) < 0 else -nh[1]
        return nh[0] + n * off, n
    n = hit[1]
    if n.dot(d) > 0:
        n = -n
    return hit[0] + n * off, n


# ------------------------------------------------------------------ garment pieces
class Wardrobe:
    def __init__(self, spec, J, coll):
        self.spec = spec
        self.J = J
        self.H = spec['H']
        self.coll = coll
        self.tr = torso_radii(spec, J)
        self.objs = []          # (object, mode) mode: 'skin' | (bone,) rigid
        self.lib = MT.library()

    def add(self, bm, name, mats, mode='skin', thick=None, sub=1, **kw):
        ob = obj_from_bm(bm, '%s_%s' % (self.spec['id'], name), self.coll, mats)
        if thick:
            solidify(ob, thick, offset=1.0)
        if sub:
            m = ob.modifiers.new('Subdivision', 'SUBSURF')
            m.levels = m.render_levels = sub
        self.objs.append((ob, mode, kw))
        return ob

    # ---------------------------------------------------------------- torso garment
    def torso_sections(self, z0, z1, ease, flare=0.0, n=24, front_gap=None, neck=None, cy=0.0,
                       shoulder_pad=0.0):
        """Sections from z0 (hem) to z1 (shoulder line)."""
        H = self.H
        J = self.J
        secs = []
        zs = J['chest_top'].z
        for i in range(n + 1):
            t = i / n
            z = lerp(z0, z1, t)
            zc = min(max(z, J['pelvis'].z - 0.03 * H), zs)
            rx, ry = self.tr(zc)
            below = max(0.0, J['pelvis'].z - z)
            fl = flare * below
            # shoulders: widen to cover the deltoids
            sh = smooth(J['chest'].z, zs, z)
            rx2 = rx + ease + fl + sh * (shoulder_pad + 0.018 * H)
            ry2f = ry + ease + fl * 0.6
            ry2b = ry + ease + fl * 0.8
            # over the shoulder top the section narrows toward the neck
            top = smooth(zs - 0.004 * H, z1, z)
            rx2 = lerp(rx2, self.spec['body']['shoulder_w'] * H * 1.05, top)
            ry2f = lerp(ry2f, ry * 0.75, top)
            ry2b = lerp(ry2b, ry * 0.75, top)
            g = front_gap(z) if front_gap else 0.0
            secs.append((z, rx2, ry2f, ry2b, cy + J['chest'].y * 0, g))
        return secs

    def neck_cut(self, rows, neck_fn, z_from):
        """Lower the top rows to form a neckline: neck_fn(angle) -> depth (m)."""
        pass

    # ---------------------------------------------------------------- scrubs
    def scrubs(self, color):
        H, J = self.H, self.J
        mat = MT.fabric('%s_scrubs' % self.spec['id'], color, weave=1400, rough=0.8, sheen=0.08)
        # top: V-neck, short sleeves, to the hips
        bm = bmesh.new()
        z_hem = J['pelvis'].z - 0.045 * H
        z_top = J['shoulder_L'].z + 0.012 * H
        secs = self.torso_sections(z_hem, z_top, 0.010 * H, n=26)
        rows, faces = loft(bm, secs, segs=72)
        self._vneck(bm, rows, depth=0.085 * H, width_deg=26)
        self._sleeves(bm, 0, ease=0.004 * H, length=0.42, flare=0.002 * H)
        self.add(bm, 'scrub_top', [mat], thick=0.0025 * H)
        self.trousers(color, name='scrub_trousers', mat=mat)

    def _vneck(self, bm, rows, depth, width_deg):
        """Carve a V neckline into the top rows of a torso loft (front)."""
        H = self.H
        top_z = rows[-1][0].co.z
        for row in rows:
            for v in row:
                a = math.degrees(math.atan2(v.co.x, -v.co.y))
                if abs(a) < width_deg * 1.6 and v.co.y < 0:
                    k = max(0.0, 1 - abs(a) / (width_deg * 1.6))
                    lim = top_z - depth * k ** 1.2
                    if v.co.z > lim:
                        v.co.z = lim + (v.co.z - lim) * 0.05
        # neck hole around the back: gentle scoop
        for v in rows[-1]:
            v.co.x *= 0.92

    def _sleeves(self, bm, mat, ease, length, flare=0.0, cuff=None):
        """Sleeves from the shoulder along the arm. length = fraction of the
        arm (shoulder->wrist) covered."""
        J = self.J
        r = self.spec['body']['radii']
        H = self.H
        for S in ('L', 'R'):
            sh, el, wr = J['shoulder_' + S], J['elbow_' + S], J['wrist_' + S]
            inner = J['chest_top'].lerp(sh, 0.55)
            Lua = (el - sh).length
            Lfa = (wr - el).length
            tot = Lua + Lfa
            L = tot * length
            pts = [inner, sh]
            rad = [r['shoulder'] * H * 1.05 + ease * 0.8, r['shoulder'] * H + ease * 0.9]
            if L <= Lua:
                pts.append(sh.lerp(el, L / Lua))
                rad.append(lerp(r['shoulder'], r['elbow'], L / Lua) * H + ease + flare)
            else:
                pts.append(el)
                rad.append(r['elbow'] * H + ease)
                pts.append(el.lerp(wr, (L - Lua) / Lfa))
                rad.append(lerp(r['elbow'], r['wrist'][0], (L - Lua) / Lfa) * H + ease + flare)
            limb_sleeve(bm, pts, rad, segs=28, mat=mat, side=1 if S == 'L' else 2)
            if cuff:
                d = (pts[-1] - pts[-2]).normalized()
                c0 = pts[-1] - d * cuff[0]
                rings = tube(bm, [c0, pts[-1] + d * 0.002], rad[-1] * 1.04 + 0.0015, segs=28, mat=cuff[1], cap=False)
                lay = bm.verts.layers.int.get('sleeve')
                lay_s = bm.verts.layers.float.get('sleeve_s')
                if lay is not None:
                    for rg in rings:
                        for v in rg:
                            v[lay] = 1 if S == 'L' else 2
                            v[lay_s] = 1.0

    # ---------------------------------------------------------------- trousers
    def trousers(self, color, name='trousers', mat=None, hem_ease=0.014):
        H, J = self.H, self.J
        r = self.spec['body']['radii']
        mat = mat or MT.fabric('%s_%s' % (self.spec['id'], name), color, weave=1300, rough=0.82, sheen=0.3)
        bm = bmesh.new()
        z_top = J['waist'].z + 0.005 * H
        z_crotch = J['hip_L'].z - 0.07 * H
        secs = []
        for i in range(9):
            z = lerp(z_crotch, z_top, i / 8)
            rx, ry = self.tr(min(z, J['waist'].z))
            secs.append((z, rx + 0.012 * H, ry + 0.01 * H, ry + 0.014 * H, 0.0, 0))
        loft(bm, secs, segs=64)
        for S in ('L', 'R'):
            hp, kn, an = J['hip_' + S], J['knee_' + S], J['ankle_' + S]
            top = hp + Vector((0, 0, 0.0))
            pts = [top, hp.lerp(kn, 0.5), kn, kn.lerp(an, 0.5), an + Vector((0, 0, -0.012 * H))]
            e = hem_ease * H
            rad = [r['thigh'] * H + 0.016 * H, r['thigh_mid'] * H + e * 1.2, r['knee'] * H + e * 1.6,
                   r['calf'] * H + e * 1.2, r['ankle'] * H + e * 1.9]
            limb_sleeve(bm, pts, rad, segs=36)
        # waistband
        rx, ry = self.tr(J['waist'].z)
        ob = self.add(bm, name, [mat], thick=0.0022 * H)
        return ob

    # ---------------------------------------------------------------- doctor coat
    def doctor_coat(self, color):
        H, J = self.H, self.J
        sid = self.spec['id']
        mat = MT.fabric('%s_coat' % sid, color, weave=1100, rough=0.72, sheen=0.3, bump=0.12)
        thread = MT.principled('%s_thread' % sid, '#e2e1dc', rough=0.6)
        btn = MT.principled('%s_button' % sid, '#f4f3ee', rough=0.25, coat=0.6)
        bm = bmesh.new()
        hem = 0.30 * H if sid == 'doctor_male' else 0.31 * H
        z_top = J['shoulder_L'].z + 0.016 * H
        break_z = J['chest'].z - 0.01 * H

        def gap(z):
            # open coat: narrow below the break point, V above it
            v = smooth(break_z, z_top, z)
            return 16 + 30 * v ** 0.9
        secs = self.torso_sections(hem, z_top, 0.02 * H, flare=0.10, n=30, front_gap=gap,
                                   shoulder_pad=0.004 * H)
        rows, faces = loft(bm, secs, segs=80)
        self._sleeves(bm, 0, ease=0.017 * H, length=0.985, flare=0.004 * H, cuff=(0.035 * H, 0))
        bvh = BVHTree.FromBMesh(bm)
        coat = self.add(bm, 'coat', [mat], thick=0.0035 * H)
        self.objs[-1] = (coat, 'skin', dict(loose=('hips', 0.35)))
        # ---- lapels and collar (separate panels lying on the coat)
        bm2 = bmesh.new()
        for side in (1, -1):
            n, m = 14, 5
            V = []
            for i in range(n + 1):
                t = i / n
                z = lerp(break_z, z_top - 0.004 * H, t)
                a_edge = math.radians(gap(z)) * side
                width = math.radians(lerp(2, 20, smooth(0.0, 0.8, t)) * (1 - 0.35 * smooth(0.85, 1.0, t)))
                row = []
                for j in range(m + 1):
                    u = j / m
                    a = a_edge + side * width * u
                    rx, ry = self.tr(min(z, J['chest_top'].z))
                    d = Vector((math.sin(a), -math.cos(a), 0)).normalized()
                    o = Vector((0, 0, z)) + d * 0.6
                    p, nn = project(bvh, o, -d, 0.004 * H + 0.0015 * H * u)
                    row.append(bm2.verts.new(p))
                V.append(row)
            for i in range(n):
                for j in range(m):
                    q = (V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1])
                    if side < 0:
                        q = q[::-1]
                    bm2.faces.new(q)
            # stitch along the lapel outer edge
            stitch_line(bm2, [V[i][m].co + Vector((0, -0.002 * H, 0)) for i in range(0, n + 1, 2)], 1)
            # front edge top-stitching down to the hem
            pts = []
            for k in range(12):
                z = lerp(hem + 0.01 * H, break_z, k / 11)
                a = math.radians(gap(z) + 2.5) * side
                d = Vector((math.sin(a), -math.cos(a), 0))
                p, nn = project(bvh, Vector((0, 0, z)) + d * 0.6, -d, 0.0045 * H)
                pts.append(p)
            stitch_line(bm2, pts, 1)
        # collar: a rolled band around the back of the neck
        cpts = []
        for k in range(15):
            a = math.radians(-120 + 240 * k / 14) + math.pi
            rx, ry = self.tr(J['chest_top'].z)
            nr = self.spec['body']['radii']['neck'] * H * 2.3
            cpts.append(Vector((math.sin(a) * nr, -math.cos(a) * nr * 1.05 + 0.006 * H,
                                z_top + 0.012 * H - 0.012 * H * abs(math.cos(a / 2)))))
        sweep(bm2, cpts, lambda t: (0.006 * H, 0.016 * H), segs=12, mat=0, shape=_flat(0.5),
              up=Vector((0, 0, 1)))
        self.add(bm2, 'coat_lapels_collar', [mat, thread], sub=1)
        # ---- pockets: two hip patch pockets + chest pocket
        bm3 = bmesh.new()
        pockets = [(1, J['pelvis'].z - 0.06 * H, 0.105 * H, 0.10 * H, 38),
                   (-1, J['pelvis'].z - 0.06 * H, 0.105 * H, 0.10 * H, 38),
                   (1, J['chest'].z + 0.012 * H, 0.06 * H, 0.06 * H, 28)]
        self.pocket_info = []
        for side, zc, w, h, ang in pockets:
            n, m = 10, 8
            V = []
            for i in range(n + 1):
                row = []
                for j in range(m + 1):
                    u, v = i / n - 0.5, j / m - 0.5
                    # rounded bottom corners
                    z = zc + v * h
                    a = math.radians(ang + side * 0) * side + side * u * (w / (0.09 * H)) * 0.5
                    d = Vector((math.sin(a), -math.cos(a), 0))
                    p, nn = project(bvh, Vector((0, 0, z)) + d * 0.6, -d, 0.0058 * H)
                    row.append(bm3.verts.new(p))
                V.append(row)
            for i in range(n):
                for j in range(m):
                    q = (V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1])
                    if side < 0:
                        q = q[::-1]
                    bm3.faces.new(q).material_index = 0
            # stitching around three sides, hem band on top
            edge = [V[0][m].co] + [V[0][j].co for j in range(m, -1, -1)] + [V[i][0].co for i in range(n + 1)] + \
                   [V[n][j].co for j in range(m + 1)]
            stitch_line(bm3, [V[0][j].co for j in range(m, -1, -1)] + [V[i][0].co for i in range(1, n + 1)] +
                        [V[n][j].co for j in range(1, m + 1)], 1)
            stitch_line(bm3, [V[i][m - 1].co for i in range(n + 1)], 1)
            self.pocket_info.append((side, V[n // 2][m].co.copy(), V[0][m].co.copy(), V[n][m].co.copy()))
        self.add(bm3, 'coat_pockets', [mat, thread], thick=0.0015 * H, sub=1, )
        self.objs[-1] = (self.objs[-1][0], 'skin', dict(loose=('hips', 0.35)))
        # ---- buttons down the front edge and on the cuffs
        bm4 = bmesh.new()
        for k in range(4):
            z = lerp(break_z - 0.005 * H, J['pelvis'].z - 0.02 * H, k / 3)
            a = math.radians(gap(z) + 6)
            d = Vector((math.sin(a), -math.cos(a), 0))
            p, nn = project(bvh, Vector((0, 0, z)) + d * 0.6, -d, 0.005 * H)
            self._button(bm4, p, nn, 0.0075 * H)
        self.add(bm4, 'coat_buttons', [btn], sub=1, mode='skin')
        self.objs[-1] = (self.objs[-1][0], 'skin', dict(loose=('hips', 0.35)))
        # ---- back half-belt with two buttons
        bm5 = bmesh.new()
        zb = J['waist'].z - 0.01 * H
        pts = []
        for k in range(9):
            a = math.pi + math.radians(-34 + 68 * k / 8)
            d = Vector((math.sin(a), -math.cos(a), 0))
            p, nn = project(bvh, Vector((0, 0, zb)) + d * 0.6, -d, 0.0055 * H)
            pts.append(p)
        sweep(bm5, pts, lambda t: (0.0025 * H, 0.012 * H), segs=8, shape=_flat(0.4), up=Vector((0, 0, 1)))
        for a in (-28, 28):
            aa = math.pi + math.radians(a)
            d = Vector((math.sin(aa), -math.cos(aa), 0))
            p, nn = project(bvh, Vector((0, 0, zb)) + d * 0.6, -d, 0.009 * H)
            self._button(bm5, p, nn, 0.006 * H, mat=1)
        self.add(bm5, 'coat_back_belt', [mat, btn], sub=1)
        self.coat_bvh = bvh
        self.coat_gap = gap

    def _button(self, bm, p, n, r, mat=0):
        n = n.normalized()
        pts = [p - n * r * 0.15, p + n * r * 0.35]
        sweep(bm, pts, lambda t: (r, r), segs=16, mat=mat)
        # four thread holes as dark dimples are skipped; a rim ring reads well
        tube(bm, [p + n * r * 0.36 + n.orthogonal() * 0, p + n * r * 0.4], r * 0.7, segs=12, mat=mat)

    # ---------------------------------------------------------------- gowns
    def gown(self, g):
        H, J = self.H, self.J
        sid = self.spec['id']
        mat = MT.fabric('%s_gown' % sid, g['color'], weave=1500, rough=0.8, sheen=0.3,
                        motif=g['motif'], motif_color=g['ink'], motif_scale=0.026 * (H / 1.7))
        trim = MT.fabric('%s_gown_trim' % sid, g['trim'], weave=1600, rough=0.75, sheen=0.3)
        bm = bmesh.new()
        hem = g['hem'] * H
        z_top = J['shoulder_L'].z + 0.014 * H
        secs = self.torso_sections(hem, z_top, 0.026 * H, flare=0.20, n=30, shoulder_pad=0.006 * H)
        rows, faces = loft(bm, secs, segs=88)
        if g['neck'] == 'v':
            self._vneck(bm, rows, depth=0.07 * H, width_deg=24)
        elif g['neck'] == 'wrap':
            self._vneck(bm, rows, depth=0.09 * H, width_deg=22)
        else:
            self._vneck(bm, rows, depth=0.025 * H, width_deg=40)
        # soft vertical folds below the chest
        for row in rows:
            for v in row:
                z = v.co.z
                k = smooth(J['chest'].z, J['waist'].z - 0.1 * H, z)
                a = math.atan2(v.co.x, -v.co.y)
                bump = 0.004 * H * k * (math.sin(a * 9) + 0.5 * math.sin(a * 17 + 1.3))
                d = Vector((v.co.x, v.co.y, 0)).normalized()
                v.co += d * bump
        # wide short sleeves
        self._sleeves(bm, 0, ease=0.018 * H, length=0.40, flare=0.008 * H)
        bvh = BVHTree.FromBMesh(bm)
        nb = [v.co.copy() for v in rows[-1][::2]]
        nb.append(nb[0])
        gob = self.add(bm, 'gown', [mat, trim], thick=0.0025 * H)
        self.objs[-1] = (gob, 'skin', dict(loose=('hips', 0.25)))
        # trims: neckline binding and sleeve hems
        bm2 = bmesh.new()
        lay = bm2.verts.layers.int.new('sleeve')
        lay_s = bm2.verts.layers.float.new('sleeve_s')
        sweep(bm2, nb, lambda t: (0.0035 * H, 0.0035 * H), segs=8, cap=False, closed_path=False)
        for S in ('L', 'R'):
            sh, el = J['shoulder_' + S], J['elbow_' + S]
            Lua = (el - sh).length
            wr = J['wrist_' + S]
            tot = Lua + (wr - el).length
            Ls = tot * 0.40
            end = sh.lerp(el, min(1.0, Ls / Lua))
            d = (el - sh).normalized()
            rr = lerp(self.spec['body']['radii']['shoulder'], self.spec['body']['radii']['elbow'],
                      min(1.0, Ls / Lua)) * H + 0.018 * H + 0.008 * H
            ring = []
            u = d.orthogonal().normalized()
            w_ = d.cross(u)
            for k in range(33):
                a = TAU * k / 32
                ring.append(end + (u * math.cos(a) + w_ * math.sin(a)) * (rr + 0.0025 * H))
            rings = sweep(bm2, ring, lambda t: (0.0035 * H, 0.0035 * H), segs=8, cap=False)
            # hem binding follows the arm like the sleeve it sits on
            for rg in rings:
                for v in rg:
                    v[lay] = 1 if S == 'L' else 2
                    v[lay_s] = 1.0
        # ties
        if g.get('ties') == 'back':
            for zt in (J['neck0'].z - 0.03 * H, J['waist'].z):
                p, nn = project(bvh, Vector((0, 0.6, zt)), Vector((0, -1, 0)), 0.004 * H)
                self._bow(bm2, p, nn, 0.022 * H)
        elif g.get('ties') == 'side':
            p, nn = project(bvh, Vector((0.6, -0.02, J['waist'].z)), Vector((-1, 0, 0)), 0.004 * H)
            self._bow(bm2, p, nn, 0.02 * H, hang=0.12 * H)
        if g['neck'] == 'wrap':
            # diagonal wrap edge from the left shoulder to the right waist
            pts = []
            for k in range(14):
                t = k / 13
                z = lerp(J['neck0'].z - 0.02 * H, J['waist'].z - 0.02 * H, t)
                a = math.radians(lerp(25, -60, t))
                d = Vector((math.sin(a), -math.cos(a), 0))
                p, nn = project(bvh, Vector((0, 0, z)) + d * 0.6, -d, 0.0035 * H)
                pts.append(p)
            sweep(bm2, pts, lambda t: (0.002 * H, 0.006 * H), segs=8, shape=_flat(0.5))
        self.add(bm2, 'gown_trim_ties', [trim], sub=1)
        self.objs[-1] = (self.objs[-1][0], 'skin', dict(loose=('hips', 0.25)))
        self.gown_bvh = bvh

    def _bow(self, bm, p, n, size, hang=0.06):
        n = n.normalized()
        up = Vector((0, 0, 1))
        side = n.cross(up).normalized()
        for s in (1, -1):
            loop = [p, p + side * s * size * 0.6 + up * size * 0.35 + n * 0.002,
                    p + side * s * size + n * 0.003, p + side * s * size * 0.6 - up * size * 0.3 + n * 0.002, p]
            sweep(bm, catmull(loop, 16), lambda t: (0.0012 * self.H, 0.0035 * self.H), segs=6)
            tail = [p, p + side * s * size * 0.3 - up * hang * 0.5 + n * 0.003, p + side * s * size * 0.5 - up * hang]
            sweep(bm, catmull(tail, 12), lambda t: (0.0012 * self.H, 0.0035 * self.H), segs=6)

    # ---------------------------------------------------------------- shawl
    def shawl(self, color):
        H, J = self.H, self.J
        mat = MT.fabric('%s_shawl' % self.spec['id'], color, weave=420, rough=0.9, sheen=0.6, bump=0.5)
        bm = bmesh.new()
        z_top = J['shoulder_L'].z + 0.03 * H
        z_bot = J['chest'].z - 0.07 * H
        secs = self.torso_sections(z_bot, z_top, 0.024 * H, n=12, shoulder_pad=0.012 * H,
                                   front_gap=lambda z: 22 + 18 * smooth(z_bot, z_top, z))
        rows, faces = loft(bm, secs, segs=72)
        # longer front ends hanging down
        for row in rows:
            for v in row:
                a = abs(math.degrees(math.atan2(v.co.x, -v.co.y)))
                v.co.z -= 0.12 * H * (1 - smooth(25, 70, a)) * (1 - smooth(z_bot, z_top, v.co.z)) * 1.0
        ob = self.add(bm, 'shawl', [mat], thick=0.007 * H)

    # ---------------------------------------------------------------- shoes
    def shoes(self, kind, color='#f4f3ef', felt=False):
        H, J = self.H, self.J
        sid = self.spec['id']
        r = self.spec['body']['radii']
        if kind == 'sneaker':
            upper = MT.fabric('%s_sneaker_leather' % sid, '#f2f1ec', weave=700, rough=0.45, sheen=0.1, bump=0.08)
            sole = self.lib['rubber_white']
            lace = MT.principled('%s_laces' % sid, '#ebe9e3', rough=0.7)
        else:
            upper = MT.fabric('%s_slipper' % sid, color, weave=260 if felt else 520,
                              rough=0.95, sheen=0.8, bump=0.6)
            sole = MT.principled('%s_slipper_sole' % sid, '#d9d6cf' if not felt else '#77797d', rough=0.8)
            lace = None
        for S, sg in (('L', 1), ('R', -1)):
            bm = bmesh.new()
            an, ba, to, he = J['ankle_' + S], J['ball_' + S], J['toe_' + S], J['heel_' + S]
            heel = Vector((an.x, he.y + 0.01 * H, 0.0))
            tip = Vector((to.x, to.y - 0.012 * H, 0.0))
            L = (tip - heel).length
            fw = r['ball'][0] * H * 1.25
            n = 18
            rows = []
            for i in range(n + 1):
                t = i / n
                p = heel.lerp(tip, t)
                w = fw * (0.72 + 0.28 * math.sin(math.pi * min(1, t * 1.25)) ** 0.7) * (1 - 0.35 * smooth(0.85, 1.0, t))
                if kind == 'sneaker':
                    h = lerp(0.075 * H, 0.03 * H, smooth(0.25, 0.75, t)) * (1 - 0.5 * smooth(0.9, 1.0, t))
                else:
                    h = (0.0 if t < 0.42 else 0.032 * H * math.sin(math.pi * min(1, (t - 0.42) / 0.62)) ** 0.6) + 0.012 * H
                rows.append((p, w, h, t))
            # upper as a lofted shell (u around, v along)
            ring_n = 24
            V = []
            for (p, w, h, t) in rows:
                ring = []
                for j in range(ring_n + 1):
                    a = math.pi * j / ring_n               # 0..pi over the top from one side to the other
                    x = math.cos(a) * w
                    z = 0.012 * H + math.sin(a) * h
                    ring.append(bm.verts.new(p + Vector((x, 0, z))))
                V.append(ring)
            if kind == 'slipper':
                # open back: drop the rows behind the instep
                start = int(n * 0.42)
            else:
                start = 0
            for i in range(start, n):
                for j in range(ring_n):
                    bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j])).material_index = 0
            # sole slab
            srow = []
            for (p, w, h, t) in rows:
                srow.append((p, w * 1.06))
            top, bot = [], []
            for p, w in srow:
                top.append((bm.verts.new(p + Vector((-w, 0, 0.013 * H))), bm.verts.new(p + Vector((w, 0, 0.013 * H)))))
                bot.append((bm.verts.new(p + Vector((-w * 0.97, 0, 0.0))), bm.verts.new(p + Vector((w * 0.97, 0, 0.0)))))
            for i in range(len(srow) - 1):
                for a, b in ((top[i][0], top[i][1]), ):
                    pass
                bm.faces.new((top[i][0], top[i][1], top[i + 1][1], top[i + 1][0])).material_index = 1
                bm.faces.new((bot[i][1], bot[i][0], bot[i + 1][0], bot[i + 1][1])).material_index = 1
                bm.faces.new((bot[i][0], top[i][0], top[i + 1][0], bot[i + 1][0])).material_index = 1
                bm.faces.new((top[i][1], bot[i][1], bot[i + 1][1], top[i + 1][1])).material_index = 1
            bm.faces.new((top[0][1], top[0][0], bot[0][0], bot[0][1])).material_index = 1
            bm.faces.new((top[-1][0], top[-1][1], bot[-1][1], bot[-1][0])).material_index = 1
            mats = [upper, sole]
            if kind == 'sneaker':
                # laces across the instep + eyelet stitching
                for k in range(5):
                    t = 0.38 + k * 0.07
                    p = heel.lerp(tip, t)
                    w = fw * 0.42
                    hh = lerp(0.075 * H, 0.03 * H, smooth(0.25, 0.75, t)) + 0.012 * H
                    a, b = p + Vector((-w, 0, hh - 0.004 * H)), p + Vector((w, 0, hh - 0.004 * H))
                    mid = p + Vector((0, 0, hh + 0.003 * H))
                    sweep(bm, catmull([a, mid, b], 10), lambda t: (0.0012 * H, 0.0028 * H), segs=6, mat=2,
                          shape=_flat(0.6))
                # bow
                p = heel.lerp(tip, 0.36)
                hh = 0.075 * H * 0.95 + 0.014 * H
                self._bow(bm, p + Vector((0, 0, hh)), Vector((0, -0.4, 1)), 0.018 * H, hang=0.02 * H)
                mats.append(lace)
            ob = self.add(bm, 'shoe_%s' % S, mats, thick=0.002 * H, sub=1)
            self.objs[-1] = (ob, 'skin', dict(only=('foot_' + S, 'toe_' + S)))

    # ---------------------------------------------------------------- accessories
    def stethoscope(self, around_coat=True):
        H, J = self.H, self.J
        lib = self.lib
        bm = bmesh.new()
        nr = self.spec['body']['radii']['neck'] * H
        zc = J['neck0'].z
        rx, ry = self.tr(J['chest_top'].z)
        ease = 0.03 * H if around_coat else 0.012 * H
        # tubing around the back of the neck, both ends down the chest
        pts = []
        for k in range(17):
            a = math.radians(-115 + 230 * k / 16) + math.pi
            pts.append(Vector((math.sin(a) * (nr * 2.6), -math.cos(a) * (nr * 2.4) + 0.012 * H,
                               zc + 0.01 * H - 0.004 * H * math.cos(a))))
        left = [pts[-1] + Vector((0.01 * H, -0.03 * H, -0.04 * H)), Vector((0.05 * H, -ry - ease, J['chest'].z + 0.04 * H)),
                Vector((0.055 * H, -ry - ease - 0.004 * H, J['chest'].z - 0.01 * H))]
        right = [Vector((-0.06 * H, -ry - ease - 0.004 * H, J['chest'].z - 0.02 * H)),
                 Vector((-0.055 * H, -ry - ease, J['chest'].z + 0.04 * H)), pts[0] + Vector((-0.01 * H, -0.03 * H, -0.04 * H))]
        path = catmull(right + pts + left, 70)
        tube(bm, path, 0.0045 * H, segs=10, mat=0)
        # chest piece on the right end
        cp = path[0]
        d = Vector((0, -1, 0))
        sweep(bm, [cp + d * 0.002 * H, cp + d * 0.012 * H], lambda t: (0.017 * H, 0.017 * H), segs=24, mat=1)
        sweep(bm, [cp + d * 0.012 * H, cp + d * 0.015 * H], lambda t: (0.014 * H, 0.014 * H), segs=24, mat=0)
        # binaurals (metal ear tubes) on the left end, hanging
        e = path[-1]
        for s in (1, -1):
            tp = [e, e + Vector((s * 0.012 * H, -0.004 * H, 0.03 * H)), e + Vector((s * 0.018 * H, -0.008 * H, 0.07 * H)),
                  e + Vector((s * 0.012 * H, -0.012 * H, 0.085 * H))]
            tube(bm, catmull(tp, 14), 0.0022 * H, segs=8, mat=1)
            tip = tp[-1]
            uv_sphere(bm, tip, 0.005 * H, nu=12, nv=8, mat=0)
        ob = self.add(bm, 'stethoscope', [lib['rubber_navy'] if self.spec['id'] != 'doctor_male' else lib['rubber_dark'],
                                          lib['chrome']], sub=1)
        self.objs[-1] = (ob, 'skin', dict(only=('chest', 'neck', 'spine')))

    def badge(self):
        H, J = self.H, self.J
        lib = self.lib
        bm = bmesh.new()
        side, mid, a, b = self.pocket_info[2] if hasattr(self, 'pocket_info') else (1, Vector((0.06 * H, -0.06 * H, J['chest'].z)), None, None)
        p = mid + Vector((0.004 * H, -0.006 * H, -0.012 * H))
        # clip
        sweep(bm, [p + Vector((0, 0, 0.012 * H)), p + Vector((0, 0, -0.008 * H))], lambda t: (0.002 * H, 0.006 * H),
              segs=8, mat=1, shape=_flat(0.4))
        # card holder + card + photo
        c = p + Vector((0, -0.003 * H, -0.045 * H))
        def card(bm, c, w, h, t, mat):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((w, t, h, 1)))
            for f in bm.faces[-6:]:
                f.material_index = mat
        card(bm, c, 0.05 * H, 0.068 * H, 0.002 * H, 2)
        card(bm, c + Vector((0, -0.0014 * H, 0.008 * H)), 0.042 * H, 0.04 * H, 0.0006 * H, 3)
        card(bm, c + Vector((-0.011 * H, -0.0018 * H, 0.012 * H)), 0.014 * H, 0.018 * H, 0.0005 * H, 4)
        card(bm, c + Vector((0.008 * H, -0.0018 * H, 0.006 * H)), 0.02 * H, 0.002 * H, 0.0005 * H, 5)
        card(bm, c + Vector((0.008 * H, -0.0018 * H, 0.014 * H)), 0.02 * H, 0.002 * H, 0.0005 * H, 5)
        ob = self.add(bm, 'id_badge', [lib['plastic_clear'], lib['chrome'], lib['plastic_white'], lib['card'],
                                      lib['photo'], lib['ink']], sub=0)
        self.objs[-1] = (ob, 'skin', dict(only=('chest',)))

    def pens(self):
        H = self.H
        lib = self.lib
        if not hasattr(self, 'pocket_info'):
            return
        side, mid, a, b = self.pocket_info[2]
        bm = bmesh.new()
        cols = [lib['ink'], lib['gold'], lib['rubber_dark']]
        for k, dx in enumerate((-0.013, 0.0, 0.012)):
            p = mid + Vector((dx * H, 0.004 * H, -0.04 * H))
            top = p + Vector((0, -0.001 * H, 0.055 * H + 0.006 * H * (k % 2)))
            sweep(bm, [p, top], lambda t: (0.0032 * H, 0.0032 * H), segs=12, mat=k)
            sweep(bm, [top, top + Vector((0, 0, 0.008 * H))], lambda t: (0.0032 * H * (1 - 0.6 * t),) * 2, segs=12, mat=3)
            # pocket clip
            sweep(bm, [top - Vector((0, 0.0034 * H, 0)), top - Vector((0, 0.0034 * H, 0.028 * H))],
                  lambda t: (0.0006 * H, 0.0012 * H), segs=6, mat=3)
        ob = self.add(bm, 'pens', cols + [lib['chrome']], sub=1)
        self.objs[-1] = (ob, 'skin', dict(only=('chest',)))

    def wristband(self, S='L'):
        H, J = self.H, self.J
        lib = self.lib
        bm = bmesh.new()
        wr, el = J['wrist_' + S], J['elbow_' + S]
        d = (wr - el).normalized()
        c = wr - d * 0.018 * H
        r = self.spec['body']['radii']['wrist'][0] * H * 1.45
        u = d.orthogonal().normalized()
        w = d.cross(u)
        ring = [c + (u * math.cos(TAU * k / 40) + w * math.sin(TAU * k / 40) * 0.8) * r for k in range(40)]
        ring.append(ring[0])
        sweep(bm, ring, lambda t: (0.0012 * H, 0.0075 * H), segs=8, shape=_flat(0.5), cap=False)
        # snap dots
        for k in range(4):
            p = c + (u * math.cos(0.3 * k) + w * math.sin(0.3 * k) * 0.8) * (r + 0.0012 * H)
            uv_sphere(bm, p, 0.0012 * H, nu=8, nv=6, mat=1)
        ob = self.add(bm, 'wristband', [lib['wristband'], lib['ink']], sub=1)
        self.objs[-1] = (ob, 'skin', dict(only=('farm_' + S, 'hand_' + S)))

    def cannula(self, S='R'):
        H, J = self.H, self.J
        lib = self.lib
        bm = bmesh.new()
        wr, el = J['wrist_' + S], J['elbow_' + S]
        d = (wr - el).normalized()
        c = el.lerp(wr, 0.55)
        r = self.spec['body']['radii']['forearm'] * H * 0.95
        n = Vector((0, -1, 0))
        n = (n - d * n.dot(d)).normalized()
        p = c + n * r
        side = d.cross(n)
        # transparent dressing
        V = []
        for i in range(6):
            row = []
            for j in range(6):
                u, v = i / 5 - 0.5, j / 5 - 0.5
                q = c + d * u * 0.045 * H + (n * math.cos(v * 1.2) + side * math.sin(v * 1.2)) * (r + 0.0012 * H)
                row.append(bm.verts.new(q))
            V.append(row)
        for i in range(5):
            for j in range(5):
                bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1])).material_index = 0
        # hub + port + short line
        sweep(bm, [p + n * 0.003 * H, p + n * 0.003 * H + d * 0.02 * H], lambda t: (0.0035 * H, 0.0035 * H), segs=10, mat=1)
        sweep(bm, [p + n * 0.006 * H, p + n * 0.012 * H], lambda t: (0.003 * H, 0.003 * H), segs=10, mat=1)
        tube(bm, catmull([p + n * 0.003 * H + d * 0.02 * H, p + n * 0.006 * H + d * 0.05 * H + side * 0.01 * H,
                          p + n * 0.004 * H + d * 0.08 * H], 10), 0.0015 * H, segs=6, mat=2)
        ob = self.add(bm, 'iv_cannula', [lib['tape'], lib['cannula_blue'], lib['plastic_clear']], sub=1)
        self.objs[-1] = (ob, 'skin', dict(only=('farm_' + S,)))


# ------------------------------------------------------------------ head accessories
def glasses(spec, head, coll, s, M):
    """Round thin wire spectacles sitting on the nose, temples to the ears."""
    lib = MT.library()
    bm = bmesh.new()
    e = head.f['eye']
    rr = e['r'] * 0.95
    out = []
    for side in (1, -1):
        c, R = head.eyes[side]
        front = c + R @ Vector((0, -1, 0)) * (e['r'] * 1.13 + 0.035)
        ring = [front + R @ Vector((math.cos(TAU * k / 48) * rr, 0, math.sin(TAU * k / 48) * rr * 0.95)) for k in range(48)]
        ring.append(ring[0])
        sweep(bm, ring, lambda t: (0.006, 0.006), segs=8, cap=False, mat=0)
        disc = bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=rr,
                                       matrix=Matrix.Translation(front) @ R.to_4x4() @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        for f in {f for v in disc['verts'] for f in v.link_faces}:
            f.material_index = 1
        out.append((front, R))
    # bridge
    (fl, Rl), (fr, Rr) = out
    a = fl + Rl @ Vector((-rr, 0, 0.01))
    b = fr + Rr @ Vector((rr, 0, 0.01))
    mid = (a + b) / 2 + Vector((0, -0.01, 0.025))
    tube(bm, catmull([a, mid, b], 12), 0.006, segs=8, mat=0)
    # temples back to the ears
    ez = head.f['ears']['z']
    for (f_, R_), side in ((out[0], 1), (out[1], -1)):
        p0 = f_ + R_ @ Vector((side * rr, 0, 0.005))
        w = head.width(ez + 0.1)
        p1 = Vector((side * (w + 0.01), -0.05, ez + 0.08))
        p2 = Vector((side * (w + 0.0), 0.08, ez + 0.06))
        p3 = Vector((side * (w - 0.02), 0.12, ez - 0.02))
        tube(bm, catmull([p0, p1, p2, p3], 20), 0.006, segs=8, mat=0)
    for v in bm.verts:
        v.co = M @ (v.co * s)
    return obj_from_bm(bm, '%s_glasses' % spec['id'], coll, [lib['gold'], lib['glass']])


def earrings(spec, head, coll, s, M):
    lib = MT.library()
    bm = bmesh.new()
    e = head.f['ears']
    for side in (1, -1):
        w = head.width(e['z'])
        p = Vector((side * (w + 0.015), e['y'] - 0.03, e['z'] - e['h'] * 0.42))
        uv_sphere(bm, p, 0.022, nu=16, nv=12, mat=0)
    for v in bm.verts:
        v.co = M @ (v.co * s)
    return obj_from_bm(bm, '%s_pearl_earrings' % spec['id'], coll, [lib['pearl']])


def iv_stand(spec, coll, at):
    """Articulated IV stand: rolling base, telescoping pole, hook and bag.
    Returns the root empty; children are separate named parts."""
    lib = MT.library()
    root = bpy.data.objects.new('%s_iv_stand' % spec['id'], None)
    root.empty_display_type = 'PLAIN_AXES'
    coll.objects.link(root)
    root.location = at
    parts = {}

    def part(name, bm, mats, parent, loc=(0, 0, 0)):
        ob = obj_from_bm(bm, '%s_iv_%s' % (spec['id'], name), coll, mats)
        ob.parent = parent
        ob.location = loc
        parts[name] = ob
        return ob
    bm = bmesh.new()
    for k in range(5):
        a = TAU * k / 5
        d = Vector((math.cos(a), math.sin(a), 0))
        tube(bm, [Vector((0, 0, 0.09)), d * 0.3 + Vector((0, 0, 0.07))], 0.012, segs=10)
    sweep(bm, [Vector((0, 0, 0.06)), Vector((0, 0, 0.12))], lambda t: (0.03, 0.03), segs=16)
    base = part('base', bm, [lib['chrome']], root)
    for k in range(5):
        a = TAU * k / 5
        d = Vector((math.cos(a), math.sin(a), 0)) * 0.3
        bm = bmesh.new()
        sweep(bm, [Vector((-0.012, 0, 0)), Vector((0.012, 0, 0))], lambda t: (0.032, 0.032), segs=16)
        w = part('wheel_%d' % k, bm, [lib['rubber_dark']], base, loc=(d.x, d.y, 0.032))
        w.rotation_euler = (0, 0, a + math.pi / 2)
    bm = bmesh.new()
    tube(bm, [Vector((0, 0, 0.1)), Vector((0, 0, 1.25))], 0.014, segs=12)
    lower = part('pole_lower', bm, [lib['chrome']], base)
    bm = bmesh.new()
    tube(bm, [Vector((0, 0, 0)), Vector((0, 0, 0.75))], 0.009, segs=12)
    upper = part('pole_upper', bm, [lib['chrome']], lower, loc=(0, 0, 1.2))
    bm = bmesh.new()
    for s in (1, -1):
        tube(bm, catmull([Vector((0, 0, 0.74)), Vector((s * 0.08, 0, 0.78)), Vector((s * 0.12, 0, 0.74)),
                          Vector((s * 0.12, 0, 0.7))], 12), 0.005, segs=8)
    hook = part('hooks', bm, [lib['chrome']], upper)
    bm = bmesh.new()
    sweep(bm, [Vector((0.12, 0, 0.69)), Vector((0.12, 0, 0.5))],
          lambda t: (0.055 * math.sin(math.pi * (0.15 + 0.85 * t)) ** 0.4, 0.02), segs=20)
    tube(bm, catmull([Vector((0.12, 0, 0.5)), Vector((0.12, 0, 0.42)), Vector((0.08, -0.05, 0.0)),
                      Vector((0.02, -0.1, -0.5))], 24), 0.003, segs=6, mat=1)
    part('bag_line', bm, [lib['iv_bag'], lib['plastic_clear']], upper)
    root['articulation'] = 'wheels rotate (Z), pole_upper slides in Z (telescoping), hooks rotate'
    return root, parts
