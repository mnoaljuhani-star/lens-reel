"""10-second reception interaction test.

Male doctor and female doctor greet the elderly female patient at the
reception: eye contact, turning toward one another, gestures, smiles, the
female doctor hands the patient a document (the document is held by
copy-transform constraints to grip empties on the hands; the hand-over is
a keyed influence swap while both hands meet at one IK target), then all
three walk to the clinic door together.

Every character is driven by its own Action assembled from the same pose
model as the action library (scripts/actions.py), keyed on twos.
Renders PNG frames on twos and encodes hospital_interaction_test.mp4."""
import os
import math
import shutil
import subprocess
import time
import bpy
import bmesh
from mathutils import Vector, Matrix

from . import actions as AC
from . import environment as ENV
from . import materials as MT
from .core import collection, obj_from_bm, hexcol

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = 240            # 10 s at 24 fps
CAST = ('doctor_male', 'doctor_female', 'patient_female_elderly')

# timeline (frames)
T_GREET = 8
T_LOOK_EACH = 52
T_REACH = 92
T_SWAP = 116
T_RELEASE = 126
T_TURN = 150
T_WALK = 168


def heading_to(src, dst):
    """Yaw (deg) that makes a character's -Y point from src to dst."""
    d = (dst - src)
    return math.degrees(math.atan2(d.x, -d.y))


def document(coll):
    bm = bmesh.new()
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res['verts']:
        v.co = Vector((v.co.x * 0.21, v.co.y * 0.006, v.co.z * 0.30))
    # clip on top
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res['verts']:
        v.co = Vector((v.co.x * 0.08, -0.006 + v.co.y * 0.008, 0.135 + v.co.z * 0.03))
    for f in bm.faces[6:]:
        f.material_index = 1
    paper = MT.principled('doc_paper', '#fbfaf6', rough=0.7)
    clip = MT.brushed_metal('doc_clip', '#c3c7cc')
    ob = obj_from_bm(bm, 'interaction_document', coll, [paper, clip], smooth_shade=False)
    bv = ob.modifiers.new('Bevel', 'BEVEL')
    bv.width = 0.002
    # printed lines + a turquoise header band as a separate thin layer
    bm2 = bmesh.new()
    for i in range(9):
        res = bmesh.ops.create_cube(bm2, size=1.0)
        w = 0.15 if i else 0.17
        for v in res['verts']:
            v.co = Vector((-0.01 + v.co.x * w, -0.0035, 0.09 - i * 0.026 + v.co.z * (0.012 if i == 0 else 0.004)))
        for f in bm2.faces[-6:]:
            f.material_index = 0 if i else 1
    ink = obj_from_bm(bm2, 'interaction_document_print', coll,
                      [MT.principled('doc_ink', '#4a5563', rough=0.6), MT.principled('doc_band', '#18b3b8', rough=0.5)],
                      smooth_shade=False)
    ink.parent = ob
    return ob


def grip_empty(arm, side, name, coll):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.04
    coll.objects.link(e)
    e.parent = arm
    e.parent_type = 'BONE'
    e.parent_bone = 'hand_' + side
    # bone-parented objects sit at the bone tail: pull back toward the palm, out to the palm face
    b = arm.data.bones['hand_' + side]
    L = b.length
    e.location = (0.0, -L * 0.25, 0.012)
    e.rotation_euler = (math.radians(-90), 0, 0)
    return e


