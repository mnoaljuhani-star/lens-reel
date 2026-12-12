"""Articulated porcelain-doll characters.

Each character is a real armature (root / spine / neck / head / arms with
articulated fingers / IK legs) with rigid sculpted parts parented to bones,
like a stop-motion puppet, and cloth (gowns, lab coats) skinned with
weighted vertex groups so hems swing with the legs and sway with motion.
"""
import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector
import lib
from lib import P, hexcol, mat

TEX = None  # set by build.py (absolute texture dir)

# ------------------------------------------------------------------ specs
SPECS = {
    'sara': dict(  # female patient (ref: headband + flower gown)
        sex='f', scale=1.0, skin='skin', eyes='doll', iris='iris',
        hair='bun', headband=True, outfit='gown_f', gown_tex='gown_sara.png',
        legs='bare', shoes='slipper', wristband=True),
    'yusuf': dict(  # young male patient (curly hair, beard)
        sex='m', scale=1.06, skin='skin_m', eyes='soft', iris='iris_brown',
        hair='curly', beard=True, outfit='gown_m', gown_tex='gown_yusuf.png',
        legs='trousers', trouser='#9db7d8', shoes='slipper', wristband=True),
    'grandpa': dict(  # elderly patient (glasses, white moustache, IV)
        sex='m', scale=1.02, skin='skin_old', eyes='soft', iris='iris_brown',
        hair='bald', moustache=True, glasses=True, outfit='gown_m',
        gown_tex='gown_grandpa.png', legs='trousers', trouser='#a9bad6',
        shoes='slipper_grey', wristband=True, iv=True, thin=0.9),
    'layla': dict(  # female doctor
        sex='f', scale=1.0, skin='skin', eyes='doll', iris='iris',
        hair='bun', outfit='coat', scrub='#4d5f92', legs='trousers',
        trouser='#56679a', shoes='sneaker', stetho=True, earrings=True),
    'omar': dict(  # male doctor
        sex='m', scale=1.06, skin='skin', eyes='doll_m', iris='iris',
        hair='pompadour', beard=True, outfit='coat', scrub='#2b3a63',
        legs='trousers', trouser='#2b3a63', shoes='sneaker', stetho=True),
    'huda': dict(  # nurse (new, same doll language)
        sex='f', scale=0.98, skin='skin', eyes='doll', iris='iris',
        hair='bun', cap=True, outfit='scrubs', scrub='#5fa9ab',
        legs='trousers', trouser='#5fa9ab', shoes='sneaker', earrings=True),
    'mona': dict(  # receptionist (new)
        sex='f', scale=0.99, skin='skin', eyes='doll', iris='iris_brown',
        hair='bun', outfit='blazer', scrub='#33456f', skirt='#efe6d6',
        legs='bare', shoes='flat', earrings=True),
}

# ------------------------------------------------------------------ skeleton
# (name, head, tail, parent) in metres for a 1.0-scale female; +x = left
BONES = [
    ('root', (0, 0, 0), (0, 0.25, 0), None),
    ('hips', (0, 0, 0.86), (0, 0, 1.0), 'root'),
    ('spine', (0, 0, 1.0), (0, 0, 1.17), 'hips'),
    ('chest', (0, 0, 1.17), (0, 0, 1.27), 'spine'),
    ('neck', (0, 0, 1.27), (0, 0, 1.43), 'chest'),
    ('head', (0, 0, 1.43), (0, 0, 1.75), 'neck'),
    ('skirt', (0, 0, 0.86), (0, 0, 0.36), 'hips'),
]
for s, sx in (('L', 1), ('R', -1)):
    BONES += [
        (f'clav_{s}', (0.03 * sx, 0, 1.25), (0.15 * sx, 0, 1.255), 'chest'),
        (f'uparm_{s}', (0.155 * sx, 0, 1.245), (0.17 * sx, 0.012, 0.985), f'clav_{s}'),
        (f'farm_{s}', (0.17 * sx, 0.012, 0.985), (0.178 * sx, -0.004, 0.745), f'uparm_{s}'),
        (f'hand_{s}', (0.178 * sx, -0.004, 0.745), (0.178 * sx, -0.004, 0.672), f'farm_{s}'),
        (f'thigh_{s}', (0.085 * sx, 0, 0.86), (0.085 * sx, -0.02, 0.465), 'hips'),
        (f'shin_{s}', (0.085 * sx, -0.02, 0.465), (0.085 * sx, 0, 0.07), f'thigh_{s}'),
        (f'foot_{s}', (0.085 * sx, 0, 0.07), (0.085 * sx, -0.115, 0.025), f'shin_{s}'),
        # IK controls live in armature (= world) space
        (f'ik_foot_{s}', (0.085 * sx, 0, 0.07), (0.085 * sx, -0.115, 0.025), None),
        (f'ik_hand_{s}', (0.178 * sx, -0.004, 0.745), (0.178 * sx, -0.004, 0.672), None),
        (f'pole_leg_{s}', (0.085 * sx, -0.9, 0.48), (0.085 * sx, -0.9, 0.58), 'root'),
        (f'pole_arm_{s}', (0.45 * sx, 0.6, 1.0), (0.45 * sx, 0.6, 1.1), 'chest'),
    ]
    # fingers: index..pinky spread front->back, plus thumb
    for i, fy in enumerate((-0.021, -0.007, 0.007, 0.02)):
        L = (0.052, 0.058, 0.055, 0.045)[i]
        BONES.append((f'f{i}_{s}', (0.178 * sx, fy - 0.004, 0.672),
                      (0.178 * sx, fy - 0.004, 0.672 - L), f'hand_{s}'))
    BONES.append((f'thumb_{s}', (0.172 * sx, -0.022, 0.722),
                  (0.168 * sx, -0.05, 0.682), f'hand_{s}'))


