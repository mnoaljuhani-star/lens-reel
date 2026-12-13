"""Action library: 18 named Actions per character rig, keyed on twos.

Poses are evaluated analytically (no depsgraph round-trips): every FK
channel is an armature-space rotation about the bone's rest head, turned
into the bone's local basis with  local = B^-1 . R . B .  Feet are driven by
the leg IK controls (`ik_foot_*`, children of `root`) at world-fixed plant
positions, so a moving root never drags a planted foot (no foot sliding).

Conventions verified on the built rig (see checks/NOTES.md):
  uparm / farm / spine / neck / head  +X = forward
  farm limited to 0..150 (elbow bends forward only)
  fingers +X = curl toward the palm;  toe +X = toe bends up
  jaw  -X = open (drives the mouth_open shape key)
  the character faces -Y, its left is +X
"""
import math
import os
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion

from .core import smooth, lerp
from .poses import HAND_POSES, FINGERS

FPS = 24
TWOS = 2          # keys every second frame, CONSTANT interpolation: stop-motion cadence

ACTION_NAMES = [
    'idle_breathing', 'blink', 'walk', 'walk_elderly_slow', 'sit_down', 'stand_up',
    'head_turn', 'look_at_character', 'greeting', 'wave_goodbye', 'conversation',
    'hand_over_documents', 'typing', 'open_door', 'push_wheelchair', 'adjust_equipment',
    'eye_exam', 'adjust_blanket',
]


# ------------------------------------------------------------------ pose model
def neutral():
    """A pose is a flat dict of channels; numbers blend linearly."""
    P = dict(
        root=(0.0, 0.0, 0.0),                    # x, y (m), yaw (deg)
        hips=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0),     # dx dy dz (m, root frame) pitch roll yaw (deg)
        spine=(0.0, 0.0, 0.0), chest=(0.0, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(0.0, 0.0, 0.0),
        jaw=0.0, eyes=(0.0, 0.0),                # eye target offset x, z (m at 2.5 m)
        fx={},
    )
    for S in ('L', 'R'):
        P['clav_' + S] = (0.0, 0.0)              # raise, forward (deg)
        P['arm_' + S] = (0.0, 0.0, 0.0)          # forward, out, twist (deg) from hanging
        P['elbow_' + S] = 12.0
        P['hand_' + S] = (0.0, 0.0, 0.0)         # local euler x, y, z (deg)
        P['fingers_' + S] = {'relaxed': 1.0}
        P['foot_' + S] = (0.0, 0.0, 0.0, 0.0, 0.0)  # dx dy dz (m, root frame), pitch, yaw (deg)
        P['toe_' + S] = 0.0
        P['footpin_' + S] = None                 # world-fixed ankle (x, y, z) overrides foot_
        P['ikhand_' + S] = (0.0, 0.0, 0.0)       # armature-space wrist target (used when ikw_ > 0)
        P['ikw_' + S] = 0.0                      # arm IK influence 0..1
    return P


def blend(a, b, t):
    out = {}
    for k in a:
        va, vb = a[k], b.get(k, a[k])
        if k.startswith('ikhand_'):
            if va is None or vb is None:
                out[k] = va or vb
            else:
                out[k] = tuple(lerp(x, y, t) for x, y in zip(va, vb))
        elif k.startswith('footpin_'):
            out[k] = vb if t >= 0.5 else va
            if va is not None and vb is not None:
                out[k] = tuple(lerp(x, y, t) for x, y in zip(va, vb))
        elif isinstance(va, dict):
            keys = set(va) | set(vb)
            out[k] = {n: lerp(va.get(n, 0.0), vb.get(n, 0.0), t) for n in keys}
        elif isinstance(va, tuple):
            out[k] = tuple(lerp(x, y, t) for x, y in zip(va, vb))
        else:
            out[k] = lerp(va, vb, t)
    return out


