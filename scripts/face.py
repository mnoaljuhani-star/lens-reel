"""Sculpted porcelain-doll head.

The head is one connected mesh: skull, face plane, nose, cheeks, chin,
brow ridge and eye sockets are displacement fields on a lofted cross-section
surface.  Eyelids, lips, brows, ears, lashes, beard and mustache are joined
into the same object as separate islands so that a single set of facial
shape keys (expressions + visemes) drives all of them coherently.

Coordinates are built in *head units* (chin z=0, skull top z=1, face toward
-Y) and converted to metres at the end with head_h and the chin position.
"""
import math
import bmesh
import bpy
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

from .core import (TAU, spline_pw, smooth, gauss, catmull, sweep, obj_from_bm)
from . import materials as MT


# ---------------------------------------------------------------- helpers
def _sgnpow(v, e):
    return math.copysign(abs(v) ** e, v)


class Head:
    """Builds the head mesh; keeps every feature location for shape keys."""

    def __init__(self, spec):
        self.f = spec['face']
        self.spec = spec
        self.groups = {}           # group name -> list of vert indices (in final mesh)
        self._gv = {}              # group name -> list of BMVerts (during build)
        self.bm = bmesh.new()
        self.uvl = self.bm.loops.layers.uv.verify()
        self.mat_index = {}
        self.mats = []

    # ---------------------------------------------------------- materials
    def mi(self, name, m):
        if name not in self.mat_index:
            self.mat_index[name] = len(self.mats)
            self.mats.append(m)
        return self.mat_index[name]

    def tag(self, group, verts):
        self._gv.setdefault(group, []).extend(verts)

    # ---------------------------------------------------------- base surface
    def width(self, z):
        return spline_pw(z, self.f['w'])

    def depth_front(self, z):
        return spline_pw(z, self.f['df'])

    def depth_back(self, z):
        return spline_pw(z, self.f['db'])

    def section(self, z, th):
        """Cross-section point before features (th=0 -> front centre)."""
        f = self.f
        s, c = math.sin(th), math.cos(th)
        front = c > 0
        p = f.get('p_front', 2.6) if front else f.get('p_back', 2.1)
        w = self.width(z)
        d = self.depth_front(z) if front else self.depth_back(z)
        x = w * _sgnpow(s, 2.0 / p)
        y = -d * _sgnpow(c, 2.0 / p)
        y += f.get('y_shift', 0.0)
        return Vector((x, y, z))

    def features(self, p):
        """Displacement (Vector) of the sculpted facial features at point p."""
        f = self.f
        x, y, z = p
        d = Vector((0, 0, 0))
        dep = self.depth_front(z)
        front = smooth(0.15, 0.75, -y / max(dep, 1e-3))
        if front <= 0:
            return d
        ax = abs(x)
        # nose: ridge from the brow to the tip, then columella back to the lip
        n = f['nose']
        top, tip, base = n['top'], n['tip'], n['base']
        if base - 0.03 < z < top + 0.04:
            if z >= tip:
                t = (top - z) / (top - tip)
                prof = n['proj'] * (smooth(-0.15, 1.0, t) ** n.get('curve', 1.25))
                wid = n['w_bridge'] + (n['w_tip'] - n['w_bridge']) * max(0, min(1, t)) ** 2
            else:
                t = (z - base) / (tip - base)
                prof = n['proj'] * smooth(0.0, 1.0, t) ** 0.7
                wid = n['w_tip'] * (0.75 + 0.25 * max(0, t))
            # flat-topped lateral falloff (porcelain wedge nose)
            lat = math.exp(-((ax / wid) ** 2.6))
            # rounded tip bulb
            bulb = n.get('bulb', 0.012) * gauss(z - tip, 0.018) * gauss(ax, n['w_tip'] * 0.8)
            d.y -= (prof * lat + bulb) * front
            # nostril wings
            ala = n.get('ala', 0.02)
            d.y -= ala * gauss(z - (tip - 0.012), 0.016) * gauss(ax - n['w_tip'] * 1.15, 0.016) * front
        # nostril dimples (underside of the tip)
        nd = gauss(z - (n['tip'] - 0.03), 0.008) * gauss(ax - n['w_tip'] * 0.55, 0.008)
        d.y += 0.010 * nd * front
        # brow ridge (and the soft "Y" into the nose sides)
        b = f.get('brow_ridge', 0.012)
        ez, ex = f['eye']['z'], f['eye']['x']
        d.y -= b * gauss(z - (ez + 0.105), 0.03) * smooth(0.0, 0.05, ax) * gauss(ax - ex, 0.12) * front
        # cheekbones
        ch = f.get('cheek', 0.018)
        d.y -= ch * gauss(z - (ez - 0.12), 0.06) * gauss(ax - ex * 1.1, 0.07) * front
        # muzzle / lips area
        m = f['mouth']
        d.y -= f.get('muzzle', 0.018) * gauss(z - m['z'], 0.06) * gauss(ax, m['w'] * 1.4) * front
        # philtrum groove
        d.y += 0.004 * gauss(ax, 0.008) * smooth(m['z'] + 0.005, m['z'] + 0.02, z) * \
            (1 - smooth(n['base'] - 0.02, n['base'], z)) * front
        # chin
        c = f.get('chin', dict(proj=0.02, z=0.07, w=0.05))
        d.y -= c['proj'] * gauss(z - c['z'], 0.045) * gauss(ax, c['w']) * front
        # temple hollow
        d.y += f.get('temple', 0.008) * gauss(z - (ez + 0.08), 0.06) * gauss(ax - self.width(z) * 0.92, 0.05)
        return d

    def build_surface(self):
        f = self.f
        bm = self.bm
        zm = f['mouth']['z']
        ez = f['eye']['z']
        # non-uniform rings: denser around eyes / nose / mouth
        zs = set()
        N = f.get('rings', 120)
        for i in range(1, N):
            u = i / N
            zs.add(round(u, 5))
        for zz in (zm - 0.012, zm - 0.006, zm, zm + 0.006, zm + 0.012):
            zs.add(round(zz, 5))
        for k in range(-12, 13):
            zs.add(round(ez + k * 0.008, 5))
        zs = sorted(z for z in zs if 0.004 < z < 0.995)
        # snap the mouth ring exactly
        zs = sorted(set(zs) | {zm})
        S = f.get('segs', 144)
        rows = []
        for z in zs:
            row = []
            for j in range(S):
                th = TAU * j / S
                p = self.section(z, th)
                p += self.features(p)
                row.append(bm.verts.new(p))
            rows.append(row)
        self.rows, self.zs, self.S = rows, zs, S
        skin = self.mi('skin', None)
        for i in range(len(rows) - 1):
            for j in range(S):
                j1 = (j + 1) % S
                fc = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
                fc.material_index = skin
        # poles
        top = bm.verts.new(self.section(0.999, 0) * 0 + Vector((0, f.get('y_shift', 0.0) +
                                                                  (self.depth_back(0.99) - self.depth_front(0.99)) / 2, 1.0)))
        bot = bm.verts.new(Vector((0, f.get('y_shift', 0) + (self.depth_back(0.004) - self.depth_front(0.004)) / 2, 0.0)))
        for j in range(S):
            j1 = (j + 1) % S
            bm.faces.new((rows[-1][j], rows[-1][j1], top)).material_index = skin
            bm.faces.new((rows[0][j1], rows[0][j], bot)).material_index = skin
        self.tag('skin', [v for r in rows for v in r] + [top, bot])

    # ---------------------------------------------------------- eyes
    def eye_frame(self, side):
        e = self.f['eye']
        x = e['x'] * side
        z = e['z']
        # surface y at the eye centre (ray from the front)
        y_s = self.surface_y(x, z)
        r = e['r']
        c = Vector((x, y_s + r * e.get('sink', 0.85), z))
        yaw = math.radians(e.get('yaw', 8.0)) * side
        R = Matrix.Rotation(yaw, 3, 'Z')
        return c, R

    def surface_y(self, x, z):
        bvh = BVHTree.FromBMesh(self.bm)
        hit = bvh.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))
        return hit[0].y if hit[0] is not None else -self.depth_front(z)

    def _almond(self, side):
        e = self.f['eye']
        W = e['W']
        Au, Al = e['Au'], e['Al']
        tilt = e.get('tilt', 0.0)
        peak = e.get('peak', 0.0)   # shift of the upper-lid apex toward outer corner

        def upper(po):            # po: outward horizontal angle in [-W, W]
            t = po / W
            sh = t - peak
            base = max(0.0, 1 - sh * sh / (1 + abs(peak)) ** 2)
            return Au * base ** e.get('pu', 0.75) + tilt * t * W

        def lower(po):
            t = po / W
            return -Al * max(0.0, 1 - t * t) ** e.get('pl', 0.9) + tilt * t * W
        return upper, lower

    def sph(self, c, R, side, phi_o, psi, r):
        """Point on a sphere around eye centre c: outward angle phi_o, elevation psi."""
        phi = phi_o * side
        v = Vector((math.sin(phi) * math.cos(psi), -math.cos(phi) * math.cos(psi), math.sin(psi)))
        return c + (R @ v) * r

    def carve_sockets(self):
        e = self.f['eye']
        rl = e['r'] * e.get('lid_r', 1.13)
        frames_ = {}
        for side in (1, -1):
            c, R = self.eye_frame(side)
            Ri = R.inverted()
            Phi, Psi = e.get('Phi', 1.05), e.get('Psi', 0.85)
            upper, lower = self._almond(side)
            frames_[side] = (c, R)
            hole = set()
            for v in self._gv['skin']:
                rel = Ri @ (v.co - c)
                dist = rel.length
                if dist < 1e-6 or rel.y > 0.3 * dist:
                    continue
                phi_o = math.atan2(rel.x * side, -rel.y)
                psi = math.asin(max(-1, min(1, rel.z / dist)))
                q = (phi_o / Phi) ** 2 + (psi / Psi) ** 2
                if q >= 1.0:
                    continue
                w = 1 - smooth(0.78, 1.0, math.sqrt(q))
                target = rl * 0.975
                # inside the almond opening (plus a margin hidden by the lids) the skin is removed
                if abs(phi_o) < e['W'] * 1.12 and lower(phi_o) - 0.1 < psi < upper(phi_o) + 0.1:
                    hole.add(v)
                nd = dist + (target - dist) * w
                v.co = c + (v.co - c) * (nd / dist)
            dead = [f for f in self.bm.faces if all(v in hole for v in f.verts)]
            bmesh.ops.delete(self.bm, geom=dead, context='FACES_ONLY')
            loose = [v for v in hole if v.is_valid and not v.link_faces]
            bmesh.ops.delete(self.bm, geom=loose, context='VERTS')
            self._gv['skin'] = [v for v in self._gv['skin'] if v.is_valid]
        self.eyes = frames_

    def build_lids(self, M):
        """Annular eyelid surfaces on the lid sphere with a rolled margin."""
        e = self.f['eye']
        r = e['r']
        rl = r * e.get('lid_r', 1.13)
        skin = self.mi('skin', None)
        liner = self.mi('lash', MT.library()['lash'])
        self.lid_data = {}
        A = 64           # around the aperture
        K = 9            # rows from margin to outer edge
        Phi, Psi = e.get('Phi', 1.05) * 0.92, e.get('Psi', 0.85) * 0.92
        for side in (1, -1):
            c, R = self.eyes[side]
            upper, lower = self._almond(side)
            W = e['W']
            ring_rows = []
            info = []
            for a in range(A):
                # param around almond: 0..A/2 upper (outer->inner), A/2..A lower (inner->outer)
                h = a / (A / 2)
                if h <= 1:
                    po = W * math.cos(h * math.pi)        # outer(+W) -> inner(-W)
                    ps = upper(po)
                    up = True
                else:
                    po = W * math.cos((2 - h) * math.pi)
                    ps = lower(po)
                    up = False
                # outer boundary: ellipse in the same angular direction
                cx = 0.0
                cz = (upper(0) + lower(0)) * 0.5
                ang = math.atan2(ps - cz, po - cx)
                op, os_ = Phi * math.cos(ang), Psi * math.sin(ang) + cz * 0.5
                col = []
                for k in range(K + 1):
                    t = k / K
                    tt = t ** 0.85
                    pp = po + (op - po) * tt
                    ss = ps + (os_ - ps) * tt
                    rr = rl
                    # lid crease above the upper lid
                    if up and e.get('crease', 0):
                        rr -= r * e['crease'] * gauss(t - 0.42, 0.1) * math.sin(h * math.pi)
                    # puffy lower lid
                    if not up:
                        rr += r * 0.006 * gauss(t - 0.18, 0.1)
                    col.append((pp, ss, rr, t))
                info.append((po, ps, up))
                ring_rows.append(col)
            # margin: one row tucked toward the eyeball
            verts = []
            for a in range(A):
                po, ps, up = info[a]
                row = []
                vm = self.bm.verts.new(self.sph(c, R, side, po, ps, r * 1.085))
                row.append((vm, po, ps, -0.05, up))
                for (pp, ss, rr, t) in ring_rows[a]:
                    v = self.bm.verts.new(self.sph(c, R, side, pp, ss, rr))
                    row.append((v, pp, ss, t, up))
                verts.append(row)
            nrow = len(verts[0])
            for a in range(A):
                a1 = (a + 1) % A
                for k in range(nrow - 1):
                    q = (verts[a][k][0], verts[a1][k][0], verts[a1][k + 1][0], verts[a][k + 1][0])
                    if side < 0:
                        q = q[::-1]
                    try:
                        fc = self.bm.faces.new(q)
                        # dark lash line on the upper lid margin
                        fc.material_index = liner if (k == 0 and verts[a][k][4] and verts[a1][k][4]
                                                      and e.get('liner', True)) else skin
                    except ValueError:
                        pass
            upv = [it for row in verts for it in row if it[4]]
            lov = [it for row in verts for it in row if not it[4]]
            self.tag('lidU_%s' % ('L' if side > 0 else 'R'), [it[0] for it in upv])
            self.tag('lidL_%s' % ('L' if side > 0 else 'R'), [it[0] for it in lov])
            self.lid_data[side] = dict(c=c, R=R, verts=verts, upper=upper, lower=lower)

    def build_lashes(self):
        e = self.f['eye']
        L = e.get('lash')
        if not L:
            return
        lm = self.mi('lash', MT.library()['lash'])
        r = e['r']
        for side in (1, -1):
            d = self.lid_data[side]
            c, R = d['c'], d['R']
            upper, lower = d['upper'], d['lower']
            W = e['W']
            before = set(self.bm.verts)
            for (n, length, curl, which, dens, thick) in L:
                fn = upper if which == 'U' else lower
                for i in range(n):
                    t = (i + 0.5) / n
                    # denser and longer toward the outer corner
                    po = -W + 2 * W * (t ** dens)
                    if abs(po) > W * 0.96:
                        continue
                    ps = fn(po)
                    root = self.sph(c, R, side, po, ps, r * 1.12)
                    radial = (root - c).normalized()
                    upv = (R @ Vector((0, 0, 1 if which == 'U' else -1)))
                    outw = R @ Vector((side, 0, 0))
                    lo = length * (0.55 + 0.45 * smooth(-W, W, po)) * (1 + 0.2 * math.sin(i * 7.3))
                    tip_dir = (radial * 0.55 + upv * 0.75 + outw * 0.25 * (po / W)).normalized()
                    p1 = root + radial * lo * 0.35 + upv * lo * 0.1
                    p2 = root + tip_dir * lo * 0.75
                    p3 = root + tip_dir * lo + upv * lo * curl
                    path = catmull([root, p1, p2, p3], 6)
                    sweep(self.bm, path, lambda t, th=thick: (th * (1 - 0.8 * t),) * 2,
                          segs=4, mat=lm)
            self.tag('lash_%s' % ('L' if side > 0 else 'R'), [v for v in self.bm.verts if v not in before])

    # ---------------------------------------------------------- eyeballs (separate objects)
    def eyeballs(self, coll, s, M, iris_mat):
        e = self.f['eye']
        r = e['r']
        lib = MT.library()
        out = {}
        for side in (1, -1):
            c, R = self.eyes[side]
            bm = bmesh.new()
            # eyeball with a gentle corneal bulge, built around origin, front -Y
            def fn(u, v, rr=1.0):
                th = u * TAU
                ph = (v - 0.5) * math.pi
                p = Vector((math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph)))
                return p * rr
            from .core import grid_surface
            V = grid_surface(bm, fn, 40, 24, closed_u=True)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
            ob = obj_from_bm(bm, '%s_eye_%s' % (self.spec['id'], 'L' if side > 0 else 'R'), coll,
                             [iris_mat])
            # cornea cap
            bm = bmesh.new()
            ca = e.get('cornea', 0.34)
            def fc(u, v, rr=1.0):
                th = u * TAU
                a = v * ca * math.pi
                p = Vector((math.sin(a) * math.cos(th), -math.cos(a), math.sin(a) * math.sin(th)))
                bulge = 1.0 + 0.07 * (1 - v) ** 2
                return p * rr * 1.006 * bulge
            grid_surface(bm, fc, 32, 6, closed_u=True)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
            cob = obj_from_bm(bm, ob.name + '_cornea', coll, [lib['cornea']])
            ob.scale = (s * r, s * r, s * r)
            cob.parent = ob
            cob.scale = (1, 1, 1)
            ob.location = M @ (c * s)
            out[side] = ob
        return out

    # ---------------------------------------------------------- mouth
    def split_mouth(self):
        """Rip the mouth ring so the jaw can open; tag the lower lip side."""
        f = self.f
        zm, mw = f['mouth']['z'], f['mouth']['w']
        ri = self.zs.index(f['mouth']['z'])
        row = self.rows[ri]
        S = self.S
        edges = []
        for j in range(S):
            a, b = row[j], row[(j + 1) % S]
            if a.co.y < 0 and b.co.y < 0 and abs(a.co.x) < mw * 0.98 and abs(b.co.x) < mw * 0.98:
                e = self.bm.edges.get((a, b))
                if e:
                    edges.append(e)
        res = bmesh.ops.split_edges(self.bm, edges=edges)
        lower = []
        for v in self.bm.verts:
            if abs(v.co.z - zm) < 1e-6 and abs(v.co.x) < mw and v.co.y < 0:
                fz = [fc.calc_center_median().z for fc in v.link_faces]
                if fz and max(fz) < zm:
                    v.co.z -= 1e-4
                    lower.append(v)
        self.mouth_lower = set(lower)

    def build_mouth_parts(self):
        """Lips, cavity, teeth and tongue."""
        f = self.f
        m = f['mouth']
        lib = MT.library()
        lipm = self.mi('lips', MT.principled('%s_lips' % self.spec['id'], m['color'], rough=0.32,
                                             coat=0.5, coat_rough=0.15, sss=0.1))
        mw, zm = m['w'], m['z']
        bvh = BVHTree.FromBMesh(self.bm)

        def on_surface(x, z, out=0.0):
            hit = bvh.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))
            y = hit[0].y if hit[0] is not None else -self.depth_front(z)
            return Vector((x, y - out, z))
        n = 25
        for which in ('U', 'L'):
            pts = []
            for i in range(n):
                t = i / (n - 1)
                x = -mw + 2 * mw * t
                u = abs(x) / mw
                if which == 'U':
                    th = m['upper'] * (1 - u ** 2.2) ** 0.8
                    bow = m.get('bow', 0.004) * (gauss(abs(x) - mw * 0.22, mw * 0.12) - 0.6 * gauss(x, mw * 0.07))
                    zc = zm + th * 0.55 + bow
                else:
                    th = m['lower'] * (1 - u ** 2.0) ** 0.75
                    zc = zm - th * 0.55
                p = on_surface(x, zc, -th * 0.25)
                pts.append(p)
            def rad(t, which=which):
                x = -1 + 2 * t
                u = abs(x)
                th = (m['upper'] if which == 'U' else m['lower']) * (1 - u ** 2.2) ** 0.8
                return (max(th * 0.62, 0.0012), max(th * 0.75, 0.0012))
            rings = sweep(self.bm, pts, rad, segs=12, mat=lipm, up=Vector((0, -1, 0)))
            self.tag('lip' + which, [v for rg in rings for v in rg])
        # cavity, teeth, tongue (hidden until the jaw opens)
        y_front = on_surface(0, zm).y
        cav = self.mi('mouth', lib['mouth'])
        cb = []
        for i in range(10):
            for j in range(16):
                pass
        # cavity: an ellipsoid shell just behind the lips
        from .core import uv_sphere
        before = set(self.bm.verts)
        uv_sphere(self.bm, (0, y_front + mw * 0.75, zm), mw * 0.95, nu=20, nv=12, mat=cav,
                  scale=(1.0, 0.7, 0.55))
        cavv = [v for v in self.bm.verts if v not in before]
        self.tag('cavity', cavv)
        teeth = self.mi('teeth', lib['teeth'])
        for which, dz in (('U', 0.006), ('L', -0.006)):
            path = []
            for i in range(13):
                a = (i / 12 - 0.5) * 2.2
                path.append(Vector((math.sin(a) * mw * 0.72, y_front + mw * 0.32 - math.cos(a) * mw * 0.28 + mw * 0.28,
                                    zm + dz)))
            before = set(self.bm.verts)
            sweep(self.bm, path, lambda t: (0.0035, 0.006), segs=6, mat=teeth)
            self.tag('teeth' + which, [v for v in self.bm.verts if v not in before])
        before = set(self.bm.verts)
        tg = self.mi('tongue', lib['tongue'])
        uv_sphere(self.bm, (0, y_front + mw * 0.7, zm - 0.012), mw * 0.6, nu=16, nv=10, mat=tg,
                  scale=(1.0, 1.0, 0.35))
        self.tag('tongue', [v for v in self.bm.verts if v not in before])
        self.y_mouth = y_front

    # ---------------------------------------------------------- brows
    def build_brows(self, hair_mat):
        b = self.f.get('brows')
        if not b:
            return
        hm = self.mi('brow', hair_mat)
        bvh = BVHTree.FromBMesh(self.bm)
        for side in (1, -1):
            pts, n = [], 18
            for i in range(n):
                t = i / (n - 1)
                x = b['x0'] + (b['x1'] - b['x0']) * t
                z = b['z'] + b['arch'] * math.sin(math.pi * min(1, t / b.get('apex', 0.6)) * 0.5) \
                    - b.get('drop', 0.0) * smooth(b.get('apex', 0.6), 1.0, t)
                hit = bvh.ray_cast(Vector((x * side, -2.0, z)), Vector((0, 1, 0)))
                p = hit[0] if hit[0] is not None else Vector((x * side, -0.3, z))
                nrm = hit[1] if hit[0] is not None else Vector((0, -1, 0))
                pts.append((p, nrm))
            path = [p + nr * b['thick'] * 0.25 for p, nr in pts]
            def rad(t, b=b):
                w = b['width'] * (b.get('inner', 1.0) * (1 - t) + b.get('outer', 0.35) * t)
                w *= smooth(0.0, 0.08, t) * 0.5 + 0.5
                return (b['thick'] * 0.5, w * 0.5)
            before = set(self.bm.verts)
            from .core import _flat
            sweep(self.bm, path, rad, segs=12, mat=hm, up=Vector((0, -1, 0)), shape=_flat(0.35))
            self.tag('brow_%s' % ('L' if side > 0 else 'R'), [v for v in self.bm.verts if v not in before])

    # ---------------------------------------------------------- ears
    def build_ears(self):
        """Solid sculpted ears: helix rim, antihelix ridge, cupped concha, lobe."""
        e = self.f['ears']
        skin = self.mi('skin', None)
        from .core import grid_surface
        for side in (1, -1):
            bm = self.bm
            before = set(bm.verts)
            W, Hh, D = e['w'], e['h'] * 0.5, e['d']

            def fn(u, v):
                ph = u * TAU
                cy, sz = math.cos(ph), math.sin(ph)
                # C-shaped outline: fuller top, narrower soft lobe
                ky = 1.0 + 0.12 * sz
                y = W * cy * ky
                z = Hh * sz * (1.0 if sz > 0 else 0.92)
                R = math.sin(math.pi * v)
                X = D * 0.5 * math.cos(math.pi * v)
                if v < 0.5:                       # outward face: sculpt
                    rr = R
                    X += D * 0.55 * smooth(0.72, 0.9, rr) * (1 - smooth(0.93, 1.0, rr))   # helix rim
                    X += D * 0.25 * gauss(rr - 0.55, 0.07) * (1 if sz > -0.3 else 0.3)     # antihelix
                    X -= D * 0.75 * (1 - smooth(0.25, 0.5, rr)) * (1 if sz < 0.6 else 0.6)  # concha
                return Vector((X, y * R, z * R))
            grid_surface(bm, fn, 40, 16, closed_u=True, mat=skin)
            new = [v for v in bm.verts if v not in before]
            bmesh.ops.remove_doubles(bm, verts=new, dist=1e-5)
            new = [v for v in bm.verts if v not in before and v.is_valid]
            if side < 0:
                fs = list({f for v in new for f in v.link_faces})
                bmesh.ops.reverse_faces(bm, faces=fs)
            z = e['z']
            wz = self.width(z)
            M = (Matrix.Translation((side * (wz - e.get('inset', 0.02)), e['y'], z)) @
                 Matrix.Translation((0, -W, 0)) @
                 Matrix.Rotation(side * math.radians(e.get('out', 20)), 4, 'Z') @
                 Matrix.Translation((0, W, 0)) @
                 Matrix.Rotation(math.radians(e.get('tilt', 10)), 4, 'X'))
            if side < 0:
                M = M @ Matrix.Scale(-1, 4, Vector((1, 0, 0)))
            for v in new:
                v.co = M @ v.co
            self.tag('ear', new)

    # ---------------------------------------------------------- shells (beard, mustache)
    def shell(self, name, mat, field, grow=0.03, base_group='skin', smooth_iter=4):
        """Offset a copy of the skin along normals: thickness = field(co) (head
        units, negative values sink under the skin so edges blend smoothly)."""
        mi = self.mi(name, mat) if mat is not None else 0
        src = set(self._gv[base_group])
        self.bm.normal_update()
        nrm = {v: v.normal.copy() for v in src}
        faces = [f for f in self.bm.faces if all(v in src for v in f.verts)
                 and max(field(v.co, nrm[v]) for v in f.verts) > 0.0]
        if not faces:
            return
        res = bmesh.ops.duplicate(self.bm, geom=faces)
        nv = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
        nf = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
        self.bm.normal_update()
        for f in nf:
            f.material_index = mi
        T = {v: field(v.co, v.normal) for v in nv}
        N = {v: v.normal.copy() for v in nv}
        nvs = set(nv)
        for it in range(smooth_iter):
            T2 = {}
            for v in nv:
                nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in nvs]
                T2[v] = 0.5 * T[v] + 0.5 * (sum(T[u] for u in nb) / len(nb) if nb else T[v])
            T = T2
        for v in nv:
            if any(e.is_boundary for e in v.link_edges):
                T[v] = min(T[v], -0.01)
            v.co = v.co + N[v] * T[v]
        self.tag(name, nv)
        return nv

    # ---------------------------------------------------------- finalize
    def to_object(self, coll, s, M, skin_mat):
        self.mats[self.mat_index['skin']] = skin_mat
        bm = self.bm
        # merge mouth group bookkeeping
        bm.verts.index_update()
        for v in bm.verts:
            v.co = M @ (v.co * s)
        idx = {}
        for g, vs in self._gv.items():
            idx[g] = sorted({v.index for v in vs if v.is_valid})
        idx['jaw_lower'] = sorted({v.index for v in self.mouth_lower if v.is_valid})
        ob = obj_from_bm(bm, '%s_head' % self.spec['id'], coll, self.mats)
        for g, ids in idx.items():
            vg = ob.vertex_groups.new(name='face_' + g)
            vg.add(ids, 1.0, 'REPLACE')
        self.ob = ob
        return ob
