"""
build.py - builds an original low, wide, orange mid-engine supercar in Blender, from scratch.
Only Blender's own Python: bpy, bmesh, mathutils, modifiers, curves, node materials.

Run:  blender --background --python build.py -- --check 3     (renders checks/check_03.png, 960x540)
      blender --background --python build.py -- --final       (saves model.blend, renders final.png 1920x1080)

Axes: metres, +X = front of the car, +Y = the car's left side, +Z = up.
"""
import bpy, bmesh, math, os, sys, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

pi, sin, cos, exp, sqrt = math.pi, math.sin, math.cos, math.exp, math.sqrt

# ----------------------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
SCENE = bpy.context.scene

COLLS = {}
def coll(name):
    if name not in COLLS:
        c = bpy.data.collections.new(name)
        SCENE.collection.children.link(c)
        COLLS[name] = c
    return COLLS[name]

# ----------------------------------------------------------------------------- helpers
def spline(keys):
    """Smooth cubic Hermite curve through (x, value) keys."""
    keys = sorted(keys)
    xs = [k[0] for k in keys]; vs = [k[1] for k in keys]; n = len(keys)
    m = []
    for i in range(n):
        if i == 0: m.append((vs[1] - vs[0]) / (xs[1] - xs[0]))
        elif i == n - 1: m.append((vs[-1] - vs[-2]) / (xs[-1] - xs[-2]))
        else: m.append((vs[i + 1] - vs[i - 1]) / (xs[i + 1] - xs[i - 1]))
    def f(x):
        if x <= xs[0]: return vs[0]
        if x >= xs[-1]: return vs[-1]
        for i in range(n - 1):
            if xs[i] <= x <= xs[i + 1]:
                h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
                return ((2*t**3 - 3*t**2 + 1) * vs[i] + (t**3 - 2*t**2 + t) * h * m[i]
                        + (-2*t**3 + 3*t**2) * vs[i + 1] + (t**3 - t**2) * h * m[i + 1])
    return f

