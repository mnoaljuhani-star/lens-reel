"""
animate.py - "getting ready to launch" sequence for the supercar built by build.py.

Run from the supercar folder:
  blender --background --python build.py --python video/animate.py -- --render          (all frames)
  blender --background --python build.py --python video/animate.py -- --test 1 60 150   (a few frames)

Timeline (30 fps, 180 frames = 6 s):
  1-30    dark studio; lights snap on one after another
  34-44   DRLs flicker on, headlight beams hit the floor
  46-75   engine starts, idles (body trembles)
  76-110  two throttle blips: body rocks with torque, front wheels straighten
  112-126 launch revs held, rear squats
  126-180 launch: car rockets out of frame, wheels spin, camera pans after it
"""
import bpy, math, os, sys, json, random
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
S = bpy.context.scene
FPS, F_END = 30, 180
F_LAUNCH = 126
REAR_AXLE, WHEEL_R = -1.30, 0.345
S.render.fps = FPS
S.frame_start, S.frame_end = 1, F_END
random.seed(7)

def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def keyed(keys):
    """Piecewise eased interpolation through (frame, value) keys."""
    def f(fr):
        if fr <= keys[0][0]: return keys[0][1]
        for (f0, v0), (f1, v1) in zip(keys[:-1], keys[1:]):
            if f0 <= fr <= f1: return v0 + (v1 - v0) * ease((fr - f0) / (f1 - f0))
        return keys[-1][1]
    return f

# engine speed over time (also drives the sound track)
RPM = keyed([(1, 0), (51, 0), (54, 2600), (70, 950), (77, 950), (83, 6600), (95, 1100), (100, 1100),
             (106, 7200), (112, 3800), (118, 4600), (126, 4600), (150, 7800), (151, 5600), (180, 7600)])
def rpm(fr):
    if 46 <= fr < 52: return 250.0          # starter cranking
    return RPM(fr)

# ----------------------------------------------------------------------------- rig
car_objs = [o for o in bpy.data.collections["Car"].objects] + [o for o in bpy.data.collections["Cutters"].objects]
root = bpy.data.objects.new("Car_Root", None); bpy.data.collections["Car"].objects.link(root)
pivot = bpy.data.objects.new("Body_Pivot", None); bpy.data.collections["Car"].objects.link(pivot)
PIV = Vector((REAR_AXLE, 0.0, 0.35))           # body pitches around the rear axle
pivot.parent = root; pivot.location = PIV
wheels = [bpy.data.objects[n] for n in ("Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR")]
inv = Matrix.Translation(-PIV)
for o in car_objs:
    if o.parent is not None: continue
    if o in wheels:
        o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
    else:
        o.parent = pivot; o.matrix_parent_inverse = inv

# headlight beams (spot lights that ride with the car)
beams = []
for side in (1, -1):
    ld = bpy.data.lights.new("Headlight_Beam_" + ("L" if side > 0 else "R"), "SPOT")
    ld.spot_size = math.radians(55); ld.spot_blend = 0.6; ld.color = (1.0, 0.96, 0.9)
    ld.shadow_soft_size = 0.05
    lo = bpy.data.objects.new(ld.name, ld); bpy.data.collections["Car"].objects.link(lo)
    lo.parent = pivot; lo.matrix_parent_inverse = inv
    lo.location = (2.15, side * 0.62, 0.56)
    lo.rotation_euler = (Vector((6.0, side * 0.9, 0.0)) - Vector((2.15, side * 0.62, 0.56))).to_track_quat("-Z", "Y").to_euler()
    beams.append(ld)

# ----------------------------------------------------------------------------- keyframes
def constant_interp(id_data):
    ad = id_data.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"