def with_(P, **kw):
    Q = dict(P)
    for k, v in kw.items():
        if k == 'fx':
            f = dict(P.get('fx', {}))
            f.update(v)
            Q['fx'] = f
        else:
            Q[k] = v
    return Q


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def track(keys, f):
    """keys: [(frame, pose)] -> pose at frame f (smoothstep between keys)."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, p0), (f1, p1) in zip(keys, keys[1:]):
        if f <= f1:
            return blend(p0, p1, ease((f - f0) / max(f1 - f0, 1e-6)))
    return keys[-1][1]


# ------------------------------------------------------------------ evaluator
class RigEval:
    def __init__(self, arm, J, spec):
        self.arm, self.J, self.spec, self.H = arm, J, spec, spec['H']
        self.B = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.B3 = {n: m.to_3x3() for n, m in self.B.items()}
        self.names = set(self.B)
        self.leg = {S: (J['hip_' + S] - J['knee_' + S]).length + (J['knee_' + S] - J['ankle_' + S]).length
                    for S in ('L', 'R')}

    def local_rot(self, name, R):
        B = self.B3[name]
        return B.inverted() @ R @ B

    @staticmethod
    def eul(p, r, y):
        """pitch (about X, + = forward i.e. toward -Y), roll (about Y), yaw (about Z)."""
        return (Matrix.Rotation(math.radians(y), 3, 'Z') @ Matrix.Rotation(math.radians(r), 3, 'Y')
                @ Matrix.Rotation(math.radians(p), 3, 'X'))

    def arm_dir(self, S, fwd, out):
        sg = 1 if S == 'L' else -1
        d = Vector((sg * 0.16, 0.03, -1.0)).normalized()
        d = Matrix.Rotation(math.radians(-sg * out), 3, 'Y') @ d
        d = Matrix.Rotation(math.radians(-fwd), 3, 'X') @ d
        return d.normalized()

    def channels(self, P, frame):
        """-> {bone: (loc Vector or None, rot Matrix3 local)} plus props."""
        J, H = self.J, self.H
        out = {}
        rx, ry, ryaw = P['root']
        Rroot = Matrix.Rotation(math.radians(ryaw), 3, 'Z')
        out['root'] = (Vector((rx, ry, 0.0)), self.local_rot('root', Rroot))
        hx, hy, hz, hp, hr, hyaw = P['hips']
        # keep legs reachable: lower the hips just enough for both IK chains
        feet = {}
        for S in ('L', 'R'):
            feet[S] = self.foot_target(P, S, Rroot, Vector((rx, ry, 0.0)))
        hip_off = Vector((hx, hy, hz))
        for S in ('L', 'R'):
            hip = Vector((rx, ry, 0.0)) + Rroot @ (J['hip_' + S] + hip_off)
            an = feet[S][0]
            Lmax = self.leg[S] * 0.985
            d = hip - an
            horiz = Vector((d.x, d.y, 0)).length
            if d.length > Lmax and horiz < Lmax:
                zmax = an.z + math.sqrt(Lmax ** 2 - horiz ** 2)
                hip_off.z -= (hip.z - zmax)
        out['hips'] = (self.B3['hips'].inverted() @ hip_off, self.local_rot('hips', self.eul(hp, hr, hyaw)))
        for n in ('spine', 'chest', 'neck', 'head'):
            out[n] = (None, self.local_rot(n, self.eul(*P[n])))
        for S in ('L', 'R'):
            sg = 1 if S == 'L' else -1
            raise_, fw = P['clav_' + S]
            # raise: shoulder tip up (about Y); forward: tip toward -Y (about Z)
            Rc = Matrix.Rotation(math.radians(-sg * fw), 3, 'Z') @ Matrix.Rotation(math.radians(-sg * raise_), 3, 'Y')
            out['clav_' + S] = (None, self.local_rot('clav_' + S, Rc))
            fwd, ab, tw = P['arm_' + S]
            rest_dir = (self.B3['uparm_' + S].col[1]).normalized()
            d = self.arm_dir(S, fwd, ab)
            Ru = Matrix.Rotation(math.radians(tw * sg), 3, d) @ rest_dir.rotation_difference(d).to_matrix()
            out['uparm_' + S] = (None, self.local_rot('uparm_' + S, Ru))
            e = max(0.0, min(150.0, P['elbow_' + S]))
            out['farm_' + S] = (None, Matrix.Rotation(math.radians(e), 3, 'X'))
            hxr, hyr, hzr = P['hand_' + S]
            out['hand_' + S] = (None, Euler((math.radians(hxr), math.radians(hyr * sg), math.radians(hzr * sg)), 'XYZ').to_matrix())
            W = P['fingers_' + S]
            tot = sum(W.values()) or 1.0
            for fn in FINGERS:
                for k in range(3):
                    c = sp = 0.0
                    for pn, w in W.items():
                        curls, spread = HAND_POSES[pn][fn]
                        c += curls[k] * w / tot
                        if k == 0:
                            sp += spread * w / tot
                    out['%s_%d_%s' % (fn, k + 1, S)] = (None, Euler((math.radians(c), 0.0, math.radians(sp * sg)), 'XYZ').to_matrix())
            an, Rf = feet[S]
            nm = 'ik_foot_' + S
            # ik_foot lives in root space
            an_r = Rroot.inverted() @ (an - Vector((rx, ry, 0.0)))
            out[nm] = (self.B3[nm].inverted() @ (an_r - self.B[nm].translation),
                       self.local_rot(nm, Rroot.inverted() @ Rf))
            out['toe_' + S] = (None, Matrix.Rotation(math.radians(P['toe_' + S]), 3, 'X'))
            nm = 'ik_hand_' + S
            w = P.get('ikw_' + S, 0.0)
            if nm in self.names:
                tgt = Vector(P.get('ikhand_' + S) or self.B[nm].translation) if w > 0 else self.B[nm].translation
                tr = Rroot.inverted() @ (Vector(tgt) - Vector((rx, ry, 0.0)))
                out[nm] = (self.B3[nm].inverted() @ (tr - self.B[nm].translation), Matrix.Identity(3))
                out.setdefault('__props', []).append(('pose.bones["farm_%s"].constraints["arm_ik"].influence' % S,
                                                      'farm_' + S, w))
        jr = math.radians(-P['jaw'])
        out['jaw'] = (None, Matrix.Rotation(jr, 3, 'X'))
        ex, ez = P['eyes']
        if 'eyes_target' in self.names:
            out['eyes_target'] = (self.B3['eyes_target'].inverted() @ Vector((ex, 0.0, ez)), Matrix.Identity(3))
        return out

    def foot_target(self, P, S, Rroot, Troot):
        """World ankle position + world foot rotation. footpin_ gives a world
        ankle (x, y, z); foot_ gives a root-frame offset."""
        J = self.J
        dx, dy, dz, pitch, yaw = P['foot_' + S]
        an0, ball0, heel0 = J['ankle_' + S], J['ball_' + S], J['heel_' + S]
        Rf = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(pitch), 3, 'X')
        pin = P['footpin_' + S]
        if pin is not None:
            base = Vector(pin)
        else:
            base = Troot + Rroot @ (an0 + Vector((dx, dy, dz)))
        # pitch > 0: heel lifts, pivot on the ball; pitch < 0: toe lifts, pivot on the heel
        if pitch > 0:
            piv = ball0 - an0
        else:
            piv = heel0 - an0
        R = Rroot @ Rf
        an = base + Rroot @ piv - R @ piv
        return an, R


# ------------------------------------------------------------------ keying
def write_action(arm, name, frames, pose_at, ev, cyclic=False):
    """Sample pose_at(frame) on twos and write CONSTANT keys into a new Action."""
    act = bpy.data.actions.get(name)
    if act:
        bpy.data.actions.remove(act)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    act['frames'] = frames
    act['cyclic'] = cyclic
    curves = {}
    prev_eul = {}
    for f in range(1, frames + 2, TWOS):
        P = pose_at(f)
        ch = ev.channels(P, f)
        for path, grp, val in ch.pop('__props', []):
            curves.setdefault((path, 0, grp), []).append((f, val))
        for bn, (loc, rot) in ch.items():
            if bn not in ev.names:
                continue
            pe = prev_eul.get(bn)
            e = rot.to_euler('XYZ', pe) if pe else rot.to_euler('XYZ')
            prev_eul[bn] = e
            for i in range(3):
                curves.setdefault(('pose.bones["%s"].rotation_euler' % bn, i, bn), []).append((f, e[i]))
            if loc is not None:
                for i in range(3):
                    curves.setdefault(('pose.bones["%s"].location' % bn, i, bn), []).append((f, loc[i]))
        for k, v in P.get('fx', {}).items():
            curves.setdefault(('["fx_%s"]' % k, 0, 'Face'), []).append((f, v))
    # every fx channel present somewhere is keyed everywhere (0 where absent)
    for (path, idx, grp), pts in list(curves.items()):
        fc = act.fcurves.new(path, index=idx, action_group=grp)
        fc.keyframe_points.add(len(pts))
        flat = [c for p in pts for c in p]
        fc.keyframe_points.foreach_set('co', flat)
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
        if cyclic:
            fc.modifiers.new('CYCLES')
        fc.update()
    return act


# ------------------------------------------------------------------ generators
def gait(ev, f, P0, step=0.30, cycle=28, lift=0.06, arm_swing=16, elderly=False, start=1, speed_scale=1.0,
         origin=(0.0, 0.0), heading=0.0):
    """Walk pose at frame f: feet are pinned in world space while in stance.
    The walk runs along the root's -Y rotated by `heading` (deg) from `origin`."""
    H = ev.H
    J = ev.J
    stride = step * H * 2.0             # one full cycle covers two steps
    v = stride / cycle * speed_scale    # m per frame, along -Y
    t = max(0.0, f - start)
    P = dict(P0)
    Rh = Matrix.Rotation(math.radians(heading), 3, 'Z')
    O = Vector((origin[0], origin[1], 0.0))
    rp = O + Rh @ Vector((0.0, -v * t, 0.0))
    P['root'] = (rp.x, rp.y, heading)
    duty = 0.62 if not elderly else 0.7
    for S, off in (('L', 0.0), ('R', 0.5)):
        ph = ((t / cycle) + off) % 1.0
        k = math.floor((t / cycle) + off)
        an0 = J['ankle_' + S]

        def plant(kk):
            # ankle y where the cycle-kk stance plants: root reaches it mid-stance
            tm = (kk - off) * cycle + duty * 0.5 * cycle
            return an0.y - v * tm
        if ph < duty:
            y = plant(k)
            z = 0.0
            s = ph / duty
            pitch = -14 * (1 - smooth(0.0, 0.18, s)) + 22 * smooth(0.72, 1.0, s)
            toe = 22 * smooth(0.72, 1.0, s)
        else:
            s = (ph - duty) / (1 - duty)
            y0, y1 = plant(k), plant(k + 1)
            y = lerp(y0, y1, ease(s))
            z = lift * H * math.sin(math.pi * s) * (0.6 if elderly else 1.0)
            pitch = lerp(22, -14, smooth(0.0, 0.9, s))
            toe = 22 * (1 - smooth(0.0, 0.4, s))
        pin = O + Rh @ Vector((an0.x, y, 0.0))
        P['footpin_' + S] = (pin.x, pin.y, an0.z + z)
        P['foot_' + S] = (0.0, 0.0, 0.0, pitch, 0.0)
        P['toe_' + S] = toe
    ph = (t / cycle) % 1.0
    bob = 0.008 * H * math.cos(4 * math.pi * (ph - duty * 0.25))
    sway = 0.010 * H * math.sin(2 * math.pi * (ph - 0.25 * duty)) * (1.4 if elderly else 1.0)
    h = P0['hips']
    P['hips'] = (h[0] + sway, h[1], h[2] + bob - 0.012 * H, h[3] + (6 if elderly else 2), h[4] - sway * 40,
                 h[5] + 5 * math.sin(2 * math.pi * ph))
    P['chest'] = (P0['chest'][0], P0['chest'][1], -6 * math.sin(2 * math.pi * ph))
    sw = arm_swing * math.sin(2 * math.pi * ph)
    for S, sgn in (('L', 1), ('R', -1)):
        a = P0['arm_' + S]
        P['arm_' + S] = (a[0] + sgn * sw, a[1] + 4, a[2])
        P['elbow_' + S] = P0['elbow_' + S] + 8 + 6 * max(0.0, sgn * math.sin(2 * math.pi * ph))
    P['head'] = (P0['head'][0] - 2, P0['head'][1], P0['head'][2] + 2 * math.sin(2 * math.pi * ph))
    return P


