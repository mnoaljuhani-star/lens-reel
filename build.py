"""A Beautiful Day at the New Hospital — MAGRABI Health character library.

Run with Blender in background mode:

    blender --background --python build.py -- [options]

Options (after the --):
    --chars id1,id2       characters to build (default: all six)
    --check TAG           render check images to checks/<id>/TAG_<view>.png
    --views v1,v2         views for --check (front, front_three_quarter, left_profile,
                          right_profile, back, rear_three_quarter, face_closeup, portrait)
    --res WxH             render resolution (default 540x960)
    --pose NAME           stand | pockets | rest
    --save                save characters/<id>.blend per character
    --library             save hospital_character_library.blend with everything
    --renders             final renders: 6 angles + face close-up per character
    --portraits           2160x3840 portraits per character
    --turntable N         N-frame turntable PNG sequence per character
    --actions             build the 18-action movement library on every rig
    --tests               walking / sitting / deformation / expression test renders
    --interaction         build + render the 10 s reception interaction test
    --quality preview|final
"""
import os
import sys
import time
import json

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
for m in [k for k in list(sys.modules) if k == 'scripts' or k.startswith('scripts.')]:
    del sys.modules[m]

import bpy  # noqa: E402

from scripts import specs, character, studio, poses  # noqa: E402

T0 = time.time()
LOG = []


def log(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    LOG.append('%7.1fs  %s' % (time.time() - T0, s))


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    o = dict(chars=[s['id'] for s in specs.SPECS], check=None, views=None, res=(540, 960), pose='stand',
             save=False, library=False, renders=False, portraits=False, turntable=0, actions=False,
             tests=False, interaction=False, quality='preview')
    i = 0
    while i < len(a):
        k = a[i]
        if k == '--chars':
            o['chars'] = a[i + 1].split(','); i += 1
        elif k == '--check':
            o['check'] = a[i + 1]; i += 1
        elif k == '--views':
            o['views'] = a[i + 1].split(','); i += 1
        elif k == '--res':
            w, h = a[i + 1].split('x'); o['res'] = (int(w), int(h)); i += 1
        elif k == '--pose':
            o['pose'] = a[i + 1]; i += 1
        elif k == '--turntable':
            o['turntable'] = int(a[i + 1]); i += 1
        elif k == '--quality':
            o['quality'] = a[i + 1]; i += 1
        elif k == '--iframes':
            o['iframes'] = [int(x) for x in a[i + 1].split(',')]; i += 1
        elif k.startswith('--'):
            o[k[2:]] = True
        i += 1
    return o


def render_to(path, cam):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    log('render', os.path.relpath(path, ROOT), '%.1fs' % (time.time() - t))


def isolate(infos, keep):
    """Show only one character (others hidden for per-character renders)."""
    for inf in infos:
        hide = inf is not keep
        inf['collection'].hide_render = hide
        inf['collection'].hide_viewport = hide


def main():
    o = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 24
    studio.setup_render(o['quality'], o['res'])
    studio.build_studio()
    lib = bpy.data.collections.new('Characters')
    sc.collection.children.link(lib)
    infos = []
    for cid in o['chars']:
        sp = specs.get(cid)
        info = character.build_character(sp, lib, log=log)
        infos.append(info)
        if o['pose'] == 'stand':
            poses.stand(info['arm'], info['J'])
        elif o['pose'] == 'pockets':
            poses.stand(info['arm'], info['J'], arms='pockets')
    if o['actions'] or o['interaction'] or o['tests']:
        from scripts import actions
        for info in infos:
            n = actions.build_library(info, log=log)
    if o['check']:
        for info in infos:
            isolate(infos, info)
            cams = studio.character_cameras(info)
            d = os.path.join(ROOT, 'checks', info['spec']['id'])
            os.makedirs(d, exist_ok=True)
            for v in (o['views'] or ['front', 'left_profile', 'face_closeup']):
                render_to(os.path.join(d, '%s_%s.png' % (o['check'], v)), cams[v])
    if o['tests']:
        from scripts import tests
        tests.run(infos, o, render_to, isolate, log)
    if o['renders'] or o['portraits'] or o['turntable']:
        from scripts import deliver
        deliver.run(infos, o, render_to, isolate, log)
    # un-isolate: every character visible again (isolate() inside a loop would
    # leave only the last one visible)
    for info in infos:
        info['collection'].hide_render = False
        info['collection'].hide_viewport = False
    if o['save']:
        from scripts import deliver
        deliver.save_characters(infos, log)
    if o['interaction']:
        from scripts import interaction
        interaction.run(infos, o, log)
    if o['library']:
        from scripts import deliver
        deliver.save_library(infos, log)
    stats = []
    for info in infos:
        stats.append(dict(id=info['spec']['id'], build_seconds=round(info['seconds'], 1)))
    os.makedirs(os.path.join(ROOT, 'checks'), exist_ok=True)
    with open(os.path.join(ROOT, 'checks', 'last_build_log.txt'), 'w') as f:
        f.write('\n'.join(LOG) + '\n')
    log('total %.1fs' % (time.time() - T0))


main()
