"""Render, world and colour-management settings."""
import math
import bpy
from lib import hexcol


def setup(scene, quality='preview', res=(1080, 1920)):
    r = scene.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.fps = 24
    r.film_transparent = False
    e = scene.eevee
    e.taa_render_samples = 24 if quality == 'preview' else 64
    e.use_gtao = True
    e.gtao_distance = 0.6
    e.gtao_factor = 1.2
    e.use_bloom = True
    e.bloom_threshold = 1.2
    e.bloom_intensity = 0.03
    e.bloom_radius = 5.0
    e.use_ssr = True
    e.use_ssr_refraction = False
    e.ssr_quality = 0.5
    e.ssr_thickness = 0.2
    e.use_soft_shadows = True
    e.shadow_cube_size = '512' if quality == 'preview' else '2048'
    e.shadow_cascade_size = '1024' if quality == 'preview' else '2048'
    e.light_threshold = 0.05
    e.use_motion_blur = False  # stop-motion: crisp frames
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'Medium High Contrast'
    scene.view_settings.exposure = -0.25
    # world: soft, warm-white ambient bounce
    w = scene.world or bpy.data.worlds.new('World')
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = hexcol('#e9eef0')
    bg.inputs['Strength'].default_value = 0.45
    return scene
