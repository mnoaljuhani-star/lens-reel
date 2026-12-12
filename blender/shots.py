"""Choreography + cinematography for "A Beautiful Day at the New Hospital".

24 fps, keyed and rendered on twos (odd frames). 120 BPM music = 12 frames
per beat, so walks use 12-frame steps and land on the beat.

    S1    1-168   exterior plate: doctors arrive, greet, head for the door
    S2  169-528   doors open into the lobby; receptionist types, answers the
                  phone and hands Sara her file; nurse wheels Grandpa past
    S3  529-792   Sara crosses to the waiting area, Yusuf waves; Dr Layla
                  comes to collect her
    S4  793-1104  corridor: Dr Omar passes and hands Layla a report; Layla
                  opens the exam-room door
    S5 1105-1440  eye exam: slit lamp + phoropter; close-up blink
    S6 1441-1704  match-cut to Grandpa's eye; patient room; curtain wipe
    S7 1705-1896  finale in the lobby, everyone waves, title
"""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion
import anim
from anim import Puppet, cam_key, key_obj, smooth
import lib
from lib import hexcol

R = math.radians
SHOTS = []  # (name, f0, f1, camera, collections)


def Y(dx, dy):
    """Yaw that makes a puppet face direction (dx, dy)."""
    return math.atan2(dx, -dy)


def shot(name, f0, f1, cam, cols):
    SHOTS.append((name, f0, f1, cam, cols))
    m = bpy.context.scene.timeline_markers.new(name, frame=f0)
    m.camera = cam


INT = ['Set_Lobby', 'Set_Corridor', 'Set_Exam', 'Set_Room']
LOB = ['Set_Lobby', 'Set_Corridor']
EXAM = ['Set_Exam', 'Set_Corridor']
ROOM = ['Set_Room', 'Set_Corridor']