def run(infos, o, log):
    t0 = time.time()
    sc = bpy.context.scene
    by = {i['spec']['id']: i for i in infos}
    missing = [c for c in CAST if c not in by]
    if missing:
        log('interaction: missing characters %s' % missing)
        return
    # hide the studio; build the reception
    for name in ('Studio',):
        cl = bpy.data.collections.get(name)
        if cl:
            cl.hide_render = True
            cl.hide_viewport = True
    for i in infos:
        if i['spec']['id'] not in CAST:
            i['collection'].hide_render = True
    env = ENV.build()
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = hexcol('#e9eef2')
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    coll = collection('Interaction')
    DM, DF, EF = by['doctor_male'], by['doctor_female'], by['patient_female_elderly']
    # ---- placement: doctors on the left facing the patient; door on the right
    # staggered in depth so the group fits a vertical 9:16 frame
    # a shallow arc: patient left, doctors right, everyone cheated 3/4 toward camera
    pos = {'doctor_male': Vector((0.74, 0.5, 0)), 'doctor_female': Vector((0.2, 0.05, 0)),
           'patient_female_elderly': Vector((-0.6, 0.42, 0))}
    CHEAT = Vector((0, -0.9, 0))
    door = ENV.DOOR + Vector((-0.6, 0.0, 0))
    centre = sum(pos.values(), Vector()) / 3
    walk_head = heading_to(centre, door)
    for cid, inf in by.items():
        if cid not in CAST:
            continue
        arm = inf['arm']
        arm.location = pos[cid]
        arm.rotation_euler = (0, 0, math.radians(walk_head))
    bpy.context.view_layer.update()
    # the IV stand travels with the patient's root
    ivr = bpy.data.objects.get('patient_female_elderly_iv_stand')
    if ivr:
        mw = ivr.matrix_world.copy()
        ivr.parent = EF['arm']
        ivr.parent_type = 'BONE'
        ivr.parent_bone = 'root'
        bpy.context.view_layer.update()
        ivr.matrix_world = mw

    def facing(cid, target):
        """root yaw (relative to the walk heading) that faces a world point."""
        return heading_to(pos[cid], target) - walk_head

    # meeting point of the document hand-over (world), between DF and EF at chest height
    meet_w = pos['doctor_female'].lerp(pos['patient_female_elderly'], 0.5) + Vector((0, -0.08, 0.98))

    def local(inf, p):
        return inf['arm'].matrix_world.inverted() @ p

    blinkers = {'doctor_male': (30, 140, 205), 'doctor_female': (44, 160, 226), 'patient_female_elderly': (20, 100, 190)}

    def choreo(cid, inf):
        ev = AC.RigEval(inf['arm'], inf['J'], inf['spec'])
        H = inf['spec']['H']
        elderly = cid == 'patient_female_elderly'
        N = AC.neutral()
        if elderly:
            N = AC.with_(N, spine=(8, 0, 0), neck=(6, 0, 0), head=(-4, 0, 0), elbow_L=22, elbow_R=22,
                         arm_L=(8, 2, 0), hand_L=(0, 0, 0))
        tgt = {'doctor_male': pos['patient_female_elderly'], 'doctor_female': pos['patient_female_elderly'],
               'patient_female_elderly': pos['doctor_female'].lerp(pos['doctor_male'], 0.35)}[cid]
        yaw = facing(cid, tgt + CHEAT)
        face = AC.with_(N, root=(0, 0, yaw))
        keys = [(1, AC.with_(face, fx={'smile_gentle': 0.3}))]
        if cid == 'doctor_male':
            # greets with the far (left) hand: the right arm would cross the female doctor
            greet = AC.with_(face, arm_L=(45, 10, -40), elbow_L=95, hand_L=(0, -30, 10),
                             fingers_L={'open_palm': 1.0}, neck=(12, 0, 0), head=(8, 0, 0), fx={'happy': 0.8})
            look_df = AC.with_(face, neck=(0, 0, 18), head=(0, 4, 16), eyes=(0.6, -0.1), chest=(0, 0, 6),
                               fx={'smile_gentle': 0.8})
            talk = AC.with_(face, arm_L=(28, 8, -20), elbow_L=70, hand_L=(0, -40, 0), fingers_L={'open_palm': 1.0},
                            fx={'smile_gentle': 0.6, 'vis_A': 0.5})
            keys += [(T_GREET, face), (T_GREET + 10, greet), (T_GREET + 30, greet),
                     (T_LOOK_EACH, look_df), (T_LOOK_EACH + 26, look_df),
                     (T_REACH, talk), (T_SWAP + 10, AC.with_(talk, fx={'happy': 0.6})),
                     (T_TURN, AC.with_(face, fx={'smile_gentle': 0.6}))]
        elif cid == 'doctor_female':
            wave = AC.with_(face, arm_L=(40, 12, -35), elbow_L=90, hand_L=(0, -40, 0), fingers_L={'open_palm': 1.0},
                            fx={'happy': 0.8}, head=(4, -4, 0))
            look_dm = AC.with_(face, neck=(0, 0, -18), head=(0, -4, -16), eyes=(-0.6, 0.1), chest=(0, 0, -6),
                               fx={'smile_gentle': 0.9})
            hold = AC.with_(face, arm_R=(30, 6, -30), elbow_R=80, hand_R=(0, -70, 0), fingers_R={'hold_document': 1.0},
                            fx={'smile_gentle': 0.7})
            reach = AC.with_(hold, arm_R=(62, 6, -25), elbow_R=38, ikw_R=1.0, ikhand_R=tuple(local(inf, meet_w)),
                             chest=(4, 0, 0), spine=(4, 0, 0), head=(8, 0, 0), eyes=(0, -0.5),
                             fx={'smile_gentle': 0.9})
            keys += [(T_GREET + 4, face), (T_GREET + 16, wave), (T_GREET + 34, AC.with_(wave, fingers_L={'relaxed': 1.0})),
                     (T_LOOK_EACH, look_dm), (T_LOOK_EACH + 22, look_dm), (T_REACH - 14, hold),
                     (T_REACH + 12, reach), (T_RELEASE, AC.with_(reach, fingers_R={'open_palm': 1.0})),
                     (T_RELEASE + 16, AC.with_(face, fx={'happy': 0.7})), (T_TURN, face)]
        else:
            smile = AC.with_(face, fx={'happy': 0.7}, neck=(6, 0, 0), head=(6, 0, 0))
            take = AC.with_(face, arm_R=(55, 6, -25), elbow_R=45, ikw_R=1.0, ikhand_R=tuple(local(inf, meet_w)),
                            hand_R=(0, -70, 0), fingers_R={'hold_document': 0.6, 'open_palm': 0.4}, eyes=(0, -0.4),
                            fx={'smile_gentle': 0.8}, spine=(10, 0, 0))
            hold = AC.with_(face, arm_R=(22, 8, -30), elbow_R=85, hand_R=(0, -70, 0), fingers_R={'hold_document': 1.0},
                            fx={'happy': 0.8})
            keys += [(T_GREET, face), (T_GREET + 14, smile), (T_LOOK_EACH + 10, smile),
                     (T_REACH, AC.with_(smile, fingers_R={'open_palm': 1.0})), (T_REACH + 18, take),
                     (T_SWAP + 4, AC.with_(take, fingers_R={'hold_document': 1.0})),
                     (T_RELEASE + 18, hold), (T_TURN, AC.with_(hold, fx={'smile_gentle': 0.8}))]
        # turn toward the clinic before walking (root yaw back to the walk heading)
        if cid == 'patient_female_elderly':
            pre = AC.with_(keys[-1][1], root=(0, 0, 0))
        else:
            pre = AC.with_(face, root=(0, 0, 0), fx={'smile_gentle': 0.6})
        keys.append((T_WALK - 2, pre))
        start_walk = T_WALK + (6 if elderly else 0)
        Pwalk = AC.with_(pre, arm_R=pre['arm_R'] if elderly else N['arm_R'],
                         elbow_R=pre['elbow_R'] if elderly else N['elbow_R'])
        if elderly:
            Pwalk = AC.with_(Pwalk, spine=(12, 0, 0))

        def at(f):
            if f < T_WALK:
                P = AC.track(keys, f)
            else:
                g = AC.gait(ev, f, Pwalk, step=0.16 if elderly else 0.21, cycle=40 if elderly else 30,
                            lift=0.03 if elderly else 0.04, arm_swing=6 if elderly else 12,
                            elderly=elderly, start=start_walk)
                if elderly:
                    g['arm_R'], g['elbow_R'] = Pwalk['arm_R'], Pwalk['elbow_R']
                if f < start_walk + 10:
                    # settle into the first step: feet travel from the stance to the first
                    # plants with a visible lift (a step, not a slide)
                    e = AC.ease((f - T_WALK) / float(start_walk + 10 - T_WALK))
                    S0 = dict(AC.track(keys, keys[-1][0]))
                    for S in ('L', 'R'):
                        a = inf['J']['ankle_' + S]
                        S0['footpin_' + S] = (a.x, a.y, a.z)
                    P = AC.blend(S0, g, e)
                    for S, (u0, u1) in (('L', (0.0, 0.5)), ('R', (0.5, 1.0))):
                        u = max(0.0, min(1.0, (e - u0) / (u1 - u0)))
                        x, y, z = P['footpin_' + S]
                        P['footpin_' + S] = (x, y, z + 0.035 * H * math.sin(math.pi * u))
                else:
                    P = g
            fx = dict(P.get('fx', {}))
            fx['blink'] = max(AC.blink_curve(f, b) for b in blinkers[cid])
            P = dict(P)
            P['fx'] = fx
            return P
        return ev, at

    acts = {}
    for cid in CAST:
        inf = by[cid]
        ev, at = choreo(cid, inf)
        act = AC.write_action(inf['arm'], 'interaction__' + cid, FRAMES, at, ev)
        AC.assign(inf['arm'], act)
        acts[cid] = act
    # ---- the document: held by DF, handed to EF
    doc = document(coll)
    gA = grip_empty(DF['arm'], 'R', 'grip_doctor_female_R', coll)
    gB = grip_empty(EF['arm'], 'R', 'grip_patient_female_elderly_R', coll)
    cA = doc.constraints.new('COPY_TRANSFORMS')
    cA.target = gA
    cA.name = 'held_by_doctor_female'
    cB = doc.constraints.new('COPY_TRANSFORMS')
    cB.target = gB
    cB.name = 'held_by_patient'
    for f, a, b in ((1, 1.0, 0.0), (T_SWAP - 2, 1.0, 0.0), (T_SWAP, 0.0, 1.0), (FRAMES, 0.0, 1.0)):
        cA.influence, cB.influence = a, b
        cA.keyframe_insert('influence', frame=f)
        cB.keyframe_insert('influence', frame=f)
    for fc in doc.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    # ---- camera: vertical medium-wide, gentle follow toward the door
    cd = bpy.data.cameras.new('cam_interaction')
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    cd.lens = 35
    cam = bpy.data.objects.new('cam_interaction', cd)
    coll.objects.link(cam)
    sc.camera = cam
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 5.6
    look0 = centre + Vector((0, 0, 0.92))
    look1 = centre.lerp(door, 0.45) + Vector((0, 0, 0.92))
    for f, lk, cp in ((1, look0, centre + Vector((0.25, -4.9, 1.2))),
                      (T_TURN, look0, centre + Vector((0.35, -4.5, 1.2))),
                      (FRAMES, look1, centre + Vector((1.6, -4.3, 1.2)))):
        cam.location = cp
        cam.rotation_euler = (lk - cp).to_track_quat('-Z', 'Y').to_euler()
        cd.dof.focus_distance = (lk - cp).length
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)
        cd.dof.keyframe_insert('focus_distance', frame=f)
    sc.frame_start, sc.frame_end = 1, FRAMES
    # save the scene (for inspection / re-render) before rendering
    os.makedirs(os.path.join(ROOT, 'animations'), exist_ok=True)
    if o.get('save_scene', True):
        p = os.path.join(ROOT, 'animations', 'hospital_interaction_test.blend')
        bpy.ops.wm.save_as_mainfile(filepath=p, compress=True, copy=True)
        log('saved', os.path.relpath(p, ROOT))
    if o.get('norender'):
        return
    render_frames(o, log, t0)


