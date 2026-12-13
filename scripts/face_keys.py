"""Facial shape keys: expressions, blinks and speech visemes.

Every key is built from a few analytic displacement fields (jaw rotation,
lip-corner lift, pucker, press, brow lift, lid rotation) evaluated in head
units on the rest mesh.  Because skin, lids, lashes, lips, teeth, beard and
mustache live in the same mesh, one key moves all of them coherently.
"""
import math
from mathutils import Vector, Matrix, Quaternion

from .core import smooth, gauss

EXPRESSIONS = ['smile_gentle', 'happy', 'concerned', 'surprised', 'thinking',
               'blink_L', 'blink_R', 'blink', 'brow_raise', 'mouth_open', 'mouth_closed']
VISEMES = ['vis_A', 'vis_E', 'vis_I', 'vis_O', 'vis_U', 'vis_MBP', 'vis_FV', 'vis_L', 'vis_rest']


class Fields:
    def __init__(self, head, ob, s, M):
        self.h = head
        self.f = head.f
        self.s = s
        self.M = M
        self.Mi = M.inverted()
        me = ob.data
        names = {g.index: g.name[5:] for g in ob.vertex_groups if g.name.startswith('face_')}
        self.groups = [set() for _ in me.vertices]
        for v in me.vertices:
            for g in v.groups:
                n = names.get(g.group)
                if n:
                    self.groups[v.index].add(n)
        self.P = [(self.Mi @ v.co) / s for v in me.vertices]
        m = self.f['mouth']
        self.zm, self.mw = m['z'], m['w']
        self.ym = head.y_mouth
        self.jaw_pivot = Vector((0, 0.02, 0.38))

    # ---------------------------------------------------------------- weights
    def jaw_w(self, i):
        g = self.groups[i]
        p = self.P[i]
        if g & {'lipL', 'teethL', 'tongue', 'jaw_lower'}:
            return 1.0
        if g & {'lipU', 'teethU', 'mustache', 'hair', 'brow_L', 'brow_R', 'ear', 'headband'}:
            return 0.0
        if any(k.startswith(('lid', 'lash')) for k in g):
            return 0.0
        if 'cavity' in g:
            return 0.5 * smooth(self.zm + 0.01, self.zm - 0.03, p.z)
        x, y, z = p
        if z >= self.zm:
            return 0.0
        inner = 1 - smooth(self.mw * 0.9, self.mw * 1.5, abs(x))
        ramp = smooth(self.zm, self.zm - 0.06, z)
        w = max(inner, ramp)
        w *= 1 - smooth(-0.04, 0.12, y)          # back of the jaw stays with the neck
        w *= 1 - smooth(0.29, 0.36, abs(x)) * 0.6
        return w

    def mouth_zone(self, p, sx=1.6, sz=0.05):
        return gauss(abs(p.x) / (self.mw * sx), 0.6) * gauss((p.z - self.zm) / sz, 0.7) * \
            (1 - smooth(-0.05, 0.1, p.y))

    # ---------------------------------------------------------------- fields
    def jaw(self, i, amt):
        w = self.jaw_w(i) * amt
        if w <= 0:
            return Vector()
        p = self.P[i]
        a = math.radians(15) * w
        R = Matrix.Rotation(a, 3, 'X')
        return (R @ (p - self.jaw_pivot) + self.jaw_pivot) - p

    def corners(self, i, amt, side=0):
        p = self.P[i]
        g = self.groups[i]
        if g & {'hair', 'ear', 'brow_L', 'brow_R', 'headband'}:
            return Vector()
        if side and (p.x * side) < 0:
            return Vector()
        c = gauss(abs(p.x) - self.mw, 0.032) * gauss(p.z - self.zm, 0.035) * (1 - smooth(-0.05, 0.1, p.y))
        ck = gauss(abs(p.x) - 0.19, 0.07) * gauss(p.z - 0.37, 0.06) * (1 - smooth(-0.1, 0.05, p.y))
        if any(k.startswith(('lid', 'lash')) for k in g):
            ck *= 0.3
        sx = 1 if p.x >= 0 else -1
        return Vector((sx * 0.006 * c, 0.004 * c, 0.016 * c + 0.009 * ck)) * amt

    def wide(self, i, amt):
        p = self.P[i]
        m = self.mouth_zone(p)
        return Vector((p.x * 0.18 * m, 0.003 * m, 0)) * amt

    def pucker(self, i, amt):
        p = self.P[i]
        m = self.mouth_zone(p, 1.4, 0.045)
        return Vector((-p.x * 0.42 * m, -0.016 * m, 0)) * amt

    def press(self, i, amt):
        p = self.P[i]
        g = self.groups[i]
        m = self.mouth_zone(p, 1.2, 0.03)
        if 'lipU' in g:
            return Vector((0, 0.002, -0.003)) * amt
        if 'lipL' in g:
            return Vector((0, 0.003, 0.004)) * amt
        return Vector((0, 0.001 * m, 0)) * amt

    def lower_lip_tuck(self, i, amt):
        if 'lipL' in self.groups[i]:
            return Vector((0, 0.012, 0.007)) * amt
        return Vector()

    def tongue_up(self, i, amt):
        if 'tongue' in self.groups[i]:
            return Vector((0, -0.006, 0.02)) * amt
        return Vector()

    def brow(self, i, inner, outer, side=0):
        p = self.P[i]
        g = self.groups[i]
        if side and p.x * side < 0:
            return Vector()
        ex = self.f['eye']['x']
        t = smooth(0.03, ex * 1.8, abs(p.x))
        a = inner * (1 - t) + outer * t
        if g & {'brow_L', 'brow_R'}:
            w = 1.0
        elif g & {'hair', 'ear', 'headband'} or any(k.startswith(('lid', 'lash')) for k in g):
            w = 0.0
        else:
            ez = self.f['eye']['z']
            w = smooth(ez + 0.06, ez + 0.11, p.z) * (1 - smooth(ez + 0.2, ez + 0.32, p.z)) * \
                gauss(abs(p.x) - ex, 0.13) * (1 - smooth(-0.1, 0.05, p.y))
        dz = 0.03 * a * w
        dx = -0.006 * max(0.0, inner) * (1 - t) * w * (1 if p.x > 0 else -1)
        return Vector((dx, 0, dz))

    def lid(self, i, side, up_amt, low_amt):
        """Rotate lid geometry around the eye's horizontal axis.
        up_amt=1 closes the upper lid to the lower lid line; negative opens."""
        g = self.groups[i]
        S = 'L' if side > 0 else 'R'
        isU = ('lidU_' + S) in g or ('lash_' + S) in g
        isL = ('lidL_' + S) in g
        if not (isU or isL):
            return Vector()
        p = self.P[i]
        c, R = self.h.eyes[side]
        Ri = R.inverted()
        rel = Ri @ (p - c)
        dist = rel.length
        upper, lower = self.h._almond(side)
        phi_o = math.atan2(rel.x * side, -rel.y)
        psi = math.asin(max(-1, min(1, rel.z / max(dist, 1e-6))))
        W = self.f['eye']['W']
        po = max(-W, min(W, phi_o))
        gap = upper(po) - lower(po)
        if isU:
            outer = self.f['eye'].get('Psi', 0.78) * 0.92
            # rows near the margin rotate fully, the outer rows stay put
            wrow = 1 - smooth(upper(po), upper(po) + (outer - upper(po)) * 0.85, psi)
            if ('lash_' + S) in g:
                wrow = 1.0
            ang = -(gap * 0.92) * up_amt * wrow
        else:
            outer = -self.f['eye'].get('Psi', 0.78) * 0.92
            wrow = 1 - smooth(-lower(po), -lower(po) + (-outer + lower(po)) * 0.85, -psi)
            ang = gap * 0.1 * low_amt * wrow
        axis = R @ Vector((1, 0, 0))
        q = Quaternion(axis, -ang * side if False else -ang)
        # rotation about the eye centre: positive ang raises, negative lowers
        newp = c + Quaternion(axis, -ang) @ (p - c) if False else c + Matrix.Rotation(-ang, 3, axis) @ (p - c)
        # make "lower the upper lid" rotate downward regardless of axis sign
        return newp - p