def build(C, S):
    sc = bpy.context.scene
    P = {k: Puppet(c) for k, c in C.items()}
    sara, yusuf, gp, layla, omar, huda, mona = (P[k] for k in ('sara', 'yusuf', 'grandpa', 'layla', 'omar', 'huda', 'mona'))

    # ------------------------------------------------------------ start poses
    for p in P.values():
        p.stand(1, (0, -30, 0), 0)  # parked off-set until needed
    # ================================================================ S1 exterior
    ox = 200.0
    omar.stand(1, (ox - 1.5, -2.7, 0), Y(0.35, 1), arms='pockets')
    layla.stand(1, (ox + 1.7, -1.9, 0), Y(-0.5, 1))
    e = omar.walk(13, [(ox - 1.5, -2.7), (ox - 0.75, -1.3), (ox - 0.4, -0.65)], end_yaw=Y(1, 0.2), arm_amp=10)
    el = layla.walk(25, [(ox + 1.7, -1.9), (ox + 0.9, -1.1), (ox + 0.45, -0.55)], end_yaw=Y(-1, -0.1))
    omar.stand(e + 2, arms='relaxed', look=(0, 0))
    ew = omar.wave('R', e + 4, 2)
    omar.smile(1, 0.3); omar.smile(e + 4, 1.0)
    layla.stand(el + 2, look=(0, 4))
    layla.smile(1, 0.4); layla.smile(el, 1.0)
    layla.nod(el + 4, 1, 12)
    omar.talk(e + 10, e + 34, 4, seed=1)
    layla.talk(el + 16, el + 36, 4, seed=2)
    # both turn to the entrance and set off (continues off-shot)
    t = max(ew, el + 40) + 1
    t += (1 - t % 2)  # keep odd
    omar.walk(t, [(ox - 0.3, 1.2)], end_yaw=Y(0, 1))
    layla.walk(t + 6, [(ox + 0.35, 1.25)], end_yaw=Y(0, 1))
    for p in (omar, layla):
        p.blinks(1, 168, 50, 3)
    c1 = anim.camera('CAM_S1_exterior', 26, 11)
    pc = S['plate_cam']
    cam_key(c1, 1, pc.location, pc.location + Vector((0, 10, math.tan(R(-6)) * 10)), 26, 9.0)
    cam_key(c1, 167, (ox, -6.3, 1.85), (ox, 2.5, 1.35), 26, 7.0)
    c1.data.dof.use_dof = False
    shot('S1_exterior', 1, 168, c1, ['Set_Exterior'])

    # ================================================================ S2 lobby
    door = S['entrance_parts']
    for k, sg in (('leafL', 1), ('leafR', -1)):
        key_obj(door[k], 1, rot=(0, 0, 0))
        key_obj(door[k], 177, rot=(0, 0, 0))
        key_obj(door[k], 199, rot=(0, 0, -82 * sg))
        key_obj(door[k], 1880, rot=(0, 0, -82 * sg))
    # Omar & Layla enter (teleport from the exterior plate at the cut)
    omar.teleport(169); layla.teleport(169)
    omar.stand(181, (-0.35, -0.35, 0), Y(0, 1))
    layla.stand(181, (0.4, -0.45, 0), Y(0, 1))
    e_o = omar.walk(187, [(-0.5, 3.8), (-0.15, 8.5), (0.0, 11.6)], end_yaw=Y(0, 1), arm_amp=14)
    e_l = layla.walk(193, [(0.55, 3.3), (-0.6, 4.9), (-1.2, 5.35)], end_yaw=Y(-1, 0.3))
    layla.stand(e_l + 2, look=(-20, -5))
    # Mona at the desk
    mona.stand(1, (3.12, 7.98, 0), 0, lean=6)
    mona.stand(169, (3.12, 7.98, 0), 0, lean=6, look=(0, -22))
    kb = Vector((3.05, 7.62, 1.115))
    # typing: hands patter on the keys
    for s, dx in (('L', 0.07), ('R', -0.07)):
        pts = []
        for i, f in enumerate(range(169, 299, 4)):
            z = 0.012 if (i + (s == 'L')) % 2 else 0.0
            pts.append((f, kb + Vector((dx + 0.01 * math.sin(i * 1.7), 0.0, z))))
        mona.ik_track(s, pts, yaw=0, pitch=R(-70))
        mona.ik_influence(s, 169, 1.0)
        mona.ik_influence(s, 297, 1.0)
        mona.fingers(169, s, 30)
    mona.gaze(169, 0, -1); mona.blinks(169, 528, 55, 1)
    # phone rings
    ph = S['phone']
    base = ph.location.copy()
    for i, f in enumerate(range(301, 325, 2)):
        key_obj(ph, f, loc=base + Vector((0.004 * (1 if i % 2 else -1), 0, 0.006 * (i % 2))))
    key_obj(ph, 1, loc=base); key_obj(ph, 299, loc=base); key_obj(ph, 327, loc=base)
    mona.ik_influence('R', 305, 0.0)
    mona.ik_influence('L', 305, 0.0)
    mona.stand(307, lean=3, look=(28, -18))
    mona.gaze(305, 1, -0.5)
    hs = S['handset']
    hs_w = Vector((3.78, 7.55, 1.09)) + Matrix.Rotation(R(200), 3, 'Z') @ Vector((0, 0.06, 0.112))
    mona.ik_track('L', [(307, hs_w + Vector((0.0, 0.06, 0.12)))], pitch=R(-60), yaw=R(10))
    mona.ik_track('L', [(317, hs_w + Vector((0, 0, 0.02))), (323, hs_w + Vector((0, 0, 0.02)))], pitch=R(-60), yaw=R(10))
    ear = Vector((3.12 + 0.13, 7.98 + 0.02, 1.45))
    mona.ik_track('L', [(335, ear), (387, ear)], yaw=R(-20), pitch=R(170))
    mona.ik_track('L', [(399, hs_w + Vector((0, 0, 0.02))), (403, hs_w + Vector((0, 0, 0.02)))], pitch=R(-60), yaw=R(10))
    mona.ik_track('L', [(413, hs_w + Vector((0.0, 0.1, 0.15)))], pitch=R(-60), yaw=R(10))
    mona.ik_influence('L', 307, 0.0); mona.ik_influence('L', 315, 1.0); mona.ik_influence('L', 403, 1.0)
    mona.ik_influence('L', 415, 0.0)
    mona.fingers(315, 'L', 30); mona.fingers(321, 'L', 70); mona.fingers(403, 'L', 70); mona.fingers(409, 'L', 20)
    mona.look(335, -8, 0, 12); mona.look(389, 0, -10, 0)
    mona.talk(339, 385, 4, seed=5)
    mona.smile(333, 0.3); mona.smile(351, 1.0); mona.smile(395, 0.6)
    mona.nod(355, 2, 8)
    mona.gaze(337, -0.6, 0.2); mona.gaze(389, 0, 0)
    # Sara waits at the desk front, then receives her file
    sara.stand(1, (3.15, 6.85, 0), Y(0, 1), arms='clasp', look=(0, 6))
    sara.stand(169, (3.15, 6.85, 0), Y(0, 1), arms='clasp', look=(0, 6))
    sara.stand(337, arms='clasp', look=(-6, 8))
    sara.blinks(169, 520, 48, 2)
    sara.smile(169, 0.3); sara.smile(333, 0.6)
    # handover: Mona (R hand) -> Sara (R hand)
    fo = S['file']
    fw = Vector((2.78, 7.62, 1.1))
    mona.look(419, 14, 6)
    mona.ik_track('R', [(421, fw + Vector((0.0, 0.09, 0.12))), (431, fw + Vector((0.0, -0.02, 0.03))),
                        (435, fw + Vector((0.0, -0.02, 0.03))), (451, Vector((3.1, 7.3, 1.2))),
                        (459, Vector((3.1, 7.3, 1.2))), (471, Vector((2.95, 7.75, 1.0)))], pitch=R(-75), yaw=R(-10))
    mona.ik_influence('R', 419, 0.0); mona.ik_influence('R', 429, 1.0); mona.ik_influence('R', 459, 1.0)
    mona.ik_influence('R', 471, 0.0)
    mona.fingers(429, 'R', 20); mona.fingers(435, 'R', 65); mona.fingers(457, 'R', 65); mona.fingers(463, 'R', 15)
    mona.smile(437, 1.0); mona.talk(441, 465, 4, seed=9)
    sara.stand(441, arms='clasp', look=(0, 8))
    sara.ik_track('R', [(441, Vector((3.2, 6.95, 0.95))), (453, Vector((3.12, 7.18, 1.17))),
                        (461, Vector((3.12, 7.18, 1.17))), (477, Vector((3.05, 6.72, 1.12)))],
                  yaw=R(180), pitch=R(-80))
    sara.ik_influence('R', 441, 0.0); sara.ik_influence('R', 451, 1.0)
    sara.fingers(451, 'R', 20); sara.fingers(459, 'R', 65)
    sara.smile(457, 1.0); sara.nod(475, 1, 10); sara.talk(479, 491, 4, seed=4)
    # Yusuf reads in the waiting area all along
    yusuf.sit(1, (-4.35, 7.65, 0), Y(1, 0), arms='lap', look=(0, -18))
    yusuf.sit(169, (-4.35, 7.65, 0), Y(1, 0), arms='lap', look=(0, -18))
    yusuf.blinks(1, 690, 60, 7)
    # Huda wheels Grandpa across the lobby
    gp.stand(1, (5.0, 2.2, 0), Y(-1, 0.4))
    huda.stand(1, (5.75, 1.9, 0), Y(-1, 0.4))
    push_wheelchair(huda, gp, S['wheelchair'], S['wheelchair_parts'], 205,
                    [(5.75, 1.9), (2.4, 3.6), (0.2, 5.8), (-0.15, 9.5), (0.1, 12.2)], (5.0, 2.2))
    # off-camera (S3a->S3b cut): Grandpa is settled in bed, Huda by his side
    wc = S['wheelchair']
    for o in [wc] + S['wheelchair_parts']['wheels']:
        for fc in o.animation_data.action.fcurves:
            fc.keyframe_points.insert(659, fc.evaluate(659))
    key_obj(wc, 661, loc=(2.0, 22.95, 0), rot=(0, 0, 150))
    key_obj(wc, 1703, loc=(2.0, 22.95, 0), rot=(0, 0, 150))
    gp.teleport(661); huda.teleport(661)
    gp.lie(661, (4.75, 21.05, 0.62), -math.pi / 2, pitch=-72, look=(0, -6))
    huda.stand(661, (5.2, 20.25, 0), Y(0, 1), look=(0, -18))
    huda.smile(205, 0.8); gp.smile(205, 0.7)
    huda.blinks(205, 520, 50, 4); gp.blinks(205, 520, 70, 5)

    c2 = anim.camera('CAM_S2a_doors', 24, 4.0)
    cam_key(c2, 169, (0.0, -1.85, 1.55), (0.0, 4.0, 1.5), 24)
    cam_key(c2, 205, (0.05, -0.6, 1.52), (0.3, 5.0, 1.45), 24)
    cam_key(c2, 299, (0.9, 2.8, 1.5), (3.1, 7.7, 1.25), 24)
    shot('S2a_entrance', 169, 300, c2, LOB)
    c2b = anim.camera('CAM_S2b_phone', 42, 2.8)
    cam_key(c2b, 301, (2.55, 6.35, 1.48), (3.12, 7.98, 1.42), 42)
    cam_key(c2b, 419, (2.62, 6.55, 1.48), (3.14, 7.98, 1.45), 46)
    shot('S2b_phone', 301, 420, c2b, LOB)
    c2c = anim.camera('CAM_S2c_handover', 36, 2.8)
    cam_key(c2c, 421, (2.62, 8.65, 1.6), (3.15, 6.85, 1.38), 36)
    cam_key(c2c, 527, (2.75, 8.6, 1.58), (2.9, 6.6, 1.3), 34)
    shot('S2c_handover', 421, 528, c2c, LOB)

    # ================================================================ S3 waiting area
    sara.stand(493, arms='clasp')
    sara.arm_pose(493, 'R', (-22, 0, 10), (-88, 10, 0), (20, 0, 0))
    sara.ik_influence('R', 485, 1.0); sara.ik_influence('R', 497, 0.0)
    e_s = sara.walk(497, [(2.7, 6.1), (0.6, 5.8), (-1.4, 5.95), (-2.5, 6.4), (-2.52, 6.75)],
                    end_yaw=Y(-1, 0), stride=0.42, hold_arm='R', look=lambda f: (0, 4))
    sara.arm_pose(e_s - 4, 'R', (-22, 0, 10), (-88, 10, 0), (20, 0, 0))
    sit_f = e_s + 2
    sara.stand(sit_f, arms='clasp')
    sara.sit(sit_f + 14, (-2.05, 6.75, 0), Y(-1, 0), arms='lap', look=(-6, 0))
    sara.smile(sit_f + 10, 1.0)
    sara.blinks(529, 792, 45, 11)
    # Yusuf looks up from his book, waves
    yusuf.sit(e_s - 30, look=(0, -18))
    yusuf.sit(e_s - 20, look=(-6, 6))
    yusuf.gaze(e_s - 20, -0.3, 0.4)
    yusuf.smile(e_s - 18, 1.0)
    yusuf.sit(e_s, look=(-10, 4))
    wv = yusuf.wave('R', e_s, 2)
    yusuf.talk(wv - 10, wv + 14, 4, seed=3)
    sara.talk(sit_f + 20, sit_f + 40, 4, seed=8)
    sara.look(sit_f + 18, -6, 4, 8)
    yusuf.sit(wv + 16, look=(-8, 0))
    # Layla comes to collect Sara
    layla.teleport(631)
    layla.stand(631, (0.9, 4.2, 0), Y(-1, 1))
    e_l2 = layla.walk(633, [(0.0, 5.0), (-1.3, 5.85), (-1.55, 6.05)], end_yaw=Y(-0.6, 1))
    layla.stand(e_l2 + 2, look=(-10, -10))
    layla.smile(e_l2, 1.0)
    layla.talk(e_l2 + 2, e_l2 + 20, 4, seed=12)
    layla.arm_pose(e_l2 + 6, 'L', (-40, 0, -10), (-40, 0, 0), (0, -60, 0))
    layla.fingers(e_l2 + 6, 'L', 5)
    layla.arm_pose(e_l2 + 22, 'L', (4, 0, -4), (-12, 0, 0))
    sara.look(e_l2, 18, 10, 0)
    sara.gaze(e_l2, 0.8, 0.5)
    sara.sit(e_l2 + 8, look=(18, 10))
    up = e_l2 + 22
    sara.stand(up, (-2.45, 6.65, 0), Y(1, -0.3), arms='clasp', look=(10, 6))
    c3 = anim.camera('CAM_S3a_track', 30, 2.8)
    cam_key(c3, 529, (3.4, 4.6, 1.35), (2.5, 6.4, 1.3), 30)
    cam_key(c3, 600, (0.9, 4.1, 1.3), (0.4, 6.0, 1.25), 30)
    cam_key(c3, 660, (-1.2, 4.3, 1.25), (-2.0, 6.4, 1.1), 28)
    shot('S3a_track', 529, 660, c3, LOB)
    c3b = anim.camera('CAM_S3b_yusuf', 40, 2.0)
    cam_key(c3b, 661, (-2.55, 8.55, 1.25), (-4.3, 7.6, 1.15), 40)
    cam_key(c3b, 721, (-2.65, 8.45, 1.22), (-4.3, 7.6, 1.2), 46)
    shot('S3b_yusuf', 661, 722, c3b, LOB)
    c3c = anim.camera('CAM_S3c_layla', 28, 2.8)
    cam_key(c3c, 723, (-2.95, 4.05, 1.3), (-1.95, 6.4, 1.1), 26)
    cam_key(c3c, 791, (-2.85, 4.2, 1.4), (-1.95, 6.4, 1.3), 27)
    shot('S3c_layla', 723, 792, c3c, LOB)

    # ================================================================ S4 corridor
    for p in (layla, sara, omar):
        p.teleport(793)
    layla.stand(793, (-0.35, 10.7, 0), Y(0, 1))
    sara.stand(793, (0.3, 10.55, 0), Y(0, 1), arms='clasp')
    # Sara keeps holding her file in front
    e_l3 = layla.walk(793, [(-0.35, 12.55)], end_yaw=Y(0, 1), look=lambda f: (14 if f > 820 else 0, 0))
    e_s3 = sara.walk(799, [(0.3, 12.2)], end_yaw=Y(0, 1), hold_arm='R', look=lambda f: (-12 if f > 830 else 0, 0))
    sara.arm_pose(799, 'R', (-22, 0, 10), (-88, 10, 0), (20, 0, 0))
    sara.arm_pose(e_s3, 'R', (-22, 0, 10), (-88, 10, 0), (20, 0, 0))
    layla.talk(815, 845, 4, seed=21); sara.talk(851, 871, 4, seed=22); sara.smile(845, 1.0)
    # Omar comes the other way with a report and hands it over
    omar.stand(793, (0.55, 17.0, 0), Y(0, -1), arms='relaxed')
    e_o4 = omar.walk(805, [(0.45, 13.25)], end_yaw=Y(-0.6, -1), hold_arm='L')
    omar.arm_pose(805, 'L', (-24, 0, -8), (-80, -10, 0), (25, 0, 0))
    omar.arm_pose(e_o4, 'L', (-24, 0, -8), (-80, -10, 0), (25, 0, 0))
    hand_f = e_o4 + 8
    hp = Vector((0.05, 12.9, 1.15))
    omar.ik_track('L', [(e_o4, Vector((0.32, 13.0, 1.1))), (hand_f, hp), (hand_f + 14, hp), (hand_f + 26, Vector((0.35, 13.1, 0.9)))],
                  yaw=Y(-0.6, -1), pitch=R(-80))
    omar.ik_influence('L', e_o4, 0.6); omar.ik_influence('L', hand_f, 1.0); omar.ik_influence('L', hand_f + 14, 1.0)
    omar.ik_influence('L', hand_f + 26, 0.0)
    omar.smile(e_o4 - 10, 1.0); omar.talk(e_o4, hand_f + 10, 4, seed=31); omar.nod(hand_f + 16, 1, 10)
    layla.stand(e_l3 + 2, look=(16, 4))
    layla.ik_track('L', [(hand_f - 4, Vector((-0.15, 12.75, 1.0))), (hand_f + 4, hp + Vector((-0.03, -0.04, 0))),
                         (hand_f + 14, hp + Vector((-0.03, -0.04, 0))), (hand_f + 28, Vector((-0.28, 12.72, 1.12)))],
                  yaw=Y(0.3, 1), pitch=R(-80))
    layla.ik_influence('L', hand_f - 6, 0.0); layla.ik_influence('L', hand_f + 4, 1.0)
    layla.fingers(hand_f + 4, 'L', 65)
    layla.smile(hand_f, 1.0); layla.nod(hand_f + 18, 1, 8)
    S['_handoff'] = hand_f
    omar_go = hand_f + 30
    omar_go += (1 - omar_go % 2)
    omar.walk(omar_go, [(0.75, 11.0), (0.6, 8.0)], end_yaw=Y(0, -1))
    # Layla turns to the exam room door and opens it
    lk = layla.walk(omar_go + 6, [(-0.75, 13.8)], end_yaw=Y(-1, 0))
    layla.ik_influence('L', lk, 1.0)  # keeps the report tucked
    layla.ik_track('L', [(lk, Vector((-0.65, 13.6, 1.12)))], yaw=Y(-1, 0), pitch=R(-80))
    sara_f = sara.walk(omar_go + 10, [(0.1, 13.2), (-0.35, 13.55)], end_yaw=Y(-1, 0.3), hold_arm='R')
    sara.arm_pose(sara_f, 'R', (-22, 0, 10), (-88, 10, 0), (20, 0, 0))
    doors = S['corr_doors']
    exam_door = doors[('L', 14.0)][1]['leaf']
    knob = Vector((-1.2, 14.43, 1.0))
    layla.reach('R', lk + 2, lk + 22, lk + 30, knob + Vector((0.05, 0, 0)), yaw=Y(-1, 0), pitch=R(-85), curl=(20, 70))
    key_obj(exam_door, 1, rot=(0, 0, 0)); key_obj(exam_door, lk + 12, rot=(0, 0, 0))
    key_obj(exam_door, lk + 32, rot=(0, 0, 84))
    key_obj(exam_door, 1440, rot=(0, 0, 84)); key_obj(exam_door, 1442, rot=(0, 0, 0))
    go_in = lk + 32
    layla.blinks(793, 1104, 50, 13); sara.blinks(793, 1104, 47, 14); omar.blinks(793, 1000, 52, 15)
    c4 = anim.camera('CAM_S4a_corridor', 30, 2.8)
    cam_key(c4, 793, (0.0, 15.2, 1.5), (0.0, 11.0, 1.45), 30)
    cam_key(c4, 899, (-0.1, 15.6, 1.5), (0.0, 12.0, 1.4), 32)
    shot('S4a_corridor', 793, 900, c4, LOB)
    c4b = anim.camera('CAM_S4b_exchange', 38, 2.4)
    cam_key(c4b, 901, (-0.95, 14.9, 1.6), (0.15, 12.85, 1.35), 32)
    cam_key(c4b, 1001, (-0.9, 15.1, 1.6), (-0.2, 13.0, 1.3), 30)
    shot('S4b_exchange', 901, 1002, c4b, LOB)
    c4c = anim.camera('CAM_S4c_door', 26, 3.5)
    cam_key(c4c, 1003, (0.85, 11.9, 1.6), (-1.0, 14.1, 1.3), 26)
    cam_key(c4c, 1103, (0.45, 13.05, 1.62), (-2.6, 14.5, 1.15), 24)
    shot('S4c_door', 1003, 1104, c4c, ['Set_Corridor', 'Set_Exam', 'Set_Lobby'])

    # ================================================================ S5 exam room
    t5 = max(go_in, 1105)
    t5 += (1 - t5 % 2)
    el5 = layla.walk(t5, [(-1.6, 14.0), (-2.6, 13.75), (-3.3, 13.85)], end_yaw=Y(0, 1))
    layla.ik_influence('L', t5, 0.0)
    es5 = sara.walk(t5 + 12, [(-1.0, 14.2), (-2.2, 14.6), (-3.15, 15.15)], end_yaw=Y(-1, 0), hold_arm='R')
    layla.stand(el5 + 2)
    layla.sit(el5 + 16, (-3.8, 13.85, 0), Y(0, 1), seat_h=0.6, arms='lap', look=(0, 4))
    sara.stand(es5 + 2, arms='clasp')
    sara.sit(es5 + 18, (-3.8, 15.2, 0), 0.0, seat_h=0.6, arms='lap', look=(0, -4))
    f_lean = max(es5 + 30, 1221)
    f_lean += (1 - f_lean % 2)
    # Sara leans into the chin rest
    sara.sit(f_lean, look=(0, 0))
    sara.key('hips', f_lean + 16, rot=(36, 0, 0)); sara.key('spine', f_lean + 16, rot=(6, 0, 0))
    sara.key('neck', f_lean + 16, rot=(-16, 0, 0)); sara.key('head', f_lean + 16, rot=(-14, 0, 0))
    sara.key('hips', f_lean + 56, rot=(36, 0, 0)); sara.key('spine', f_lean + 56, rot=(6, 0, 0))
    sara.key('neck', f_lean + 56, rot=(-16, 0, 0)); sara.key('head', f_lean + 56, rot=(-14, 0, 0))
    sara.gaze(f_lean + 18, 0, 0); sara.gaze(f_lean + 30, 0.8, 0); sara.gaze(f_lean + 40, -0.8, 0); sara.gaze(f_lean + 50, 0, 0.8)
    sara.blink(f_lean + 26); sara.blink(f_lean + 52)
    # Layla leans to the eyepieces and works the joystick
    layla.sit(f_lean + 4, look=(0, 0))
    layla.key('hips', f_lean + 20, rot=(30, 0, 0)); layla.key('head', f_lean + 20, rot=(-12, 0, 0))
    layla.key('hips', f_lean + 56, rot=(30, 0, 0)); layla.key('head', f_lean + 56, rot=(-12, 0, 0))
    lamp = S['slitlamp_parts']
    joy = Vector((-3.8, 14.42 - 0.1, 0.9 + 0.18))
    layla.reach('R', f_lean + 10, f_lean + 56, f_lean + 66, joy, yaw=Y(0, 1), pitch=R(-30), curl=(20, 60))
    layla.reach('L', f_lean + 14, f_lean + 56, f_lean + 66, Vector((-3.6, 14.25, 0.95)), yaw=Y(0, 1), pitch=R(-80), curl=(10, 25))
    for f, dx, rot in ((f_lean, 0, 0), (f_lean + 22, 0.02, 40), (f_lean + 36, -0.015, -30), (f_lean + 50, 0.01, 20), (f_lean + 62, 0, 0)):
        key_obj(lamp['body'], f, loc=(dx, 0.05 - 0.02 * (f > f_lean), 0.9))
        key_obj(lamp['knob'], f, rot=(0, rot, 0))
    layla.talk(f_lean + 30, f_lean + 54, 4, seed=41)
    # slit beam
    sp = bpy.data.lights.new('slit_beam', 'SPOT')
    sp.energy = 0; sp.spot_size = R(4); sp.spot_blend = 0.1; sp.color = (0.85, 0.92, 1.0); sp.shadow_soft_size = 0.002
    so = bpy.data.objects.new('slit_beam', sp)
    lib.collection('Set_Exam').objects.link(so)
    so.location = (-3.7, 14.42, 1.3)
    so.rotation_euler = (R(-90 + 8), 0, R(-8))
    for f, en in ((1, 0), (f_lean + 20, 0), (f_lean + 24, 8), (f_lean + 56, 8), (f_lean + 60, 0)):
        sp.energy = en; sp.keyframe_insert('energy', frame=f)
    # sit back, phoropter swings in, Layla stands to dial it
    back = f_lean + 70
    sara.sit(back, look=(0, -2))
    layla.sit(back)
    ph = S['phoropter_parts']['arm']
    key_obj(ph, 1, rot=(0, 0, 160)); key_obj(ph, back + 4, rot=(0, 0, 160))
    key_obj(ph, back + 26, rot=(0, 0, 50))
    layla.stand(back + 12, (-3.8, 13.95, 0), Y(0, 1))
    stp = layla.walk(back + 14, [(-3.45, 14.3)], end_yaw=Y(-0.4, 1), arms=False)
    dial = Vector((-3.8 + 0.3, 14.98, 1.4))
    layla.reach('R', stp, stp + 22, stp + 32, dial + Vector((0.02, -0.06, 0)), yaw=Y(-0.4, 1), pitch=R(-10), curl=(10, 50))
    key_obj(ph, stp + 26, rot=(0, 0, 50)); key_obj(ph, stp + 44, rot=(0, 0, 160))
    S['_eye5'] = stp + 44
    layla.smile(stp, 1.0); layla.talk(stp + 4, stp + 30, 4, seed=43)
    sara.smile(back + 30, 0.4); sara.smile(stp + 30, 1.0)
    sara.blink(stp + 16); sara.gaze(stp + 22, 0.6, 0.6); sara.gaze(stp + 34, 0, 0)
    sara.blink(1427)
    c5 = anim.camera('CAM_S5a_room', 20, 4.0)
    cam_key(c5, 1105, (-5.6, 12.45, 1.8), (-3.2, 14.6, 1.0), 20)
    cam_key(c5, 1219, (-5.5, 12.6, 1.7), (-3.6, 14.8, 0.95), 22)
    shot('S5a_exam_wide', 1105, 1220, c5, EXAM)
    c5b = anim.camera('CAM_S5b_slitlamp', 40, 2.4)
    cam_key(c5b, 1221, (-2.0, 14.0, 1.5), (-3.8, 14.5, 1.2), 30)
    cam_key(c5b, 1329, (-2.2, 14.1, 1.45), (-3.8, 14.55, 1.25), 34)
    shot('S5b_slitlamp', 1221, 1330, c5b, EXAM)
    c5c = anim.camera('CAM_S5c_closeup', 50, 2.0)
    shot('S5c_phoropter', 1331, 1440, c5c, EXAM)
    S['_closeup5'] = (c5c, sara, back)

    # ================================================================ S6 patient room
    gp.lie(1441, (4.75, 21.05, 0.62), -math.pi / 2, pitch=-72, look=(0, -6))
    for side in 'LR':
        e_ = gp.ch.face[f'eye_{side}']
        for f, sz in ((1441, 0.1), (1463, 0.1), (1467, 0.5), (1471, 1.0)):
            e_.scale = (1, 1, sz); e_.keyframe_insert('scale', frame=f)
    gp.smile(1441, 0.0); gp.smile(1477, 1.0)
    gp.gaze(1475, 0.3, 0.3)
    gp.blinks(1481, 1700, 55, 61)
    huda.stand(1441, (5.2, 20.25, 0), Y(0, 1), look=(0, -18))
    huda.reach('L', 1501, 1531, 1545, Vector((5.05, 20.62, 0.78)), yaw=Y(0, 1), pitch=R(-80), curl=(20, 60))
    huda.reach('R', 1501, 1531, 1545, Vector((5.45, 20.62, 0.78)), yaw=Y(0, 1), pitch=R(-80), curl=(20, 60))
    bl = S['blanket']
    key_obj(bl, 1, loc=(0, 0, 0)); key_obj(bl, 1513, loc=(0, 0, 0)); key_obj(bl, 1531, loc=(0, 0.06, 0.01))
    huda.smile(1531, 1.0); huda.talk(1535, 1555, 4, seed=51); huda.blinks(1441, 1704, 50, 52)
    omar.teleport(1441)
    omar.sit(1441, (5.0, 22.38, 0), Y(0, -1), arms='lap', look=(8, 6))
    omar.sit(1521, (5.0, 22.38, 0), Y(0, -1), arms='lap', look=(10, 8))
    omar.smile(1441, 1.0)
    f_talk = 1561
    omar.talk(f_talk, f_talk + 40, 4, seed=61)
    omar.key('hips', f_talk, rot=(-14, 0, 0))
    omar.arm_pose(f_talk + 10, 'R', (-40, 0, 10), (-50, 30, 0), (0, 0, 0))
    omar.arm_pose(f_talk + 30, 'R', (-30, 0, 6), (-60, 0, 0), (0, 0, 0))
    gp.talk(f_talk + 44, f_talk + 64, 3, seed=62)
    gp.look(f_talk + 40, 14, -10, 8); gp.look(f_talk + 52, 10, -16, -6); gp.look(f_talk + 64, 12, -10, 6)
    gp.brows(f_talk + 40, 1.0); gp.brows(f_talk + 70, 0.0)
    huda.stand(1591, look=(-10, -12))
    # privacy curtain wipe (Huda hurries along and draws it)
    huda.teleport(1651)
    huda.stand(1651, (1.98, 18.7, 0), Y(0, 1))
    huda.walk(1653, [(1.98, 21.9)], end_yaw=Y(0, 1), hold_arm='R', stride=0.5, step_frames=8)
    S['_curtain'] = huda
    c6 = anim.camera('CAM_S6a_eye', 70, 1.6)
    shot('S6a_grandpa_eye', 1441, 1500, c6, ROOM)
    c6b = anim.camera('CAM_S6b_room', 22, 3.2)
    cam_key(c6b, 1501, (3.05, 18.35, 1.8), (5.3, 21.3, 0.9), 22)
    cam_key(c6b, 1599, (3.2, 18.5, 1.7), (5.3, 21.4, 0.95), 24)
    shot('S6b_room', 1501, 1600, c6b, ROOM)
    c6c = anim.camera('CAM_S6c_laugh', 40, 2.2)
    shot('S6c_laugh', 1601, 1650, c6c, ROOM)
    c6d = anim.camera('CAM_S6d_curtain', 26, 3.0)
    cam_key(c6d, 1651, (1.45, 19.7, 1.6), (5.0, 21.4, 1.0), 24)
    cam_key(c6d, 1703, (1.47, 19.6, 1.6), (5.0, 21.3, 1.0), 24)
    shot('S6d_curtain', 1651, 1704, c6d, ROOM)
    S['_s6'] = (c6, c6c, gp, omar)

    # ================================================================ S7 finale
    for p in P.values():
        p.teleport(1705)
    mona.stand(1705, (3.12, 7.98, 0), 0, look=(-10, 0))
    mona.wave('L', 1729, 3)
    mona.smile(1705, 1.0)
    layla.stand(1705, (2.35, 6.2, 0), Y(-0.7, -1))
    omar.stand(1705, (2.95, 5.95, 0), Y(-0.6, -1), arms='pockets')
    layla.wave('R', 1741, 3); omar.wave('R', 1753, 2)
    layla.smile(1705, 1.0); omar.smile(1705, 1.0)
    sara.stand(1705, (-0.95, 6.2, 0), Y(0.2, -1))
    yusuf.stand(1705, (-0.4, 6.35, 0), Y(0.1, -1))
    es7 = sara.walk(1713, [(-0.75, 3.0), (-0.35, 1.2)], end_yaw=Y(0.6, 1), hold_arm='L')
    yusuf.walk(1719, [(-0.15, 3.2), (0.25, 1.35)], end_yaw=Y(0.6, 1))
    sara.wave('L', 1713, 4, 8)
    sara.smile(1705, 1.0); yusuf.smile(1705, 1.0)
    gp.stand(1705, (-3.0, 10.2, 0), Y(-1, -1))
    huda.stand(1705, (-2.45, 10.75, 0), Y(-1, -1))
    push_wheelchair(huda, gp, S['wheelchair'], S['wheelchair_parts'], 1707,
                    [(-2.45, 10.75), (-3.6, 9.4), (-4.2, 8.4)], (-3.0, 10.2), wave=True)
    for p in P.values():
        p.blinks(1705, 1890, 46, 71)
    c7 = anim.camera('CAM_S7_finale', 22, 5.6)
    cam_key(c7, 1705, (0.6, 1.4, 1.35), (1.0, 7.0, 1.3), 22)
    cam_key(c7, 1895, (0.2, -0.2, 2.75), (0.6, 7.0, 1.75), 20)
    shot('S7_finale', 1705, 1896, c7, LOB)
    title(1777)
    return P


