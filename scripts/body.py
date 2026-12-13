"""Continuous organic body mesh + skeleton definition.

The body is generated with Blender's Skin modifier from a joint graph
(pelvis root, spine, neck, clavicles, arms, palm, five three-jointed fingers,
legs, feet) and smoothed with Subdivision Surface, so shoulders, elbows,
wrists, hips and knees are one continuous surface (no ball-joint seams).

Character faces -Y; the character's LEFT side is +X.  Rest pose is a relaxed
A-pose (arms 32 deg from vertical) which deforms best at the shoulders.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

from .core import smooth, lerp


def joints(spec):
    """Joint positions (metres) and radii from the spec proportions."""
    H = spec['H']
    b = spec['body']
    J = {}
    R = {}

    def P(x, y, z):
        return Vector((x * H, y * H, z * H))
    zc = 1.0 - spec['head_frac']                    # chin height
    J['pelvis'] = P(0, 0.0, b['pelvis'])
    J['waist'] = P(0, 0.002, b['waist'])
    J['chest'] = P(0, 0.0, b['chest'])
    J['chest_top'] = P(0, 0.004, b['shoulder'] + 0.005)
    J['neck0'] = P(0, 0.006, b['shoulder'] + 0.02)
    J['neck1'] = P(0, b.get('neck_fwd', 0.0) * 0.5 + 0.006, (b['shoulder'] + zc) / 2 + 0.01)
    J['neck2'] = P(0, b.get('neck_fwd', 0.0) + 0.008, zc + spec['head_frac'] * 0.22)
    J['head_top'] = P(0, 0.0, 1.0)
    A = math.radians(b.get('arm_angle', 32))
    for s, S in ((1, 'L'), (-1, 'R')):
        sh = P(s * b['shoulder_w'], 0.004, b['shoulder'])
        J['clav0_' + S] = P(s * 0.012, -0.004, b['shoulder'] + 0.002)
        J['shoulder_' + S] = sh
        d = Vector((s * math.sin(A), 0.0, -math.cos(A)))
        J['elbow_' + S] = sh + d * (b['uparm'] * H)
        J['wrist_' + S] = J['elbow_' + S] + d * (b['farm'] * H)
        # hand frame: down the arm, palm faces the body, thumb toward the front
        n = Vector((-s * math.cos(A), 0.0, -math.sin(A)))       # palm normal (toward body)
        wdir = Vector((0, -1, 0))                               # thumb side = front
        hl = b['hand'] * H
        J['palm_' + S] = J['wrist_' + S] + d * hl * 0.25
        J['knuck_' + S] = J['wrist_' + S] + d * hl * 0.5
        fingers = dict(index=(-1.45, 0.92), middle=(-0.48, 1.0), ring=(0.48, 0.94), pinky=(1.4, 0.76))
        pw = b['palm_w'] * H
        for fn, (off, ln) in fingers.items():
            base = J['knuck_' + S] + wdir * (-off * pw * 0.30) + d * hl * 0.03 * (1 - abs(off) / 1.5)
            L = hl * 0.5 * ln
            spread = wdir * (-off * 0.05)
            dd = (d + spread).normalized()
            J['%s1_%s' % (fn, S)] = base
            J['%s2_%s' % (fn, S)] = base + dd * L * 0.44
            J['%s3_%s' % (fn, S)] = base + dd * L * 0.72
            J['%s4_%s' % (fn, S)] = base + dd * L
        # thumb: from the palm base toward the front, angled down
        tb = J['wrist_' + S] + d * hl * 0.08 + wdir * pw * 0.32 + n * pw * 0.05
        td = (d * 0.75 + wdir * 0.55 + n * 0.25).normalized()
        TL = hl * 0.46
        J['thumb1_' + S] = tb
        J['thumb2_' + S] = tb + td * TL * 0.38
        td2 = (d * 0.9 + wdir * 0.3 + n * 0.3).normalized()
        J['thumb3_' + S] = J['thumb2_' + S] + td2 * TL * 0.33
        J['thumb4_' + S] = J['thumb3_' + S] + td2 * TL * 0.29
        # legs
        J['hip_' + S] = P(s * b['hip_w'], 0.0, b['hip'])
        J['knee_' + S] = P(s * b['hip_w'] * 0.92, -0.004, b['knee'])
        J['ankle_' + S] = P(s * b['hip_w'] * 0.88, 0.004, b['ankle'])
        fl = b['foot'] * H
        J['ball_' + S] = J['ankle_' + S] + Vector((s * 0.004 * H, -fl * 0.62, -b['ankle'] * H * 0.62))
        J['toe_' + S] = J['ball_' + S] + Vector((s * 0.002 * H, -fl * 0.30, -b['ankle'] * H * 0.12))
        J['heel_' + S] = J['ankle_' + S] + Vector((0, fl * 0.16, -b['ankle'] * H * 0.72))
    return J


def skin_graph(spec, J):
    """Vertices [(name, pos, rx, ry)] and edges for the Skin modifier."""
    H = spec['H']
    b = spec['body']
    r = b['radii']
    V = []
    E = []
    idx = {}

    def add(name, pos, rx, ry=None):
        idx[name] = len(V)
        V.append((name, pos, rx * H, (ry if ry is not None else rx) * H))

    def edge(a, c):
        E.append((idx[a], idx[c]))
    add('pelvis', J['pelvis'], r['pelvis'][0], r['pelvis'][1])
    add('belly', (J['pelvis'] + J['waist']) / 2, r['belly'][0], r['belly'][1])
    add('waist', J['waist'], r['waist'][0], r['waist'][1])
    add('chest', J['chest'], r['chest'][0], r['chest'][1])
    add('chest_top', J['chest_top'], r['chest_top'][0], r['chest_top'][1])
    add('neck0', J['neck0'], r['neck'] * 1.25)
    add('neck1', J['neck1'], r['neck'])
    add('neck2', J['neck2'], r['neck'] * 0.98)
    for a, c in (('pelvis', 'belly'), ('belly', 'waist'), ('waist', 'chest'), ('chest', 'chest_top'),
                 ('chest_top', 'neck0'), ('neck0', 'neck1'), ('neck1', 'neck2')):
        edge(a, c)
    for S in ('L', 'R'):
        add('shoulder_' + S, J['shoulder_' + S], r['shoulder'])
        sh, el, wr = J['shoulder_' + S], J['elbow_' + S], J['wrist_' + S]
        add('bicep_' + S, sh.lerp(el, 0.45), r['bicep'])
        add('elbow_' + S, el, r['elbow'])
        add('forearm_' + S, el.lerp(wr, 0.3), r['forearm'])
        add('wrist_' + S, wr, r['wrist'][0], r['wrist'][1])
        add('palm_' + S, J['palm_' + S], r['palm'][0], r['palm'][1])
        add('knuck_' + S, J['knuck_' + S], r['knuck'][0], r['knuck'][1])
        edge('chest_top', 'shoulder_' + S)
        for a, c in (('shoulder_', 'bicep_'), ('bicep_', 'elbow_'), ('elbow_', 'forearm_'),
                     ('forearm_', 'wrist_'), ('wrist_', 'palm_'), ('palm_', 'knuck_')):
            edge(a + S, c + S)
        for fn in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            fr = r['finger'] * (dict(index=1.0, middle=1.04, ring=0.96, pinky=0.84, thumb=1.18)[fn])
            for k in range(1, 5):
                add('%s%d_%s' % (fn, k, S), J['%s%d_%s' % (fn, k, S)], fr * (1 - 0.07 * k))
            for k in range(1, 4):
                edge('%s%d_%s' % (fn, k, S), '%s%d_%s' % (fn, k + 1, S))
            edge(('knuck_' if fn != 'thumb' else 'palm_') + S, '%s1_%s' % (fn, S))
        hp, kn, an = J['hip_' + S], J['knee_' + S], J['ankle_' + S]
        add('hip_' + S, hp, r['thigh'])
        add('thigh_' + S, hp.lerp(kn, 0.45), r['thigh_mid'])
        add('knee_' + S, kn, r['knee'])
        add('calf_' + S, kn.lerp(an, 0.28), r['calf'])
        add('shin_' + S, kn.lerp(an, 0.65), r['shin'])
        add('ankle_' + S, an, r['ankle'])
        add('ball_' + S, J['ball_' + S], r['ball'][0], r['ball'][1])
        add('toe_' + S, J['toe_' + S], r['toe'][0], r['toe'][1])
        add('heel_' + S, J['heel_' + S], r['heel'])
        edge('pelvis', 'hip_' + S)
        for a, c in (('hip_', 'thigh_'), ('thigh_', 'knee_'), ('knee_', 'calf_'), ('calf_', 'shin_'),
                     ('shin_', 'ankle_'), ('ankle_', 'ball_'), ('ball_', 'toe_'), ('ankle_', 'heel_')):
            edge(a + S, c + S)
    return V, E, idx


def build_body(spec, coll, skin_mat):
    J = joints(spec)
    V, E, idx = skin_graph(spec, J)
    me = bpy.data.meshes.new(spec['id'] + '_body')
    me.from_pydata([v[1] for v in V], E, [])
    ob = bpy.data.objects.new(spec['id'] + '_body', me)
    coll.objects.link(ob)
    sk = ob.modifiers.new('Skin', 'SKIN')
    sk.branch_smoothing = 0.6
    sk.use_smooth_shade = True
    swap = set(spec['body'].get('swap_radius', ()))
    for i, (name, pos, rx, ry) in enumerate(V):
        sv = me.skin_vertices[0].data[i]
        base = name.split('_')[0]
        # Skin frames along the arms put "x" across the palm thickness: swap there
        if base in ('wrist', 'palm', 'knuck') or base in swap:
            sv.radius = (ry, rx)
        else:
            sv.radius = (rx, ry)
    me.skin_vertices[0].data[idx['pelvis']].use_root = True
    from .core import apply_modifiers
    apply_modifiers(ob)
    # one level of smoothing baked (cage for skinning), one more live after the armature
    m = ob.modifiers.new('Subdivision', 'SUBSURF')
    m.levels = 1
    apply_modifiers(ob)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.materials.append(skin_mat)
    return ob, J


# ----------------------------------------------------------------- weights
def segments(J, spec):
    """Deform-bone segments (bone, head, tail, r_head, r_tail, parent)."""
    H = spec['H']
    r = spec['body']['radii']
    S = []

    def seg(b, a, c, ra, rc, parent):
        S.append((b, a, c, ra * H, rc * H, parent))
    seg('hips', J['pelvis'] + Vector((0, 0, -0.03 * H)), J['pelvis'].lerp(J['waist'], 0.5),
        r['pelvis'][0], r['belly'][0], None)
    seg('spine', J['pelvis'].lerp(J['waist'], 0.5), J['chest'], r['belly'][0], r['chest'][0], 'hips')
    seg('chest', J['chest'], J['chest_top'], r['chest'][0], r['chest_top'][0], 'spine')
    seg('neck', J['neck0'], J['neck2'], r['neck'] * 1.2, r['neck'], 'chest')
    seg('head', J['neck2'], J['head_top'], r['neck'], r['neck'], 'neck')
    for s in ('L', 'R'):
        seg('clav_' + s, J['clav0_' + s], J['shoulder_' + s], r['chest_top'][1], r['shoulder'], 'chest')
        seg('uparm_' + s, J['shoulder_' + s], J['elbow_' + s], r['shoulder'], r['elbow'], 'clav_' + s)
        seg('farm_' + s, J['elbow_' + s], J['wrist_' + s], r['elbow'], r['wrist'][0], 'uparm_' + s)
        seg('hand_' + s, J['wrist_' + s], J['knuck_' + s], r['wrist'][0], r['knuck'][0], 'farm_' + s)
        for fn in ('thumb', 'index', 'middle', 'ring', 'pinky'):
            par = 'hand_' + s
            for k in range(1, 4):
                bn = '%s_%d_%s' % (fn, k, s)
                seg(bn, J['%s%d_%s' % (fn, k, s)], J['%s%d_%s' % (fn, k + 1, s)], r['finger'], r['finger'], par)
                par = bn
        seg('thigh_' + s, J['hip_' + s], J['knee_' + s], r['thigh'], r['knee'], 'hips')
        seg('shin_' + s, J['knee_' + s], J['ankle_' + s], r['knee'], r['ankle'], 'thigh_' + s)
        seg('foot_' + s, J['ankle_' + s], J['ball_' + s], r['ankle'], r['ball'][0], 'shin_' + s)
        seg('toe_' + s, J['ball_' + s], J['toe_' + s], r['ball'][0], r['toe'][0], 'foot_' + s)
    return S


def _seg_dist(p, a, c):
    ac = c - a
    L2 = ac.length_squared
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, (p - a).dot(ac) / L2))
    return (p - (a + ac * t)).length, t


def assign_weights(ob, segs, sharp=1.0, only=None, loose=None, matrix=None, loose_z=None):
    """Smooth skin weights from distance-to-bone-segment (radius normalised).

    For each vertex the closest segment wins; its parent and children get
    gaussian blended influence so joints bend smoothly.  `only` restricts
    candidate bones; `loose` = (bone, amount) mixes a fraction of a bone
    into every vertex (used to calm long coat skirts).
    """
    children = {}
    for s in segs:
        if s[5]:
            children.setdefault(s[5], []).append(s[0])
    bymap = {s[0]: s for s in segs}
    cand_all = [s for s in segs if (only is None or s[0] in only)]
    vgs = {}
    mw = matrix or ob.matrix_world
    me = ob.data
    sl = me.attributes.get('sleeve')
    sl_s = me.attributes.get('sleeve_s')
    sleeve_side = [a.value for a in sl.data] if sl else None
    sleeve_s = [a.value for a in sl_s.data] if sl_s else None
    for v in me.vertices:
        p = mw @ v.co
        if sleeve_side and sleeve_side[v.index]:
            S = 'L' if sleeve_side[v.index] == 1 else 'R'
            _sleeve_weights(ob, v.index, p, S, sleeve_s[v.index], bymap, vgs)
            continue
        best, bd = None, 1e9
        for s in cand_all:
            d, t = _seg_dist(p, s[1], s[2])
            rr = s[3] + (s[4] - s[3]) * t
            dn = d / max(rr, 1e-4)
            if dn < bd:
                bd, best = dn, s
        names = [best[0]]
        if best[5] and (only is None or best[5] in only):
            names.append(best[5])
        for c in children.get(best[0], []):
            if only is None or c in only:
                names.append(c)
        ws = {}
        for n in names:
            s = bymap[n]
            d, t = _seg_dist(p, s[1], s[2])
            rr = s[3] + (s[4] - s[3]) * t
            ws[n] = math.exp(-((d / max(rr, 1e-4)) / (1.15 * sharp)) ** 2 * 2.0) + 1e-6
        # suppress the far side so fingers do not drag the palm etc.
        tot = sum(ws.values())
        if loose and best[0] != loose[0] and loose_z is not None:
            amt = loose[1] * smooth(loose_z, loose_z - 0.12, p.z)
            if best[0].startswith(('uparm', 'farm', 'hand', 'clav')) or '_' in best[0] and best[0].split('_')[0] in (
                    'thumb', 'index', 'middle', 'ring', 'pinky'):
                amt = 0.0
            if amt > 0:
                for n in ws:
                    ws[n] *= (1 - amt)
                ws[loose[0]] = ws.get(loose[0], 0) + amt * tot
                tot = sum(ws.values())
        for n, w in ws.items():
            w /= tot
            if w < 0.01:
                continue
            g = vgs.get(n)
            if g is None:
                g = ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
                vgs[n] = g
            g.add([v.index], w, 'ADD')


def _sleeve_weights(ob, vi, p, S, sdist, bymap, vgs):
    """Sleeve vertices follow the arm chain; the sleeve root (inside the
    shoulder) blends into the chest so the armhole stays attached."""
    arm = ['uparm_' + S, 'farm_' + S, 'hand_' + S]
    ws = {}
    for n in arm:
        s = bymap[n]
        d, t = _seg_dist(p, s[1], s[2])
        if n == 'uparm_' + S:
            d *= 0.6          # prefer the upper arm near the shoulder
        ws[n] = math.exp(-(d / max(s[3], 1e-4)) ** 2 * 1.2) + 1e-6
    tot = sum(ws.values())
    for n in ws:
        ws[n] /= tot
    sh = bymap['uparm_' + S][1]
    root = bymap['clav_' + S][1]
    L_in = max((sh - root).length * 0.55, 1e-3)
    k = smooth(0.35, 1.25, sdist / L_in)
    for n in ws:
        ws[n] *= k
    ws['chest'] = (1 - k) * 0.6
    ws['clav_' + S] = (1 - k) * 0.4
    for n, w in ws.items():
        if w < 0.01:
            continue
        g = vgs.get(n)
        if g is None:
            g = ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
            vgs[n] = g
        g.add([vi], w, 'ADD')
