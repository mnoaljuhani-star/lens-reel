"""Build the whole film scene headless:

    blender -b -P blender/build.py -- [--save out/hospital.blend]

Characters, sets, props, choreography, cameras (timeline markers) and
render settings are all generated from code.
"""
import os
import sys
import math
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib, characters, props, sets, anim, shots, render_setup  # noqa: E402

FRAME_END = 1896


def build(quality='preview', res=(720, 1280)):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    characters.TEX = os.path.join(HERE, 'tex')
    C = characters.build_all()
    S = sets.build_all(os.path.join(HERE, 'plates', 'exterior.jpg'))
    lib.set_collection(lib.collection('Props_Anim'))
    wc, wp = props.wheelchair('wheelchair')
    S['wheelchair'], S['wheelchair_parts'] = wc, wp
    rep, _ = props.folder('report', '#e6c9a4')
    rep.location = (0.6, 17.2, 1.0)
    S['report'] = rep
    lib.set_collection(None)
    print(f'[build] geometry {time.time() - t0:.1f}s, {len(bpy.data.objects)} objects', flush=True)

    sc.frame_start, sc.frame_end = 1, FRAME_END
    P = shots.build(C, S)
    print(f'[build] choreography {time.time() - t0:.1f}s', flush=True)

    # ---- hand-held props (need the final poses)
    from mathutils import Matrix
    hs_off = Matrix.Translation((-0.03, 0.06, 0.0)) @ Matrix.Rotation(math.radians(90), 4, 'Z')
    anim.grab(S['handset'], P['mona'], 'hand_L', 321, 403, offset=hs_off)
    anim.grab(S['file'], P['mona'], 'hand_R', 435, 457)
    anim.grab(S['file'], P['sara'], 'hand_R', 457, FRAME_END)
    hf = S['_handoff']
    # the report starts in Omar's left hand
    rep = S['report']
    anim.grab(rep, P['omar'], 'hand_L', 793, hf + 6)
    anim.grab(rep, P['layla'], 'hand_L', hf + 6, 1104)
    shots.finish_cameras(S)
    print(f'[build] props + tracking cameras {time.time() - t0:.1f}s', flush=True)

    # ---- render settings + light budget (CPU EEVEE)
    render_setup.setup(sc, quality, res)
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT':
            n = ob.name
            ld = ob.data
            if n.startswith(('sconce', 'lobby_fill', 'corr_fill', 'exam_fill2')):
                ld.use_shadow = False
            if ld.type == 'POINT':
                ld.use_shadow = False
            if ld.type == 'AREA':
                ld.shadow_soft_size = 0.4 if hasattr(ld, 'shadow_soft_size') else 0
    sc.frame_set(1)
    print(f'[build] done {time.time() - t0:.1f}s', flush=True)
    return C, S, P


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    build()
    if '--save' in argv:
        path = argv[argv.index('--save') + 1]
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True)
        print('[build] saved', path)