def finish_cameras(S):
    """Cameras that track puppets (need evaluated poses)."""
    c5c, sara, back = S['_closeup5']
    eye_f = S['_eye5']
    for f in list(range(1331, eye_f, 8)) + [eye_f]:
        h = anim.head_pos(sara, f, 0.0)
        u = (f - 1331) / max(1, eye_f - 1331)
        cam_key(c5c, f, h + Vector((0.95 - 0.1 * u, -0.25, 0.06)), h + Vector((-0.1, -0.05, -0.02)), 42 + 6 * u)
    for f in range(eye_f + 2, 1441, 4):
        h = anim.head_pos(sara, f, 0.09)
        u = smooth((f - eye_f) / max(1, 1440 - eye_f))
        cam_key(c5c, f, h + Vector((0.32 - 0.12 * u, -0.55 + 0.25 * u, 0.04)), h + Vector((0.035, 0, 0.0)), 55 + 30 * u)
    c6, c6c, gp, omar = S['_s6']
    for f in range(1441, 1501, 6):
        h = anim.head_pos(gp, f, 0.09)
        u = (f - 1441) / 60.0
        cam_key(c6, f, h + Vector((-0.35 - 0.35 * u, 0.0, 0.18 + 0.1 * u)), h, 80 - 25 * u)
    huda = S['_curtain']
    pc_ = S['privacy']
    key_obj(pc_, 1, scale=(0.12, 1, 1)); key_obj(pc_, 1651, scale=(0.12, 1, 1))
    for f in range(1653, 1705, 2):
        bpy.context.scene.frame_set(f)
        r = huda.pb['root'].location
        hand = Vector((2.27, r.y + 0.22, 1.32))
        huda.key_world('ik_hand_R', f, hand, extra=Quaternion((0, 0, 1), math.pi) @ Quaternion((1, 0, 0), R(-10)))
        huda.ik_influence('R', f, 1.0)
        key_obj(pc_, f, scale=(max(0.12, min(1.0, (hand.y - 18.6) / 3.2)), 1, 1))
    huda.ik_influence('R', 1651, 0.0)
    key_obj(pc_, 1884, scale=(1.0, 1, 1))
    for f in (1601, 1649):
        h = anim.head_pos(gp, f, 0.05)
        cam_key(c6c, f, (5.05, 22.85, 2.0) if f == 1601 else (5.12, 22.75, 1.95), h, 36 if f == 1601 else 42)