KEY_RECIPES = {
    'smile_gentle': [('corners', 1.0), ('wide', 0.45)],
    'happy': [('corners', 1.5), ('wide', 0.8), ('jaw', 0.22), ('lid_both', (0.25, 1.0)), ('brow', (0.25, 0.25))],
    'concerned': [('brow', (1.0, -0.4)), ('corners', -0.5), ('press', 0.3)],
    'surprised': [('brow', (1.0, 1.0)), ('lid_both', (-0.25, 0.0)), ('jaw', 0.55), ('pucker', 0.3)],
    'thinking': [('brow_L', (0.9, 0.9)), ('brow_R', (-0.4, -0.4)), ('press', 0.6), ('corners_L', 0.3),
                 ('lid_R', (0.25, 0.6))],
    'blink_L': [('lid_L', (1.0, 0.3))],
    'blink_R': [('lid_R', (1.0, 0.3))],
    'blink': [('lid_both', (1.0, 0.3))],
    'brow_raise': [('brow', (1.0, 1.0))],
    'mouth_open': [('jaw', 1.0)],
    'mouth_closed': [('press', 1.0)],
    'vis_A': [('jaw', 0.75), ('wide', 0.2)],
    'vis_E': [('jaw', 0.35), ('wide', 0.8), ('corners', 0.2)],
    'vis_I': [('jaw', 0.18), ('wide', 1.0), ('corners', 0.3)],
    'vis_O': [('jaw', 0.55), ('pucker', 0.6)],
    'vis_U': [('jaw', 0.2), ('pucker', 1.0)],
    'vis_MBP': [('press', 1.0)],
    'vis_FV': [('jaw', 0.1), ('tuck', 1.0)],
    'vis_L': [('jaw', 0.4), ('tongue', 1.0)],
    'vis_rest': [('jaw', 0.05)],
}