def smooth01(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def lerp(a, b, t): return a + (b - a) * t

def set_smooth(ob, angle=None):
    me = ob.data
    if hasattr(me, "polygons") and len(me.polygons):
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if angle is not None and hasattr(me, "use_auto_smooth"):
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(angle)
    me.update()

def recalc_normals(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()

def mesh_obj(name, verts, faces, mat=None, coll_name="Car", smooth=True, angle=None, recalc=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.validate(); me.update()
    ob = bpy.data.objects.new(name, me)
    coll(coll_name).objects.link(ob)
    if mat: me.materials.append(mat)
    if recalc: recalc_normals(ob)
    if smooth: set_smooth(ob, angle)
    return ob

def add_mod(ob, kind, name=None, **kw):
    m = ob.modifiers.new(name or kind.title(), kind)
    for k, v in kw.items(): setattr(m, k, v)
    return m

def parent_to(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = Matrix.Identity(4)

def box(name, x0, x1, y0, y1, z0, z1, mat=None, coll_name="Car", bevel=0.0, subsurf=0):
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    ob = mesh_obj(name, v, f, mat, coll_name, smooth=bool(bevel or subsurf), angle=40)
    if bevel: add_mod(ob, "BEVEL", width=bevel, segments=3, limit_method="ANGLE")
    if subsurf: add_mod(ob, "SUBSURF", levels=subsurf, render_levels=subsurf)
    return ob

def prism(name, pts, a0, a1, axis="Y", mat=None, coll_name="Car", bevel=0.0, smooth=False):
    """Extrude a 2D outline. axis Y: pts are (x,z), extruded from y=a0 to a1. axis Z: pts are (x,y), z=a0..a1.
    axis X: pts are (y,z), x=a0..a1."""
    n = len(pts); verts = []
    for a in (a0, a1):
        for p, q in pts:
            if axis == "Y": verts.append((p, a, q))
            elif axis == "Z": verts.append((p, q, a))
            else: verts.append((a, p, q))
    faces = [tuple(range(n))[::-1], tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    ob = mesh_obj(name, verts, faces, mat, coll_name, smooth=smooth or bool(bevel), angle=35)
    if bevel: add_mod(ob, "BEVEL", width=bevel, segments=2, limit_method="ANGLE")
    return ob

def lathe(name, prof, seg=48, closed=True, th0=0.0, th1=2*pi, mat=None, side=1, offset=(0,0,0),
          coll_name="Car", angle=None, verts_only=False):
    """Revolve a profile of (radius, h) around the local Y axis (h along Y, multiplied by side)."""
    full = abs((th1 - th0) - 2*pi) < 1e-6
    nring = seg if full else seg + 1
    ox, oy, oz = offset
    verts = []
    for j in range(nring):
        th = th0 + (th1 - th0) * j / seg
        for r, h in prof:
            verts.append((ox + r*cos(th), oy + h*side, oz + r*sin(th)))
    npf = len(prof); faces = []
    span = npf if closed else npf - 1
    for j in range(seg):
        j2 = (j + 1) % nring if full else j + 1
        for i in range(span):
            i2 = (i + 1) % npf
            faces.append((j*npf + i, j*npf + i2, j2*npf + i2, j2*npf + i))
    if not full and closed:
        faces.append(tuple(range(npf)))
        faces.append(tuple(range((nring-1)*npf, nring*npf))[::-1])
    if verts_only: return verts, faces
    return mesh_obj(name, verts, faces, mat, coll_name, angle=angle)

def join_parts(name, parts, mat=None, coll_name="Car", angle=None):
    verts, faces = [], []
    for v, f in parts:
        base = len(verts); verts += v
        faces += [tuple(i + base for i in fc) for fc in f]
    return mesh_obj(name, verts, faces, mat, coll_name, angle=angle)

def evaluated_bvh(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    return BVHTree.FromObject(ob, dg)

def project_patch(name, bvh, nu, nv, origin_fn, direction, offset, mat, thick=0.0, coll_name="Car"):
    """Grid patch whose vertices are ray-cast onto a surface (decal-like part that hugs the body)."""
    d = Vector(direction).normalized()
    index, verts = {}, []
    for i in range(nu + 1):
        for j in range(nv + 1):
            o = Vector(origin_fn(i / nu, j / nv))
            loc, nrm, _, _ = bvh.ray_cast(o, d, 20.0)
            if loc is None: continue
            if nrm.dot(d) > 0: nrm = -nrm
            index[(i, j)] = len(verts); verts.append(loc + nrm * offset)
    faces = []
    for i in range(nu):
        for j in range(nv):
            ks = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(k in index for k in ks): faces.append(tuple(index[k] for k in ks))
    ob = mesh_obj(name, verts, faces, mat, coll_name, angle=60)
    if thick: add_mod(ob, "SOLIDIFY", thickness=thick, offset=-1.0)
    return ob

def surface_line(name, bvh, pts, origin_fn, direction, radius, mat, offset=0.0, step=0.02, coll_name="Car"):
    """Thin curve laid on the body surface (panel gaps)."""
    dense = []
    for a, b in zip(pts[:-1], pts[1:]):
        a = Vector(a); b = Vector(b)
        n = max(1, int((b - a).length / step))
        for k in range(n): dense.append(a.lerp(b, k / n))
    dense.append(Vector(pts[-1]))
    d = Vector(direction).normalized()
    hits = []
    for p in dense:
        loc, nrm, _, _ = bvh.ray_cast(Vector(origin_fn(p)), d, 20.0)
        if loc is None: continue
        if nrm.dot(d) > 0: nrm = -nrm
        hits.append(loc + nrm * offset)
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radius; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(len(hits) - 1)
    for i, h in enumerate(hits): sp.points[i].co = (h.x, h.y, h.z, 1.0)
    ob = bpy.data.objects.new(name, cu); coll(coll_name).objects.link(ob)
    if mat: cu.materials.append(mat)
    return ob

def tube_curve(name, pts, radius, mat, coll_name="Car"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, h in enumerate(pts): sp.points[i].co = (h[0], h[1], h[2], 1.0)
    ob = bpy.data.objects.new(name, cu); coll(coll_name).objects.link(ob)
    if mat: cu.materials.append(mat)
    return ob

# ----------------------------------------------------------------------------- materials
def pbsdf_set(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value; return

def material(name, color, metallic=0.0, rough=0.5, coat=0.0, coat_rough=0.03, emit=None, strength=0.0,
             alpha=1.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    pbsdf_set(b, ["Base Color"], (*color, 1.0))
    pbsdf_set(b, ["Metallic"], metallic)
    pbsdf_set(b, ["Roughness"], rough)
    pbsdf_set(b, ["Coat Weight", "Clearcoat"], coat)
    pbsdf_set(b, ["Coat Roughness", "Clearcoat Roughness"], coat_rough)
    pbsdf_set(b, ["Specular IOR Level", "Specular"], spec)
    if emit:
        pbsdf_set(b, ["Emission Color", "Emission"], (*emit, 1.0))
        pbsdf_set(b, ["Emission Strength"], strength)
    if alpha < 1.0:
        pbsdf_set(b, ["Alpha"], alpha)
        m.blend_method = "BLEND"; m.shadow_method = "NONE"
        if hasattr(m, "show_transparent_back"): m.show_transparent_back = False
    m.diffuse_color = (*color, 1.0)
    return m

M = {}
M["paint"]   = material("Paint_Orange_Metallic", (1.0, 0.20, 0.0), metallic=0.45, rough=0.30, coat=1.0, coat_rough=0.02)
M["glass"]   = material("Glass_Tinted", (0.002, 0.003, 0.004), rough=0.06, alpha=0.90, spec=0.5)
M["lens"]    = material("Glass_Lens_Smoked", (0.015, 0.016, 0.02), metallic=0.3, rough=0.05, coat=1.0)
M["carbon"]  = material("Carbon_Gloss_Black", (0.012, 0.012, 0.013), rough=0.18, coat=1.0, coat_rough=0.05)
M["plastic"] = material("Plastic_Matte_Black", (0.015, 0.015, 0.016), rough=0.65)
M["rubber"]  = material("Rubber_Tire", (0.018, 0.018, 0.018), rough=0.82, spec=0.3)
M["rim"]     = material("Metal_Rim_Graphite", (0.12, 0.12, 0.13), metallic=1.0, rough=0.28)
M["chrome"]  = material("Metal_Chrome", (0.85, 0.85, 0.86), metallic=1.0, rough=0.08)
M["steel"]   = material("Metal_Brake_Disc", (0.45, 0.44, 0.43), metallic=1.0, rough=0.42)
M["caliper"] = material("Paint_Caliper_Yellow", (0.95, 0.65, 0.02), rough=0.3, coat=1.0)
M["led_w"]   = material("Light_LED_White", (1.0, 1.0, 1.0), emit=(1.0, 0.97, 0.92), strength=25.0)
M["led_r"]   = material("Light_LED_Red", (0.6, 0.0, 0.0), emit=(1.0, 0.02, 0.01), strength=18.0)
M["leather"] = material("Leather_Dark", (0.03, 0.028, 0.027), rough=0.6)
M["mirror"]  = material("Mirror_Glass", (0.9, 0.9, 0.9), metallic=1.0, rough=0.02)
M["dark"]    = material("Gap_Black", (0.0, 0.0, 0.0), rough=0.9, spec=0.0)

# ----------------------------------------------------------------------------- dimensions
XF, XR = 2.34, -2.30            # front / rear end of the body
FRONT_AXLE, REAR_AXLE = 1.42, -1.30
WHEEL_R = 0.345
WHEEL_Z = 0.345
TRACK_F, TRACK_R = 0.83, 0.84   # wheel centre |y|

B_W  = spline([(-2.30,0.84),(-2.15,0.95),(-1.75,0.99),(-1.25,1.00),(-0.75,0.96),(-0.2,0.92),(0.5,0.92),
               (1.0,0.95),(1.45,0.98),(1.85,0.96),(2.15,0.88),(2.34,0.70)])
B_ZT = spline([(-2.30,0.78),(-2.05,0.83),(-1.5,0.84),(-1.0,0.83),(0.0,0.80),(0.8,0.76),(1.3,0.67),
               (1.8,0.57),(2.15,0.47),(2.34,0.38)])
B_ZS = spline([(-2.30,0.56),(-1.3,0.56),(-0.3,0.50),(0.8,0.50),(1.5,0.48),(2.0,0.40),(2.34,0.30)])
B_ZB = spline([(-2.30,0.30),(-2.05,0.18),(-1.7,0.14),(1.9,0.14),(2.20,0.16),(2.34,0.20)])

def bump(x):
    return 0.11 * exp(-((x - REAR_AXLE) / 0.55) ** 2) + 0.15 * exp(-((x - FRONT_AXLE) / 0.45) ** 2)

def body_pt(x, a):
    """Point on the body: a in [-pi/2, 3pi/2): bottom centre -> left side -> top centre -> right side."""
    left = a <= pi / 2
    aa = a if left else pi - a
    c = max(0.0, cos(aa)); s = sin(aa)
    W, zt, zs, zb = B_W(x), B_ZT(x), B_ZS(x), B_ZB(x)
    if s >= 0:
        p = 2.5
        y = W * c ** (2 / p); z = zs + (zt - zs) * s ** (2 / p)
        z += bump(x) * exp(-((y / W - 0.80) / 0.20) ** 2) * smooth01(s / 0.5)
    else:
        p = 3.4
        y = W * c ** (2 / p) * (1.0 - 0.07 * (-s) ** 1.5); z = zs - (zs - zb) * (-s) ** (2 / p)
    return Vector((x, y if left else -y, z))

# ----------------------------------------------------------------------------- body shell
def build_body():
    N, NA = 60, 44
    xs = []
    for i in range(N):
        t = i / (N - 1)
        u = 0.55 * t + 0.45 * (0.5 - 0.5 * cos(pi * t))
        xs.append(XR + (XF - XR) * u)
    verts, faces = [], []
    for x in xs:
        for k in range(NA):
            verts.append(body_pt(x, -pi / 2 + 2 * pi * k / NA))
    for i in range(N - 1):
        for k in range(NA):
            k2 = (k + 1) % NA
            faces.append((i*NA + k, i*NA + k2, (i+1)*NA + k2, (i+1)*NA + k))
    for end, sgn in ((0, -1), (N - 1, 1)):
        ring = [verts[end*NA + k] for k in range(NA)]
        cen = sum(ring, Vector()) / NA
        base = len(verts)
        for v in ring: verts.append(cen + (v - cen) * 0.82 + Vector((0.025 * sgn, 0, 0)))
        for k in range(NA):
            k2 = (k + 1) % NA
            faces.append((end*NA + k, end*NA + k2, base + k2, base + k))
        ci = len(verts); verts.append(cen + Vector((0.035 * sgn, 0, 0)))
        for k in range(NA):
            k2 = (k + 1) % NA
            faces.append((base + k, base + k2, ci))
    body = mesh_obj("Body_Shell", verts, faces, M["paint"], angle=50)
    add_mod(body, "SUBSURF", levels=2, render_levels=2)
    return body

def build_cutters():
    parts = []
    # wheel wells: short cylinders entering from each side only
    for ax, r in ((FRONT_AXLE, 0.405), (REAR_AXLE, 0.415)):
        for side in (1, -1):
            prof = [(0.0, 0.48), (r, 0.48), (r, 1.5), (0.0, 1.5)]
            parts.append(lathe("", prof, seg=56, side=side, offset=(ax, 0, WHEEL_Z), verts_only=True))
    # side air intakes: scoop ahead of the rear wheels, deeper at the back
    poly = [(0.10, 0.57), (-0.84, 0.69), (-0.88, 0.30), (-0.30, 0.34)]
    for side in (1, -1):
        v = []
        for x, z in poly:
            y_in = lerp(0.97, 0.70, (0.10 - x) / 0.98)
            v.append((x, side * y_in, z))
        for x, z in poly: v.append((x, side * 1.6, z))
        f = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        parts.append((v, f))
    # front intakes and rear recess (boxes)
    def bx(x0, x1, y0, y1, z0, z1):
        v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        return v, f
    parts.append(bx(2.05, 2.8, 0.30, 0.78, 0.19, 0.34))
    parts.append(bx(2.05, 2.8, -0.78, -0.30, 0.19, 0.34))
    parts.append(bx(2.10, 2.8, -0.24, 0.24, 0.18, 0.30))
    parts.append(bx(-2.8, -2.14, -0.80, 0.80, 0.08, 0.50))
    parts.append(bx(-0.95, 0.98, -0.64, 0.64, 0.30, 1.6))          # cockpit opening under the canopy
    cut = join_parts("Body_Cutters", parts, M["plastic"], coll_name="Cutters")
    cut.hide_render = True; cut.display_type = "WIRE"
    return cut

# ----------------------------------------------------------------------------- canopy
G_W = spline([(1.12,0.70),(0.8,0.76),(0.2,0.76),(-0.5,0.74),(-1.0,0.66),(-1.48,0.42)])
G_T = spline([(1.12,0.70),(0.85,0.83),(0.45,1.00),(0.05,1.09),(-0.35,1.09),(-0.75,1.05),(-1.15,0.96),(-1.48,0.86)])
G_ZB = 0.58
G_X0, G_X1 = -1.48, 1.12

def canopy_pt(x, a):
    c, s = cos(a), max(0.0, sin(a)); p = 2.2
    w, zt = G_W(x), G_T(x)
    y = w * math.copysign(abs(c) ** (2 / p), c)
    z = G_ZB + (zt - G_ZB) * s ** (2 / p)
    y *= 1.0 - 0.30 * ((z - G_ZB) / max(1e-4, zt - G_ZB)) ** 2
    return Vector((x, y, z))

def build_canopy():
    N, NA = 40, 30
    verts, faces = [], []
    for i in range(N):
        x = lerp(G_X0, G_X1, i / (N - 1))
        for k in range(NA + 1):
            verts.append(canopy_pt(x, pi * k / NA))
    for i in range(N - 1):
        for k in range(NA):
            a = i*(NA+1) + k; b = (i+1)*(NA+1) + k
            faces.append((a, a + 1, b + 1, b))
    ob = mesh_obj("Glass_Greenhouse", verts, faces, M["glass"])
    add_mod(ob, "SUBSURF", levels=2, render_levels=2)
    return ob

# ----------------------------------------------------------------------------- wheels
def build_wheel(name, x, side, steer, hw):
    emp = bpy.data.objects.new(name, None); coll("Car").objects.link(emp)
    emp.empty_display_size = 0.4
    emp.location = (x, side * (TRACK_F if x > 0 else TRACK_R), WHEEL_Z)
    emp.rotation_euler = (0, 0, steer)
    R = WHEEL_R; rb = 0.245
    # tire profile (r, h) from inner bead around the tread to the outer bead
    half = [(rb, -hw + 0.012), (0.272, -hw - 0.004), (0.305, -hw - 0.006), (0.330, -hw + 0.006),
            (R - 0.002, -hw + 0.03), (R, -hw + 0.055)]
    tread = []
    for g in (-0.06, -0.02, 0.02, 0.06):
        tread += [(R, g - 0.012), (R - 0.008, g - 0.008), (R - 0.008, g + 0.008), (R, g + 0.012)]
    prof = half + tread + [(r, -h) for r, h in reversed(half)]
    tire = lathe(name + "_Tire", prof, seg=72, mat=M["rubber"], side=side, angle=35)
    # rim barrel + lip
    rim_prof = [(0.226, -hw + 0.015), (0.226, hw - 0.03), (0.249, hw - 0.006), (0.251, hw + 0.004),
                (0.240, hw + 0.008), (0.216, hw - 0.025), (0.216, -hw + 0.015)]
    rim = lathe(name + "_Rim", rim_prof, seg=72, mat=M["rim"], side=side, angle=40)
    # spokes: 5 twin spokes, concave dish
    sp_parts = []
    for k in range(5):
        base_th = 2 * pi * k / 5 + 0.3
        for d in (-1, 1):
            th0 = base_th + d * 0.05; th1 = base_th + d * 0.17
            r0, r1 = 0.07, 0.222
            w0, w1 = 0.030, 0.024
            h0f, h1f = 0.075, hw - 0.012
            v = []
            for (r, th, w, hf) in ((r0, th0, w0, h0f), (r1, th1, w1, h1f)):
                dr = Vector((cos(th), 0, sin(th))); tg = Vector((-sin(th), 0, cos(th)))
                for sw in (-0.5, 0.5):
                    for hh in (hf, hf - 0.04):
                        p = dr * r + tg * (w * sw)
                        v.append((p.x, hh * side, p.z))
            f = [(0,1,3,2),(4,6,7,5),(0,2,6,4),(1,5,7,3),(0,4,5,1),(2,3,7,6)]
            sp_parts.append((v, f))
    spokes = join_parts(name + "_Spokes", sp_parts, M["rim"], angle=30)
    add_mod(spokes, "BEVEL", width=0.004, segments=2, limit_method="ANGLE")
    hub = lathe(name + "_Hub", [(0.0, 0.088), (0.045, 0.088), (0.078, 0.072), (0.078, 0.0), (0.0, 0.0)],
                seg=40, mat=M["rim"], side=side, angle=40)
    nut_parts = []
    for k in range(5):
        th = 2 * pi * k / 5
        nut_parts.append(lathe("", [(0.0, 0.104), (0.009, 0.104), (0.012, 0.098), (0.012, 0.08), (0.0, 0.08)],
                               seg=6, side=side, offset=(0.05*cos(th), 0, 0.05*sin(th)), verts_only=True))
    nuts = join_parts(name + "_LugNuts", nut_parts, M["chrome"], angle=30)
    disc = lathe(name + "_BrakeDisc", [(0.10, -0.03), (0.19, -0.03), (0.19, -0.005), (0.10, -0.005)],
                 seg=56, mat=M["steel"], side=side, angle=30)
    cal = lathe(name + "_Caliper", [(0.150, -0.055), (0.214, -0.055), (0.214, 0.022), (0.150, 0.022)],
                seg=14, th0=math.radians(105), th1=math.radians(165), mat=M["caliper"], side=side, angle=30)
    add_mod(cal, "BEVEL", width=0.006, segments=2, limit_method="ANGLE")
    for p in (tire, rim, spokes, hub, nuts, disc, cal): parent_to(p, emp)
    return emp

# ----------------------------------------------------------------------------- build the car
print("building body ...")
body = build_body()
cutters = build_cutters()
bm_ = add_mod(body, "BOOLEAN", name="Cuts", object=cutters, operation="DIFFERENCE", solver="EXACT")
if hasattr(bm_, "material_mode"): bm_.material_mode = "TRANSFER"   # cut walls get the cutter's black
canopy = build_canopy()

bpy.context.view_layer.update()
BODY_BVH = evaluated_bvh(body)
CANOPY_BVH = evaluated_bvh(canopy)

# roof panel (black) projected onto the canopy
def roof_origin(u, v):
    x = lerp(-0.82, 0.40, u)
    w = G_W(x) * 0.62
    return (x, lerp(-w, w, v), 3.0)
project_patch("Roof_Panel", CANOPY_BVH, 30, 16, roof_origin, (0, 0, -1), 0.004, M["carbon"], thick=0.006)

# A-pillars along the canopy edge
for side, tag in ((1, "L"), (-1, "R")):
    pts = []
    for i in range(14):
        x = lerp(1.08, 0.40, i / 13)
        w = G_W(x) * 0.62
        loc, n, _, _ = CANOPY_BVH.ray_cast(Vector((x, side * w, 3.0)), Vector((0, 0, -1)), 10)
        if loc: pts.append(loc + n * 0.004)
    tube_curve("A_Pillar_" + tag, pts, 0.022, M["carbon"])

# rear buttresses (orange) on the canopy flanks behind the side windows
for side, tag in ((1, "L"), (-1, "R")):
    def b_origin(u, v, side=side):
        x = lerp(-1.48, -0.80, u)
        z = lerp(0.70, G_T(x) - 0.06, v)
        return (x, side * 2.0, z)
    project_patch("Buttress_" + tag, CANOPY_BVH, 14, 8, b_origin, (0, -side, 0), 0.004, M["paint"], thick=0.005)

# headlights: lens + LED strip projected onto the nose
for side, tag in ((1, "L"), (-1, "R")):
    def h_origin(u, v, side=side):
        x = lerp(1.86, 2.20, u)
        y_out = B_W(x) - 0.07 - 0.10 * u
        y_in = y_out - lerp(0.12, 0.26, u)
        return (x, side * lerp(y_in, y_out, v), 3.0)
    project_patch("Headlight_" + tag, BODY_BVH, 16, 6, h_origin, (0, 0, -1), 0.004, M["lens"], thick=0.004)
    def d_origin(u, v, side=side):
        x = lerp(1.90, 2.20, u)
        y_out = B_W(x) - 0.07 - 0.10 * u
        y_in = y_out - lerp(0.12, 0.26, u)
        return (x, side * lerp(y_in + 0.01, y_in + 0.035, v), 3.0)
    project_patch("Headlight_DRL_" + tag, BODY_BVH, 16, 1, d_origin, (0, 0, -1), 0.008, M["led_w"], thick=0.004)

# full-width tail-light bar
def t_origin(u, v):
    return (-3.0, lerp(-0.80, 0.80, u), lerp(0.66, 0.71, v))
project_patch("Taillight_Bar", BODY_BVH, 40, 2, t_origin, (1, 0, 0), 0.005, M["led_r"], thick=0.004)

# hood vents and engine louvers
def ev_origin(u, v):
    return (lerp(-2.02, -1.52, u), lerp(-0.50, 0.50, v), 3.0)
project_patch("Engine_Vent_Panel", BODY_BVH, 14, 14, ev_origin, (0, 0, -1), 0.003, M["plastic"], thick=0.004)
slat_parts = []
for i in range(9):
    x = -1.56 - 0.054 * i
    v, f = [], []
    for j in range(13):
        y = lerp(-0.48, 0.48, j / 12)
        loc, n, _, _ = BODY_BVH.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)), 10)
        z = loc.z if loc else 0.86
        for dx, dz in ((-0.012, 0.0), (0.012, 0.0), (0.004, 0.028), (-0.020, 0.028)):
            v.append((x + dx, y, z + dz))
    for j in range(12):
        for q in range(4):
            a, b = j*4 + q, j*4 + (q + 1) % 4
            f.append((a, b, b + 4, a + 4))
    f.append((0, 1, 2, 3)); f.append(tuple(range(48, 52))[::-1])
    slat_parts.append((v, f))
join_parts("Engine_Louvers", slat_parts, M["carbon"], angle=30)

def louver_vent(name, x0, x1, y0, y1, n):
    """Black recessed panel with slats running across y, hugging the body."""
    project_patch(name + "_Panel", BODY_BVH, 8, 8, lambda u, v: (lerp(x0, x1, u), lerp(y0, y1, v), 3.0),
                  (0, 0, -1), 0.003, M["plastic"], thick=0.004)
    parts = []
    for i in range(n):
        x = lerp(x0 + 0.02, x1 - 0.02, i / max(1, n - 1))
        v, f = [], []
        for j in range(7):
            y = lerp(y0 + 0.01, y1 - 0.01, j / 6)
            loc, nn, _, _ = BODY_BVH.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)), 10)
            z = loc.z if loc else 0.7
            for dx, dz in ((-0.008, 0.0), (0.008, 0.0), (0.002, 0.018), (-0.012, 0.018)):
                v.append((x + dx, y, z + dz))
        for j in range(6):
            for q in range(4):
                a_, b_ = j*4 + q, j*4 + (q + 1) % 4
                f.append((a_, b_, b_ + 4, a_ + 4))
        f.append((0, 1, 2, 3)); f.append(tuple(range(24, 28))[::-1])
        parts.append((v, f))
    join_parts(name, parts, M["carbon"], angle=30)

louver_vent("Hood_Vent_L", 1.52, 1.80, 0.15, 0.36, 7)
louver_vent("Hood_Vent_R", 1.52, 1.80, -0.36, -0.15, 7)

# panel gaps
for side, tag in ((1, "L"), (-1, "R")):
    door = [(0.92, 0.0, 0.79), (0.98, 0.0, 0.50), (0.93, 0.0, 0.22), (0.20, 0.0, 0.22), (0.16, 0.0, 0.52),
            (0.05, 0.0, 0.70), (-0.10, 0.0, 0.80)]
    surface_line("Door_Gap_" + tag, BODY_BVH, door, lambda p, s=side: (p.x, s * 2.0, p.z), (0, -side, 0),
                 0.0045, M["dark"], offset=0.0)
    loc, n, _, _ = BODY_BVH.ray_cast(Vector((0.36, side * 2.0, 0.66)), Vector((0, -side, 0)), 10)
    if loc:
        hb = box("Door_Handle_" + tag, -0.08, 0.08, -0.006, 0.006, -0.012, 0.012, M["carbon"], bevel=0.004)
        hb.location = loc + n * 0.004
lid = [(1.02, -0.50, 0), (1.95, -0.42, 0), (2.10, 0.0, 0), (1.95, 0.42, 0), (1.02, 0.50, 0)]
surface_line("Front_Lid_Gap", BODY_BVH, lid, lambda p: (p.x, p.y, 3.0), (0, 0, -1), 0.004, M["dark"])

# grilles: wireframe grids inside the boolean openings
def grille(name, p00, p10, p01, nu, nv, backing=True):
    p00, p10, p01 = Vector(p00), Vector(p10), Vector(p01)
    du, dv = p10 - p00, p01 - p00
    verts = [p00 + du * (i / nu) + dv * (j / nv) for i in range(nu + 1) for j in range(nv + 1)]
    faces = [(i*(nv+1)+j, (i+1)*(nv+1)+j, (i+1)*(nv+1)+j+1, i*(nv+1)+j+1) for i in range(nu) for j in range(nv)]
    g = mesh_obj(name, verts, faces, M["plastic"], smooth=False)
    add_mod(g, "WIREFRAME", thickness=0.005, use_even_offset=True)
    if backing:
        nrm = du.cross(dv).normalized()
        b = [p00 - nrm * 0.03, p00 + du - nrm * 0.03, p00 + du + dv - nrm * 0.03, p00 + dv - nrm * 0.03]
        mesh_obj(name + "_Backing", b, [(0, 1, 2, 3)], M["dark"], smooth=False)
    return g

grille("Front_Grille_L", (2.12, 0.29, 0.18), (2.12, 0.79, 0.18), (2.12, 0.29, 0.35), 16, 5)
grille("Front_Grille_R", (2.12, -0.79, 0.18), (2.12, -0.29, 0.18), (2.12, -0.79, 0.35), 16, 5)
grille("Front_Grille_C", (2.16, -0.25, 0.17), (2.16, 0.25, 0.17), (2.16, -0.25, 0.31), 16, 4)
grille("Rear_Grille", (-2.17, -0.81, 0.30), (-2.17, 0.81, 0.30), (-2.17, -0.81, 0.51), 40, 6)
for side, tag in ((1, "L"), (-1, "R")):
    y_in = lambda x: lerp(0.97, 0.70, (0.10 - x) / 0.98) + 0.004
    gx0, gx1 = -0.86, -0.50
    grille("Side_Intake_Grille_" + tag, (gx0, side * y_in(gx0), 0.31), (gx1, side * y_in(gx1), 0.33),
           (gx0, side * y_in(gx0), 0.68), 6, 7)

# front splitter
sp_pts = []
for i in range(25):
    y = lerp(-0.93, 0.93, i / 24)
    sp_pts.append((1.92 + 0.50 * max(0.0, 1 - abs(y / 0.95) ** 3) ** (1 / 3), y))
sp_pts += [(1.92, 0.93), (1.92, -0.93)][::-1]
prism("Front_Splitter", sp_pts[::-1], 0.105, 0.13, axis="Z", mat=M["carbon"], bevel=0.006)

# side skirts
for side, tag in ((1, "L"), (-1, "R")):
    rings = []
    for i in range(16):
        x = lerp(-0.86, 1.00, i / 15)
        W = B_W(x)
        rings.append([(x, side * (W - 0.10), 0.115), (x, side * (W + 0.025), 0.115),
                      (x, side * (W + 0.02), 0.20), (x, side * (W - 0.10), 0.21)])
    v = [p for r in rings for p in r]
    f = [(i*4 + k, i*4 + (k+1) % 4, (i+1)*4 + (k+1) % 4, (i+1)*4 + k) for i in range(15) for k in range(4)]
    f += [(0, 1, 2, 3), (60, 61, 62, 63)]
    sk = mesh_obj("Side_Skirt_" + tag, v, f, M["carbon"], angle=40)
    add_mod(sk, "BEVEL", width=0.006, segments=2, limit_method="ANGLE")

# rear diffuser + fins
prism("Rear_Diffuser", [(-1.70, 0.12), (-2.36, 0.30), (-2.36, 0.32), (-1.70, 0.14)], -0.82, 0.82,
      axis="Y", mat=M["carbon"])
for i, y in enumerate((-0.56, -0.28, 0.0, 0.28, 0.56)):
    prism("Diffuser_Fin_%d" % (i + 1), [(-1.80, 0.13), (-2.38, 0.24), (-2.38, 0.33), (-1.80, 0.15)],
          y - 0.008, y + 0.008, axis="Y", mat=M["carbon"])

# exhausts
for side, tag in ((1, "L"), (-1, "R")):
    ex = lathe("Exhaust_" + tag, [(0.040, 0.10), (0.056, 0.10), (0.058, 0.40), (0.048, 0.40)], seg=40,
               mat=M["chrome"], angle=40)
    ex.rotation_euler = (0, 0, pi / 2)
    ex.location = (-2.00, side * 0.16, 0.36)
    inner = lathe("Exhaust_Inner_" + tag, [(0.0, 0.30), (0.042, 0.30), (0.042, 0.32), (0.0, 0.32)], seg=24,
                  mat=M["dark"])
    inner.rotation_euler = (0, 0, pi / 2); inner.location = (-2.00, side * 0.16, 0.36)

# rear wing (cambered airfoil, inverted for downforce)
def airfoil(c=0.38, n=22, m=0.05, p=0.4, t=0.11):
    up, lo = [], []
    for i in range(n + 1):
        xc = 0.5 - 0.5 * cos(pi * i / n)
        yt = 5 * t * (0.2969*sqrt(xc) - 0.1260*xc - 0.3516*xc**2 + 0.2843*xc**3 - 0.1015*xc**4)
        yc = m / p**2 * (2*p*xc - xc**2) if xc < p else m / (1-p)**2 * ((1 - 2*p) + 2*p*xc - xc**2)
        up.append((xc * c, (yc + yt) * c)); lo.append((xc * c, (yc - yt) * c))
    return up + lo[::-1][1:-1]
WX, WZ, WA = -2.00, 1.01, math.radians(9)
foil = []
for xc, zc in airfoil():
    zc = -zc
    xr = -(xc * cos(WA)) - zc * sin(WA) * 0
    zr = zc + xc * sin(WA)
    foil.append((WX + xr, WZ + zr))
prism("Rear_Wing", foil[::-1], -0.84, 0.84, axis="Y", mat=M["carbon"], smooth=True)
for side, tag in ((1, "L"), (-1, "R")):
    ep = [(WX + 0.06, WZ + 0.05), (WX - 0.40, WZ + 0.12), (WX - 0.42, WZ - 0.12), (WX - 0.02, WZ - 0.10)]
    prism("Wing_Endplate_" + tag, ep, side * 0.84, side * 0.855, axis="Y", mat=M["carbon"], bevel=0.004)
    pv = [(WX - 0.10, 0.80), (WX - 0.24, 0.80), (WX - 0.22, WZ), (WX - 0.14, WZ)]
    prism("Wing_Pylon_" + tag, pv, side * 0.40 - 0.012, side * 0.40 + 0.012, axis="Y", mat=M["carbon"], bevel=0.004)

# mirrors
for side, tag in ((1, "L"), (-1, "R")):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        sx = 0.13 if x > 0 else 0.06
        v.co = Vector((x * sx, y * 0.075, z * 0.05 * (1.0 if z > 0 else 0.8)))
    me = bpy.data.meshes.new("Mirror_" + tag); bm.to_mesh(me); bm.free()
    mo = bpy.data.objects.new("Mirror_" + tag, me); coll("Car").objects.link(mo)
    me.materials.append(M["paint"]); set_smooth(mo)
    mo.location = (0.80, side * 1.04, 0.86)
    gl = lathe("Mirror_Glass_" + tag, [(0.0, 0.0), (0.045, 0.0), (0.045, 0.004), (0.0, 0.004)], seg=24, mat=M["mirror"])
    gl.scale = (1.0, 1.0, 0.8); gl.rotation_euler = (0, 0, pi / 2); gl.location = (0.745, side * 1.04, 0.86)
    tube_curve("Mirror_Stalk_" + tag, [(0.86, side * 0.84, 0.74), (0.85, side * 0.92, 0.80), (0.82, side * 1.00, 0.85)],
               0.012, M["carbon"])

# interior
for side, tag in ((1, "L"), (-1, "R")):
    seat = box("Seat_" + tag, -0.55, -0.15, side * 0.35 - 0.24, side * 0.35 + 0.24, 0.31, 0.42, M["leather"], subsurf=2)
    back = box("Seat_Back_" + tag, -0.62, -0.50, side * 0.35 - 0.24, side * 0.35 + 0.24, 0.34, 0.98, M["leather"], subsurf=2)
    back.rotation_euler = (0, math.radians(-18), 0)
    back.location = (-0.16, 0, 0.12)
box("Dashboard", 0.45, 0.95, -0.72, 0.72, 0.55, 0.72, M["leather"], subsurf=2)
sw = lathe("Steering_Wheel", [(0.17 + 0.016*cos(t), 0.016*sin(t)) for t in [2*pi*i/10 for i in range(10)]],
           seg=36, mat=M["leather"])
sw.rotation_euler = (0, math.radians(-65), pi / 2)
sw.location = (0.40, 0.36, 0.74)

# wheels
build_wheel("Wheel_FL", FRONT_AXLE, 1, math.radians(12), 0.130)
build_wheel("Wheel_FR", FRONT_AXLE, -1, math.radians(12), 0.130)
build_wheel("Wheel_RL", REAR_AXLE, 1, 0.0, 0.155)
build_wheel("Wheel_RR", REAR_AXLE, -1, 0.0, 0.155)

# ----------------------------------------------------------------------------- studio
def build_stage():
    st = "Studio"
    # floor with radial falloff
    fl = mesh_obj("Studio_Floor", [(-30,-30,0),(30,-30,0),(30,30,0),(-30,30,0)], [(0,1,2,3)], None, st, smooth=False)
    fm = bpy.data.materials.new("Studio_Floor_Mat"); fm.use_nodes = True
    nt = fm.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "LENGTH"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 2.0; mr.inputs["From Max"].default_value = 11.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.06, 0.06, 0.065, 1)
    ramp.color_ramp.elements[1].color = (0.004, 0.004, 0.005, 1)
    nt.links.new(tc.outputs["Object"], vm.inputs[0])
    nt.links.new(vm.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Specular IOR Level"].default_value = 0.3
    fl.data.materials.append(fm)

    def area(name, loc, size, size_y, power, target=(0, 0, 0.5), color=(1, 1, 1), spec=1.0):
        ld = bpy.data.lights.new(name, "AREA"); ld.shape = "RECTANGLE"
        ld.size = size; ld.size_y = size_y; ld.energy = power; ld.color = color
        if hasattr(ld, "use_contact_shadow"): ld.use_contact_shadow = True
        ld.specular_factor = spec
        lo = bpy.data.objects.new(name, ld); coll(st).objects.link(lo)
        lo.location = loc
        d = Vector(target) - Vector(loc)
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return lo
    area("Key_Light", (0.0, 0.0, 5.5), 6.0, 2.5, 1500, target=(0, 0, 0), spec=0.35)
    area("Fill_Light", (5.0, -5.5, 2.4), 3.0, 2.0, 700)
    area("Rim_Light", (-5.5, 4.0, 3.0), 3.0, 1.5, 1400)
    area("Kicker_Light", (-1.0, -6.5, 1.0), 4.0, 1.0, 400)

    # emissive softboxes for reflections (outside the camera frame)
    sm = material("Softbox_Emit", (1, 1, 1), emit=(1, 1, 1), strength=4.0)
    for i, (loc, rot, sx, sy) in enumerate([((0, 1.3, 4.2), (0, 0, 0), 3.5, 0.12),
                                             ((0, -1.3, 4.2), (0, 0, 0), 3.5, 0.12),
                                             ((2.0, -7.5, 3.4), (math.radians(65), 0, 0), 3.0, 0.5)]):
        sb = mesh_obj("Softbox_%d" % (i + 1), [(-sx,-sy,0),(sx,-sy,0),(sx,sy,0),(-sx,sy,0)], [(0,1,2,3)], sm, st, smooth=False)
        sb.location = loc; sb.rotation_euler = rot

    world = bpy.data.worlds.new("Studio_World"); SCENE.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.010, 0.010, 0.012, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

    cam_d = bpy.data.cameras.new("Camera"); cam_d.lens = 46
    cam = bpy.data.objects.new("Camera", cam_d); coll(st).objects.link(cam)
    cam.location = (6.6, -5.1, 1.10)
    tgt = Vector((0.05, 0.0, 0.52))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    SCENE.camera = cam

    try:
        pd = bpy.data.lightprobes.new("Reflection_Probe", "CUBE")
        po = bpy.data.objects.new("Reflection_Probe", pd); coll(st).objects.link(po)
        po.location = (0, 0, 1.0); pd.influence_distance = 12.0
    except Exception as e:
        print("probe failed", e)

build_stage()

# ----------------------------------------------------------------------------- render settings
r = SCENE.render
r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in
           bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
ee = SCENE.eevee
for k, v in dict(taa_render_samples=48, use_gtao=True, gtao_distance=0.5, use_ssr=True, use_ssr_refraction=True,
                 ssr_quality=0.5, use_soft_shadows=True, shadow_cube_size="2048", shadow_cascade_size="2048",
                 use_bloom=True, bloom_threshold=6.0, bloom_intensity=0.01).items():
    if hasattr(ee, k):
        try: setattr(ee, k, v)
        except Exception as e: print("eevee setting", k, e)
try:
    SCENE.view_settings.view_transform = "AgX"
    SCENE.view_settings.look = "AgX - Medium High Contrast"
except Exception as e:
    print("colour management:", e)

def bake_probes():
    try:
        bpy.ops.scene.light_cache_bake()
        print("light cache baked")
    except Exception as e:
        print("light cache bake failed:", e)

def stats():
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in SCENE.objects if o.type in ("MESH", "CURVE") and not o.hide_render
            and o.users_collection[0].name == "Car"]
    polys = 0
    for o in objs:
        e = o.evaluated_get(dg)
        try:
            me = e.to_mesh(); polys += len(me.polygons); e.to_mesh_clear()
        except Exception: pass
    return len(objs), polys

def render(path, w, h, samples):
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    ee.taa_render_samples = samples
    r.image_settings.file_format = "PNG"
    r.filepath = path
    bpy.ops.render.render(write_still=True)

n_obj, n_poly = stats()
print("BUILD DONE: %d car objects, %d polygons, %.1fs" % (n_obj, n_poly, time.time() - T0))

if "--check" in ARGS:
    n = int(ARGS[ARGS.index("--check") + 1])
    os.makedirs(os.path.join(HERE, "checks"), exist_ok=True)
    bake_probes()
    render(os.path.join(HERE, "checks", "check_%02d.png" % n), 960, 540, 32)
    # extra orthographic side view for the same check
    sd = bpy.data.cameras.new("Check_Side"); sd.type = "ORTHO"; sd.ortho_scale = 5.4
    sc = bpy.data.objects.new("Check_Side", sd); coll("Studio").objects.link(sc)
    sc.location = (0.0, -10.0, 0.6); sc.rotation_euler = (pi / 2, 0, 0)
    main_cam = SCENE.camera; SCENE.camera = sc
    render(os.path.join(HERE, "checks", "check_%02d_side.png" % n), 960, 540, 16)
    SCENE.camera = main_cam; bpy.data.objects.remove(sc)
if "--final" in ARGS:
    bake_probes()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "model.blend"))
    render(os.path.join(HERE, "final.png"), 1920, 1080, 96)
print("TOTAL %.1fs" % (time.time() - T0))