def push_wheelchair(huda, gp, wc, wparts, f0, path, gp_start, wave=False):
    """Nurse walks the path pushing the chair; chair + patient follow her."""
    sc = bpy.context.scene
    end = huda.walk(f0, path, arms=False, stride=0.38)
    wheels = wparts['wheels']
    spin = 0.0
    prev = None
    for f in range(f0 - 2, end + 3, 2):
        sc.frame_set(f)
        pb = huda.pb['root']
        loc = pb.location.copy()
        yaw = pb.rotation_euler.z
        fwd = Vector((math.sin(yaw), -math.cos(yaw), 0))
        wpos = Vector((loc.x, loc.y, 0)) + fwd * 0.82
        if prev is not None:
            spin += (wpos - prev).length / 0.3
        prev = wpos.copy()
        key_obj(wc, f, loc=wpos, rot=(0, 0, math.degrees(yaw)))
        for w in wheels:
            key_obj(w, f, rot=(-math.degrees(spin), 0, 0))
        gp.sit(f, (wpos.x - fwd.x * 0.02, wpos.y - fwd.y * 0.02, 0), yaw, seat_h=0.53, feet_fwd=0.36,
               arms='armrest', look=(0, 0))
        M = Matrix.Translation(wpos) @ Matrix.Rotation(yaw, 4, 'Z')
        for s, sx in (('L', 1), ('R', -1)):
            g = M @ Vector((0.25 * sx, 0.38, 1.0))
            huda.key_world(f'ik_hand_{s}', f, g, extra=Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), R(-80)))
            huda.ik_influence(s, f, 1.0)
            huda.fingers(f, s, 65)
    if wave:
        gp.arm_pose(f0 + 40, 'R', (-20, 0, 110), (-30, 0, 0))
        for k in range(3):
            gp.key('farm_R', f0 + 46 + k * 8, rot=(-30, 0, 20))
            gp.key('farm_R', f0 + 50 + k * 8, rot=(-30, 0, -15))
    for s in 'LR':
        huda.ik_influence(s, end + 4, 0.0)
    return end