class Character:
    def __init__(self, key):
        self.key = key
        self.spec = SPECS[key]
        self.s = self.spec['scale']
        self.parts = []
        self.face = {}

    # -------------------------------------------------------------- helpers
    def v(self, x, y, z):
        return Vector((x * self.s, y * self.s, z * self.s))

    def attach(self, ob, bone):
        arm = self.arm
        b = arm.data.bones[bone]
        M = arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
        ob.parent = arm
        ob.parent_type = 'BONE'
        ob.parent_bone = bone
        ob.matrix_parent_inverse = M.inverted()
        self.parts.append(ob)
        return ob

    def attach_to(self, ob, parent_ob):
        ob.parent = parent_ob
        ob.matrix_parent_inverse = parent_ob.matrix_world.inverted()
        self.parts.append(ob)
        return ob

    def skin_weights(self, ob, fn):
        """fn(co) -> {bone: weight}; adds Armature modifier."""
        groups = {}
        for v in ob.data.vertices:
            for bn, w in fn(v.co).items():
                if w <= 0:
                    continue
                if bn not in groups:
                    groups[bn] = ob.vertex_groups.new(name=bn)
                groups[bn].add([v.index], w, 'REPLACE')
        md = ob.modifiers.new('rig', 'ARMATURE')
        md.object = self.arm
        md.use_deform_preserve_volume = True
        # cloth is modelled in world space at rest: parent to armature object
        ob.parent = self.arm
        self.parts.append(ob)
        return ob

    # -------------------------------------------------------------- build
    def build(self):
        col = lib.collection(f'CH_{self.key}', lib.collection('Characters'))
        lib.set_collection(col)
        self._armature()
        sp = self.spec
        self.m_skin = lib.porcelain_skin(f'skin_{self.key}', P(sp['skin']))
        self.m_skin_plain = lib.porcelain_skin(f'skinp_{self.key}', P(sp['skin']), blush=False)
        self._head()
        self._hair()
        self._body()
        self._limbs()
        self._accessories()
        for o in self.parts:
            o.name = f'{self.key}.{o.name}'
        return self

    def _armature(self):
        ad = bpy.data.armatures.new(f'{self.key}_rig')
        ad.display_type = 'STICK'
        arm = bpy.data.objects.new(f'{self.key}_rig', ad)
        lib.link(arm)
        self.arm = arm
        vl = bpy.context.view_layer
        # make sure the object is in the view layer for edit mode
        vl.objects.active = arm
        arm.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        eb = ad.edit_bones
        thin = self.spec.get('thin', 1.0)
        for name, h, t, par in BONES:
            b = eb.new(name)
            hx = h[0] * (thin if 'arm' in name or 'hand' in name or name[0] == 'f' or 'thumb' in name else 1)
            tx = t[0] * (thin if 'arm' in name or 'hand' in name or name[0] == 'f' or 'thumb' in name else 1)
            b.head = self.v(hx, h[1], h[2])
            b.tail = self.v(tx, t[1], t[2])
            b.roll = 0
            if par:
                b.parent = eb[par]
            b.use_deform = not (name.startswith('ik_') or name.startswith('pole'))
        bpy.ops.object.mode_set(mode='OBJECT')
        arm.select_set(False)
        for pb in arm.pose.bones:
            pb.rotation_mode = 'XYZ'
        # leg IK + feet stay level with their controls
        for s in 'LR':
            c = arm.pose.bones[f'shin_{s}'].constraints.new('IK')
            c.target = arm; c.subtarget = f'ik_foot_{s}'
            c.pole_target = arm; c.pole_subtarget = f'pole_leg_{s}'
            c.pole_angle = math.radians(-90)
            c.chain_count = 2
            c = arm.pose.bones[f'foot_{s}'].constraints.new('COPY_ROTATION')
            c.target = arm; c.subtarget = f'ik_foot_{s}'
            # arm IK, blended in for reaches (influence keyed per shot)
            c = arm.pose.bones[f'farm_{s}'].constraints.new('IK')
            c.name = 'IK'
            c.target = arm; c.subtarget = f'ik_hand_{s}'
            c.pole_target = arm; c.pole_subtarget = f'pole_arm_{s}'
            c.pole_angle = math.radians(-90)
            c.chain_count = 2
            c.influence = 0.0
            c = arm.pose.bones[f'hand_{s}'].constraints.new('COPY_ROTATION')
            c.name = 'IKrot'
            c.target = arm; c.subtarget = f'ik_hand_{s}'
            c.influence = 0.0
        bpy.context.view_layer.update()

    # .............................................................. head
    def head_center(self):
        return self.v(0, 0, 1.585)

    def _head_shape(self):
        sp = self.spec
        k = 1.12  # big doll heads
        if sp['sex'] == 'f':
            return (0.096 * k, 0.102 * k, 0.152 * k, 0.42, 0.15)  # a, b, c, chin taper x, y
        if sp['hair'] == 'bald':
            return (0.1 * k, 0.106 * k, 0.15 * k, 0.25, 0.1)
        return (0.102 * k, 0.108 * k, 0.15 * k, 0.3, 0.1)

    def surf(self, x, z, out=0.0):
        """Point on the front surface of the egg head (relative coords)."""
        a, b, c, tx, ty = self._head_shape()
        zz = z / c
        kx = 1 - tx * max(0, -zz) ** 1.5
        ky = 1 - ty * max(0, -zz) ** 1.5
        aa, bb = a * kx, b * ky
        t = 1 - (x / aa) ** 2 - zz ** 2
        y = -bb * math.sqrt(max(t, 0.0)) - out
        return Vector((x, y, z))

    def _head(self):
        sp = self.spec
        s = self.s
        a, b, c, tx, ty = self._head_shape()
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=28, radius=1.0)
        for v in bm.verts:
            zz = v.co.z
            kx = 1 - tx * max(0, -zz) ** 1.5
            ky = 1 - ty * max(0, -zz) ** 1.5
            v.co.x *= a * kx
            v.co.y *= b * ky
            v.co.z *= c
        hc = self.head_center()
        for v in bm.verts:
            v.co = v.co * s
        head = lib._finish(bm, 'head', self.m_skin, True, loc=hc)
        self.attach(head, 'head')

        def rel(x, z, out=0.0):
            return hc + self.surf(x, z, out) * s

        dark = mat('lash_dark', hexcol('#1b1512'), rough=0.4)
        white = mat('eye_white', hexcol('#fbf8f2'), rough=0.15, coat=0.6)
        iris = mat(f'iris_{sp["iris"]}', P(sp['iris']), rough=0.2, coat=0.8)
        pupil = mat('pupil', hexcol('#0d0b0a'), rough=0.1, coat=1.0)
        shine = lib.emission_mat('eye_shine', (1, 1, 1, 1), 3.0)
        style = sp['eyes']
        big = style in ('doll', 'doll_m')
        ex = 0.05 if big else 0.044
        ez = -0.014 if sp['sex'] == 'f' else -0.006
        if big:
            ew, eh = (0.033, 0.0155) if style == 'doll' else (0.027, 0.014)
        else:
            ew, eh = 0.021, 0.0125
        ir = eh * (0.95 if big else 0.9)
        for side, sx in (('L', 1), ('R', -1)):
            c0 = rel(ex * sx, ez, -0.002)
            yaw = math.atan2(c0.x - hc.x, -(c0.y - hc.y)) * 0.9
            eye = lib.empty(f'eye_{side}', c0, 0.02)
            eye.rotation_euler = (0, 0, yaw)
            self.attach(eye, 'head')
            # almond: flattened sphere, slightly tilted (doll eyes lift out)
            sc = lib.sphere(f'sclera_{side}', 1.0, (0, 0, 0), (ew * s, 0.006 * s, eh * s),
                            (0, sx * (0.12 if big else 0.05), 0), white, 20, 12)
            sc.parent = eye
            gaze = lib.empty(f'gaze_{side}', (0, -0.004 * s, 0), 0.01)
            gaze.parent = eye
            ir_o = lib.sphere(f'iris_{side}', 1.0, (0, 0, 0), (ir * s, 0.003 * s, ir * s), (0, 0, 0), iris, 16, 10)
            ir_o.parent = gaze
            pu = lib.sphere(f'pupil_{side}', 1.0, (0, -0.0018 * s, 0), (ir * 0.45 * s, 0.0025 * s, ir * 0.45 * s), (0, 0, 0), pupil, 12, 8)
            pu.parent = gaze
            hl = lib.sphere(f'shine_{side}', 1.0, (0.003 * s, -0.0042 * s, ir * 0.4 * s), (0.0022 * s,) * 3, (0, 0, 0), shine, 8, 6)
            hl.parent = gaze
            parts = [sc, ir_o, pu, hl]
            # upper lash line + lashes (doll) / soft lid line (others)
            lash = lib.torus(f'lashline_{side}', ew * 1.02 * s, (0.0016 if big else 0.0011) * s,
                             (0, -0.001 * s, 0), (math.pi / 2, 0, 0),
                             (1, eh / ew * 1.25, 1), dark, 24, 6, arc=math.radians(150), a0=math.radians(15))
            lash.parent = eye
            parts.append(lash)
            if big and sp['sex'] == 'f':
                for k in range(5):
                    t = math.radians(35 + 25 * k)
                    px = math.cos(t) * ew * s
                    pz = math.sin(t) * eh * 1.25 * s
                    # outer lashes longer
                    L = (0.004 + 0.0016 * (k if sx < 0 else 4 - k)) * s
                    ang = math.atan2(pz, px)
                    lc = lib.cyl(f'lash_{side}{k}', 0.0007 * s, 0.0002 * s, L,
                                 (px, -0.002 * s, pz), (0, math.pi / 2 - ang, 0), (1, 1, 1), dark, 5)
                    lc.parent = eye
                    parts.append(lc)
            for o in parts:
                o.matrix_parent_inverse = Matrix()
            self.face[f'eye_{side}'] = eye
            self.face[f'gaze_{side}'] = gaze
            # brows
            bz = ez + (0.036 if big else 0.028)
            bc = rel(ex * sx * 1.05, bz, -0.0015)
            brow_col = hexcol('#d8d2cc') if sp['hair'] == 'bald' else hexcol('#2a1f1a')
            bthick = (0.0012 if sp['sex'] == 'f' else 0.0035) * s
            if sp['hair'] == 'bald':
                bthick = 0.004 * s
            brow = lib.torus(f'brow_{side}', 0.024 * s, bthick, bc,
                             (math.pi / 2, 0, yaw), (1, 0.32, 1), mat(f'brow_{sp["hair"]}', brow_col, 0.6),
                             16, 6, arc=math.radians(110), a0=math.radians(35))
            brow.location = bc + Vector((0, 0, -0.016 * s))
            self.attach(brow, 'head')
            self.face[f'brow_{side}'] = brow
        # nose: long, delicate ridge
        nose = lib.sphere('nose', 1.0, rel(0, -0.05, 0.004), (0.007 * s, 0.009 * s, 0.024 * s if sp['sex'] == 'f' else 0.028 * s),
                          (math.radians(-12), 0, 0), self.m_skin_plain, 14, 10)
        self.attach(nose, 'head')
        # lips with shape keys (smile / open)
        lip_col = P('lips') if sp['sex'] == 'f' else hexcol('#c07a6e')
        lw = 0.018 if sp['sex'] == 'f' else 0.02
        mz = -0.1 if sp['sex'] == 'f' else -0.094
        lips = lib.sphere('lips', 1.0, rel(0, mz, -0.001), (lw * s, 0.006 * s, 0.0065 * s), (0, 0, 0),
                          mat(f'lips_{sp["sex"]}', lip_col, 0.25, coat=0.6), 20, 12)
        lips.shape_key_add(name='Basis')
        sk = lips.shape_key_add(name='smile')
        for i, vv in enumerate(lips.data.vertices):
            x = vv.co.x
            sk.data[i].co.x = x * 1.18
            sk.data[i].co.z = vv.co.z * 0.8 + 0.75 * x * x  # corners up (unit sphere space)
        sk = lips.shape_key_add(name='open')
        for i, vv in enumerate(lips.data.vertices):
            sk.data[i].co.z = vv.co.z * (2.3 if vv.co.z < 0 else 1.2)
            sk.data[i].co.x = vv.co.x * 0.85
        self.attach(lips, 'head')
        self.face['lips'] = lips
        if sp['sex'] == 'm' or sp['hair'] == 'bald':
            for side, sx in (('L', 1), ('R', -1)):
                a_, b_, c_, *_ = self._head_shape()
                ear = lib.sphere(f'ear_{side}', 1.0, hc + Vector((sx * a_ * 0.98 * s, 0.01 * s, -0.01 * s)),
                                 (0.012 * s, 0.022 * s, 0.032 * s), (0, 0, sx * 0.3), self.m_skin_plain, 14, 10)
                self.attach(ear, 'head')

    # .............................................................. hair
    def _hair_mat(self, grey=False):
        name = 'hair_grey' if grey else 'hair_dark'
        if name in lib._MATS:
            return lib._MATS[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = lib._principled(nt)
        b.inputs['Base Color'].default_value = P('hair_grey') if grey else P('hair')
        b.inputs['Roughness'].default_value = 0.35
        b.inputs['Coat Weight'].default_value = 0.4
        tc = nt.nodes.new('ShaderNodeTexCoord')
        w = nt.nodes.new('ShaderNodeTexWave')
        w.wave_type = 'BANDS'; w.bands_direction = 'Z' if not grey else 'X'
        w.inputs['Scale'].default_value = 28
        w.inputs['Distortion'].default_value = 3
        nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = 0.35
        bp.inputs['Distance'].default_value = 0.002
        nt.links.new(w.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        lib._MATS[name] = m
        return m

    def _shell(self, name, field, grow=1.04, material=None, width=0.06, sink=0.93):
        """Closed sculpted shell over the head. field(unit_co) > 0 inside the
        region; outside it the shell sinks under the skin so edges are smooth."""
        a, b, c, tx, ty = self._head_shape()
        s = self.s
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=44, radius=1.0)
        hc = self.head_center()
        for v in bm.verts:
            f = field(v.co)
            t = min(1.0, max(0.0, (f + width) / (2 * width)))
            t = t * t * (3 - 2 * t)
            g = sink + (grow - sink) * t
            zz = v.co.z
            kx = 1 - tx * max(0, -zz) ** 1.5
            ky = 1 - ty * max(0, -zz) ** 1.5
            v.co.x *= a * kx * g
            v.co.y *= b * ky * g
            v.co.z *= c * g
            v.co = v.co * s
        return lib._finish(bm, name, material, True, loc=hc)

    def _hair(self):
        sp = self.spec
        s = self.s
        hc = self.head_center()
        hm = self._hair_mat()
        kind = sp['hair']
        rng = random.Random(hash(self.key) & 0xffff)
        if kind == 'bun':
            def bun_field(co):
                face = min(-0.18 - co.y, (0.5 - 0.42 * abs(co.x) ** 1.3) - co.z)
                return min(-face, co.z + 0.6 + 0.3 * co.y)
            cap = self._shell('hair_cap', bun_field, 1.05, hm)
            self.attach(cap, 'head')
            bun = lib.sphere('bun', 0.06 * s, hc + Vector((0, 0.125 * s, -0.085 * s)), (1, 0.8, 0.85), (0, 0, 0), hm)
            self.attach(bun, 'head')
            sw = lib.torus('bun_swirl', 0.032 * s, 0.013 * s, hc + Vector((0, 0.172 * s, -0.085 * s)),
                           (math.pi / 2, 0, 0), (1, 1, 1), hm, 24, 8)
            self.attach(sw, 'head')
            self.face['bun'] = bun
            if sp.get('headband'):
                band_m = lib.mat('band_blue', hexcol('#9cb9df'), 0.7, sheen=0.5, bump=0.25, bump_scale=200)
                axis = Vector((0, 1.0, -0.35)).normalized()
                band = self._shell('headband', lambda co: min(0.3 - abs(co.dot(axis) + 0.4), co.z + 0.05), 1.1, band_m, 0.04, 0.9)
                self.attach(band, 'head')
            if sp.get('cap'):
                cap_m = lib.mat('nurse_cap', hexcol('#5fa9ab'), 0.7, sheen=0.4, bump=0.2, bump_scale=200)
                axis = Vector((0, 0.3, 1)).normalized()
                cp = self._shell('scrub_cap', lambda co: co.dot(axis) - 0.45, 1.1, cap_m, 0.04, 0.9)
                self.attach(cp, 'head')
        elif kind in ('curly', 'pompadour'):
            pts = []
            a, b, c, *_ = self._head_shape()
            for i in range(520 if kind == 'curly' else 600):
                u = rng.uniform(-1, 1); th = rng.uniform(0, 2 * math.pi)
                r = math.sqrt(1 - u * u)
                co = Vector((r * math.cos(th), r * math.sin(th), u))
                # coverage: top + back, hairline at forehead
                if co.z < 0.18 - 0.75 * max(0.0, co.y) and not (co.y > 0.55 and co.z > -0.55):
                    continue
                if co.y > 0.2 and co.z < -0.5:
                    continue
                vol = 1.12
                if kind == 'pompadour':
                    vol += 0.28 * max(0, co.z) * (1 - 0.6 * max(0, co.y)) + 0.05
                else:
                    vol += 0.12 * max(0, co.z)
                p = Vector((co.x * a * vol, co.y * b * vol, co.z * c * vol))
                pts.append(p)
            mb = bpy.data.metaballs.new(f'mb_{self.key}')
            mb.resolution = 0.012 * s
            mb.render_resolution = 0.012 * s
            mb.threshold = 0.6
            for p in pts[::2]:
                el = mb.elements.new()
                el.co = hc + p * 0.97 * s
                el.radius = rng.uniform(0.03, 0.04) * s
            mob = bpy.data.objects.new(f'mbo_{self.key}', mb)
            lib.link(mob)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(mob.evaluated_get(dg))
            bpy.data.objects.remove(mob)
            hair = bpy.data.objects.new('hair', me)
            me.materials.append(hm)
            me.shade_smooth()
            lib.link(hair)
            # base cap so no scalp peeks through
            cap = self._shell('hair_base', lambda co: max(co.z - 0.22 + 0.75 * max(0, co.y), min(co.y - 0.5, co.z + 0.5)), 1.06, hm)
            self.attach(hair, 'head')
            self.attach(cap, 'head')
            self.face['hair'] = hair
        elif kind == 'bald':
            gm = self._hair_mat(grey=True)
            def ring_field(co):
                f1 = min(0.3 - co.z, co.z + 0.42, co.y + 0.12, abs(co.x) - 0.2)
                f2 = min(co.y - 0.5, co.z + 0.42, 0.28 - co.z)
                return max(f1, f2)
            ring = self._shell('hair_ring', ring_field, 1.17, gm, 0.07)
            self.attach(ring, 'head')
        if sp.get('beard'):
            bmat = self._hair_mat()
            a, b, c, *_ = self._head_shape()
            mz = -0.084 / c

            mz = -0.094 / c

            def beard_field(co):
                lower = max(-0.2 - co.z, min(abs(co.x) - 0.82, 0.15 - co.z))
                mouth = max(((co.x / 0.26) ** 2 + ((co.z - mz) / 0.09) ** 2) - 1, co.y + 0.3)
                cheek = max(-0.52 - co.z, abs(co.x) - 0.8, co.y + 0.45)
                return min(0.3 - co.y, lower, mouth * 0.3, cheek)
            beard = self._shell('beard', beard_field, 1.035, bmat, 0.03, 0.95)
            self.attach(beard, 'head')
            mus = lib.torus('moustache', 0.024 * s, 0.006 * s, hc + self.surf(0, -0.068, 0.004) * s,
                            (math.pi / 2, 0, 0), (1, 0.4, 1), bmat, 16, 6, arc=math.pi, a0=math.pi)
            self.attach(mus, 'head')
        if sp.get('moustache'):
            gm = self._hair_mat(grey=True)
            for side, sx in (('L', 1), ('R', -1)):
                m = lib.sphere(f'moustache_{side}', 1.0, hc + self.surf(0.018 * sx, -0.068, 0.006) * s,
                               (0.022 * s, 0.009 * s, 0.009 * s), (0, -sx * 0.35, 0), gm, 16, 10)
                self.attach(m, 'head')
                tip = lib.sphere(f'moustip_{side}', 1.0, hc + self.surf(0.042 * sx, -0.06, 0.004) * s,
                                 (0.008 * s, 0.006 * s, 0.006 * s), (0, 0, 0), gm, 10, 8)
                self.attach(tip, 'head')

    # .............................................................. body / cloth
    def _cloth_weights(self, hem_z, sway=True, top_to_chest=1.12):
        s = self.s

        def fn(co):
            z = co.z / s
            w = {}
            if z > top_to_chest:
                return {'chest': 1.0}
            if z > 1.0:
                t = (z - 1.0) / (top_to_chest - 1.0)
                return {'chest': t, 'spine': 1 - t}
            leg = min(1.0, max(0.0, (0.86 - z) / 0.5))
            side = min(1.0, max(0.0, (co.x / s + 0.06) / 0.12))
            k = 0.55 * leg
            w['hips'] = max(0.0, 1 - k - (0.3 * leg if sway else 0))
            w['thigh_L'] = k * side
            w['thigh_R'] = k * (1 - side)
            if sway:
                w['skirt'] = 0.3 * leg
            if z > 0.86:
                t = (z - 0.86) / 0.14
                w = {'spine': t, 'hips': 1 - t}
            return w
        return fn

    def _body(self):
        sp = self.spec
        s = self.s
        th = sp.get('thin', 1.0)
        sxy = (1.0, 0.68)
        outfit = sp['outfit']
        if outfit.startswith('gown'):
            m = lib.image_mat(f'gown_{self.key}', f'{TEX}/{sp["gown_tex"]}', rough=0.75, bump=0.25,
                              coord='UV', uv_scale=(9, 9, 1))
            hem = 0.3 if outfit == 'gown_f' else 0.42
            prof = [(0.042, 1.325), (0.09, 1.31), (0.135 * th, 1.282), (0.152 * th, 1.245), (0.15 * th, 1.17), (0.142, 1.06),
                    (0.146, 0.98), (0.165, 0.85), (0.19, 0.65), (0.21, hem + 0.05), (0.213, hem)]
            prof = [(r * s, z * s) for r, z in prof]
            gown = lib.lathe('gown', prof, 40, material=m, scale_xy=(1.0, 0.74))
            lib.solidify(gown, 0.006 * s)
            self.skin_weights(gown, self._cloth_weights(hem))
            trim = lib.mat('trim_blue', hexcol('#5878b8'), 0.6, sheen=0.4)
            neck = lib.torus('neck_trim', 0.047 * s, 0.006 * s, self.v(0, 0, 1.312), (0, 0, 0), (1, 0.8, 1), trim, 24, 8)
            self.attach(neck, 'chest')
            if outfit == 'gown_f':
                # back ties
                for z in (1.18, 0.98):
                    tie = lib.torus(f'tie{z}', 0.012 * s, 0.002 * s, self.v(0, 0.117, z), (0, math.pi / 2, 0), (1, 1, 1), trim, 12, 6)
                    self.attach(tie, 'spine' if z > 1.0 else 'hips')
            self.cloth_main = gown
        elif outfit in ('coat', 'scrubs', 'blazer'):
            scrub = lib.mat(f'scrub_{self.key}', hexcol(sp['scrub']), 0.7, sheen=0.3, bump=0.15, bump_scale=180)
            top = lib.lathe('scrub_top', [(r * s, z * s) for r, z in
                                          [(0.042, 1.31), (0.1, 1.295), (0.15, 1.262), (0.152, 1.2), (0.14, 1.06),
                                           (0.142, 0.95), (0.155, 0.82)]], 36, material=scrub, scale_xy=sxy,
                            cap_bottom=True)
            self.skin_weights(top, self._cloth_weights(0.82, sway=False))
            if outfit == 'coat':
                coat_m = lib.mat('labcoat', hexcol('#f6f6f3'), 0.55, sheen=0.3, bump=0.12, bump_scale=150)
                cprof = [(0.05, 1.33), (0.11, 1.31), (0.168, 1.275), (0.168, 1.2), (0.158, 1.06), (0.16, 0.95),
                         (0.18, 0.84), (0.205, 0.62), (0.215, 0.46)]
                coat = lib.lathe('coat', [(r * s, z * s) for r, z in cprof], 40, material=coat_m,
                                 scale_xy=(1.0, 0.72), gap=(-0.32, 0.32))
                lib.solidify(coat, 0.008 * s)
                self.skin_weights(coat, self._cloth_weights(0.46))
                # lapels
                for side, sx in (('L', 1), ('R', -1)):
                    lp = lib.box(f'lapel_{side}', (0.035 * s, 0.006 * s, 0.13 * s), self.v(0.045 * sx, -0.112, 1.215),
                                 (math.radians(-8), 0, sx * math.radians(25)), coat_m, 0.003)
                    self.attach(lp, 'chest')
                    pk = lib.box(f'pocket_{side}', (0.08 * s, 0.006 * s, 0.075 * s), self.v(0.1 * sx, -0.14, 0.74),
                                 (0, 0, sx * math.radians(-18)), coat_m, 0.004)
                    self.attach(pk, 'hips')
                self.cloth_main = coat
            elif outfit == 'blazer':
                skirt_m = lib.mat(f'skirt_{self.key}', hexcol(sp['skirt']), 0.7, sheen=0.3)
                sk = lib.lathe('skirt', [(r * s, z * s) for r, z in
                                         [(0.15, 0.95), (0.17, 0.85), (0.2, 0.65), (0.21, 0.42)]], 36,
                               material=skirt_m, scale_xy=(1.0, 0.74))
                lib.solidify(sk, 0.006 * s)
                self.skin_weights(sk, self._cloth_weights(0.42))
                # cream blouse collar
                col = lib.torus('collar', 0.05 * s, 0.009 * s, self.v(0, 0, 1.305), (0, 0, 0), (1, 0.8, 1),
                                lib.mat('blouse', hexcol('#f7f1e6'), 0.5), 24, 8)
                self.attach(col, 'chest')
                for i in range(3):
                    bt = lib.sphere(f'button{i}', 0.006 * s, self.v(0, -0.106, 1.18 - i * 0.07), (1, 0.5, 1), (0, 0, 0),
                                    lib.mat('gold', P('gold'), 0.25, metal=1.0))
                    self.attach(bt, 'spine' if i else 'chest')
                self.cloth_main = sk
            else:
                # scrubs: top hangs to hip; v-neck trim
                trim = lib.mat('trim_navy', P('navy'), 0.6)
                vn = lib.torus('vneck', 0.045 * s, 0.005 * s, self.v(0, -0.005, 1.3), (0, 0, 0), (1, 0.9, 1), trim, 24, 6)
                self.attach(vn, 'chest')
                hemtop = lib.lathe('scrub_hem', [(r * s, z * s) for r, z in [(0.155, 0.84), (0.168, 0.74)]], 36,
                                   material=scrub, scale_xy=sxy)
                lib.solidify(hemtop, 0.005 * s)
                self.skin_weights(hemtop, self._cloth_weights(0.74, sway=False))
                self.cloth_main = top
        # neck
        nr = (0.028 if sp['sex'] == 'f' else 0.034) * th
        neck = lib.cyl('neck', nr * s, nr * 0.95 * s, 0.22 * s, self.v(0, 0.004, 1.27), material=self.m_skin_plain, seg=16)
        self.attach(neck, 'neck')

    def _limbs(self):
        sp = self.spec
        s = self.s
        th = sp.get('thin', 1.0)
        arm = self.arm
        sleeve_long = sp['outfit'] in ('coat', 'blazer')
        if sp['outfit'] == 'coat':
            sl_m = lib._MATS['labcoat']
        elif sp['outfit'] == 'blazer':
            sl_m = lib._MATS[f'scrub_{self.key}']
        elif sp['outfit'] == 'scrubs':
            sl_m = lib._MATS[f'scrub_{self.key}']
        else:
            sl_m = lib._MATS[f'gown_{self.key}']
        for side, sx in (('L', 1), ('R', -1)):
            bU = arm.data.bones[f'uparm_{side}']
            bF = arm.data.bones[f'farm_{side}']
            bH = arm.data.bones[f'hand_{side}']
            def place(bone, r1, r2, name, material, extend=0.0, start=0.0, cap=True):
                h = arm.matrix_world @ bone.head_local
                t = arm.matrix_world @ bone.tail_local
                d = (t - h)
                L = d.length
                ob = lib.cyl(name, r1, r2, L * (1 + extend - start), material=material, seg=16, cap=cap)
                if not cap:
                    lib.solidify(ob, 0.004)
                q = d.to_track_quat('Z', 'Y')
                ob.rotation_mode = 'QUATERNION'
                ob.rotation_quaternion = q
                ob.location = h + d * start
                bpy.context.view_layer.update()
                self.attach(ob, bone.name)
                return ob
            ar = (0.024 if sp['sex'] == 'f' else 0.029) * s * th
            place(bU, ar, ar * 0.92, f'uparm_{side}', self.m_skin_plain)
            place(bF, ar * 0.9, ar * 0.75, f'farm_{side}', self.m_skin_plain, 0.05)
            el = lib.sphere(f'elbow_{side}', ar * 0.95, arm.matrix_world @ bF.head_local, material=self.m_skin_plain, seg=12, rings=8)
            self.attach(el, f'farm_{side}')
            sh = lib.sphere(f'shoulder_{side}', ar * 1.6 if sleeve_long else ar * 1.1,
                            arm.matrix_world @ bU.head_local, material=sl_m if sleeve_long else self.m_skin_plain,
                            seg=14, rings=10)
            self.attach(sh, f'uparm_{side}')
            if sleeve_long:
                place(bU, ar * 1.75, ar * 1.55, f'sleeveU_{side}', sl_m, 0.02, -0.08)
                place(bF, ar * 1.6, ar * 1.5, f'sleeveF_{side}', sl_m, -0.02, -0.06)
                elb = lib.sphere(f'sleeveE_{side}', ar * 1.62, arm.matrix_world @ bF.head_local, material=sl_m, seg=14, rings=10)
                self.attach(elb, f'farm_{side}')
            else:
                # short flared sleeve
                place(bU, ar * 1.7, ar * 2.0, f'sleeve_{side}', sl_m, -0.55, -0.1, cap=False)
                if sp['outfit'].startswith('gown'):
                    tr = lib.torus(f'sleevetrim_{side}', ar * 1.95, 0.004 * s,
                                   arm.matrix_world @ (bU.head_local + (bU.tail_local - bU.head_local) * 0.45),
                                   (0, 0, 0), (1, 1, 1), lib._MATS['trim_blue'], 20, 6)
                    d = (bU.tail_local - bU.head_local)
                    tr.rotation_mode = 'QUATERNION'
                    tr.rotation_quaternion = d.to_track_quat('Z', 'Y')
                    bpy.context.view_layer.update()
                    self.attach(tr, f'uparm_{side}')
            # hand: palm + articulated fingers
            hh = arm.matrix_world @ bH.head_local
            palm = lib.sphere(f'palm_{side}', 1.0, hh + Vector((0, -0.004 * s, -0.036 * s)),
                              (0.011 * s, 0.03 * s * th, 0.042 * s), (0, 0, 0), self.m_skin_plain, 16, 10)
            self.attach(palm, f'hand_{side}')
            for i in range(4):
                bf = arm.data.bones[f'f{i}_{side}']
                fr = 0.0062 * s * th
                place(bf, fr, fr * 0.85, f'finger{i}_{side}', self.m_skin_plain, -0.1, 0.0)
                tip = lib.sphere(f'tip{i}_{side}', fr * 0.85, arm.matrix_world @ (bf.head_local + (bf.tail_local - bf.head_local) * 0.9),
                                 material=self.m_skin_plain, seg=10, rings=6)
                self.attach(tip, bf.name)
            bt = arm.data.bones[f'thumb_{side}']
            place(bt, 0.0068 * s, 0.006 * s, f'thumb_{side}', self.m_skin_plain, 0.0)
            # legs
            bT = arm.data.bones[f'thigh_{side}']
            bS = arm.data.bones[f'shin_{side}']
            legs = sp['legs']
            if legs == 'bare':
                lr = 0.026 * s
                lm = self.m_skin_plain
                place(bT, lr * 1.25, lr, f'thigh_{side}', lm, 0.02)
                place(bS, lr, lr * 0.7, f'shin_{side}', lm, 0.03)
                kn = lib.sphere(f'knee_{side}', lr, arm.matrix_world @ bS.head_local, material=lm, seg=12, rings=8)
                self.attach(kn, f'shin_{side}')
            else:
                tm = lib.mat(f'trouser_{self.key}', hexcol(sp['trouser']), 0.75, sheen=0.3, bump=0.12, bump_scale=180)
                lr = 0.05 * s * th
                place(bT, lr * 1.15, lr, f'thigh_{side}', tm, 0.04, -0.05)
                place(bS, lr, lr * 0.95, f'shin_{side}', tm, 0.0)
                kn = lib.sphere(f'knee_{side}', lr * 1.0, arm.matrix_world @ bS.head_local, material=tm, seg=14, rings=10)
                self.attach(kn, f'shin_{side}')
            # shoes
            bFt = arm.data.bones[f'foot_{side}']
            fh = arm.matrix_world @ bFt.head_local
            shoes = sp['shoes']
            if shoes.startswith('slipper'):
                sm = lib.mat('slipper_' + shoes, hexcol('#f4f2ee') if shoes == 'slipper' else hexcol('#8d8c8a'), 0.9,
                             sheen=0.8, bump=0.3, bump_scale=250)
                sh = lib.sphere(f'shoe_{side}', 1.0, fh + Vector((0, -0.045 * s, -0.045 * s)),
                                (0.045 * s, 0.1 * s, 0.03 * s), (0, 0, 0), sm, 20, 12)
            elif shoes == 'sneaker':
                sm = lib.mat('sneaker', hexcol('#f4f3f0'), 0.45)
                sh = lib.sphere(f'shoe_{side}', 1.0, fh + Vector((0, -0.045 * s, -0.04 * s)),
                                (0.042 * s, 0.105 * s, 0.035 * s), (0, 0, 0), sm, 20, 12)
                sole = lib.box(f'sole_{side}', (0.088 * s, 0.215 * s, 0.014 * s), fh + Vector((0, -0.045 * s, -0.063 * s)),
                               (0, 0, 0), lib.mat('sole', hexcol('#e8e4dc'), 0.6), 0.006)
                self.attach(sole, f'foot_{side}')
            else:
                sm = lib.mat('flat_navy', P('navy'), 0.35, coat=0.5)
                sh = lib.sphere(f'shoe_{side}', 1.0, fh + Vector((0, -0.045 * s, -0.048 * s)),
                                (0.036 * s, 0.095 * s, 0.022 * s), (0, 0, 0), sm, 20, 12)
            self.attach(sh, f'foot_{side}')

    def _accessories(self):
        sp = self.spec
        s = self.s
        arm = self.arm
        gold = lib.mat('gold', P('gold'), 0.25, metal=1.0)
        if sp.get('earrings'):
            hc = self.head_center()
            a, b, c, *_ = self._head_shape()
            for side, sx in (('L', 1), ('R', -1)):
                p = lib.sphere(f'pearl_{side}', 0.007 * s, hc + Vector((sx * (a + 0.004) * s, 0.0, -0.05 * s)),
                               material=lib.mat('pearl', hexcol('#f6f1ea'), 0.15, coat=1.0), seg=12, rings=8)
                self.attach(p, 'head')
        if sp.get('wristband'):
            bL = arm.data.bones['farm_L']
            p = arm.matrix_world @ (bL.head_local + (bL.tail_local - bL.head_local) * 0.9)
            wb = lib.torus('wristband', 0.024 * s, 0.006 * s, p, (0, 0, 0), (1, 1, 1.0),
                           lib.mat('wristband', hexcol('#fbfbf8'), 0.4), 20, 6)
            wb.scale = (1, 1, 1.6)
            self.attach(wb, 'farm_L')
        if sp.get('iv'):
            bR = arm.data.bones['farm_R']
            p = arm.matrix_world @ (bR.head_local + (bR.tail_local - bR.head_local) * 0.6)
            tape = lib.box('iv_tape', (0.012 * s, 0.035 * s, 0.04 * s), p + Vector((0, -0.022 * s, 0)), (0, 0, 0),
                           lib.mat('iv_tape', (0.95, 0.95, 0.95, 1), 0.2, alpha=0.6), 0.003)
            self.attach(tape, 'farm_R')
            cn = lib.cyl('iv_cannula', 0.003 * s, 0.003 * s, 0.02 * s, p + Vector((0, -0.03 * s, 0)), (math.pi / 2, 0, 0),
                         material=lib.mat('iv_blue', hexcol('#4aa3df'), 0.3))
            self.attach(cn, 'farm_R')
        if sp.get('glasses'):
            hc = self.head_center()
            gm = lib.mat('glasses_gold', hexcol('#b99a63'), 0.3, metal=1.0)
            for side, sx in (('L', 1), ('R', -1)):
                c0 = hc + self.surf(0.04 * sx, -0.005, 0.016) * s
                rim = lib.torus(f'rim_{side}', 0.022 * s, 0.0018 * s, c0, (math.pi / 2, 0, 0), (1, 1, 1), gm, 28, 6)
                self.attach(rim, 'head')
                lens = lib.cyl(f'lens_{side}', 0.022 * s, 0.022 * s, 0.001 * s, c0, (math.pi / 2, 0, 0),
                               material=lib.mat('lens_glass', (0.9, 0.95, 1.0, 1), 0.02, alpha=0.15))
                self.attach(lens, 'head')
                a, *_ = self._head_shape()
                arm_t = lib.curve_tube(f'temple_{side}', [tuple(c0 + Vector((0.021 * sx * s, 0, 0))),
                                                          tuple(hc + Vector((sx * (a + 0.006) * s, -0.04 * s, -0.004 * s))),
                                                          tuple(hc + Vector((sx * (a + 0.004) * s, 0.02 * s, -0.02 * s)))],
                                       0.0014 * s, gm)
                self.attach(arm_t, 'head')
            br = lib.torus('bridge', 0.009 * s, 0.0016 * s, hc + self.surf(0, 0.0, 0.016) * s, (math.pi / 2, 0, 0),
                           (1, 1, 1), gm, 12, 6, arc=math.pi)
            self.attach(br, 'head')
        if sp.get('stetho'):
            tube = lib.mat('stetho', hexcol('#33405e'), 0.35, coat=0.4)
            steel = lib.mat('steel', hexcol('#c9ccd1'), 0.2, metal=1.0)
            pts = [(0.085, -0.115, 1.06), (0.07, -0.13, 1.17), (0.075, -0.1, 1.27), (0.04, 0.02, 1.32),
                   (-0.04, 0.02, 1.32), (-0.075, -0.1, 1.27), (-0.07, -0.13, 1.15), (-0.06, -0.128, 1.08)]
            t = lib.curve_tube('stetho_tube', [tuple(self.v(*p)) for p in pts], 0.0045 * s, tube)
            self.attach(t, 'chest')
            cp = lib.cyl('stetho_bell', 0.017 * s, 0.017 * s, 0.01 * s, self.v(0.085, -0.122, 1.04), (math.pi / 2, 0, 0),
                         material=steel)
            self.attach(cp, 'chest')
            badge = lib.box('badge', (0.04 * s, 0.004 * s, 0.055 * s), self.v(-0.095, -0.125, 1.12),
                            (0, 0, math.radians(18)), lib.mat('badge', hexcol('#d9e6f2'), 0.3), 0.003)
            self.attach(badge, 'chest')
            for i, cc in enumerate(('#1d1d1d', '#c9a15a')):
                pen = lib.cyl(f'pen{i}', 0.004 * s, 0.004 * s, 0.07 * s, self.v(0.07 + i * 0.015, -0.125, 1.12),
                              material=lib.mat('pen' + cc, hexcol(cc), 0.3))
                self.attach(pen, 'chest')


def build_all(keys=None):
    out = {}
    for k in (keys or SPECS.keys()):
        out[k] = Character(k).build()
    lib.set_collection(None)
    return out
