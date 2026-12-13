"""Save the reception environment on its own: environments/reception_magrabi.blend"""
import os
import sys
import bpy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scripts import environment  # noqa: E402
bpy.ops.wm.read_factory_settings(use_empty=True)
environment.build()
w = bpy.data.worlds.new('reception_world')
bpy.context.scene.world = w
os.makedirs(os.path.join(ROOT, 'environments'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'environments', 'reception_magrabi.blend'), compress=True)
print('ENV saved')
