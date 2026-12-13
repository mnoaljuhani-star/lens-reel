"""Armature: deform skeleton, face controls, IK controls and joint limits.

Bone axis conventions (all limbs rolled so local Z points to the front -Y,
fingers so Z points to the palm):
  spine/neck/head   +X  = bend forward,  Y = twist,  Z = side bend
  thigh             +X  = lift leg forward
  shin              -X  = knee flexion (limited 0..150 deg)
  uparm             +X  = swing arm forward
  farm              +X  = elbow flexion (limited 0..150 deg)
  finger/thumb      +X  = curl toward the palm
  foot              +X  = toes up
"""
import math
import bpy
from mathutils import Vector, Matrix

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')


def _mode(ob, mode):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode=mode)


def build_armature(spec, J, coll, face_info=None):
    H = spec['H']
    name = spec['id'] + '_rig'
    ad = bpy.data.armatures.new(name)
    ad.display_type = 'OCTAHEDRAL'
    arm = bpy.data.objects.new(name, ad)
    coll.objects.link(arm)
    arm.show_in_front = True
    _mode(arm, 'EDIT')
    eb = ad.edit_bones
    FRONT = Vector((0, -1, 0))

    def bone(n, h, t, parent=None, roll_to=FRONT, deform=True, connect=False):
        b = eb.new(n)
        b.head, b.tail = Vector(h), Vector(t)
        if roll_to is not None:
            b.align_roll(roll_to)
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        b.use_deform = deform
        return b

    root = bone('root', (0, 0, 0), (0, 0.25 * H * 0.6, 0), roll_to=Vector((0, 0, 1)), deform=False)
    pel = J['pelvis']
    mid = J['pelvis'].lerp(J['waist'], 0.5)
    bone('hips', pel + Vector((0, 0, -0.03 * H)), mid, 'root')
    bone('spine', mid, J['chest'], 'hips', connect=True)
    bone('chest', J['chest'], J['chest_top'], 'spine', connect=True)
    bone('neck', J['neck0'], J['neck2'], 'chest')
    bone('head', J['neck2'], J['head_top'], 'neck', connect=True)
    if face_info:
        # jaw hinge just under the ears, pointing to the chin
        bone('jaw', face_info['jaw_pivot'], face_info['chin'], 'head', deform=False, roll_to=Vector((0, 0, 1)))
        for s in ('L', 'R'):
            c = face_info['eye_' + s]
            bone('eye_' + s, c, c + Vector((0, -face_info['eye_r'] * 2.2, 0)), 'head', deform=False,
                 roll_to=Vector((0, 0, 1)))
        tgt = (face_info['eye_L'] + face_info['eye_R']) / 2 + Vector((0, -2.5, 0))
        bone('eyes_target', tgt, tgt + Vector((0, 0, 0.06)), 'head', deform=False, roll_to=FRONT)
    for s, sg in (('L', 1), ('R', -1)):
        bone('clav_' + s, J['clav0_' + s], J['shoulder_' + s], 'chest', roll_to=Vector((0, 0, 1)))
        bone('uparm_' + s, J['shoulder_' + s], J['elbow_' + s], 'clav_' + s, connect=True)
        bone('farm_' + s, J['elbow_' + s], J['wrist_' + s], 'uparm_' + s, connect=True)
        palm_n = (J['wrist_' + s] - J['elbow_' + s]).normalized().cross(Vector((0, -1, 0)))
        palm_n = palm_n * (-sg)
        bone('hand_' + s, J['wrist_' + s], J['knuck_' + s], 'farm_' + s, connect=True, roll_to=FRONT)
        for fn in FINGERS:
            par = 'hand_' + s
            for k in range(1, 4):
                bn = '%s_%d_%s' % (fn, k, s)
                a = J['%s%d_%s' % (fn, k, s)]
                c = J['%s%d_%s' % (fn, k + 1, s)]
                # curl axis: Z toward the palm (for the thumb toward the index finger)
                if fn == 'thumb':
                    rt = (J['index2_' + s] - a)
                else:
                    rt = Vector((-sg, 0, 0)) * 0.3 + palm_n
                bone(bn, a, c, par, roll_to=-rt, connect=(k > 1))
                par = bn
        bone('thigh_' + s, J['hip_' + s], J['knee_' + s], 'hips')
        bone('shin_' + s, J['knee_' + s], J['ankle_' + s], 'thigh_' + s, connect=True)
        bone('foot_' + s, J['ankle_' + s], J['ball_' + s], 'shin_' + s, connect=True, roll_to=Vector((0, 0, 1)))
        bone('toe_' + s, J['ball_' + s], J['toe_' + s], 'foot_' + s, connect=True, roll_to=Vector((0, 0, 1)))
        # --- controls (non deforming)
        an = J['ankle_' + s]
        bone('ik_foot_' + s, an, J['ball_' + s], 'root', deform=False, roll_to=Vector((0, 0, 1)))
        kn = J['knee_' + s]
        bone('pole_leg_' + s, kn + Vector((0, -0.25 * H, 0)), kn + Vector((0, -0.28 * H, 0)), 'root', deform=False)
        wr = J['wrist_' + s]
        bone('ik_hand_' + s, wr, J['knuck_' + s], 'root', deform=False, roll_to=FRONT)
        el = J['elbow_' + s]
        bone('pole_arm_' + s, el + Vector((0, 0.25 * H, 0)), el + Vector((0, 0.28 * H, 0)), 'root', deform=False)
    _mode(arm, 'POSE')
    pb = arm.pose.bones
    for b in pb:
        b.rotation_mode = 'XYZ'
    for s in ('L', 'R'):
        ik = pb['shin_' + s].constraints.new('IK')
        ik.target, ik.subtarget = arm, 'ik_foot_' + s
        ik.pole_target, ik.pole_subtarget = arm, 'pole_leg_' + s
        ik.pole_angle = math.radians(90)
        ik.chain_count = 2
        cr = pb['foot_' + s].constraints.new('COPY_ROTATION')
        cr.target, cr.subtarget = arm, 'ik_foot_' + s
        cr.mix_mode = 'REPLACE'
        cr.target_space = cr.owner_space = 'WORLD'
        # foot keeps its rest orientation relative to the ik control
        cr.name = 'foot_follow'
        ik = pb['farm_' + s].constraints.new('IK')
        ik.target, ik.subtarget = arm, 'ik_hand_' + s
        ik.pole_target, ik.pole_subtarget = arm, 'pole_arm_' + s
        ik.pole_angle = math.radians(-90)
        ik.chain_count = 2
        ik.influence = 0.0            # FK by default; actions blend IK in
        ik.name = 'arm_ik'
        ch = pb['hand_' + s].constraints.new('COPY_ROTATION')
        ch.target, ch.subtarget = arm, 'ik_hand_' + s
        ch.influence = 0.0
        ch.name = 'hand_ik_rot'
        # joint limits (respected by IK, documented for FK)
        for bn, axis, lo, hi in (('shin_' + s, 'x', -150, 0), ('farm_' + s, 'x', 0, 150)):
            b = pb[bn]
            b.lock_ik_y = b.lock_ik_z = True
            setattr(b, 'use_ik_limit_' + axis, True)
            setattr(b, 'ik_min_' + axis, math.radians(lo))
            setattr(b, 'ik_max_' + axis, math.radians(hi))
            lim = b.constraints.new('LIMIT_ROTATION')
            lim.use_limit_x = True
            lim.min_x, lim.max_x = math.radians(lo), math.radians(hi)
            lim.use_limit_y = lim.use_limit_z = True
            lim.min_y = lim.max_y = lim.min_z = lim.max_z = 0
            lim.owner_space = 'LOCAL'
            lim.use_transform_limit = True
            lim.name = 'joint_limit'
        for fn in FINGERS:
            for k in range(1, 4):
                b = pb['%s_%d_%s' % (fn, k, s)]
                lim = b.constraints.new('LIMIT_ROTATION')
                lim.use_limit_x = True
                lim.min_x, lim.max_x = math.radians(-20), math.radians(100)
                lim.use_limit_z = k > 1
                lim.min_z = lim.max_z = 0
                lim.owner_space = 'LOCAL'
                lim.name = 'joint_limit'
        hl = pb['hand_' + s].constraints.new('LIMIT_ROTATION')
        hl.use_limit_x = hl.use_limit_z = True
        hl.min_x, hl.max_x = math.radians(-70), math.radians(80)
        hl.min_z, hl.max_z = math.radians(-35), math.radians(35)
        hl.owner_space = 'LOCAL'
        hl.name = 'joint_limit'
    nl = pb['neck'].constraints.new('LIMIT_ROTATION')
    nl.use_limit_x = nl.use_limit_y = nl.use_limit_z = True
    nl.min_x, nl.max_x = math.radians(-35), math.radians(40)
    nl.min_y, nl.max_y = math.radians(-60), math.radians(60)
    nl.min_z, nl.max_z = math.radians(-30), math.radians(30)
    nl.owner_space = 'LOCAL'
    nl.name = 'joint_limit'
    if face_info:
        for s in ('L', 'R'):
            dt = pb['eye_' + s].constraints.new('DAMPED_TRACK')
            dt.target, dt.subtarget = arm, 'eyes_target'
            dt.track_axis = 'TRACK_Y'
            dt.name = 'look'
    # bone collections for organisation
    cols = {}
    for nm in ('Deform', 'Controls', 'Face'):
        cols[nm] = ad.collections.new(nm)
    for b in ad.bones:
        if b.name.startswith(('ik_', 'pole_', 'root')):
            cols['Controls'].assign(b)
        elif b.name.startswith(('eye', 'jaw')):
            cols['Face'].assign(b)
        else:
            cols['Deform'].assign(b)
    _mode(arm, 'OBJECT')
    return arm


def bind(ob, arm, segs, **kw):
    """Skin ob to arm with procedural weights; subdivision stays after it."""
    from .body import assign_weights
    assign_weights(ob, segs, **kw)
    mods = [(m.name, m.type, getattr(m, 'levels', None)) for m in ob.modifiers]
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    am = ob.modifiers.new('Armature', 'ARMATURE')
    am.object = arm
    am.use_deform_preserve_volume = True
    for n, t, lv in mods:
        if t == 'SUBSURF':
            m = ob.modifiers.new(n, 'SUBSURF')
            m.levels = m.render_levels = lv
        elif t == 'SOLIDIFY':
            pass
    ob.parent = arm
    ob.matrix_parent_inverse = arm.matrix_world.inverted()
