"""Render the film shot by shot (on twos: odd frames only).

    blender -b -P blender/render.py -- --out out/frames [--res 720x1280]
            [--samples 16] [--frames 1,301,...] [--shots S2a,S3b] [--part 0/2]

Frames are written as out/frames/f_XXXX.png where XXXX = (frame+1)//2, so
they can be assembled at 12 images/s and doubled to 24 fps (stop motion
"on twos"). Existing frames are skipped, so a render can be resumed.
"""
import os
import sys
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402
import shots  # noqa: E402


def arg(name, default=None):
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if name in argv:
        return argv[argv.index(name) + 1]
    return default


def set_visible(cols):
    vl = bpy.context.view_layer
    sets_lc = vl.layer_collection.children.get('Sets')
    if sets_lc:
        for lc in sets_lc.children:
            lc.exclude = lc.name not in cols


def main():
    out = os.path.abspath(arg('--out', 'out/frames'))
    os.makedirs(out, exist_ok=True)
    w, h = (int(x) for x in arg('--res', '720x1280').split('x'))
    q = arg('--quality', 'preview')
    build.build(q, (w, h))
    sc = bpy.context.scene
    if arg('--samples'):
        sc.eevee.taa_render_samples = int(arg('--samples'))
    want_frames = [int(x) for x in arg('--frames').split(',')] if arg('--frames') else None
    want_shots = arg('--shots').split(',') if arg('--shots') else None
    part = arg('--part')
    k, n = (int(x) for x in part.split('/')) if part else (0, 1)
    jobs = []
    for name, f0, f1, cam, cols in shots.SHOTS:
        if want_shots and not any(name.startswith(s) for s in want_shots):
            continue
        for f in range(f0 if f0 % 2 else f0 + 1, f1 + 1, 2):
            if want_frames and f not in want_frames:
                continue
            jobs.append((f, name, cam, cols))
    jobs = jobs[k::n]
    t0 = time.time()
    done = 0
    for f, name, cam, cols in jobs:
        path = os.path.join(out, f'f_{(f + 1) // 2:04d}.png')
        if os.path.exists(path) and not want_frames:
            continue
        set_visible(cols)
        sc.camera = cam
        sc.frame_set(f)
        sc.render.filepath = path
        t = time.time()
        bpy.ops.render.render(write_still=True)
        done += 1
        print(f'[render] {name} frame {f} -> {os.path.basename(path)} {time.time() - t:.1f}s '
              f'({done}/{len(jobs)}, {time.time() - t0:.0f}s total)', flush=True)


if __name__ == '__main__':
    main()
