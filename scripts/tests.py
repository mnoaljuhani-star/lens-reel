"""Quality-gate tests: walk / sit / gesture poses from the action library,
facial expressions, and a numeric foot-slide measurement.

Writes checks/<id>/test_*.png and checks/<id>/tests.txt (measured values)."""
import os
import math
import bpy
import bmesh
from mathutils import Vector

from . import actions as AC
from . import studio
from . import materials as MT
from .core import obj_from_bm, collection, sweep

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BODY_TESTS = [
    # (action, frame, view)
    ('walk', 1, 'left_profile'), ('walk', 8, 'left_profile'), ('walk', 15, 'left_profile'),
    ('walk', 22, 'front_three_quarter'),
    ('sit_down', 72, 'front_three_quarter'), ('sit_down', 72, 'left_profile'),
    ('wave_goodbye', 31, 'front'), ('hand_over_documents', 31, 'front_three_quarter'),
    ('greeting', 21, 'front_three_quarter'), ('open_door', 27, 'front_three_quarter'),
    ('typing', 13, 'front_three_quarter'), ('adjust_blanket', 41, 'left_profile'),
]
QUICK = [('walk', 8, 'left_profile'), ('walk', 22, 'front_three_quarter'), ('sit_down', 72, 'left_profile'),
         ('wave_goodbye', 31, 'front')]
FACE_TESTS = ['neutral', 'smile_gentle', 'happy', 'concerned', 'surprised', 'thinking', 'blink',
              'brow_raise', 'vis_A', 'vis_O', 'vis_MBP', 'vis_FV']


def chair(info, coll):
    """Clinic chair sized to the character's sitting height."""
    J, H = info['J'], info['spec']['H']
    seat_z = J['hip_L'].z - 0.205 * H - 0.045 * H
    cy = J['hip_L'].y + 0.22 * H + 0.02 * H
    bm = bmesh.new()
    w, d = 0.30 * H, 0.27 * H
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res['verts']:
        v.co = Vector((v.co.x * w, cy + v.co.y * d, seat_z - 0.02 * H + v.co.z * 0.04 * H))
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res['verts']:
        v.co = Vector((v.co.x * w, cy + d * 0.5 + 0.01 * H + v.co.y * 0.03 * H,
                       seat_z + 0.2 * H + v.co.z * 0.22 * H))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * w * 0.42, cy + sy * d * 0.42
            sweep(bm, [Vector((x, y, 0.0)), Vector((x, y, seat_z - 0.04 * H))], lambda t: (0.012 * H, 0.012 * H),
                  segs=12, cap=True)
    m_seat = MT.fabric('chair_upholstery', '#2c9fb8', weave=900, rough=0.8, sheen=0.2)
    ob = obj_from_bm(bm, 'test_chair', coll, [m_seat])
    bev = ob.modifiers.new('Bevel', 'BEVEL')
    bev.width = 0.012 * H
    bev.segments = 3
    sub = ob.modifiers.new('Sub', 'SUBSURF')
    sub.levels = sub.render_levels = 1
    return ob


def set_fx(info, name):
    pb = info['arm']
    for k in list(pb.keys()):
        if k.startswith('fx_'):
            pb[k] = 0.0
    if name != 'neutral' and ('fx_' + name) in pb:
        pb['fx_' + name] = 1.0
    if name.startswith('vis_') or name == 'surprised':
        pb.rotation_mode = 'XYZ'
    info['arm'].pose.bones['jaw'].rotation_euler.x = math.radians(-8 if name in ('vis_A', 'vis_O', 'surprised') else 0)
    # python-side ID property edits do not tag the depsgraph: do it explicitly
    info['arm'].update_tag()
    info['head'].data.shape_keys.update_tag()
    info['head'].update_tag()


def run(infos, o, render_to, isolate, log):
    sc = bpy.context.scene
    res0 = (sc.render.resolution_x, sc.render.resolution_y)
    for info in infos:
        sid = info['spec']['id']
        isolate(infos, info)
        d = os.path.join(ROOT, 'checks', sid)
        os.makedirs(d, exist_ok=True)
        arm = info['arm']
        lines = []
        # ---- numeric: foot slide on the locomotion actions
        for an in ('walk', 'walk_elderly_slow', 'push_wheelchair', 'sit_down', 'stand_up'):
            act = bpy.data.actions.get('%s__%s' % (sid, an))
            if act is None:
                continue
            slide = AC.measure_foot_slide(arm, act, act['frames'])
            lines.append('foot_slide_max_m %s %.4f' % (an, slide))
            log('[%s] foot slide %s = %.4f m' % (sid, an, slide))
        cams = studio.character_cameras(info)
        coll = collection('Tests')
        ch = chair(info, coll)
        ch.hide_render = True
        sc.render.resolution_x, sc.render.resolution_y = 360, 640
        body_tests = BODY_TESTS if not o.get('quick') else [t for t in BODY_TESTS if t in QUICK]
        face_tests = FACE_TESTS if not o.get('quick') else ['neutral', 'happy', 'surprised', 'vis_O']
        for an, fr, view in body_tests:
            act = bpy.data.actions.get('%s__%s' % (sid, an))
            if act is None:
                continue
            AC.assign(arm, act)
            sc.frame_set(fr)
            ch.hide_render = not an.startswith('sit')
            # walking moves the root: re-aim the camera at the character
            root = arm.pose.bones['root'].matrix.translation
            cam = cams[view]
            loc0 = cam.location.copy()
            cam.location = loc0 + Vector((root.x, root.y, 0))
            render_to(os.path.join(d, 'test_%s_f%02d_%s.png' % (an, fr, view)), cam)
            cam.location = loc0
        ch.hide_render = True
        # ---- expressions (rest stance, face close-up)
        arm.animation_data.action = None
        from . import poses
        poses.stand(arm, info['J'])
        for e in face_tests:
            set_fx(info, e)
            sc.frame_set(2)
            sc.frame_set(1)
            render_to(os.path.join(d, 'test_face_%s.png' % e), cams['face_closeup'])
        set_fx(info, 'neutral')
        with open(os.path.join(d, 'tests.txt'), 'w') as f:
            f.write('\n'.join(lines) + '\n')
    sc.render.resolution_x, sc.render.resolution_y = res0