# studio lights snap on in sequence
snap = {"Rim_Light": 8, "Kicker_Light": 14, "Fill_Light": 20, "Key_Light": 28}
for name, fr in snap.items():
    ld = bpy.data.objects[name].data; full = ld.energy
    ld.energy = 0.0; ld.keyframe_insert("energy", frame=1)
    ld.energy = full * 1.25; ld.keyframe_insert("energy", frame=fr)       # slight over-flash
    ld.energy = full; ld.keyframe_insert("energy", frame=fr + 2)
    constant_interp(ld)
sb = bpy.data.materials["Softbox_Emit"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
full = sb.default_value
for fr, v in ((1, 0.0), (28, full)):
    sb.default_value = v; sb.keyframe_insert("default_value", frame=fr)
constant_interp(bpy.data.materials["Softbox_Emit"].node_tree)

# DRL flicker, then steady; taillights glow up with the engine
drl = bpy.data.materials["Light_LED_White"].node_tree
drl_in = drl.nodes["Principled BSDF"].inputs["Emission Strength"]
for fr, v in ((1, 0), (34, 25), (36, 0), (38, 25), (40, 3), (42, 25), (44, 30)):
    drl_in.default_value = v; drl_in.keyframe_insert("default_value", frame=fr)
constant_interp(drl)
for ld in beams:
    for fr, v in ((1, 0), (42, 0), (44, 220)):
        ld.energy = v; ld.keyframe_insert("energy", frame=fr)
    constant_interp(ld)
tl = bpy.data.materials["Light_LED_Red"].node_tree
tl_in = tl.nodes["Principled BSDF"].inputs["Emission Strength"]
for fr, v in ((1, 0), (44, 0), (46, 18)):
    tl_in.default_value = v; tl_in.keyframe_insert("default_value", frame=fr)
constant_interp(tl)

# body: idle tremble, torque roll on blips, squat on launch; car travel; wheel spin; steering
def car_x(fr):
    if fr <= F_LAUNCH: return 0.0
    t = (fr - F_LAUNCH) / FPS
    return 0.5 * 13.0 * t * t

prev = 0.0
spin_extra = 0.0
for fr in range(1, F_END + 1):
    r = rpm(fr)
    d_rpm = r - prev; prev = r
    amp = 0.0 if r <= 0 else (0.0010 + r * 5.5e-7)
    if 46 <= fr < 52: amp = 0.003                          # cranking shudder
    shake_z = random.uniform(-1, 1) * amp
    roll = max(-1, min(1, d_rpm / 1500.0)) * math.radians(0.9) + random.uniform(-1, 1) * amp * 0.25
    pitch = 0.0
    if 112 <= fr < F_LAUNCH: pitch = -math.radians(0.6) * ease((fr - 112) / 6)
    if fr >= F_LAUNCH:
        k = (fr - F_LAUNCH)
        pitch = -math.radians(0.6 + 2.0 * ease(k / 5) - 1.0 * ease((k - 8) / 20))
    pivot.location = (PIV.x, PIV.y, PIV.z + shake_z)
    pivot.rotation_euler = (roll, pitch, 0.0)
    pivot.keyframe_insert("location", frame=fr); pivot.keyframe_insert("rotation_euler", frame=fr)

    x = car_x(fr)
    root.location = (x, 0, 0); root.keyframe_insert("location", frame=fr)
    if fr >= F_LAUNCH: spin_extra += 0.35 * max(0.0, 1 - (fr - F_LAUNCH) / 25)    # rear wheelspin
    steer = math.radians(12) * (1 - ease((fr - 88) / 22))
    for w in wheels:
        front = w.name in ("Wheel_FL", "Wheel_FR")
        spin = x / WHEEL_R + (0 if front else spin_extra)
        w.rotation_euler = (0.0, spin, steer if front else 0.0)
        w.keyframe_insert("rotation_euler", frame=fr)

# ----------------------------------------------------------------------------- camera
cam = S.camera
tgt = bpy.data.objects.new("Camera_Target", None); bpy.data.collections["Studio"].objects.link(tgt)
cam.constraints.clear()
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
cam.data.lens = 40
shots = [  # frame, camera location, target location, lens
    (1,   (8.2, -6.4, 1.35), (0.0, 0.0, 0.55), 40),
    (118, (5.3, -3.9, 0.60), (0.55, 0.0, 0.50), 40),
    (119, (2.4, -6.3, 0.48), (0.30, 0.0, 0.55), 30),   # cut: low side angle for the launch
    (128, (2.4, -6.3, 0.48), (0.30, 0.0, 0.55), 30),
    (180, (2.6, -6.0, 0.48), (7.50, 0.0, 0.50), 30),
]
VERTICAL = "--vertical" in ARGS     # 9:16 Reels version: more frontal framing, launch straight past the camera
if VERTICAL:
    shots = [
        (1,   (7.6, -3.7, 1.70), (0.0, 0.0, 0.80), 40),
        (118, (5.4, -2.7, 0.95), (0.3, 0.0, 0.66), 34),
        (119, (9.0, -2.3, 0.42), (0.0, 0.0, 0.70), 34),   # cut: low in front, the car charges the camera
        (128, (9.0, -2.3, 0.42), (0.0, 0.0, 0.70), 34),
        (150, (9.0, -2.3, 0.42), (4.6, 0.0, 0.65), 30),
        (157, (9.0, -2.3, 0.42), (7.2, 0.0, 0.60), 28),
        (180, (9.0, -2.3, 0.42), (7.4, 0.0, 0.60), 28),
    ]
for fr, cl, tl_, lens in shots:
    cam.location = cl; tgt.location = tl_; cam.data.lens = lens
    for ob, path in ((cam, "location"), (tgt, "location")):
        ob.keyframe_insert(path, frame=fr)
    cam.data.keyframe_insert("lens", frame=fr)
for ob in (cam, tgt, cam.data):
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if kp.co[0] == 118 else "BEZIER"

# ----------------------------------------------------------------------------- render setup
ee = S.eevee
ee.use_motion_blur = True
ee.motion_blur_shutter = 0.5
ee.taa_render_samples = 16
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = (1080, 1920, 100) if VERTICAL else (1280, 720, 100)
FRAMES = "frames_reels" if VERTICAL else "frames"
if "--half" in ARGS: S.render.resolution_percentage = 50
S.render.image_settings.file_format = "PNG"

# timeline for the sound track
os.makedirs(os.path.join(HERE, FRAMES), exist_ok=True)
json.dump({"fps": FPS, "frames": F_END, "launch": F_LAUNCH, "rpm": [rpm(f) for f in range(1, F_END + 1)],
           "clicks": sorted(snap.values()) + [34, 38, 42]},
          open(os.path.join(HERE, "timeline.json"), "w"))

S.frame_set(60)   # bake reflections with every light on
try:
    bpy.ops.scene.light_cache_bake()
except Exception as e:
    print("bake failed", e)

if VERTICAL:   # the tall frame sees the softboxes; their reflections stay in the baked cache
    for o in bpy.data.objects:
        if o.name.startswith("Softbox"): o.hide_render = True
SUPERCAR = os.path.dirname(HERE)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SUPERCAR, "launch_reels.blend" if VERTICAL else "launch.blend"))

if "--test" in ARGS:
    for fr in [int(a) for a in ARGS[ARGS.index("--test") + 1:] if a.isdigit()]:
        S.frame_set(fr)
        S.render.filepath = os.path.join(HERE, ("test_v_%03d.png" if VERTICAL else "test_%03d.png") % fr)
        bpy.ops.render.render(write_still=True)
if "--render" in ARGS:
    nxt = ARGS[ARGS.index("--render") + 1:ARGS.index("--render") + 2]
    start = int(nxt[0]) if nxt and nxt[0].isdigit() else 1
    for fr in range(start, F_END + 1):
        S.frame_set(fr)
        S.render.filepath = os.path.join(HERE, FRAMES, "f_%04d.png" % fr)
        bpy.ops.render.render(write_still=True)
        print("FRAME", fr, flush=True)