def build_keys(head, ob, s, M):
    F = Fields(head, ob, s, M)
    me = ob.data
    basis = ob.shape_key_add(name='Basis', from_mix=False)
    n = len(me.vertices)

    def disp(i, op, amt):
        if op == 'jaw':
            return F.jaw(i, amt)
        if op == 'corners':
            return F.corners(i, amt)
        if op == 'corners_L':
            return F.corners(i, amt, side=1)
        if op == 'wide':
            return F.wide(i, amt)
        if op == 'pucker':
            return F.pucker(i, amt)
        if op == 'press':
            return F.press(i, amt)
        if op == 'tuck':
            return F.lower_lip_tuck(i, amt)
        if op == 'tongue':
            return F.tongue_up(i, amt)
        if op == 'brow':
            return F.brow(i, *amt)
        if op == 'brow_L':
            return F.brow(i, *amt, side=1)
        if op == 'brow_R':
            return F.brow(i, *amt, side=-1)
        if op == 'lid_L':
            return F.lid(i, 1, *amt)
        if op == 'lid_R':
            return F.lid(i, -1, *amt)
        if op == 'lid_both':
            return F.lid(i, 1, *amt) + F.lid(i, -1, *amt)
        raise KeyError(op)
    made = []
    for name in EXPRESSIONS + VISEMES:
        kb = ob.shape_key_add(name=name, from_mix=False)
        data = kb.data
        for i in range(n):
            d = Vector()
            for op, amt in KEY_RECIPES[name]:
                d += disp(i, op, amt)
            if d.length_squared > 1e-14:
                p = F.P[i] + d
                data[i].co = M @ (p * s)
        made.append(name)
    return made


def add_jaw_driver(ob, arm):
    """mouth_open follows the jaw bone's X rotation (-0.25 rad = fully open:
    the chin swings down and back)."""
    kb = ob.data.shape_keys.key_blocks['mouth_open']
    fc = kb.driver_add('value')
    drv = fc.driver
    drv.type = 'SCRIPTED'
    v = drv.variables.new()
    v.name = 'j'
    v.type = 'TRANSFORMS'
    v.targets[0].id = arm
    v.targets[0].bone_target = 'jaw'
    v.targets[0].transform_type = 'ROT_X'
    v.targets[0].transform_space = 'LOCAL_SPACE'
    drv.expression = 'max(0.0, min(1.0, -j / 0.25))'


def add_face_controls(ob, arm, names):
    """Expose every facial shape key as a custom property on the rig object
    (fx_<key>, 0..1) and drive the key from it. Facial animation then
    lives in the armature's Action together with the body motion."""
    pb = arm      # properties live on the rig object: arm["fx_<key>"]
    kbs = ob.data.shape_keys.key_blocks
    for n in names:
        if n not in kbs or n == 'mouth_open':
            continue
        prop = 'fx_' + n
        pb[prop] = 0.0
        ui = pb.id_properties_ui(prop)
        ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0)
        fc = kbs[n].driver_add('value')
        drv = fc.driver
        drv.type = 'AVERAGE'
        v = drv.variables.new()
        v.name = 'p'
        v.type = 'SINGLE_PROP'
        v.targets[0].id = arm
        v.targets[0].data_path = '["%s"]' % prop