def blink_curve(f, at, dur=5):
    """0..1 blink envelope centred on frame `at`."""
    d = abs(f - at)
    return max(0.0, 1 - d / (dur * 0.5))


def build_library(info, names=None, log=print):
    arm, J, spec = info['arm'], info['J'], info['spec']
    ev = RigEval(arm, J, spec)
    H = spec['H']
    elderly = 'elderly' in spec['id']
    N = neutral()
    if elderly:
        N = with_(N, spine=(8, 0, 0), neck=(6, 0, 0), head=(-4, 0, 0), elbow_L=22, elbow_R=22)
    smile = {'smile_gentle': 0.6}
    made = {}

    def add(name, frames, fn, cyclic=False):
        if names and name not in names:
            return
        made[name] = write_action(arm, '%s__%s' % (spec['id'], name), frames, fn, ev, cyclic)

    # 1 idle breathing (4 s loop)
    def idle(f):
        t = f / FPS
        b = math.sin(2 * math.pi * t / 4.0)
        P = with_(N, chest=(N['chest'][0] - 1.6 * b, 0, 0.6 * math.sin(2 * math.pi * t / 8)),
                  spine=(N['spine'][0] - 0.8 * b, 0, 0),
                  hips=(0, 0, 0.0015 * H * b, 0, 0, 0),
                  head=(N['head'][0] + 1.2 * b, 1.5 * math.sin(2 * math.pi * t / 6), 0),
                  clav_L=(1.2 * b, 0), clav_R=(1.2 * b, 0),
                  fx={'blink': blink_curve(f, 58), 'smile_gentle': 0.25})
        return P
    add('idle_breathing', 96, idle, cyclic=True)

    # 2 blink (both eyes, then left, then right)
    add('blink', 36, lambda f: with_(N, fx={'blink': blink_curve(f, 8, 6), 'blink_L': blink_curve(f, 20, 6),
                                             'blink_R': blink_curve(f, 30, 6)}))

    # 3/4 walk cycles (root motion, feet pinned)
    add('walk', 56, lambda f: with_(gait(ev, f, N, step=0.21, cycle=28, lift=0.04), fx={'blink': blink_curve(f, 40)}))
    add('walk_elderly_slow', 80, lambda f: with_(gait(ev, f, with_(N, spine=(12, 0, 0), elbow_L=30, elbow_R=30),
                                                     step=0.17, cycle=40, lift=0.035, arm_swing=6, elderly=True),
                                                fx={'blink': blink_curve(f, 50)}))

    # 5/6 sit down / stand up (feet planted, hips travel back and down onto a seat)
    seat = with_(N, hips=(0, 0.22 * H, -0.205 * H, -4, 0, 0), spine=(10, 0, 0), chest=(4, 0, 0), head=(-8, 0, 0),
                 arm_L=(38, 6, 0), arm_R=(38, 6, 0), elbow_L=40, elbow_R=40,
                 fingers_L={'relaxed': 1.0}, fingers_R={'relaxed': 1.0})
    lean = with_(N, hips=(0, 0.12 * H, -0.08 * H, 0, 0, 0), spine=(34, 0, 0), chest=(10, 0, 0), head=(-14, 0, 0),
                 arm_L=(30, 12, 0), arm_R=(30, 12, 0), elbow_L=30, elbow_R=30)
    sit_keys = [(1, N), (14, lean), (34, with_(lean, hips=(0, 0.2 * H, -0.19 * H, -2, 0, 0), spine=(26, 0, 0))),
                (48, seat), (72, with_(seat, fx=smile))]
    add('sit_down', 72, lambda f: track(sit_keys, f))
    stand_keys = [(1, seat), (14, with_(seat, spine=(30, 0, 0), head=(-12, 0, 0))),
                  (32, with_(lean, hips=(0, 0.1 * H, -0.06 * H, 0, 0, 0))), (52, N), (72, with_(N, fx=smile))]
    add('stand_up', 72, lambda f: track(stand_keys, f))

    # 7 head turn (look left, right, centre)
    ht = [(1, N), (16, with_(N, neck=(0, 0, 20), head=(0, 3, 22), eyes=(0.5, 0))),
          (36, with_(N, neck=(0, 0, 20), head=(0, 3, 22), eyes=(0.5, 0))),
          (54, with_(N, neck=(0, 0, -20), head=(0, -3, -22), eyes=(-0.5, 0))),
          (70, with_(N, neck=(0, 0, -20), head=(0, -3, -22), eyes=(-0.5, 0))), (84, N)]
    add('head_turn', 84, lambda f: with_(track(ht, f), fx={'blink': blink_curve(f, 46)}))

    # 8 look at character (to the character's right, slightly down) and smile
    look = with_(N, chest=(0, 0, -10), neck=(4, 0, -16), head=(4, 4, -18), eyes=(-0.55, -0.25),
                 fx={'smile_gentle': 0.8})
    lk = [(1, N), (14, look), (60, look), (72, with_(look, fx={'happy': 0.5, 'smile_gentle': 0.4}))]
    add('look_at_character', 72, lambda f: with_(track(lk, f), fx=dict(track(lk, f)['fx'], blink=blink_curve(f, 40))))

    # 9 greeting: nod, open hand rises to chest, warm smile
    gr_hand = dict(arm_R=(45, 10, -40), elbow_R=95, hand_R=(0, -30, 10), fingers_R={'open_palm': 1.0})
    gk = [(1, N), (12, with_(N, fx={'smile_gentle': 0.6}, **gr_hand)),
          (20, with_(N, neck=(14, 0, 0), head=(10, 0, 0), fx={'happy': 0.8}, **gr_hand)),
          (34, with_(N, fx={'happy': 0.8}, **gr_hand)), (56, with_(N, fx={'smile_gentle': 0.7}))]
    add('greeting', 56, lambda f: track(gk, f))

    # 10 wave goodbye
    up = with_(N, arm_R=(18, 72, -85), elbow_R=105, hand_R=(0, -80, 0), fingers_R={'wave': 1.0},
               chest=(0, -3, 0), fx={'happy': 0.7})

    def wave(f):
        P = track([(1, N), (12, up), (60, up), (72, N)], f)
        if 12 <= f <= 60:
            P = with_(P, hand_R=(P['hand_R'][0], P['hand_R'][1], 22 * math.sin((f - 12) / 6.0 * math.pi)),
                      elbow_R=P['elbow_R'] + 6 * math.sin((f - 12) / 6.0 * math.pi))
        return P
    add('wave_goodbye', 72, wave)

    # 11 conversation: alternating open-hand gestures, nods and lip movement
    vis = ['vis_A', 'vis_E', 'vis_O', 'vis_MBP', 'vis_I', 'vis_U', 'vis_FV', 'vis_L', 'vis_rest']

    def talk(f):
        t = f / FPS
        gL = 0.5 + 0.5 * math.sin(2 * math.pi * t / 2.6)
        gR = 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.4 + 1.3)
        P = with_(N, arm_L=(25 * gL, 8, -20 * gL), elbow_L=30 + 55 * gL, hand_L=(0, -40 * gL, 0),
                  fingers_L={'open_palm': gL, 'relaxed': 1 - gL},
                  arm_R=(30 * gR, 8, -20 * gR), elbow_R=30 + 60 * gR, hand_R=(0, -40 * gR, 0),
                  fingers_R={'open_palm': gR, 'relaxed': 1 - gR},
                  neck=(4 * math.sin(2 * math.pi * t / 1.7), 0, 6 * math.sin(2 * math.pi * t / 4.1)),
                  head=(3 * math.sin(2 * math.pi * t / 1.3), 2 * math.sin(2 * math.pi * t / 2.9), 0),
                  chest=(0, 0, 3 * math.sin(2 * math.pi * t / 3.7)))
        i = int(f / 4) % len(vis)
        fx = {'smile_gentle': 0.4, vis[i]: 0.85, 'blink': blink_curve(f, 62) + blink_curve(f, 104)}
        P['jaw'] = 6 if vis[i] in ('vis_A', 'vis_O', 'vis_E') else 0
        P['fx'] = fx
        return P
    add('conversation', 120, talk)

    # 12 hand over documents (right hand extends at chest height, holds, returns)
    reach = with_(N, arm_R=(62, 6, -25), elbow_R=38, hand_R=(0, -70, -6), fingers_R={'hold_document': 1.0},
                  chest=(4, 0, -6), spine=(4, 0, 0), head=(6, 0, 0), eyes=(0, -0.6), fx={'smile_gentle': 0.7})
    hold = with_(N, arm_R=(30, 6, -30), elbow_R=80, hand_R=(0, -70, 0), fingers_R={'hold_document': 1.0})
    hk = [(1, hold), (20, reach), (44, reach), (52, with_(reach, fingers_R={'open_palm': 1.0})),
          (70, with_(N, fx={'smile_gentle': 0.7}))]
    add('hand_over_documents', 72, lambda f: track(hk, f))

    # 13 typing (seated or standing at a counter: forearms level, fingers tapping)
    def typing(f):
        P = with_(N, spine=(8, 0, 0), head=(12, 0, 0), eyes=(0, -0.9),
                  arm_L=(22, 4, -30), arm_R=(22, 4, -30), elbow_L=78, elbow_R=78,
                  hand_L=(-10, -80, 0), hand_R=(-10, -80, 0), fx={'thinking': 0.3})
        for S, ph in (('L', 0.0), ('R', 1.7)):
            a = 0.5 + 0.5 * math.sin(f * 1.3 + ph)
            P['fingers_' + S] = {'relaxed': 1 - 0.6 * a, 'operate_equipment': 0.6 * a}
        P['fx'] = dict(P['fx'], blink=blink_curve(f, 70))
        return P
    add('typing', 96, typing, cyclic=True)

    # 14 open door: reach to the handle on the right, turn it, pull back while stepping
    grab = with_(N, arm_R=(58, 22, -10), elbow_R=30, hand_R=(0, -80, 0), fingers_R={'grip_handle': 1.0},
                 chest=(0, 0, -8), head=(0, 0, -6), eyes=(-0.2, -0.2))
    turn = with_(grab, hand_R=(0, -80, -35))
    pull = with_(turn, arm_R=(35, 30, -10), elbow_R=70, chest=(0, 0, -16), hips=(0, 0.04 * H, 0, 0, 0, -6),
                 foot_R=(0.0, 0.12 * H, 0.0, 0.0, 10.0))
    dk = [(1, N), (16, grab), (26, turn), (50, pull), (62, with_(pull, fingers_R={'relaxed': 1.0})), (78, N)]
    add('open_door', 78, lambda f: track(dk, f))

    # 15 push wheelchair: slow walk with both hands on the push handles
    push = with_(N, arm_L=(48, 4, -10), arm_R=(48, 4, -10), elbow_L=48, elbow_R=48,
                 hand_L=(10, -70, 0), hand_R=(10, -70, 0), fingers_L={'grip_handle': 1.0},
                 fingers_R={'grip_handle': 1.0}, spine=(8, 0, 0), head=(-4, 0, 0))
    add('push_wheelchair', 64, lambda f: with_(gait(ev, f, push, step=0.22, cycle=32, arm_swing=0.0),
                                               arm_L=push['arm_L'], arm_R=push['arm_R'],
                                               elbow_L=push['elbow_L'], elbow_R=push['elbow_R'],
                                               fx={'smile_gentle': 0.4}), cyclic=False)

    # 16 adjust equipment: both hands at chest height, small twists, focused face
    def equip(f):
        t = f / FPS
        P = with_(N, arm_L=(55, 10, -20), arm_R=(60, 6, -25), elbow_L=70, elbow_R=62,
                  hand_L=(0, -60, 10 * math.sin(t * 3)), hand_R=(0, -70 + 15 * math.sin(t * 2.2), 0),
                  fingers_L={'operate_equipment': 1.0}, fingers_R={'operate_equipment': 1.0},
                  spine=(6, 0, 0), neck=(10, 0, 0), head=(8, 4, 0), eyes=(0, -0.5), fx={'thinking': 0.6})
        return track([(1, N), (14, P)], f) if f < 14 else P
    add('adjust_equipment', 96, equip)

    # 17 eye exam: lean in, penlight hand at the patient's eye level, sweep left-right
    def exam(f):
        base = with_(N, spine=(14, 0, 0), chest=(4, 0, 0), neck=(6, 0, 0), head=(-6, 0, 0),
                     arm_R=(78, 4, -30), elbow_R=55, hand_R=(0, -80, 0), fingers_R={'pointing': 1.0},
                     arm_L=(20, 8, 0), elbow_L=40, fx={'concerned': 0.25, 'smile_gentle': 0.3})
        if f < 16:
            return track([(1, N), (16, base)], f)
        s = math.sin((f - 16) / 18.0 * math.pi)
        return with_(base, arm_R=(78, 4 + 10 * s, -30), head=(-6, 0, 4 * s), eyes=(0.3 * s, -0.1))
    add('eye_exam', 96, exam)

    # 18 adjust blanket: bend over, both hands low and forward, tug and smooth
    def blanket(f):
        base = with_(N, hips=(0, 0.05 * H, -0.02 * H, 0, 0, 0), spine=(34, 0, 0), chest=(12, 0, 0),
                     neck=(-6, 0, 0), head=(-6, 0, 0), arm_L=(58, 12, 0), arm_R=(58, 12, 0),
                     elbow_L=25, elbow_R=25, hand_L=(20, -40, 0), hand_R=(20, -40, 0),
                     fingers_L={'hold_document': 1.0}, fingers_R={'hold_document': 1.0},
                     fx={'smile_gentle': 0.6})
        if f < 20:
            return track([(1, N), (20, base)], f)
        s = math.sin((f - 20) / 14.0 * math.pi)
        return with_(base, arm_L=(58 + 6 * s, 12, 0), arm_R=(58 - 6 * s, 12, 0), elbow_L=25 + 10 * s,
                     elbow_R=25 - 10 * s, chest=(12, 0, 4 * s))
    add('adjust_blanket', 96, blanket)

    log('[%s] %d actions' % (spec['id'], len(made)))
    return made


