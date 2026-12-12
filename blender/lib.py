"""Shared helpers: materials, bmesh primitives, object utilities.

Everything is built procedurally with bmesh (no bpy.ops) so the whole film
can be rebuilt headless with `blender -b -P build.py`.
"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler

# ---------------------------------------------------------------- palette
def hexcol(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    # sRGB -> linear
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), a)


PAL = dict(
    sky='#9fcbd6', sky_deep='#7fb3c2', turq='#6fb1b4', turq_fabric='#79b2b3',
    navy='#33456f', navy_dark='#27365a', cream='#f3ebdf', ivory='#f7f1e6',
    white='#fbfaf7', gold='#c9a15a', pink='#e9a3b5', pink_deep='#d98299',
    marble='#ebe3dc', wood='#a8754d', leaf='#5f9a4f', leaf_dark='#3f7a3a',
    skin='#f2d9c4', skin_m='#e9c4a6', skin_old='#e8bf9c', hair='#2e2420',
    hair_grey='#d8d4cf', blush='#e58b86', lips='#b8232b', iris='#4d86c6',
    iris_brown='#5b3a24', gown_blue='#6f8fd0', slipper='#f4f2ee', felt='#8b8b8b',
)


def P(name, a=1.0):
    return hexcol(PAL[name], a)


# ---------------------------------------------------------------- materials
_MATS = {}


def _principled(nt):
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n
    return None


def mat(name, color, rough=0.5, metal=0.0, sss=0.0, sheen=0.0, coat=0.0,
        bump=0.0, bump_scale=60.0, emit=None, emit_strength=0.0, alpha=1.0,
        transmission=0.0):
    """Cached principled material. `bump` adds a fine fabric/paint tooth."""
    key = name
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = _principled(nt)
    b.inputs['Base Color'].default_value = color if len(color) == 4 else (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.3, 0.12, 0.08)
        b.inputs['Subsurface Scale'].default_value = 0.02
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.08
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    if emit is not None:
        b.inputs['Emission Color'].default_value = emit
        b.inputs['Emission Strength'].default_value = emit_strength
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND'
        m.shadow_method = 'HASHED'
    if bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = bump_scale
        nz.inputs['Detail'].default_value = 6.0
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.002
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _MATS[key] = m
    return m


def emission_mat(name, color, strength=4.0):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = color
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def marble_mat(name='marble', base='#eee6df', vein='#d9cdc4', scale=0.5, tiles=0.8):
    """Polished marble floor with veining and tile grout."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = _principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.inputs['Scale'].default_value = scale
    wave.inputs['Distortion'].default_value = 14.0
    wave.inputs['Detail'].default_value = 6.0
    wave.inputs['Detail Scale'].default_value = 2.0
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hexcol(vein)
    ramp.color_ramp.elements[1].position = 0.22
    ramp.color_ramp.elements[1].color = hexcol(base)
    nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac'])
    # tile grout via brick texture
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.inputs['Scale'].default_value = tiles
    brick.inputs['Mortar Size'].default_value = 0.006
    brick.offset = 0.0
    brick.inputs['Color1'].default_value = (1, 1, 1, 1)
    brick.inputs['Color2'].default_value = (0.97, 0.96, 0.95, 1)
    brick.inputs['Mortar'].default_value = (0.75, 0.72, 0.7, 1)
    nt.links.new(tc.outputs['Object'], brick.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    nt.links.new(ramp.outputs['Color'], mix.inputs[6])
    nt.links.new(brick.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.12
    b.inputs['Coat Weight'].default_value = 0.3
    _MATS[name] = m
    return m


def stripe_floor_mat(name, a='#efe8e1', bcol='#a9cdd6', period=1.6, width=0.35):
    """Corridor floor with sky-blue bands across it (as in the corridor ref)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = _principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'PINGPONG'
    mth.inputs[1].default_value = period / 2
    nt.links.new(sep.outputs['Y'], mth.inputs[0])
    cmp = nt.nodes.new('ShaderNodeMath'); cmp.operation = 'LESS_THAN'
    cmp.inputs[1].default_value = width / 2
    nt.links.new(mth.outputs[0], cmp.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = hexcol(a)
    mix.inputs[7].default_value = hexcol(bcol)
    nt.links.new(cmp.outputs[0], mix.inputs['Factor'])
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.1
    b.inputs['Coat Weight'].default_value = 0.4
    _MATS[name] = m
    return m


def image_mat(name, path, rough=0.6, bump=0.0, projection='BOX', scale=1.0, tint=None,
              coord='Object', uv_scale=(1, 1, 1)):
    """Image texture mapped with object-space box projection (fabric prints)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = _principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = uv_scale if coord == 'UV' else (scale, scale, scale)
    nt.links.new(tc.outputs[coord], mp.inputs['Vector'])
    im = nt.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(path, check_existing=True)
    im.projection = projection if coord != 'UV' else 'FLAT'
    im.projection_blend = 0.3
    nt.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    nt.links.new(im.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Sheen Weight'].default_value = 0.4
    if bump:
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 300
        nt.links.new(tc.outputs[coord], nz.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.001
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _MATS[name] = m
    return m


def porcelain_skin(name, color, blush=True, cheek_x=0.062, cheek_y=-0.085,
                   cheek_z=-0.018, cheek_r=0.03):
    """Satin porcelain skin; painted round blush circles via object coords."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = _principled(nt)
    b.inputs['Roughness'].default_value = 0.32
    b.inputs['Subsurface Weight'].default_value = 0.15
    b.inputs['Subsurface Radius'].default_value = (0.4, 0.15, 0.1)
    b.inputs['Subsurface Scale'].default_value = 0.01
    b.inputs['Coat Weight'].default_value = 0.15
    if not blush:
        b.inputs['Base Color'].default_value = color
        _MATS[name] = m
        return m
    tc = nt.nodes.new('ShaderNodeTexCoord')
    # |x| so both cheeks come from one distance test
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs['X'], ab.inputs[0])
    com = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(ab.outputs[0], com.inputs['X'])
    nt.links.new(sep.outputs['Y'], com.inputs['Y'])
    nt.links.new(sep.outputs['Z'], com.inputs['Z'])
    dist = nt.nodes.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = (cheek_x, cheek_y, cheek_z)
    nt.links.new(com.outputs[0], dist.inputs[0])
    ramp = nt.nodes.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value = cheek_r * 0.7
    ramp.inputs['From Max'].default_value = cheek_r
    ramp.inputs['To Min'].default_value = 0.85
    ramp.inputs['To Max'].default_value = 0.0
    nt.links.new(dist.outputs['Value'], ramp.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = color
    mix.inputs[7].default_value = P('blush')
    nt.links.new(ramp.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    _MATS[name] = m
    return m


# ---------------------------------------------------------------- collections
def collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


_CUR = {'col': None}


def set_collection(c):
    _CUR['col'] = c


def link(obj):
    (_CUR['col'] or bpy.context.scene.collection).objects.link(obj)
    return obj


# ---------------------------------------------------------------- meshes
def _finish(bm, name, material=None, smooth=True, loc=(0, 0, 0), rot=(0, 0, 0),
            scale=(1, 1, 1)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    if material is not None:
        mats = material if isinstance(material, (list, tuple)) else [material]
        for mm in mats:
            me.materials.append(mm)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    link(ob)
    return ob


def sphere(name, r=1.0, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0),
           material=None, seg=24, rings=14):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    return _finish(bm, name, material, True, loc, rot, scale)


def ico(name, r=1.0, loc=(0, 0, 0), scale=(1, 1, 1), material=None, sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    return _finish(bm, name, material, True, loc, (0, 0, 0), scale)


def cyl(name, r1=1.0, r2=None, depth=1.0, loc=(0, 0, 0), rot=(0, 0, 0),
        scale=(1, 1, 1), material=None, seg=24, cap=True, smooth=True):
    """Cylinder/cone along local Z, base at z=0 (not centred)."""
    r2 = r1 if r2 is None else r2
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg,
                          radius1=r1, radius2=r2, depth=depth,
                          matrix=Matrix.Translation((0, 0, depth / 2)))
    ob = _finish(bm, name, material, smooth, loc, rot, scale)
    if smooth:
        _autosmooth(ob)
    return ob


def box(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), material=None,
        bevel=0.0, seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    ob = _finish(bm, name, material, bevel > 0, loc, rot)
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = seg
        md.limit_method = 'NONE'
        _autosmooth(ob)
    return ob


def torus(name, R=1.0, r=0.1, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1),
          material=None, seg=32, mseg=12, arc=2 * math.pi, a0=0.0):
    bm = bmesh.new()
    verts = []
    n_major = seg
    closed = abs(arc - 2 * math.pi) < 1e-4
    rng = n_major if closed else n_major + 1
    for i in range(rng):
        a = a0 + arc * i / n_major
        ring = []
        for j in range(mseg):
            b = 2 * math.pi * j / mseg
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(n_major if closed else n_major):
        a = verts[i]
        b = verts[(i + 1) % rng]
        for j in range(mseg):
            bm.faces.new((a[j], a[(j + 1) % mseg], b[(j + 1) % mseg], b[j]))
    return _finish(bm, name, material, True, loc, rot, scale)


def lathe(name, profile, seg=32, loc=(0, 0, 0), rot=(0, 0, 0), material=None,
          gap=None, scale_xy=(1.0, 1.0), cap_top=False, cap_bottom=False,
          offsets=None):
    """Revolve a (radius, z) profile around Z.

    gap=(a0, a1) leaves out an angular wedge (radians, 0 = -Y/front) for
    open lab-coat fronts. scale_xy squashes the section (oval torsos).
    offsets: optional list of (dy) per profile row to push the ring forward/back.
    """
    bm = bmesh.new()
    rows = []
    if gap:
        a0, a1 = gap
        span = 2 * math.pi - (a1 - a0)
        angs = [a1 + span * i / seg for i in range(seg + 1)]
        closed = False
    else:
        angs = [2 * math.pi * i / seg for i in range(seg)]
        closed = True
    for k, (r, z) in enumerate(profile):
        dy = offsets[k] if offsets else 0.0
        ring = []
        for a in angs:
            # angle 0 points to -Y (front)
            x = r * math.sin(a) * scale_xy[0]
            y = -r * math.cos(a) * scale_xy[1] + dy
            ring.append(bm.verts.new((x, y, z)))
        rows.append(ring)
    n = len(angs)
    for k in range(len(rows) - 1):
        a, b = rows[k], rows[k + 1]
        rng = n if closed else n - 1
        for i in range(rng):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_bottom and closed:
        bm.faces.new(list(reversed(rows[0])))
    if cap_top and closed:
        bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # cylindrical UVs
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops:
            co = l.vert.co
            l[uv].uv = (math.atan2(co.x, -co.y) / (2 * math.pi) + 0.5, co.z)
    ob = _finish(bm, name, material, True, loc, rot)
    return ob


def curve_tube(name, points, radius=0.01, material=None, closed=False, res=6):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.resolution_u = res
    sp = cu.splines.new('NURBS')
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1.0)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(points))
    sp.use_cyclic_u = closed
    ob = bpy.data.objects.new(name, cu)
    if material:
        cu.materials.append(material)
    link(ob)
    return ob


def _autosmooth(ob, angle=50):
    me = ob.data
    if hasattr(me, 'use_auto_smooth'):
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(angle)


def subsurf(ob, levels=1, render=2):
    md = ob.modifiers.new('sub', 'SUBSURF')
    md.levels = levels
    md.render_levels = render
    return ob


def solidify(ob, t=0.01):
    md = ob.modifiers.new('sol', 'SOLIDIFY')
    md.thickness = t
    return ob


def array(ob, count, offset=(1, 0, 0), relative=True):
    md = ob.modifiers.new('arr', 'ARRAY')
    md.count = count
    md.use_relative_offset = relative
    md.use_constant_offset = not relative
    if relative:
        md.relative_offset_displace = offset
    else:
        md.constant_offset_displace = offset
    return ob


def join(objs, name):
    """Join mesh objects into one (applies modifiers + transforms, keeps materials)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        remap = []
        for mm in me.materials:
            if mm not in mats:
                mats.append(mm)
            remap.append(mats.index(mm))
        for p in me.polygons:
            p.material_index = remap[p.material_index] if remap else 0
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mm in mats:
        me.materials.append(mm)
    ob = bpy.data.objects.new(name, me)
    link(ob)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    _autosmooth(ob, 40)
    return ob


def parent_keep(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


def empty(name, loc=(0, 0, 0), size=0.1):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.location = loc
    link(e)
    return e


def group(name, objs, loc=(0, 0, 0), rot_z=0.0):
    """Parent objects (modelled around the origin) to an empty, then place it."""
    e = empty(name)
    for o in objs:
        o.parent = e
    e.location = loc
    e.rotation_euler = (0, 0, rot_z)
    return e


def multi_ico(name, items, material=None, sub=1):
    """Many small icospheres in one mesh: items = [(center, r, (sx,sy,sz))]."""
    bm = bmesh.new()
    for c, r, sc in items:
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=sub, radius=r)
        for v in tmp.verts:
            v.co = Vector((v.co.x * sc[0], v.co.y * sc[1], v.co.z * sc[2])) + Vector(c)
        me = bpy.data.meshes.new('tmp')
        tmp.to_mesh(me); tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return _finish(bm, name, material, True)
