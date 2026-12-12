"""Animation toolkit for the doll puppets.

Everything is keyed "on twos" (every 2 frames at 24 fps) like real
stop-motion. Walks are footstep-planned: each foot is planted at a world
position for its whole stance phase (IK), so feet never slide.
"""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler

STEP = 2  # key every 2 frames


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Puppet:
    def __init__(self, ch):
        self.ch = ch
        self.arm = ch.arm
        self.pb = ch.arm.pose.bones
        self.s = ch.s
        self.rest = {b.name: b.matrix_local.copy() for b in ch.arm.data.bones}
        for pb in self.pb:
            pb.rotation_mode = 'XYZ'
        for n in ('ik_foot_L', 'ik_foot_R', 'ik_hand_L', 'ik_hand_R'):
            self.pb[n].rotation_mode = 'QUATERNION'
        self.pos = Vector((0, 0, 0))
        self.yaw = 0.0
        self.root_z = 0.0

    # ---------------------------------------------------------------- low level
    def hold(self, f):
        """Re-key every animated channel at f with its current value."""
        ad = self.arm.animation_data
        if not ad or not ad.action:
            return
        for fc in ad.action.fcurves:
            fc.keyframe_points.insert(f, fc.evaluate(f), options={'FAST'})
        for fc in ad.action.fcurves:
            fc.update()

    def clear(self, a, b):
        """Delete armature keys in [a, b]."""
        ad = self.arm.animation_data
        if not ad or not ad.action:
            return
        for fc in ad.action.fcurves:
            pts = [kp for kp in fc.keyframe_points if a <= kp.co.x <= b]
            for kp in reversed(pts):
                fc.keyframe_points.remove(kp, fast=True)
            fc.update()

    def teleport(self, f):
        """Freeze at f-2 and wipe later keys so a new placement can start at f."""
        self.hold(f - 2)
        self.clear(f - 1, 100000)

    def key(self, bone, f, rot=None, loc=None, scale=None):
        pb = self.pb[bone]
        if rot is not None:
            pb.rotation_euler = [math.radians(a) for a in rot]
            pb.keyframe_insert('rotation_euler', frame=f)
        if loc is not None:
            pb.location = loc
            pb.keyframe_insert('location', frame=f)
        if scale is not None:
            pb.scale = scale
            pb.keyframe_insert('scale', frame=f)

    def key_world(self, bone, f, head, yaw=0.0, pitch=0.0, extra=None):
        """Key a top-level control bone (ik_*) by world head position + yaw."""
        pb = self.pb[bone]
        R = self.rest[bone]
        q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch)
        if extra is not None:
            q = q @ extra
        rot_rest = R.to_quaternion()
        local_rot = rot_rest.inverted() @ q @ rot_rest
        pb.rotation_quaternion = local_rot
        delta = Vector(head) - R.to_translation()
        pb.location = rot_rest.inverted() @ delta
        pb.keyframe_insert('location', frame=f)
        pb.keyframe_insert('rotation_quaternion', frame=f)

    def key_root(self, f, pos, yaw, z=None):
        z = self.root_z if z is None else z
        self.key('root', f, loc=(pos.x, pos.y, z))
        pb = self.pb['root']
        pb.rotation_euler = (0, 0, yaw)
        pb.keyframe_insert('rotation_euler', frame=f)

    def foot_rest(self, side):
        return self.rest[f'ik_foot_{side}'].to_translation()

    def foot_world(self, side, pos, yaw, fwd=0.0, lift=0.0):
        """World ankle position for a foot planted relative to body pos/yaw."""
        r = self.foot_rest(side)
        off = Vector((r.x, r.y + (-fwd), r.z + lift))
        return pos + Matrix.Rotation(yaw, 3, 'Z') @ Vector((off.x, off.y, 0)) + Vector((0, 0, off.z))

    def ik_influence(self, side, f, val):
        c = self.pb[f'farm_{side}'].constraints['IK']
        c.influence = val
        c.keyframe_insert('influence', frame=f)
        c2 = self.pb[f'hand_{side}'].constraints['IKrot']
        c2.influence = val
        c2.keyframe_insert('influence', frame=f)

    # ---------------------------------------------------------------- poses
    def stand(self, f, pos=None, yaw=None, arms='relaxed', breathe=0.0, look=(0, 0), lean=0.0):
        pos = self.pos if pos is None else Vector(pos)
        yaw = self.yaw if yaw is None else yaw
        self.pos, self.yaw = pos, yaw
        self.root_z = 0.0
        self.key_root(f, pos, yaw, 0.0)
        for s in 'LR':
            self.key_world(f'ik_foot_{s}', f, self.foot_world(s, pos, yaw), yaw)
        self.key('hips', f, rot=(lean, 0, 0))
        self.key('spine', f, rot=(breathe, 0, 0))
        self.key('chest', f, rot=(0, 0, 0))
        self.key('neck', f, rot=(look[1] * 0.4, look[0] * 0.4, 0))
        self.key('head', f, rot=(look[1] * 0.6, look[0] * 0.6, 0))
        self.key('skirt', f, rot=(0, 0, 0))
        if arms == 'relaxed':
            self.arm_pose(f, 'L', (4, 0, -4), (-12, 0, 0))
            self.arm_pose(f, 'R', (4, 0, 4), (-12, 0, 0))
            self.fingers(f, 'L', 20); self.fingers(f, 'R', 20)
        elif arms == 'pockets':  # hands behind/in coat pockets
            self.arm_pose(f, 'L', (10, 0, -16), (-25, 0, 0))
            self.arm_pose(f, 'R', (10, 0, 16), (-25, 0, 0))
            self.fingers(f, 'L', 60); self.fingers(f, 'R', 60)
        elif arms == 'clasp':  # hands folded in front
            self.arm_pose(f, 'L', (-14, 0, 10), (-62, -20, 0))
            self.arm_pose(f, 'R', (-14, 0, -10), (-62, 20, 0))
            self.fingers(f, 'L', 30); self.fingers(f, 'R', 30)
        for s in 'LR':
            self.ik_influence(s, f, 0.0)

    def arm_pose(self, f, side, up, fore, hand=(0, 0, 0)):
        self.key(f'uparm_{side}', f, rot=up)
        self.key(f'farm_{side}', f, rot=fore)
        self.key(f'hand_{side}', f, rot=hand)

    def fingers(self, f, side, curl, thumb=None):
        sgn = 1 if side == 'L' else -1
        for i in range(4):
            self.key(f'f{i}_{side}', f, rot=(0, 0, sgn * (curl + i * 4)))
        t = curl * 0.6 if thumb is None else thumb
        self.key(f'thumb_{side}', f, rot=(-t * 0.6, 0, sgn * t * 0.3))

    def sit(self, f, seat_pos=None, yaw=None, seat_h=None, feet_fwd=0.42, lean=-8, arms='lap', look=(0, 0)):
        """Seated pose; seat_pos = centre of the seat (world XY)."""
        pos = self.pos if seat_pos is None else Vector(seat_pos)
        yaw = self.yaw if yaw is None else yaw
        seat_h = getattr(self, 'seat_h', 0.46) if seat_h is None else seat_h
        self.seat_h = seat_h
        self.pos, self.yaw = pos, yaw
        hip_h = 0.86 * self.s
        z = seat_h + 0.07 - hip_h
        self.root_z = z
        # push the root forward so the hips sit near the seat front-centre
        self.key_root(f, pos, yaw, z)
        for s in 'LR':
            p = self.foot_world(s, pos, yaw, fwd=feet_fwd)
            p.z = self.foot_rest(s).z
            self.key_world(f'ik_foot_{s}', f, p, yaw)
        self.key('hips', f, rot=(lean, 0, 0))
        self.key('spine', f, rot=(6, 0, 0))
        self.key('chest', f, rot=(2, 0, 0))
        self.key('neck', f, rot=(look[1] * 0.4, look[0] * 0.4, 0))
        self.key('head', f, rot=(look[1] * 0.6, look[0] * 0.6, 0))
        self.key('skirt', f, rot=(-25, 0, 0))
        if arms == 'lap':
            self.arm_pose(f, 'L', (-8, 0, -4), (-72, -10, 0), (25, 0, 0))
            self.arm_pose(f, 'R', (-8, 0, 4), (-72, 10, 0), (25, 0, 0))
            self.fingers(f, 'L', 25); self.fingers(f, 'R', 25)
        elif arms == 'armrest':
            self.arm_pose(f, 'L', (-18, 0, -18), (-55, 0, 0))
            self.arm_pose(f, 'R', (-18, 0, 18), (-55, 0, 0))
            self.fingers(f, 'L', 35); self.fingers(f, 'R', 35)
        for s in 'LR':
            self.ik_influence(s, f, 0.0)

    def lie(self, f, pos, yaw, pitch=-70, look=(0, 0)):
        """Reclined in bed (root rotated back), legs stretched."""
        pos = Vector(pos)
        self.pos, self.yaw = pos, yaw
        pb = self.pb['root']
        pb.location = pos
        pb.keyframe_insert('location', frame=f)
        pb.rotation_euler = (math.radians(pitch), 0, yaw)
        pb.keyframe_insert('rotation_euler', frame=f)
        # feet: stretched in front of the body along the bed
        M = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X')
        for s in 'LR':
            r = self.foot_rest(s)
            p = M @ Vector((r.x, r.y - 0.08, r.z + 0.02))
            self.key_world(f'ik_foot_{s}', f, p, yaw, math.radians(pitch))
        self.key('hips', f, rot=(0, 0, 0))
        self.key('spine', f, rot=(0, 0, 0))
        self.key('chest', f, rot=(-6, 0, 0))
        self.key('neck', f, rot=(look[1] * 0.4 + 20, look[0] * 0.4, 0))
        self.key('head', f, rot=(look[1] * 0.6 + 10, look[0] * 0.6, 0))
        self.arm_pose(f, 'L', (-10, 0, -8), (-30, 0, 0))
        self.arm_pose(f, 'R', (-10, 0, 8), (-30, 0, 0))
        self.fingers(f, 'L', 25); self.fingers(f, 'R', 25)
        for s in 'LR':
            self.ik_influence(s, f, 0.0)

    # ---------------------------------------------------------------- walking
    def walk(self, f0, path, step_frames=12, stride=0.36, arms=True, arm_amp=18, end_yaw=None,
             first='L', speed_scale=1.0, look=None, hold_arm=None):
        """Walk along a polyline of world XY points starting at frame f0.

        Returns the frame on which the character is standing still again.
        """
        s = self.s
        pts = [Vector((p[0], p[1], 0)) for p in path]
        if (pts[0] - self.pos.to_2d().to_3d()).length > 0.05:
            pts.insert(0, Vector((self.pos.x, self.pos.y, 0)))
        seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
        total = sum(seg)
        L = stride * s
        n = max(1, int(round(total / L)))
        L = total / n
        F = step_frames
        ov = max(2, int(F * 0.2))

        def at(d):
            d = min(max(d, 0.0), total)
            acc = 0.0
            for i, sl in enumerate(seg):
                if d <= acc + sl or i == len(seg) - 1:
                    t = 0 if sl == 0 else (d - acc) / sl
                    p = pts[i].lerp(pts[i + 1], t)
                    dirv = (pts[i + 1] - pts[i]).normalized()
                    return p, dirv
                acc += sl
            return pts[-1], (pts[-1] - pts[-2]).normalized()

        def yaw_of(dv):
            return math.atan2(dv.x, -dv.y)

        def yaw_at(d):
            # smooth turning around corners
            acc = 0.0
            ys = []
            for k in (-0.35, 0.0, 0.35):
                _, dv = at(d + k)
                ys.append(yaw_of(dv))
            # unwrap
            base = ys[1]
            ys = [base + math.atan2(math.sin(y - base), math.cos(y - base)) for y in ys]
            return sum(ys) / 3

        # footsteps: k = 0 (initial stance both feet), k=1..n alternate, n+1 closes
        sides = [first if k % 2 == 1 else ('R' if first == 'L' else 'L') for k in range(n + 2)]
        plants = {'L': [], 'R': []}  # (t_land, t_lift, pos, yaw)
        y0 = self.yaw
        for sd in 'LR':
            plants[sd].append([f0, None, self.foot_world(sd, Vector((self.pos.x, self.pos.y, 0)), y0), y0])
        for k in range(1, n + 2):
            sd = sides[k]
            d = min(k * L, total)
            p, dv = at(d)
            yw = yaw_of(dv) if k <= n else (end_yaw if end_yaw is not None else yaw_of(dv))
            if k == n + 1 and end_yaw is not None:
                pass
            t_land = f0 + k * F
            # close the last step: put feet together
            fp = self.foot_world(sd, p, yw)
            plants[sd][-1][1] = t_land - F + ov if k > 1 else f0 + ov
            plants[sd].append([t_land, None, fp, yw])
        t_end = f0 + (n + 1) * F + 2
        for sd in 'LR':
            plants[sd][-1][1] = t_end + 1

        def foot_at(sd, t):
            pl = plants[sd]
            for i, (tl, tlift, p, yw) in enumerate(pl):
                if tlift is None or t <= tlift:
                    if t >= tl or i == 0:
                        return p, yw, 0.0, 0.0
                    # swinging from previous plant to this one
                    a = pl[i - 1]
                    u = (t - a[1]) / max(1, (tl - a[1]))
                    u = smooth(u)
                    pp = a[2].lerp(p, u)
                    yy = a[3] + math.atan2(math.sin(yw - a[3]), math.cos(yw - a[3])) * u
                    lift = math.sin(math.pi * u) * 0.055 * s
                    pitch = math.sin(math.pi * u * 1.0) * math.radians(-12) * (1 - u) + math.radians(10) * math.sin(math.pi * u) * u
                    return pp + Vector((0, 0, lift)), yy, lift, pitch
            last = pl[-1]
            return last[2], last[3], 0.0, 0.0

        prev_yaw = self.yaw
        for t in range(f0, t_end + 1, STEP):
            d = (t - f0) / F * L - L * 0.5
            d = min(max(d, 0.0), total)
            bp, _ = at(d)
            yw = yaw_at(d) if d < total - 1e-3 else (end_yaw if end_yaw is not None else yaw_at(d))
            # ease the final turn
            if d >= total - 1e-3 and end_yaw is not None:
                u = smooth((t - (f0 + (n + 0.5) * F)) / (F * 1.0))
                yw = prev_yaw + math.atan2(math.sin(end_yaw - prev_yaw), math.cos(end_yaw - prev_yaw)) * u
            else:
                prev_yaw = yw
            moving = 0 < d < total
            ph = 2 * math.pi * (t - f0) / F
            bob = (-0.012 - 0.012 * math.cos(ph)) * s if moving else 0.0
            self.root_z = bob
            self.key_root(t, bp, yw, bob)
            fl = foot_at('L', t)
            fr = foot_at('R', t)
            self.key_world('ik_foot_L', t, fl[0], fl[1], fl[3])
            self.key_world('ik_foot_R', t, fr[0], fr[1], fr[3])
            # forwardness of each foot relative to the body
            fwd = Vector((math.sin(yw), -math.cos(yw), 0))
            aL = (fl[0] - bp).dot(fwd)
            aR = (fr[0] - bp).dot(fwd)
            sw = max(-1, min(1, (aL - aR) / (L * 1.2)))
            k = 1.0 if moving else 0.0
            self.key('hips', t, rot=(2 * k, -5 * sw * k, 0))
            self.key('spine', t, rot=(2 * k, 2 * sw * k, 0))
            self.key('chest', t, rot=(0, 4 * sw * k, 0))
            hl = look(t) if look else (0, 0)
            self.key('neck', t, rot=(hl[1] * 0.4, -2 * sw * k + hl[0] * 0.4, 0))
            self.key('head', t, rot=(hl[1] * 0.6 + 1.5 * math.cos(ph) * k, hl[0] * 0.6, 0))
            # skirt lags behind motion and swishes with the legs
            self.key('skirt', t, rot=(6 * k + 2 * math.sin(ph) * k, 0, 4 * sw * k))
            if arms:
                A = arm_amp * k
                for sd, sg in (('L', -1), ('R', 1)):
                    if hold_arm == sd:
                        continue
                    # arm swings opposite to the same-side leg
                    a = (sw if sd == 'L' else -sw) * A
                    self.arm_pose(t, sd, (a, 0, 4 * (-1 if sd == 'L' else 1)), (-14 - max(0, -a) * 0.6, 0, 0))
                    self.fingers(t, sd, 22)
        self.pos = Vector((pts[-1].x, pts[-1].y, 0))
        self.yaw = end_yaw if end_yaw is not None else yaw_at(total)
        self.root_z = 0.0
        return t_end

    # ---------------------------------------------------------------- gestures
    def reach(self, side, f_in, f_hold, f_out, target, yaw=0.0, pitch=0.0, roll=0.0, ramp=8, curl=(20, 55)):
        """Blend arm IK in to touch `target` (world) and back out."""
        q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, 1, 0), roll)
        for f in (f_in, f_in + ramp, f_hold, f_out):
            self.key_world(f'ik_hand_{side}', f, target, extra=q)
        self.ik_influence(side, f_in, 0.0)
        self.ik_influence(side, f_in + ramp, 1.0)
        self.ik_influence(side, f_hold, 1.0)
        self.ik_influence(side, f_out, 0.0)
        self.fingers(f_in, side, curl[0])
        self.fingers(f_in + ramp, side, curl[1])
        self.fingers(f_hold, side, curl[1])
        self.fingers(f_out, side, curl[0])

    def ik_track(self, side, frames_targets, yaw=0.0, pitch=0.0, roll=0.0):
        """Key the hand IK target along a list of (frame, world_pos)."""
        q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, 1, 0), roll)
        for f, p in frames_targets:
            self.key_world(f'ik_hand_{side}', f, p, extra=q)

    def wave(self, side, f0, n=3, period=8):
        sg = -1 if side == 'L' else 1
        self.arm_pose(f0, side, (-10, 0, 4 * sg), (-15, 0, 0))
        up = (-20, 0, 120 * sg)
        self.arm_pose(f0 + 8, side, up, (-35, 0, 0))
        self.fingers(f0 + 8, side, 0, 0)
        f = f0 + 8
        for i in range(n):
            self.key(f'farm_{side}', f + period // 2, rot=(-35, 0, 22 * sg))
            self.key(f'farm_{side}', f + period, rot=(-35, 0, -18 * sg))
            f += period
        self.arm_pose(f + 10, side, (4, 0, 4 * sg), (-12, 0, 0))
        self.fingers(f + 10, side, 20)
        return f + 10

    def nod(self, f0, times=1, amp=10):
        f = f0
        for i in range(times):
            self.key('head', f, rot=(0, 0, 0))
            self.key('head', f + 4, rot=(amp, 0, 0))
            self.key('head', f + 8, rot=(0, 0, 0))
            f += 8
        return f

    def look(self, f, yaw_deg=0, pitch_deg=0, tilt=0):
        self.key('neck', f, rot=(pitch_deg * 0.4, yaw_deg * 0.4, tilt * 0.5))
        self.key('head', f, rot=(pitch_deg * 0.6, yaw_deg * 0.6, tilt * 0.5))

    # ---------------------------------------------------------------- face
    def blink(self, f):
        for side in 'LR':
            e = self.ch.face[f'eye_{side}']
            for df, sz in ((0, 1.0), (2, 0.08), (4, 0.1), (6, 1.0)):
                e.scale = (1, 1, sz)
                e.keyframe_insert('scale', frame=f + df)

    def blinks(self, f0, f1, every=60, seed=0):
        import random
        rng = random.Random(seed + hash(self.ch.key) % 1000)
        f = f0 + rng.randint(6, every)
        while f < f1 - 6:
            self.blink(f)
            f += rng.randint(int(every * 0.6), int(every * 1.4))

    def gaze(self, f, dx=0.0, dz=0.0):
        """Eyes look sideways/up (in eye-local units, ~ -1..1)."""
        for side in 'LR':
            g = self.ch.face[f'gaze_{side}']
            g.location = (dx * 0.009 * self.s, -0.004 * self.s, dz * 0.005 * self.s)
            g.keyframe_insert('location', frame=f)

    def smile(self, f, v=1.0):
        kb = self.ch.face['lips'].data.shape_keys.key_blocks['smile']
        kb.value = v
        kb.keyframe_insert('value', frame=f)

    def talk(self, f0, f1, rate=4, seed=0):
        import random
        rng = random.Random(seed + 7)
        kb = self.ch.face['lips'].data.shape_keys.key_blocks['open']
        kb.value = 0.0
        kb.keyframe_insert('value', frame=f0)
        f = f0 + rate
        while f < f1:
            kb.value = rng.choice((0.25, 0.6, 0.9, 0.4, 0.1))
            kb.keyframe_insert('value', frame=f)
            f += rate
        kb.value = 0.0
        kb.keyframe_insert('value', frame=f1)

    def brows(self, f, up=0.0):
        for side in 'LR':
            b = self.ch.face[f'brow_{side}']
            if '_rest' not in b:
                b['_rest'] = tuple(b.location)
            r = b['_rest']
            b.location = (r[0], r[1], r[2] + up * 0.006 * self.s)
            b.keyframe_insert('location', frame=f)


# -------------------------------------------------------------------- props
def bake_follow(obj, puppet, bone, f0, f1, offset=Matrix(), step=STEP):
    """Keyframe obj's world transform to follow a bone (hand) for [f0, f1]."""
    sc = bpy.context.scene
    if obj.parent is not None:
        mw = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = mw
    obj.rotation_mode = 'QUATERNION'
    for f in range(f0, f1 + 1, step):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ae = puppet.arm.evaluated_get(dg)
        M = ae.matrix_world @ ae.pose.bones[bone].matrix @ offset
        loc, rot, _ = M.decompose()
        obj.location = loc
        obj.rotation_quaternion = rot
        obj.keyframe_insert('location', frame=f)
        obj.keyframe_insert('rotation_quaternion', frame=f)


def key_obj(obj, f, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert('location', frame=f)
    if rot is not None:
        obj.rotation_mode = 'XYZ'
        obj.rotation_euler = [math.radians(a) for a in rot]
        obj.keyframe_insert('rotation_euler', frame=f)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert('scale', frame=f)


def key_static(obj, f):
    obj.rotation_mode = 'QUATERNION'
    mw = obj.matrix_world.copy()
    loc, rot, _ = mw.decompose()
    obj.location = loc
    obj.rotation_quaternion = rot
    obj.keyframe_insert('location', frame=f)
    obj.keyframe_insert('rotation_quaternion', frame=f)


def stepped(action_owner):
    """Make every fcurve hold between keys (pure stop-motion stepping)."""
    ad = action_owner.animation_data
    if not ad or not ad.action:
        return
    for fc in ad.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'


# -------------------------------------------------------------------- camera
def camera(name, lens=32, fstop=2.8, sensor=36.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = sensor
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cd.clip_start = 0.05
    cd.clip_end = 200
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cam_key(cam, f, loc, target, lens=None, focus=None, roll=0.0):
    """Key camera position + aim (look-at target) + focus distance."""
    loc = Vector(loc)
    target = Vector(target)
    d = target - loc
    q = d.to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_mode = 'QUATERNION'
    cam.location = loc
    cam.rotation_quaternion = q
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)
    if lens is not None:
        cam.data.lens = lens
        cam.data.keyframe_insert('lens', frame=f)
    cam.data.dof.focus_distance = focus if focus is not None else d.length
    cam.data.dof.keyframe_insert('focus_distance', frame=f)


def bone_world(puppet, bone, f, tail=False):
    sc = bpy.context.scene
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ae = puppet.arm.evaluated_get(dg)
    pb = ae.pose.bones[bone]
    M = ae.matrix_world @ pb.matrix
    if tail:
        return M @ Vector((0, pb.length, 0))
    return M.to_translation()


def head_pos(puppet, f, fwd=0.0):
    """Approx. eye-level point on the face at frame f (world)."""
    sc = bpy.context.scene
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ae = puppet.arm.evaluated_get(dg)
    M = ae.matrix_world @ ae.pose.bones['head'].matrix
    # head bone points up; local -Z of an up-bone is world +Y at rest => front is local +Z
    return M @ Vector((0, 0.14 * puppet.s, fwd))


def grab(obj, puppet, bone, f_grab, f_release, step=STEP, offset=None):
    """Hand picks up obj at f_grab (no pop: offset measured at that frame),
    carries it until f_release, where it is left in place."""
    sc = bpy.context.scene
    sc.frame_set(f_grab)
    dg = bpy.context.evaluated_depsgraph_get()
    ae = puppet.arm.evaluated_get(dg)
    H = ae.matrix_world @ ae.pose.bones[bone].matrix
    if obj.animation_data and obj.animation_data.action:
        ow = obj.evaluated_get(dg).matrix_world.copy()
    else:
        ow = obj.matrix_world.copy()
    if obj.parent is not None:
        obj.parent = None
        obj.matrix_world = ow
    off = H.inverted() @ ow if offset is None else offset
    obj.rotation_mode = 'QUATERNION'
    # hold still until grabbed
    loc, rot, _ = ow.decompose()
    if not (obj.animation_data and obj.animation_data.action):
        for f in (1, f_grab - step):
            obj.location = loc; obj.rotation_quaternion = rot
            obj.keyframe_insert('location', frame=f)
            obj.keyframe_insert('rotation_quaternion', frame=f)
    bake_follow(obj, puppet, bone, f_grab, f_release, off, step)
