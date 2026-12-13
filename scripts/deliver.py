"""Deliverables: angle renders, face close-ups, 2160x3840 portraits,
turntables (PNG frames -> MP4 with ffmpeg), per-character .blend files
and the master library."""
import os
import math
import shutil
import subprocess
import time
import bpy
from mathutils import Vector

from . import studio
from . import poses

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANGLES = ['front', 'front_three_quarter', 'left_profile', 'right_profile', 'back', 'rear_three_quarter',
          'face_closeup', 'full_body_portrait']


def _res(w, h, samples=None):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    if samples:
        sc.eevee.taa_render_samples = samples


def run(infos, o, render_to, isolate, log):
    sc = bpy.context.scene
    keep = (sc.render.resolution_x, sc.render.resolution_y, sc.eevee.taa_render_samples)
    for info in infos:
        sid = info['spec']['id']
        isolate(infos, info)
        cams = studio.character_cameras(info)
        d = os.path.join(ROOT, 'renders', sid)
        os.makedirs(d, exist_ok=True)
        if o.get('renders'):
            _res(1080, 1920, 48)
            for v in ANGLES:
                if v in cams and not (v == 'full_body_portrait' and o.get('portraits')):
                    render_to(os.path.join(d, '%s_%s.png' % (sid, v)), cams[v])
        if o.get('portraits'):
            _res(2160, 3840, 24)
            render_to(os.path.join(d, '%s_portrait_2160x3840.png' % sid), cams['portrait'])
        if o.get('turntable'):
            turntable(info, cams['front'], d, render_to, log)
    _res(*keep[:2], keep[2])


def turntable(info, cam, d, render_to, log, steps=36):
    """Character spins on its spot (armature object rotated), camera fixed.
    Rendered on twos: 36 positions x 2 frames = 72 frames, 3 s at 24 fps."""
    sid = info['spec']['id']
    arm = info['arm']
    tmp = os.path.join(d, '_turntable_frames')
    os.makedirs(tmp, exist_ok=True)
    _res(540, 960, 16)
    r0 = arm.rotation_euler.z
    for i in range(steps):
        arm.rotation_euler.z = r0 + 2 * math.pi * i / steps
        bpy.context.view_layer.update()
        render_to(os.path.join(tmp, 'f%03d.png' % i), cam)
    arm.rotation_euler.z = r0
    out = os.path.join(d, '%s_turntable.mp4' % sid)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-i', os.path.join(tmp, 'f%03d.png'),
           '-vf', 'scale=1080:1920:flags=lanczos,fps=24', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
           '-crf', '18', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp)
    log('[%s] turntable %s' % (sid, os.path.relpath(out, ROOT)))


def _clean_scene_for_save(info=None):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 96
    sc.frame_set(1)


def save_characters(infos, log):
    """One file per character: requires a run that built a single character
    (build.py --chars <id> --actions --save)."""
    os.makedirs(os.path.join(ROOT, 'characters'), exist_ok=True)
    if len(infos) != 1:
        log('save: build one character per run to write characters/<id>.blend')
        return
    info = infos[0]
    arm = info['arm']
    idle = bpy.data.actions.get('%s__idle_breathing' % info['spec']['id'])
    if idle:
        arm.animation_data_create()
        arm.animation_data.action = idle
    _clean_scene_for_save(info)
    path = os.path.join(ROOT, 'characters', '%s.blend' % info['spec']['id'])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, check_existing=False)
    log('saved', os.path.relpath(path, ROOT), '%.1f MB' % (os.path.getsize(path) / 1e6))


def lineup(infos, gap=0.95):
    n = len(infos)
    for i, info in enumerate(infos):
        info['arm'].location.x = (i - (n - 1) / 2) * gap
    bpy.context.view_layer.update()


def save_library(infos, log):
    lineup(infos)
    sc = bpy.context.scene
    # a wide camera framing the whole cast
    cam_d = bpy.data.cameras.new('cam_library_lineup')
    cam_d.lens = 35
    cam = bpy.data.objects.new('cam_library_lineup', cam_d)
    sc.collection.objects.link(cam)
    studio.place(cam, Vector((0, 0, 0.85)), 0, 6.8, 0.95, 35, dof=False)
    sc.camera = cam
    for info in infos:
        idle = bpy.data.actions.get('%s__idle_breathing' % info['spec']['id'])
        if idle:
            info['arm'].animation_data_create()
            info['arm'].animation_data.action = idle
    _clean_scene_for_save()
    path = os.path.join(ROOT, 'hospital_character_library.blend')
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, check_existing=False)
    log('saved', os.path.relpath(path, ROOT), '%.1f MB' % (os.path.getsize(path) / 1e6))
