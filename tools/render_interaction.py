"""Render a chunk of the saved interaction scene in its own Blender process
(EEVEE on llvmpipe grows memory across renders; fresh processes keep it bounded).

  blender -b animations/hospital_interaction_test.blend --python tools/render_interaction.py -- FIRST LAST
  blender -b animations/hospital_interaction_test.blend --python tools/render_interaction.py -- encode
"""
import os
import sys
import bpy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scripts import interaction  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
log = lambda *a: print(*a, flush=True)
if argv[0] == 'encode':
    interaction.encode(log)
else:
    a, b = int(argv[0]), int(argv[1])
    sc = bpy.context.scene
    ee = sc.eevee
    ee.use_ssr = False
    ee.shadow_cube_size = '512'
    ee.shadow_cascade_size = '2048'
    o = dict(resume=True, ires=(432, 768), isamples=int(os.environ.get('ISAMPLES', '16')))
    frames = [f for f in range(1, interaction.FRAMES + 1, 2) if a <= f <= b]
    interaction.render_frames(o, log, frames=frames)