def title(f0):
    """Gold 3D title letters that pop in on the beat."""
    col = lib.collection('Title')
    lines = ['A Beautiful Day', 'at the New Hospital']
    gold = lib.mat('title_gold', hexcol('#d6ad5e'), 0.22, metal=1.0)
    navy = lib.mat('title_navy', hexcol('#33456f'), 0.3, coat=0.6)
    base = Vector((0.5, 4.6, 2.5))
    k = 0
    for li, text in enumerate(lines):
        cu = bpy.data.curves.new(f'title{li}', 'FONT')
        cu.body = text
        cu.align_x = 'CENTER'
        cu.size = 0.4 if li == 0 else 0.3
        cu.extrude = 0.03
        cu.bevel_depth = 0.008
        cu.materials.append(gold if li == 0 else navy)
        ob = bpy.data.objects.new(f'title{li}', cu)
        col.objects.link(ob)
        ob.location = base + Vector((0, 0, -0.44 * li))
        ob.rotation_euler = (R(90), 0, R(-3))
        f = f0 + li * 24
        ob.scale = (0.001,) * 3; ob.keyframe_insert('scale', frame=1); ob.keyframe_insert('scale', frame=f)
        ob.scale = (1.12,) * 3; ob.keyframe_insert('scale', frame=f + 8)
        ob.scale = (1.0,) * 3; ob.keyframe_insert('scale', frame=f + 14)
        ob.location.z -= 0.15; ob.keyframe_insert('location', frame=f)
        ob.location.z += 0.15; ob.keyframe_insert('location', frame=f + 10)
