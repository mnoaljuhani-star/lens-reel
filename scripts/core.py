"""Core helpers for the character library: colours, objects, splines, sweeps.

Everything is pure bpy/bmesh/mathutils so it runs in `blender --background`.
Blender's bundled Python here has no numpy, so loops are plain Python.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion

TAU = math.tau


# ------------------------------------------------------------------ colour
def hexcol(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), a)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(e0, e1, x):
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def gauss(x, s):
    return math.exp(-(x * x) / (2 * s * s))


def piecewise(x, pts):
    """Smooth (cosine) interpolation through [(x, y), ...] sorted by x."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            t = (1 - math.cos(t * math.pi)) / 2
            return y0 + (y1 - y0) * t
    return pts[-1][1]


def spline_pw(x, pts):
    """Catmull-Rom interpolation through [(x, y)] — smoother than cosine."""
    if x <= pts[0][0]:
        return pts[0][1]
    if x >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        if pts[i][0] <= x <= pts[i + 1][0]:
            break
    p0 = pts[max(i - 1, 0)][1]
    p1 = pts[i][1]
    p2 = pts[i + 1][1]
    p3 = pts[min(i + 2, len(pts) - 1)][1]
    t = (x - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


# ------------------------------------------------------------------ objects
def collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def obj_from_bm(bm, name, coll, mats=(), smooth_shade=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth_shade:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def subsurf(ob, levels=1, render=None):
    m = ob.modifiers.new('Subdivision', 'SUBSURF')
    m.levels = levels
    m.render_levels = levels if render is None else render
    m.quality = 3
    return m


def apply_modifiers(ob):
    """Bake the modifier stack into the mesh (no bpy.ops)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    return ob


def join(objs, name):
    """Join mesh objects into one (bmesh based, keeps materials/UVs)."""
    bm = bmesh.new()
    mats = []
    for o in objs:
        me = o.data
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(o.matrix_world)
        # remap materials
        remap = {}
        for i, m in enumerate(me.materials):
            if m not in mats:
                mats.append(m)
            remap[i] = mats.index(m)
        for f in tmp.faces:
            f.material_index = remap.get(f.material_index, 0)
        me2 = bpy.data.meshes.new('_tmp')
        tmp.to_mesh(me2)
        tmp.free()
        bm.from_mesh(me2)
        bpy.data.meshes.remove(me2)
    coll = objs[0].users_collection[0]
    for o in objs:
        bpy.data.objects.remove(o)
    return obj_from_bm(bm, name, coll, mats)


def set_parent_keep(ob, parent):
    mw = ob.matrix_world.copy()
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()
    ob.matrix_world = mw


def parent_to_bone(ob, arm, bone):
    """Rigid-parent ob to a bone keeping its current world transform."""
    mw = ob.matrix_world.copy()
    ob.parent = arm
    ob.parent_type = 'BONE'
    ob.parent_bone = bone
    bpy.context.view_layer.update()
    pb = arm.pose.bones[bone]
    # bone parenting attaches at the bone tail
    tail = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))
    ob.matrix_parent_inverse = tail.inverted()
    ob.matrix_world = mw


# ------------------------------------------------------------------ splines
def catmull(points, n, closed=False):
    """Sample a centripetal-ish Catmull-Rom spline; returns n points."""
    P = [Vector(p) for p in points]
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    segs = len(P) - 3
    out = []
    for k in range(n):
        u = k / (n - 1) * segs if not closed else k / n * segs
        i = min(int(u), segs - 1)
        t = u - i
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


def frames(pts, up=None):
    """Rotation-minimising frames along a polyline -> list of (T, N, B)."""
    T = []
    for i in range(len(pts)):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        t = (b - a)
        T.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    up = Vector(up) if up is not None else Vector((0, 0, 1))
    if abs(T[0].dot(up)) > 0.98:
        up = Vector((0, -1, 0)) if abs(T[0].y) < 0.9 else Vector((1, 0, 0))
    N = (up - T[0] * up.dot(T[0])).normalized()
    out = []
    for i, t in enumerate(T):
        if i:
            q = T[i - 1].rotation_difference(t)
            N = q @ N
            N = (N - t * N.dot(t)).normalized()
        out.append((t, N, t.cross(N)))
    return out


def sweep(bm, path, radius, segs=12, up=None, roll=0.0, cap=True, uv=None,
          shape=None, closed_path=False, mat=0):
    """Sweep a cross-section along `path` (list of Vectors).

    radius(t) -> (a, b) half-widths along N and B (t in 0..1 by index).
    shape(theta, t) -> (x, y) unit cross-section override (default ellipse).
    roll may be a float or a function of t (radians about the tangent).
    Returns the list of rings (lists of BMVerts).
    """
    F = frames(path, up)
    n = len(path)
    rings = []
    uvl = bm.loops.layers.uv.verify()
    for i, (p, (T, N, B)) in enumerate(zip(path, F)):
        t = i / (n - 1) if n > 1 else 0
        a, b = radius(t)
        r = roll(t) if callable(roll) else roll
        if r:
            q = Quaternion(T, r)
            N, B = q @ N, q @ B
        ring = []
        for j in range(segs):
            th = TAU * j / segs
            if shape:
                x, y = shape(th, t)
            else:
                x, y = math.cos(th), math.sin(th)
            ring.append(bm.verts.new(p + N * (a * x) + B * (b * y)))
        rings.append(ring)
    # arc-length for UV v
    L = [0.0]
    for i in range(1, n):
        L.append(L[-1] + (path[i] - path[i - 1]).length)
    tot = L[-1] or 1.0
    faces = []
    rng = range(n if closed_path else n - 1)
    for i in rng:
        r0, r1 = rings[i], rings[(i + 1) % n]
        for j in range(segs):
            j1 = (j + 1) % segs
            f = bm.faces.new((r0[j], r0[j1], r1[j1], r1[j]))
            f.material_index = mat
            v0, v1 = L[i] / tot, L[(i + 1) % n] / tot if i + 1 < n else 1.0
            for lp, (uu, vv) in zip(f.loops, ((j / segs, v0), ((j + 1) / segs, v0),
                                              ((j + 1) / segs, v1), (j / segs, v1))):
                lp[uvl].uv = (uu, vv * (uv if uv else 1.0))
            faces.append(f)
    if cap and not closed_path:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            c = sum((v.co for v in ring), Vector()) / segs
            cv = bm.verts.new(c)
            for j in range(segs):
                j1 = (j + 1) % segs
                vs = (ring[j], ring[j1], cv) if not rev else (ring[j1], ring[j], cv)
                f = bm.faces.new(vs)
                f.material_index = mat
    return rings


def tube(bm, path, r, segs=8, mat=0, taper=None, cap=True):
    """Round tube helper with optional taper(t) multiplier."""
    return sweep(bm, path, lambda t: (r * (taper(t) if taper else 1),) * 2,
                 segs=segs, cap=cap, mat=mat)


def lathe(bm, profile, segs=48, mat=0, sx=1.0, sy=1.0, gap=None, cap_top=False,
          cap_bottom=False, center=(0, 0)):
    """Revolve [(r, z)] around Z. gap=(a0, a1) leaves an opening (radians,
    measured from -Y = front). UV: u = arc length, v = profile length."""
    uvl = bm.loops.layers.uv.verify()
    cx, cy = center
    full = gap is None
    if full:
        angs = [TAU * j / segs for j in range(segs)]
    else:
        a0, a1 = gap
        span = TAU - (a1 - a0)
        angs = [a1 + span * j / (segs - 1) for j in range(segs)]
    rows = []
    for r, z in profile:
        row = []
        for a in angs:
            # angle 0 points to -Y (front)
            row.append(bm.verts.new((cx + math.sin(a) * r * sx, cy - math.cos(a) * r * sy, z)))
        rows.append(row)
    vs = [0.0]
    for i in range(1, len(profile)):
        (r0, z0), (r1, z1) = profile[i - 1], profile[i]
        vs.append(vs[-1] + math.hypot(r1 - r0, z1 - z0))
    nseg = segs if full else segs - 1
    for i in range(len(rows) - 1):
        for j in range(nseg):
            j1 = (j + 1) % segs
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mat
            R = max(profile[i][0], 1e-4)
            for lp, (jj, ii) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                lp[uvl].uv = (jj / segs * TAU * R, vs[ii])
    if cap_top and full:
        bmesh.ops.contextual_create(bm, geom=rows[-1])
    if cap_bottom and full:
        bmesh.ops.contextual_create(bm, geom=rows[0])
    return rows


def grid_surface(bm, fn, nu, nv, closed_u=False, mat=0, flip=False):
    """Parametric surface fn(u, v) -> Vector, u,v in [0,1]. UVs = (u, v)."""
    uvl = bm.loops.layers.uv.verify()
    cols = nu if closed_u else nu + 1
    V = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(cols)]
    for i in range(nu):
        i1 = (i + 1) % cols if closed_u else i + 1
        for j in range(nv):
            q = (V[i][j], V[i1][j], V[i1][j + 1], V[i][j + 1])
            if flip:
                q = q[::-1]
            f = bm.faces.new(q)
            f.material_index = mat
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))[::(-1 if flip else 1)]):
                lp[uvl].uv = (a / nu, b / nv)
    return V


def uv_sphere(bm, center, r, nu=24, nv=16, mat=0, scale=(1, 1, 1), mtx=None):
    c = Vector(center)
    def fn(u, v):
        th = u * TAU
        ph = (v - 0.5) * math.pi
        p = Vector((math.cos(ph) * math.cos(th) * scale[0], math.cos(ph) * math.sin(th) * scale[1],
                    math.sin(ph) * scale[2])) * r
        if mtx is not None:
            p = mtx @ p
        return c + p
    V = grid_surface(bm, fn, nu, nv, closed_u=True, mat=mat)
    bmesh.ops.remove_doubles(bm, verts=[v for col in V for v in col], dist=r * 1e-4)
    return V


def recalc_normals(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def solidify(ob, t, offset=-1.0, rim=True):
    m = ob.modifiers.new('Solidify', 'SOLIDIFY')
    m.thickness = t
    m.offset = offset
    m.use_rim = rim
    m.use_even_offset = False
    m.thickness_clamp = 1.0
    return m


def bevel(ob, w, segs=2, limit='ANGLE'):
    m = ob.modifiers.new('Bevel', 'BEVEL')
    m.width = w
    m.segments = segs
    m.limit_method = limit
    return m


def _flat(e=0.4):
    """Rounded-rectangle cross-section (superellipse) for sweep(shape=...)."""
    def f(th, t):
        c, s_ = math.cos(th), math.sin(th)
        return (math.copysign(abs(c) ** e, c), math.copysign(abs(s_) ** e, s_))
    return f
