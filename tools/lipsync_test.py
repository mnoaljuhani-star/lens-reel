"""Lip-sync smoke test: build the female doctor, drive her mouth from a WAV,
report the keys written and the mouth opening at a loud and a quiet frame.
  blender -b --python tools/lipsync_test.py -- path/to.wav"""
import os
import sys
import bpy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scripts import specs, character, actions  # noqa: E402
wav = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
info = character.build_character(specs.get('doctor_female'), bpy.context.scene.collection, log=print)
act = actions.lipsync_from_wav(info['arm'], wav)
nkeys = sum(len(fc.keyframe_points) for fc in act.fcurves)
kb = info['head'].data.shape_keys.key_blocks
res = []
for f in range(1, 48, 2):
    bpy.context.scene.frame_set(f)
    res.append((f, round(kb['mouth_open'].value, 2), max(((k.name, round(k.value, 2)) for k in kb if k.name.startswith('vis_')), key=lambda x: x[1])))
print('LIPSYNC fcurves=%d keys=%d' % (len(act.fcurves), nkeys))
for r in res:
    print('LIPSYNC frame %d mouth_open %.2f top viseme %s' % (r[0], r[1], r[2]))
