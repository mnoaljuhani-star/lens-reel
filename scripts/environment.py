"""Reception area for the interaction test: a bright modern clinic lobby in
the sky-blue / turquoise / navy / white palette. Deliberately plain: no
arches, no ornamental patterns, no chandeliers. Linear ceiling lights,
a navy reception counter with a white top, a turquoise accent wall,
waiting seats, planters and a clinic doorway on the right.

World layout (metres, Z up): the cast stands around the origin; the
counter is behind them (+Y); the clinic door is at x = +3.6, y = 2.4."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

from .core import collection, obj_from_bm, hexcol, sweep
from . import materials as MT

PAL = dict(sky='#8fd3ee', turq='#18b3b8', navy='#1d2b57', white='#f6f7f8', floor='#e9e6e1',
           wood='#c89d74', steel='#c9cdd2')

DOOR = Vector((3.6, 2.4, 0.0))


def box(bm, c, size, mat=0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res['verts']:
        v.co = Vector((c[0] + v.co.x * size[0], c[1] + v.co.y * size[1], c[2] + v.co.z * size[2]))
    for f in {f for v in res['verts'] for f in v.link_faces}:
        f.material_index = mat
    return res['verts']


def _obj(bm, name, coll, mats, bevel=0.01, segs=2):
    ob = obj_from_bm(bm, name, coll, mats, smooth_shade=False)
    if bevel:
        b = ob.modifiers.new('Bevel', 'BEVEL')
        b.width = bevel
        b.segments = segs
        b.limit_method = 'ANGLE'
    return ob


def terrazzo():
    nb, m = MT._new('reception_terrazzo')
    if nb is None:
        return m
    b = nb.bsdf()
    co = nb.coords('Object')
    vor = nb.node('ShaderNodeTexVoronoi', Vector=co, Scale=55.0)
    chip = nb.math('LESS_THAN', vor.outputs['Distance'], 0.16)
    tint = nb.mix(vor.outputs['Color'], hexcol('#c8d6dc'), hexcol('#9fb2ba'))
    col = nb.mix(chip, hexcol(PAL['floor']), tint)
    nb.set(b.inputs['Base Color'], col)
    b.inputs['Roughness'].default_value = 0.32
    b.inputs['Coat Weight'].default_value = 0.15
    m.diffuse_color = hexcol(PAL['floor'])
    return m


def build(coll_name='Environment_Reception'):
    c = collection(coll_name)
    m_floor = terrazzo()
    m_wall = MT.principled('rec_wall_white', PAL['white'], rough=0.8)
    m_turq = MT.principled('rec_turquoise', PAL['turq'], rough=0.55)
    m_sky = MT.principled('rec_sky', PAL['sky'], rough=0.6)
    m_navy = MT.principled('rec_navy', PAL['navy'], rough=0.45, coat=0.3)
    m_top = MT.principled('rec_counter_top', '#fbfbfa', rough=0.18, coat=0.5)
    m_steel = MT.brushed_metal('rec_steel', PAL['steel'])
    m_wood = MT.principled('rec_wood', PAL['wood'], rough=0.5)
    m_leaf = MT.principled('rec_leaf', '#3f8f5a', rough=0.55)
    m_light = MT.principled('rec_light_panel', '#ffffff', rough=0.3, emit='#fff7ec', emit_strength=6.0)
    m_glass = MT.principled('rec_glass', '#dff4fb', rough=0.05, alpha=0.25)
    m_text = MT.principled('rec_sign_text', PAL['navy'], rough=0.4)
    # ---- shell: floor, walls, ceiling
    bm = bmesh.new()
    box(bm, (0.5, 2.0, -0.05), (14, 12, 0.1), 0)
    _obj(bm, 'rec_floor', c, [m_floor], bevel=0)
    bm = bmesh.new()
    box(bm, (0.5, 5.6, 1.6), (14, 0.2, 3.2), 0)               # back wall
    box(bm, (-5.6, 2.0, 1.6), (0.2, 12, 3.2), 0)              # left wall
    box(bm, (5.0, 2.0, 1.6), (0.2, 12, 3.2), 0)               # right wall (doorway cut below)
    box(bm, (0.5, 2.0, 3.25), (14, 12, 0.1), 0)               # ceiling
    walls = _obj(bm, 'rec_walls', c, [m_wall], bevel=0)
    # turquoise accent panel + sky-blue wainscot band
    bm = bmesh.new()
    box(bm, (0.0, 5.48, 1.75), (4.6, 0.04, 2.3), 0)
    box(bm, (0.5, 5.47, 0.45), (13.6, 0.03, 0.9), 1)
    box(bm, (-5.47, 2.0, 0.45), (0.03, 11.6, 0.9), 1)
    _obj(bm, 'rec_accent_panels', c, [m_turq, m_sky], bevel=0.004)
    # ---- reception counter (navy front, white top, sky kick light)
    bm = bmesh.new()
    box(bm, (0.0, 4.25, 0.53), (3.6, 0.7, 1.06), 0)
    box(bm, (0.0, 4.2, 1.09), (3.8, 0.85, 0.05), 1)
    box(bm, (0.0, 3.88, 0.05), (3.5, 0.02, 0.06), 2)
    _obj(bm, 'rec_counter', c, [m_navy, m_top, m_light], bevel=0.012)
    # monitor and pen cup on the counter
    bm = bmesh.new()
    box(bm, (-0.9, 4.35, 1.32), (0.5, 0.03, 0.32), 0)
    box(bm, (-0.9, 4.4, 1.15), (0.05, 0.05, 0.1), 1)
    _obj(bm, 'rec_monitor', c, [MT.principled('rec_monitor', '#1b1e24', rough=0.3), m_steel], bevel=0.006)
    # sign above the counter
    bm = bmesh.new()
    box(bm, (0.0, 5.43, 2.55), (2.4, 0.06, 0.42), 0)
    _obj(bm, 'rec_sign_board', c, [MT.principled('rec_sign_board', PAL['white'], rough=0.3)], bevel=0.01)
    for txt, x, size in (('Reception', -0.55, 0.2), ('الاستقبال', 0.7, 0.2)):
        cu = bpy.data.curves.new('rec_sign_' + txt, 'FONT')
        cu.body = txt
        cu.size = size
        cu.align_x = 'CENTER'
        cu.extrude = 0.008
        o = bpy.data.objects.new('rec_sign_text_' + ('en' if txt == 'Reception' else 'ar'), cu)
        o.data.materials.append(m_text)
        c.objects.link(o)
        o.location = (x, 5.39, 2.48)
        o.rotation_euler = (math.pi / 2, 0, 0)
    # ---- linear ceiling lights (emissive strips + real area lights)
    bm = bmesh.new()
    for x in (-3.0, 0.0, 3.0):
        box(bm, (x, 2.0, 3.18), (0.12, 6.0, 0.03), 0)
    _obj(bm, 'rec_light_strips', c, [m_light], bevel=0)
    for i, x in enumerate((-3.0, 0.0, 3.0)):
        L = bpy.data.lights.new('rec_area_%d' % i, 'AREA')
        L.shape = 'RECTANGLE'
        L.size, L.size_y = 0.3, 6.0
        L.energy = 900
        L.color = hexcol('#fff4e8')[:3]
        o = bpy.data.objects.new('rec_area_%d' % i, L)
        c.objects.link(o)
        o.location = (x, 2.0, 3.1)
    sun = bpy.data.lights.new('rec_window_sun', 'SUN')
    sun.energy = 2.2
    sun.angle = math.radians(6)
    sun.color = hexcol('#fff1df')[:3]
    so = bpy.data.objects.new('rec_window_sun', sun)
    c.objects.link(so)
    so.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-35))
    # ---- clinic doorway on the right wall: frame, glass door, sign
    bm = bmesh.new()
    box(bm, (4.88, DOOR.y - 0.62, 1.1), (0.08, 0.08, 2.2), 0)
    box(bm, (4.88, DOOR.y + 0.62, 1.1), (0.08, 0.08, 2.2), 0)
    box(bm, (4.88, DOOR.y, 2.24), (0.08, 1.32, 0.08), 0)
    _obj(bm, 'rec_clinic_door_frame', c, [m_navy], bevel=0.008)
    bm = bmesh.new()
    box(bm, (4.86, DOOR.y + 0.1, 1.08), (0.03, 1.05, 2.12), 0)
    box(bm, (4.83, DOOR.y - 0.32, 1.05), (0.04, 0.03, 0.4), 1)
    _obj(bm, 'rec_clinic_door', c, [m_glass, m_steel], bevel=0.004)
    cu = bpy.data.curves.new('rec_clinic_sign', 'FONT')
    cu.body = 'Clinic 3'
    cu.size = 0.16
    cu.align_x = 'CENTER'
    cu.extrude = 0.006
    o = bpy.data.objects.new('rec_clinic_sign', cu)
    o.data.materials.append(m_turq)
    c.objects.link(o)
    o.location = (4.86, DOOR.y, 2.42)
    o.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    # hide the right wall where the doorway is (boolean-free: a dark recess panel behind the glass)
    bm = bmesh.new()
    box(bm, (4.93, DOOR.y, 1.1), (0.02, 1.2, 2.2), 0)
    _obj(bm, 'rec_clinic_corridor', c, [MT.principled('rec_corridor', '#dfe9ee', rough=0.7,
                                                       emit='#eaf6ff', emit_strength=0.6)], bevel=0)
    # ---- waiting seats (left) and planters
    for k in range(3):
        bm = bmesh.new()
        x = -4.6 + k * 0.62
        box(bm, (x, 3.6, 0.44), (0.54, 0.5, 0.08), 0)
        box(bm, (x, 3.84, 0.78), (0.54, 0.06, 0.6), 0)
        for sx in (-1, 1):
            box(bm, (x + sx * 0.22, 3.6, 0.2), (0.04, 0.44, 0.4), 1)
        _obj(bm, 'rec_seat_%d' % k, c, [m_sky, m_steel], bevel=0.02, segs=3)
    for x, y in ((-2.6, 5.0), (2.6, 5.0), (4.4, 4.6)):
        bm = bmesh.new()
        prof = [(0.0, 0.0), (0.2, 0.0), (0.24, 0.55), (0.0, 0.55)]
        from .core import lathe
        lathe(bm, [(r, z) for r, z in prof], segs=32, mat=0)
        for i in range(9):
            a = i / 9 * 2 * math.pi
            base = Vector((0, 0, 0.5))
            tip = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 1.15 + 0.2 * math.sin(3 * a)))
            sweep(bm, [base, base.lerp(tip, 0.5) + Vector((0, 0, 0.15)), tip],
                  lambda t: (0.006 + 0.07 * math.sin(math.pi * min(1, t * 1.1)), 0.004), segs=6, mat=1, cap=True)
        ob = obj_from_bm(bm, 'rec_planter', c, [m_navy, m_leaf])
        ob.location = (x, y, 0)
    return c