def assign(arm, act, frame_offset=0):
    arm.animation_data_create()
    arm.animation_data.action = act


def measure_foot_slide(arm, act, frames, scene=None):
    """Max horizontal drift (m) of each foot while it is on the ground
    (ball height below 2 cm) between consecutive keyed frames."""
    scene = scene or bpy.context.scene
    assign(arm, act)
    prev = {}
    worst = 0.0
    for f in range(1, frames + 1, TWOS):
        scene.frame_set(f)
        for S in ('L', 'R'):
            pb = arm.pose.bones['foot_' + S]
            ball = arm.matrix_world @ pb.tail
            heel_z = (arm.matrix_world @ pb.head).z
            grounded = ball.z < 0.035
            if grounded and S in prev and prev[S][1]:
                d = Vector((ball.x - prev[S][0].x, ball.y - prev[S][0].y)).length
                worst = max(worst, d)
            prev[S] = (ball, grounded)
    return worst


# ------------------------------------------------------------------ lip-sync
def lipsync_from_wav(arm, wav_path, start_frame=1, fps=FPS, name=None, gain=1.0):
    """Amplitude-driven lip-sync for any language, Arabic included. It works
    without phoneme recognition: the per-frame RMS envelope of a 16-bit PCM WAV
    opens the jaw (fx_mouth via the jaw bone), and a vowel/consonant cycle picks
    viseme shape keys (A/E/O on peaks, MBP on closures, FV/L on mid levels).
    Writes keys on twos into a new Action layered on the rig through an NLA
    track, so body actions keep playing underneath. Returns the Action.

    Limitation (stated in RESULT.md): it follows loudness, not phonemes, so
    lip shapes are plausible but not phonetically exact."""
    import wave
    import struct
    w = wave.open(wav_path, 'rb')
    n, ch, sw, rate = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    raw = w.readframes(n)
    w.close()
    if sw != 2:
        raise ValueError('lipsync_from_wav expects 16-bit PCM')
    vals = struct.unpack('<%dh' % (len(raw) // 2), raw)
    mono = vals[::ch]
    per = rate / fps
    env = []
    i = 0
    while i < len(mono):
        seg = mono[int(i):int(i + per)]
        env.append((sum(v * v for v in seg) / max(len(seg), 1)) ** 0.5 / 32768.0)
        i += per
    peak = max(env) or 1.0
    env = [min(1.0, gain * e / (peak * 0.7)) for e in env]
    act = bpy.data.actions.new(name or ('lipsync__' + os.path.splitext(os.path.basename(wav_path))[0]))
    act.use_fake_user = True
    cyc = ['vis_A', 'vis_E', 'vis_O', 'vis_I', 'vis_U', 'vis_A', 'vis_L', 'vis_E']
    curves = {}
    for k in range(0, len(env), TWOS):
        f = start_frame + k
        e = env[k]
        shapes = {v: 0.0 for v in VIS_ALL}
        if e < 0.08:
            shapes['vis_MBP'] = 0.7 if (k // TWOS) % 3 == 0 else 0.0
            shapes['vis_rest'] = 1.0 - shapes['vis_MBP']
        elif e < 0.3:
            shapes['vis_FV' if (k // TWOS) % 2 else 'vis_L'] = 0.6
        else:
            shapes[cyc[(k // TWOS) % len(cyc)]] = min(1.0, 0.5 + e)
        for v, val in shapes.items():
            curves.setdefault('["fx_%s"]' % v, []).append((f, val))
        curves.setdefault('pose.bones["jaw"].rotation_euler', []).append((f, -math.radians(14) * e))
    for path, pts in curves.items():
        fc = act.fcurves.new(path, index=0, action_group='LipSync')
        fc.keyframe_points.add(len(pts))
        fc.keyframe_points.foreach_set('co', [c for p in pts for c in p])
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    ad = arm.animation_data_create()
    tr = ad.nla_tracks.new()
    tr.name = 'LipSync'
    strip = tr.strips.new(act.name, start_frame, act)
    strip.blend_type = 'REPLACE'
    return act


VIS_ALL = ['vis_A', 'vis_E', 'vis_I', 'vis_O', 'vis_U', 'vis_MBP', 'vis_FV', 'vis_L', 'vis_rest']
