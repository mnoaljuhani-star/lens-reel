"""The hospital as ONE connected 3D set, laid out in metres.

    Lobby      x[-6, 6]    y[0, 11]   (entrance doors on y=0)
    Corridor   x[-1.3,1.3] y[11, 27]
    Exam room  x[-6.3,-1.3] y[12, 17.5]  door on corridor wall at y=14
    Patient rm x[1.3, 6.8]  y[18, 23.5]  door on corridor wall at y=20.5

plus an exterior plate rig (projection-mapped photo of the building with
proxy geometry) far away at x=200 for the establishing shot.
"""
import math
import bpy
import bmesh
from mathutils import Vector
import lib
import props as pr
from lib import P, hexcol, mat

S = {}  # named scene objects / parts for the shots


def wall_mat():
    return mat('wall_cream', hexcol('#efe3d3'), 0.75, bump=0.06, bump_scale=90)


def wains_mat():
    return mat('wainscot_sky', P('sky'), 0.6, bump=0.08, bump_scale=90)


def spandrel(name, w, h_spring, top, t=0.22, material=None, N=24):
    """Wall piece filling the space above an arch (semicircle hole)."""
    bm = bmesh.new()
    r = w / 2
    inner, outer = [], []
    for i in range(N + 1):
        a = math.pi * i / N
        x, z = r * math.cos(a), r * math.sin(a)
        inner.append((x, h_spring + z))
        # ray from centre to rectangle [-r, r] x [0, top-h_spring]
        H = top - h_spring
        dx, dz = math.cos(a), math.sin(a)
        ts = []
        if abs(dx) > 1e-6:
            ts.append(r / abs(dx))
        if dz > 1e-6:
            ts.append(H / dz)
        tt = min(ts)
        outer.append((dx * tt, h_spring + dz * tt))
    vi = [bm.verts.new((x, 0, z)) for x, z in inner]
    vo = [bm.verts.new((x, 0, z)) for x, z in outer]
    for i in range(N):
        bm.faces.new((vi[i], vo[i], vo[i + 1], vi[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = lib._finish(bm, name, material or wall_mat(), False)
    md = ob.modifiers.new('sol', 'SOLIDIFY'); md.thickness = t; md.offset = 0
    return ob


def wall_run(name, p0, p1, H, openings=(), t=0.22, wainscot=0.95, rail=True, sconces=()):
    """Straight wall from p0 to p1 (2D) with openings [(center_dist, w, h, sill, kind)].

    The wall's room side is to the LEFT of p0->p1. kind: 'door' | 'window' | 'arch'.
    """
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
    d = (p1 - p0)
    L = d.length
    d.normalize()
    ang = math.atan2(d.y, d.x)
    root = lib.empty(name, tuple(p0), 0.2)
    root.rotation_euler = (0, 0, ang)
    pieces = []
    ops = sorted(openings, key=lambda o: o[0])
    cur = 0.0
    wm, wn = wall_mat(), wains_mat()

    def seg(a, b, z0, z1, wains=True):
        if b - a < 1e-3 or z1 - z0 < 1e-3:
            return
        pieces.append(lib.box('w', (b - a, t, z1 - z0), ((a + b) / 2, 0, (z0 + z1) / 2), material=wm))
        if wains and z0 < 0.01:
            pieces.append(lib.box('wn', (b - a, 0.02, wainscot), ((a + b) / 2, -t / 2 - 0.01, wainscot / 2), material=wn))
            pieces.append(lib.box('cap', (b - a, 0.04, 0.03), ((a + b) / 2, -t / 2 - 0.02, wainscot), material=pr.M()['cream'], bevel=0.01))
            pieces.append(lib.box('base', (b - a, 0.03, 0.1), ((a + b) / 2, -t / 2 - 0.015, 0.05), material=pr.M()['cream']))
    for c, w, h, sill, kind in ops:
        a, b = c - w / 2 - 0.09, c + w / 2 + 0.09
        seg(cur, a, 0, H)
        ww = w + 0.18
        if kind == 'window':
            seg(a, b, 0, sill)
            sp = spandrel('sp', ww, sill + h - w / 2, H, t)
            sp.location = (c, 0, 0)
            pieces.append(sp)
        else:
            sp = spandrel('sp', ww, h - w / 2, H, t)
            sp.location = (c, 0, 0)
            pieces.append(sp)
        cur = b
    seg(cur, L, 0, H)
    for o in pieces:
        o.parent = root
    if rail:
        # handrails between openings
        cur = 0.3
        for c, w, h, sill, kind in ops + [(L + 0.4, 0, 0, 0, 'end')]:
            a = c - w / 2 - 0.3
            if a - cur > 0.8:
                hr, _ = pr.handrail('rail', a - cur)
                hr.parent = root
                hr.location = ((a + cur) / 2, -t / 2, 0.92)
            cur = c + w / 2 + 0.3
    for x in sconces:
        sc, _ = pr.sconce('sconce')
        sc.parent = root
        sc.location = (x, -t / 2, 1.95)
    return root


def place_on_wall(obj, wall_root, dist, z, out=0.11):
    obj.parent = wall_root
    obj.location = (dist, -out, z)
    return obj


def floor_ceiling(name, x0, x1, y0, y1, H, floor_m, lights_grid=(2.0, 2.0)):
    o = [lib.box(name + '_floor', (x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, -0.05), material=floor_m),
         lib.box(name + '_ceil', (x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, H + 0.05),
                 material=mat('ceiling', hexcol('#f2ebe2'), 0.9))]
    gx, gy = lights_grid
    nx = max(1, int((x1 - x0) / gx))
    ny = max(1, int((y1 - y0) / gy))
    for i in range(nx):
        for j in range(ny):
            x = x0 + (i + 0.5) * (x1 - x0) / nx
            y = y0 + (j + 0.5) * (y1 - y0) / ny
            dl, _ = pr.ceiling_light('dl')
            dl.location = (x, y, H)
    return o


def area_light(name, loc, size=(1, 1), power=200, rot=(0, 0, 0), color=(1, 0.97, 0.92)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size, ld.size_y = size
    ld.energy = power
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    lib.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def cove(name, loc, length, axis='x', H=0.0):
    m = lib.emission_mat('cove', hexcol('#fff3e0'), 5.0)
    if axis == 'x':
        return lib.box(name, (length, 0.04, 0.02), loc, material=m)
    return lib.box(name, (0.04, length, 0.02), loc, material=m)


# ====================================================================== lobby
def build_lobby():
    lib.set_collection(lib.collection('Set_Lobby', lib.collection('Sets')))
    m = pr.M()
    H = 3.4
    floor_ceiling('lobby', -6, 6, 0, 11, H, lib.marble_mat())
    # front wall with entrance double doors
    front = wall_run('front_wall', (6, 0), (-6, 0), H, [(6.0, 2.0, 3.0, 0, 'door')], sconces=(3.2, 8.8), rail=False)
    door, dp = pr.arched_door('entrance', 2.0, 3.0, double=True, col='sky')
    door.location = (0, 0, 0)
    door.rotation_euler = (0, 0, math.pi)  # leaves open inward (+Y)
    S['entrance'] = door
    S['entrance_parts'] = dp
    # bright outdoors behind the entrance
    out = lib.box('outdoors', (6, 0.05, 5), (0, -2.5, 2.2), material=pr.backdrop_mat('plaza'))
    # left wall with tall arched windows
    left = wall_run('left_wall', (-6, 0), (-6, 11), H,
                    [(2.2, 1.4, 2.6, 0.45, 'window'), (4.7, 1.4, 2.6, 0.45, 'window'),
                     (7.2, 1.4, 2.6, 0.45, 'window'), (9.6, 1.4, 2.6, 0.45, 'window')], rail=False)
    for i, d in enumerate((2.2, 4.7, 7.2, 9.6)):
        w, _ = pr.arched_window('win', 1.4, 2.6, 0.45)
        w.parent = left
        w.location = (d, 0, 0)
        # daylight through each window
        al = area_light(f'win_light{i}', (-5.7, d, 1.9), (1.2, 2.0), 260, (0, math.radians(-90), 0), (0.92, 0.97, 1.0))
    # sconces between windows
    for d in (3.45, 5.95, 8.4):
        sc, _ = pr.sconce('sconce')
        place_on_wall(sc, left, d, 2.0, 0.11)
    # right wall: two doors + art + sconces
    right = wall_run('right_wall', (6, 11), (6, 0), H, [(2.5, 1.1, 2.3, 0, 'door'), (8.0, 1.1, 2.3, 0, 'door')],
                     sconces=(4.2, 6.3, 9.6))
    for d in (2.5, 8.0):
        dr, _ = pr.arched_door('side_door', 1.1, 2.3)
        dr.parent = right
        dr.location = (d, 0, 0)
    art, _ = pr.wall_art('art', 0.6, 0.8)
    place_on_wall(art, right, 5.25, 1.75, 0.13)
    # back wall: corridor arch + reception feature wall
    back = wall_run('back_wall', (-6, 11), (6, 11), H, [(6.0, 2.6, 3.0, 0, 'arch')], sconces=(1.5, 4.3), rail=False)
    S['corridor_arch'] = back
    # reception: curved soffit + arched blue panels + desk
    desk, _ = pr.reception_desk('reception', 2.4, 100, 1.08)
    desk.location = (3.3, 7.3, 0)
    S['desk'] = desk
    for i in range(4):
        x = 1.95 + i * 0.9
        pnl = lib.box('panel', (0.8, 0.08, 2.2), (x, 10.86, 1.35), material=mat('panel_sky', P('sky'), 0.55, bump=0.35, bump_scale=40), bevel=0.02)
        arc = lib.torus('panel_arch', 0.4, 0.025, (x, 10.81, 2.45), (math.pi / 2, 0, 0), material=m['cream'], seg=24, mseg=8, arc=math.pi)
        cap = lib.sphere('panel_top', 0.4, (x, 10.86, 2.45), (1, 0.1, 1), material=mat('panel_sky', P('sky')), seg=24, rings=12)
        for sx in (-1, 1):
            lib.box('panel_edge', (0.03, 0.06, 2.2), (x + 0.4 * sx, 10.8, 1.35), material=m['cream'])
    soffit = lib.torus('soffit', 2.6, 0.12, (3.3, 9.4, H - 0.18), (0, 0, 0), (1, 0.75, 0.6), mat('soffit_sky', P('sky'), 0.5), 64, 10)
    cove(('soffit_glow'), (3.3, 7.6, H - 0.26), 3.6)
    area_light('desk_light', (3.3, 7.8, H - 0.3), (3.0, 1.5), 260, (0, 0, 0))
    # desk dressing (top surface z=1.09); inner work shelf z=0.76 (receptionist side +Y)
    mon, _ = pr.monitor('monitor'); pr.place(mon, (2.45, 7.5, 1.09), 180 - 35)
    kb, _ = pr.keyboard('keyboard'); pr.place(kb, (3.05, 7.62, 1.09), 180)
    ph, php = pr.telephone('phone'); pr.place(ph, (3.78, 7.55, 1.09), 200)
    S['phone'] = ph; S['handset'] = php['handset']
    lp, _ = pr.desk_lamp('lamp'); pr.place(lp, (1.75, 7.7, 1.09), 160)
    bd, _ = pr.binders('binders'); pr.place(bd, (2.0, 7.45, 1.09), 20)
    fl, _ = pr.hydrangea('desk_flowers', ('pink', 'pink2'), 0.12, seed=3); pr.place(fl, (4.6, 7.65, 1.09), 0)
    pc, _ = pr.pen_cup('pencup'); pr.place(pc, (4.15, 7.45, 1.09), 0)
    fo, _ = pr.folder('patient_file'); pr.place(fo, (2.78, 7.62, 1.1), 180)
    S['file'] = fo
    # waiting area (left/centre)
    for cy in (3.6, 7.2):
        t, _ = pr.fluted_table('table', 0.42, 0.42); pr.place(t, (-3.2, cy, 0), 0)
        fl, _ = pr.hydrangea('table_flowers', ('blue', 'hwhite') if cy < 5 else ('pink', 'pink2'), 0.1, seed=int(cy)); pr.place(fl, (-3.25, cy + 0.05, 0.44), 0)
        bk, _ = pr.books('books'); pr.place(bk, (-3.0, cy - 0.12, 0.44), 15)
        for (dx, dy, rz) in ((-1.15, -0.45, 90), (-1.15, 0.45, 90), (1.15, -0.45, -90), (1.15, 0.45, -90)):
            ch, _ = pr.armchair('armchair')
            pr.place(ch, (-3.2 + dx, cy + dy, 0), rz)
            S.setdefault('chairs', []).append(ch)
    tx, _ = pr.tissue_box('tissues'); pr.place(tx, (-3.45, 3.35, 0.44), 10)
    # plants
    for (x, y, k, h) in ((-5.4, 0.6, 'fig', 1.6), (5.3, 0.7, 'banana', 1.5), (-5.4, 10.3, 'fig', 1.7),
                         (1.5, 9.9, 'banana', 1.3), (-1.8, 10.4, 'fig', 1.4)):
        p, _ = pr.plant('plant', h, 0.22, seed=int(x * 10 + y), kind=k)
        pr.place(p, (x, y, 0), 0)
    # soft fill from the ceiling
    for (x, y) in ((-3, 3), (-3, 8), (2.5, 3), (0, 6)):
        area_light('lobby_fill', (x, y, H - 0.05), (2.0, 2.0), 140)


# ====================================================================== corridor
def build_corridor():
    lib.set_collection(lib.collection('Set_Corridor', lib.collection('Sets')))
    m = pr.M()
    H = 2.9
    o = floor_ceiling('corr', -1.3, 1.3, 11, 27, H, pr.M()['white'], (2.6, 1.8))
    o[0].data.materials[0] = lib.stripe_floor_mat('corr_floor', '#efe8e1', '#a9cdd6', 1.8, 0.3)
    # ceiling cove beams like the ref
    for sx in (-1, 1):
        lib.box('beam', (0.25, 16, 0.12), (1.15 * sx, 19, H - 0.06), material=mat('beam_sky', P('sky'), 0.5))
        cove('cove', (0.98 * sx, 19, H - 0.13), 16, 'y')
    # left wall: (seen from inside corridor, room side to the left of p0->p1 => walk +y on x=-1.3)
    lw = wall_run('corr_left', (-1.3, 11), (-1.3, 27), H,
                  [(3.0, 1.1, 2.3, 0, 'door'), (8.0, 1.1, 2.3, 0, 'door'), (12.0, 1.1, 2.3, 0, 'door')],
                  sconces=(1.4, 5.5, 10.0, 14.6))
    rw = wall_run('corr_right', (1.3, 27), (1.3, 11), H,
                  [(11.5, 1.1, 2.3, 0, 'door'), (6.5, 1.1, 2.3, 0, 'door'), (2.5, 1.1, 2.3, 0, 'door')],
                  sconces=(1.2, 4.5, 9.0, 14.0))
    doors = {}
    for wall, dists, side in ((lw, (3.0, 8.0, 12.0), 'L'), (rw, (11.5, 6.5, 2.5), 'R')):
        for d in dists:
            dr, dp = pr.arched_door('cdoor', 1.1, 2.3)
            dr.parent = wall
            dr.location = (d, 0, 0)
            y = (11 + d) if side == 'L' else (27 - d)
            doors[(side, round(y, 1))] = (dr, dp)
    S['corr_doors'] = doors
    # art + sanitizers
    for wall, d in ((lw, 6.5), (rw, 8.8), (rw, 13.0)):
        a, _ = pr.wall_art('art', 0.45, 0.6, 'eye' if d > 8 else 'abstract')
        place_on_wall(a, wall, d, 1.7, 0.13)
    sn, _ = pr.sanitizer('sanitizer'); place_on_wall(sn, lw, 4.2, 1.35, 0.11)
    # end double doors
    ew = wall_run('corr_end', (-1.3, 27), (1.3, 27), H, [(1.3, 1.6, 2.5, 0, 'door')], rail=False, wainscot=0.95)
    ed, edp = pr.arched_door('end_doors', 1.6, 2.5, double=True)
    ed.parent = ew; ed.location = (1.3, 0, 0)
    # bench + plants + cart
    b, _ = pr.bench('bench', 3); pr.place(b, (1.0, 18.0, 0), 90)
    fl, _ = pr.hydrangea('corr_flowers', ('pink', 'pink2'), 0.09, seed=8)
    pd, _ = pr.fluted_table('pedestal', 0.17, 0.68, pr.M()['cream'], pr.M()['cream'])
    pr.place(pd, (1.05, 16.4, 0), 0); pr.place(fl, (1.05, 16.4, 0.7), 0)
    for (x, y) in ((-1.0, 17.0), (1.0, 21.9), (-0.95, 25.6)):
        p, _ = pr.plant('plant', 0.9, 0.17, seed=int(y * 3), kind='banana')
        pr.place(p, (x, y, 0), 0)
    c, _ = pr.nurse_cart('cart'); pr.place(c, (-0.95, 21.2, 0), 90)
    S['cart'] = c
    for y in (13, 16, 19, 22, 25):
        area_light('corr_fill', (0, y, H - 0.05), (1.6, 1.6), 70)


# ====================================================================== exam room
def build_exam():
    lib.set_collection(lib.collection('Set_Exam', lib.collection('Sets')))
    m = pr.M()
    H = 2.9
    floor_ceiling('exam', -6.3, -1.3, 12, 17.5, H, lib.marble_mat('marble_exam', '#ece3dc', '#d6c9bf', 0.6, 1.0), (2.5, 2.7))
    # walls (room interior on the left of the run)
    w1 = wall_run('exam_s', (-1.3, 12), (-6.3, 12), H, [], sconces=(2.5,))
    w2 = wall_run('exam_w', (-6.3, 12), (-6.3, 17.5), H, [], rail=False)
    w3 = wall_run('exam_n', (-6.3, 17.5), (-1.3, 17.5), H, [(2.6, 1.5, 2.2, 0.55, 'window')], rail=False)
    win, _ = pr.arched_window('exam_window', 1.5, 2.2, 0.55, 'garden')
    win.parent = w3; win.location = (2.6, 0, 0)
    area_light('exam_win', (-3.7, 17.2, 1.7), (1.4, 1.8), 220, (math.radians(-90), 0, 0), (0.93, 0.97, 1.0))
    # blue feature wall + arched shelving niche on the west wall
    lib.box('feature', (0.04, 5.0, H), (-6.17, 14.75, H / 2), material=mat('paint_sky', P('sky')))
    niche_x = -6.1
    for i, y in enumerate((13.0,)):
        lib.box('niche_back', (0.02, 1.2, 2.0), (niche_x + 0.02, y, 1.6), material=mat('niche_warm', hexcol('#efe6da'), 0.7))
        lib.torus('niche_arch', 0.62, 0.06, (niche_x + 0.06, y, 2.6), (math.pi / 2, 0, math.pi / 2), material=m['skydeep'], seg=32, mseg=8, arc=math.pi)
        for z in (1.3, 1.75, 2.2):
            lib.box('shelf', (0.3, 1.2, 0.03), (niche_x + 0.15, y, z), material=m['skydeep'])
            cove('shelf_glow', (niche_x + 0.06, y, z - 0.02), 1.1, 'y')
        em, _ = pr.eye_model('eyemodel'); pr.place(em, (niche_x + 0.15, y - 0.3, 1.32), -90)
        for k in range(4):
            lib.box('book', (0.18, 0.045, 0.27), (niche_x + 0.14, y + 0.12 + k * 0.05, 1.885), material=(m['ivory'], m['skydeep'])[k % 2], bevel=0.005)
        box_, _ = pr.tissue_box('jar'); pr.place(box_, (niche_x + 0.15, y + 0.3, 1.32), 0)
    # counter with monitor
    lib.box('counter', (0.6, 2.2, 0.9), (-5.95, 15.6, 0.45), material=m['cream'], bevel=0.02)
    lib.box('counter_top', (0.65, 2.25, 0.04), (-5.95, 15.6, 0.92), material=pr.M()['marbletop'], bevel=0.01)
    for k in range(3):
        lib.box('drawer', (0.01, 0.62, 0.22), (-5.64, 14.9 + k * 0.7, 0.62), material=m['sky'], bevel=0.008)
        lib.sphere('knob', 0.02, (-5.62, 14.9 + k * 0.7, 0.66), material=m['gold'], seg=10, rings=6)
    mon, _ = pr.monitor('exam_monitor'); pr.place(mon, (-5.95, 15.9, 0.94), -90)
    fl, _ = pr.hydrangea('exam_flowers', ('pink', 'pink2'), 0.09, seed=12); pr.place(fl, (-5.95, 16.45, 0.94), 0)
    # the exam station: patient faces -X? -> keep simple: patient faces -Y
    ch, _ = pr.exam_chair('exam_chair'); pr.place(ch, (-3.8, 15.2, 0), 0)
    sl, slp = pr.slit_lamp('slitlamp'); pr.place(sl, (-3.8, 14.42, 0), 180)
    st, _ = pr.stool('stool'); pr.place(st, (-3.8, 13.85, 0), 0)
    ph, php = pr.phoropter('phoropter', 0.85, 0.57); pr.place(ph, (-4.45, 15.5, 0), 0)
    php['arm'].rotation_euler = (0, 0, math.radians(160))  # parked away
    S.update(exam_chair=ch, slitlamp=sl, slitlamp_parts=slp, stool=st, phoropter=ph, phoropter_parts=php)
    # door on the corridor side is the corridor's door at y=14 (left wall)
    area_light('exam_fill', (-3.8, 14.5, H - 0.05), (2.5, 2.5), 200)
    area_light('exam_fill2', (-2.2, 13, H - 0.05), (1.2, 1.2), 70)
    for (x, y) in ((-1.75, 17.0),):
        p, _ = pr.plant('plant', 1.1, 0.18, seed=5, kind='fig'); pr.place(p, (x, y, 0), 0)


# ====================================================================== patient room
def build_patient_room():
    lib.set_collection(lib.collection('Set_Room', lib.collection('Sets')))
    m = pr.M()
    H = 2.9
    floor_ceiling('room', 1.3, 6.8, 18, 23.5, H, lib.marble_mat('marble_room', '#efe8e3', '#dcd1c9', 0.55, 1.0), (2.7, 2.7))
    w1 = wall_run('room_n', (1.3, 23.5), (6.8, 23.5), H, [(3.4, 1.6, 2.2, 0.55, 'window')], rail=False)
    win, _ = pr.arched_window('room_window', 1.6, 2.2, 0.55, 'garden')
    win.parent = w1; win.location = (3.4, 0, 0)
    area_light('room_win', (4.7, 23.2, 1.7), (1.5, 1.8), 260, (math.radians(-90), 0, 0), (0.93, 0.97, 1.0))
    w2 = wall_run('room_e', (6.8, 23.5), (6.8, 18), H, [], rail=False)
    w3 = wall_run('room_s', (6.8, 18), (1.3, 18), H, [], rail=False, sconces=(1.5,))
    # vertical panelled headwall behind the bed
    for i in range(6):
        lib.box('headpanel', (0.04, 0.42, 2.3), (6.66, 19.95 + i * 0.44, 1.15), material=mat('panel_sky', P('sky')), bevel=0.01)
    lib.box('headunit', (0.12, 2.3, 0.22), (6.6, 21.05, 1.45), material=m['cream'], bevel=0.04)
    lib.box('headunit_band', (0.13, 2.3, 0.06), (6.6, 21.05, 1.42), material=m['skydeep'])
    for k, c in enumerate(('#ffffff', '#e0b43c', '#6fb1b4', '#ffffff')):
        lib.cyl('outlet', 0.03, 0.03, 0.02, (6.53, 20.4 + k * 0.25, 1.47), (0, math.pi / 2, 0), material=mat('outlet' + c, hexcol(c), 0.4))
    cove('headglow', (6.55, 21.05, 1.33), 2.2, 'y')
    bed, bp = pr.hospital_bed('bed'); pr.place(bed, (5.55, 21.05, 0), -90)
    S['bed'] = bed; S['blanket'] = bp['blanket']
    ns, _ = pr.nightstand('nightstand'); pr.place(ns, (6.3, 22.6, 0), -90)
    fl, _ = pr.hydrangea('room_flowers', ('pink', 'pink2'), 0.1, seed=21); pr.place(fl, (6.3, 22.55, 0.71), 0)
    tb, _ = pr.tissue_box('tissues'); pr.place(tb, (6.25, 22.25, 0.71), 0)
    lp, _ = pr.desk_lamp('room_lamp'); pr.place(lp, (6.35, 22.8, 0.71), -90)
    iv, _ = pr.iv_pole('iv'); pr.place(iv, (6.1, 19.7, 0), 0)
    vm, _ = pr.vitals_monitor('vitals'); pr.place(vm, (6.5, 19.95, 1.62), -90)
    ac, _ = pr.armchair('visitor_chair'); pr.place(ac, (3.35, 22.6, 0), 130)
    S['visitor_chair'] = ac
    # window curtains (turquoise) + privacy curtain on a track (drawn for a wipe)
    for x0, flip in ((2.8, 1), (6.0, -1)):
        c = pr.curtain('win_curtain', 0.9, 2.6, 7)
        c.location = (x0 + (0 if flip > 0 else 0), 23.3, 0.0)
        c.scale = (flip, 1, 1)
    priv = pr.curtain('privacy', 3.2, 2.55, 16, pr.M()['curtain_cream'])
    priv.location = (2.3, 18.6, 0.2)
    priv.rotation_euler = (0, 0, math.radians(90))
    priv.scale = (0.12, 1, 1)
    S['privacy'] = priv
    lib.box('track', (0.04, 4.8, 0.03), (2.3, 20.9, 2.78), material=m['steel'])
    area_light('room_fill', (4.4, 20.8, H - 0.05), (2.5, 2.5), 220)
    p, _ = pr.plant('plant', 1.2, 0.2, seed=31, kind='fig'); pr.place(p, (1.85, 23.0, 0), 0)


# ====================================================================== exterior plate rig
def build_exterior(plate_path, origin=(200.0, 0.0, 0.0)):
    """Camera-projection rig: the supplied exterior painting is projected from a
    'plate' camera onto a ground plane + facade plane, so the shot camera can
    push in with real parallax and 3D characters can walk on (and cast
    shadows onto) the plaza."""
    lib.set_collection(lib.collection('Set_Exterior', lib.collection('Sets')))
    ox, oy, oz = origin
    img = bpy.data.images.load(plate_path, check_existing=True)
    # plate camera
    cd = bpy.data.cameras.new('plate_cam')
    cd.lens = 26.0
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 36.0
    pc = bpy.data.objects.new('plate_cam', cd)
    lib.link(pc)
    pitch = math.radians(-6.0)
    Hc = 2.2
    pc.location = (ox, oy - 8.0, Hc)
    pc.rotation_euler = (math.pi / 2 + pitch, 0, 0)
    S['plate_cam'] = pc
    # building base row in the image (fraction from the bottom); find distance
    base_v = 1.0 - 1150 / 2000.0  # 0..1 from bottom
    vfov = 2 * math.atan(18.0 / cd.lens)
    ang = pitch + (base_v - 0.5) * vfov  # angle of the ray below horizontal (approx.)
    ang = math.atan(math.tan(pitch) + (base_v - 0.5) * 2 * math.tan(vfov / 2))
    D = Hc / max(0.02, -math.tan(ang)) if ang < 0 else 60.0
    S['plate_base_dist'] = D
    # proxy geometry: subdivided ground + facade
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=40, y_segments=40, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * 30
        v.co.y = (v.co.y + 1) / 2 * (D + 0.5) - 0.5
    ground = lib._finish(bm, 'plate_ground', None, False, loc=(ox, oy - 8.0 + 0.0, 0.0))
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=30, y_segments=30, size=1.0)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        v.co.x = x * 40
        v.co.z = (y + 1) / 2 * 45
        v.co.y = 0
    facade = lib._finish(bm, 'plate_facade', None, False, loc=(ox, oy - 8.0 + D, 0.0))
    # extend ground under the camera
    m = plate_mat(img)
    for ob in (ground, facade):
        ob.data.materials.append(m)
        uvp = ob.modifiers.new('proj', 'UV_PROJECT')
        ob.data.uv_layers.new(name='UVMap')
        uvp.uv_layer = 'UVMap'
        uvp.projector_count = 1
        uvp.projectors[0].object = pc
        uvp.aspect_x = img.size[0]
        uvp.aspect_y = img.size[1]
    S['plate_ground'] = ground
    # sun for the characters, matched to the painting (soft, warm, from front-left)
    sd = bpy.data.lights.new('ext_sun', 'SUN')
    sd.energy = 3.2
    sd.angle = math.radians(8)
    sd.color = (1.0, 0.95, 0.86)
    sun = bpy.data.objects.new('ext_sun', sd)
    lib.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-145))
    S['ext_sun'] = sun
    return pc


def plate_mat(img):
    """Projected painting, darkened only where 3D characters cast shadow."""
    m = bpy.data.materials.new('plate')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'EXTEND'
    nt.links.new(uv.outputs[0], tex.inputs['Vector'])
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
    dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB')
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(s2r.outputs['Color'], bw.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.35
    mr.inputs['From Max'].default_value = 1.2
    mr.inputs['To Min'].default_value = 0.55
    mr.inputs['To Max'].default_value = 1.0
    nt.links.new(bw.outputs[0], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    nt.links.new(tex.outputs['Color'], mul.inputs[6])
    nt.links.new(mr.outputs['Result'], mul.inputs[7])
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(mul.outputs[2], em.inputs['Color'])
    em.inputs['Strength'].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    m['shadow_map_range'] = True
    return m


def build_all(plate_path):
    build_lobby()
    build_corridor()
    build_exam()
    build_patient_room()
    build_exterior(plate_path)
    lib.set_collection(None)
    return S