def render_frames(o, log, t0=None, frames=None):
    t0 = t0 or time.time()
    sc = bpy.context.scene
    w, h = o.get('ires', (432, 768))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.eevee.taa_render_samples = o.get('isamples', 24)
    tmp = os.path.join(ROOT, 'renders', '_interaction_frames')
    os.makedirs(tmp, exist_ok=True)
    only = frames or o.get('iframes')
    k = 0
    for f in range(1, FRAMES + 1, AC.TWOS):
        if only and f not in only:
            continue
        sc.frame_set(f)
        sc.render.filepath = os.path.join(tmp, 'f%04d.png' % f)
        if not (o.get('resume') and os.path.exists(sc.render.filepath)):
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            k += 1
            log('interaction frame %d %.1fs' % (f, time.time() - t1))
    if only:
        return
    encode(log, k, t0)


def encode(log, k=0, t0=None):
    tmp = os.path.join(ROOT, 'renders', '_interaction_frames')
    # encode: each rendered frame held for two frames (stop-motion on twos)
    lst = os.path.join(tmp, 'list.txt')
    with open(lst, 'w') as fh:
        for f in range(1, FRAMES + 1, AC.TWOS):
            fh.write("file 'f%04d.png'\nduration %f\n" % (f, AC.TWOS / 24.0))
        fh.write("file 'f%04d.png'\n" % (FRAMES - 1))
    out = os.path.join(ROOT, 'renders', 'hospital_interaction_test.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-vf', 'scale=1080:1920:flags=lanczos,fps=24', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-crf', '18', '-movflags', '+faststart', out], check=True)
    log('interaction video %s' % os.path.relpath(out, ROOT))
