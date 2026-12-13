"""Pose helpers: aim bones by world direction, hand-pose library, standing."""
import math
import bpy
from mathutils import Vector, Matrix, Euler

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')

# curl (deg) per joint 1..3 and spread (deg) at joint 1, per finger
HAND_POSES = {
    'relaxed': dict(thumb=((8, 12, 12), 0), index=((14, 18, 12), -2), middle=((18, 24, 16), 0),
                    ring=((22, 28, 18), 2), pinky=((26, 30, 20), 5)),
    'open_palm': dict(thumb=((0, 0, 0), -10), index=((0, 2, 2), -6), middle=((0, 2, 2), 0),
                      ring=((0, 2, 2), 5), pinky=((0, 2, 2), 10)),
    'pointing': dict(thumb=((35, 30, 20), 0), index=((0, 0, 0), -2), middle=((85, 95, 60), 0),
                     ring=((88, 95, 60), 0), pinky=((88, 95, 60), 0)),
    'hold_document': dict(thumb=((25, 10, 5), 15), index=((18, 12, 6), -2), middle=((20, 14, 8), 0),
                          ring=((22, 16, 8), 1), pinky=((24, 18, 10), 3)),
    'hold_tablet': dict(thumb=((40, 20, 10), 18), index=((10, 10, 6), -3), middle=((12, 10, 6), 0),
                        ring=((14, 12, 6), 2), pinky=((16, 12, 8), 4)),
    'operate_equipment': dict(thumb=((35, 30, 20), 10), index=((40, 45, 30), -2), middle=((48, 50, 32), 0),
                              ring=((55, 55, 35), 1), pinky=((60, 58, 35), 3)),
    'wave': dict(thumb=((0, 5, 5), -12), index=((0, 0, 0), -7), middle=((0, 0, 0), 0),
                 ring=((0, 0, 0), 6), pinky=((0, 0, 0), 12)),
    'grip_handle': dict(thumb=((45, 40, 30), 20), index=((70, 80, 55), 0), middle=((75, 85, 55), 0),
                        ring=((78, 85, 55), 0), pinky=((80, 85, 55), 0)),
}


def update():
    bpy.context.view_layer.update()


def hand_pose(arm, side, name, amount=1.0, key=None):
    P = HAND_POSES[name]
    for fn in FINGERS:
        curls, spread = P[fn]
        for k in range(3):
            pb = arm.pose.bones['%s_%d_%s' % (fn, k + 1, side)]
            pb.rotation_euler.x = math.radians(curls[k]) * amount
            pb.rotation_euler.z = math.radians(spread) * amount * (1 if k == 0 else 0) * (1 if side == 'L' else -1)
            if key is not None:
                pb.keyframe_insert('rotation_euler', frame=key)


def aim(arm, name, d, key=None):
    """Rotate pose bone `name` so its Y axis points along armature-space d."""
    update()
    pb = arm.pose.bones[name]
    cur = pb.matrix.copy()
    cd = (cur.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cd.rotation_difference(Vector(d).normalized())
    pb.matrix = Matrix.Translation(cur.translation) @ (q.to_matrix() @ cur.to_3x3()).to_4x4()
    update()
    if key is not None:
        pb.keyframe_insert('rotation_euler', frame=key)


def reset(arm):
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    update()


def stand(arm, J, arms='down', key=None, hands='relaxed', lean=0.0, head_tilt=0.0):
    """Natural standing pose from the A-pose rest."""
    reset(arm)
    pb = arm.pose.bones
    pb['spine'].rotation_euler.x = math.radians(lean)
    pb['neck'].rotation_euler.x = math.radians(head_tilt)
    for S, sg in (('L', 1), ('R', -1)):
        sh = J['shoulder_' + S]
        if arms == 'down':
            aim(arm, 'uparm_' + S, Vector((sg * 0.16, 0.03, -1)))
            aim(arm, 'farm_' + S, Vector((sg * 0.07, -0.16, -1)))
            aim(arm, 'hand_' + S, Vector((sg * 0.03, -0.12, -1)))
        elif arms == 'pockets':
            aim(arm, 'uparm_' + S, Vector((sg * 0.3, 0.12, -1)))
            aim(arm, 'farm_' + S, Vector((-sg * 0.25, -0.55, -1)))
            aim(arm, 'hand_' + S, Vector((-sg * 0.25, -0.35, -1)))
        hand_pose(arm, S, hands)
    if key is not None:
        for b in pb:
            b.keyframe_insert('rotation_euler', frame=key)
            b.keyframe_insert('location', frame=key)
