"""Studio: warm-grey cyclorama, key/fill/rim lights, eight reference cameras."""
import math
import bpy
import bmesh
from mathutils import Vector

from .core import collection, obj_from_bm, hexcol
from . import materials as MT

VIEWS = {
    'front': (0, 1.0, 0.0),
    'front_three_quarter': (35, 1.0, 0.0),
    'left_profile': (90, 1.0, 0.0),
    'right_profile': (-90, 1.0, 0.0),
    'back': (180, 1.0, 0.0),
    'rear_three_quarter': (145, 1.0, 0.0),
}


def setup_render(quality='preview', res=(1080, 1920)):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    ee = sc.eevee
    ee.taa_render_samples = 32 if quality == 'preview' else 96
    ee.use_gtao = True
    ee.gtao_distance = 0.25
    ee.use_soft_shadows = True
    ee.shadow_cube_size = '1024' if quality == 'preview' else '2048'
    ee.shadow_cascade_size = '2048' if quality == 'preview' else '4096'
    ee.use_ssr = True
    ee.use_bloom = False
    ee.sss_samples = 7
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = 0.0
    sc.render.film_transparent = False


def build_studio(height=1.8):
    c = collection('Studio')
    # cyclorama: floor sweeping up into the back wall
    bm = bmesh.new()
    prof = []
    R = 1.5
    for i in range(25):
        a = math.pi / 2 * i / 24
        prof.append((-math.sin(a) * 0 + 0, 2.5 - R + math.sin(a) * R, R - math.cos(a) * R))
    rows = []
    for x in (-6, 6):
        pass
    pts = [(0, y, 0) for y in (-6, -3, 0, 1.0)] + [(0, 1.0 + math.sin(math.pi / 2 * i / 12) * R,
                                                    R - math.cos(math.pi / 2 * i / 12) * R) for i in range(1, 13)] + \
          [(0, 1.0 + R, 6.0)]
    V = [[bm.verts.new((x, p[1], p[2])) for p in pts] for x in (-7, 7)]
    for i in range(len(pts) - 1):
        bm.faces.new((V[0][i], V[1][i], V[1][i + 1], V[0][i + 1]))
    mat = MT.principled('studio_backdrop', '#b9b2aa', rough=0.85)
    cyc = obj_from_bm(bm, 'studio_cyclorama', c, [mat])
    cyc.location = (0, 1.2, 0)
    w = bpy.data.worlds.get('studio_world') or bpy.data.worlds.new('studio_world')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = hexcol('#c9c2ba')
    bg.inputs[1].default_value = 0.35
    lights = []
    for name, loc, energy, size, col in (('key', (-2.2, -3.0, height * 1.55), 900, 1.6, '#fff3e6'),
                                         ('fill', (2.8, -2.4, height * 0.9), 260, 2.5, '#eef3ff'),
                                         ('rim', (1.2, 2.6, height * 1.6), 650, 1.2, '#ffffff'),
                                         ('rim2', (-1.6, 2.4, height * 1.3), 300, 1.0, '#fff8ee')):
        L = bpy.data.lights.new('studio_' + name, 'AREA')
        L.energy = energy
        L.size = size
        L.color = hexcol(col)[:3]
        L.shadow_soft_size = size
        o = bpy.data.objects.new('studio_' + name, L)
        c.objects.link(o)
        o.location = loc
        d = Vector((0, 0, height * 0.6)) - o.location
        o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        lights.append(o)
    return c


def camera(name, coll=None):
    cd = bpy.data.cameras.new(name)
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    ob = bpy.data.objects.new(name, cd)
    (coll or collection('Studio')).objects.link(ob)
    return ob


def place(cam, target, yaw_deg, dist, height, lens, dof=None, fstop=4.0):
    a = math.radians(yaw_deg)
    # yaw 0 = in front of the character (character faces -Y)
    cam.location = Vector((target.x + math.sin(a) * dist, target.y - math.cos(a) * dist, height))
    d = target - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    if dof:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = d.length
        cam.data.dof.aperture_fstop = fstop
    else:
        cam.data.dof.use_dof = False


def character_cameras(info, coll=None):
    """Create the 8 studio cameras for one character; returns {view: cam}."""
    H = info['spec']['H']
    sid = info['spec']['id']
    cams = {}
    tgt = Vector((0, 0, H * 0.5))
    for view, (yaw, _, _) in VIEWS.items():
        c = camera('%s_cam_%s' % (sid, view), coll)
        place(c, tgt, yaw, H * 2.35, H * 0.55, 50, dof=False)
        cams[view] = c
    face_c = info['M'] @ (__import__('mathutils').Vector((0, -0.3, 0.45)) * info['s'])
    c = camera('%s_cam_face_closeup' % sid, coll)
    place(c, face_c, 18, H * 1.0, face_c.z + 0.01, 105, dof=True, fstop=5.6)
    cams['face_closeup'] = c
    c = camera('%s_cam_portrait' % sid, coll)
    place(c, Vector((0, 0, H * 0.52)), 22, H * 2.7, H * 0.62, 58, dof=True, fstop=8.0)
    cams['portrait'] = c
    cams['full_body_portrait'] = c
    return cams
