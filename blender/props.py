"""Miniature-style furniture and medical props (all procedural).

Every builder models around the origin (floor at z=0, front = -Y) and
returns (root_empty, parts) so shots can place it and animate named parts.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix
import lib
from lib import P, hexcol, mat


def M():
    """Shared material set."""
    return dict(
        fabric=mat('fabric_turq', P('turq_fabric'), 0.85, sheen=0.9, bump=0.55, bump_scale=420),
        fabric_sky=mat('fabric_sky', P('sky'), 0.85, sheen=0.9, bump=0.5, bump_scale=420),
        leather=mat('leather_turq', hexcol('#6faab0'), 0.45, coat=0.3, bump=0.15, bump_scale=120),
        cream=mat('lacquer_cream', P('cream'), 0.3, coat=0.4),
        ivory=mat('ceramic_ivory', P('ivory'), 0.2, coat=0.8),
        white=mat('paint_white', P('white'), 0.45),
        sky=mat('paint_sky', P('sky'), 0.55, bump=0.08, bump_scale=60),
        skydeep=mat('paint_skydeep', P('sky_deep'), 0.5),
        navy=mat('paint_navy', P('navy'), 0.45),
        gold=mat('gold', P('gold'), 0.25, metal=1.0),
        wood=mat('wood_legs', P('wood'), 0.45, coat=0.3),
        steel=mat('steel', hexcol('#c9ccd1'), 0.2, metal=1.0),
        black=mat('soft_black', hexcol('#1e1d1c'), 0.35),
        rubber=mat('rubber', hexcol('#2b2b2b'), 0.7),
        glass=mat('glass', (0.85, 0.93, 0.95, 1), 0.02, alpha=0.25),
        marbletop=mat('marble_top', hexcol('#efe7de'), 0.15, coat=0.6),
        leaf=mat('leaf', P('leaf'), 0.5, sss=0.2),
        leaf2=mat('leaf2', P('leaf_dark'), 0.5, sss=0.2),
        pink=mat('hydrangea_pink', P('pink'), 0.7, sss=0.3),
        pink2=mat('hydrangea_pink2', P('pink_deep'), 0.7, sss=0.3),
        blue=mat('hydrangea_blue', hexcol('#9eb7e6'), 0.7, sss=0.3),
        hwhite=mat('hydrangea_white', hexcol('#f3efe8'), 0.7, sss=0.3),
        paper=mat('paper', hexcol('#fbfaf6'), 0.8),
        screen=lib.emission_mat('screen_glow', hexcol('#eef4f6'), 1.2),
        screen_dark=mat('screen_dark', hexcol('#1b2a33'), 0.15, coat=1.0),
        bulb=lib.emission_mat('bulb', hexcol('#fff1d6'), 6.0),
        ceil_light=lib.emission_mat('ceil_light', hexcol('#fff6e8'), 9.0),
        sheet=mat('sheet', hexcol('#fbf9f5'), 0.85, sheen=0.6, bump=0.35, bump_scale=250),
        blanket=mat('blanket', hexcol('#6fb0b2'), 0.9, sheen=1.0, bump=0.9, bump_scale=160),
        curtain=mat('curtain', hexcol('#79b5b6'), 0.9, sheen=0.8, bump=0.4, bump_scale=300),
        curtain_cream=mat('curtain_cream', hexcol('#f3ede3'), 0.9, sheen=0.8, bump=0.4, bump_scale=300),
        liquid=mat('iv_liquid', (0.85, 0.93, 0.97, 1), 0.05, alpha=0.4),
        pinkbook=mat('book_pink', hexcol('#e7b1bd'), 0.6),
        bluebook=mat('book_blue', hexcol('#7fb6c6'), 0.6),
    )


def finish(name, objs, parts=None):
    root = lib.group(name, objs)
    return root, (parts or {})


def place(root, loc, rz=0.0):
    root.location = loc
    root.rotation_euler = (0, 0, math.radians(rz))
    return root


def _child(obj, parent):
    obj.parent = parent
    return obj


# ------------------------------------------------------------------ seating
def armchair(name='armchair', fabric=None):
    m = M()
    f = fabric or m['fabric']
    o = []
    o.append(lib.box('seat', (0.56, 0.56, 0.14), (0, 0, 0.42), material=f, bevel=0.05, seg=4))
    back = lib.box('back', (0.62, 0.16, 0.5), (0, 0.27, 0.72), (math.radians(-8), 0, 0), f, 0.07, 4)
    o.append(back)
    # cream shell wrapping arms + back
    for sx in (-1, 1):
        o.append(lib.box('arm', (0.1, 0.66, 0.32), (0.33 * sx, 0.02, 0.5), material=m['cream'], bevel=0.045, seg=4))
        o.append(lib.box('armpad', (0.07, 0.56, 0.05), (0.33 * sx, 0.0, 0.67), material=f, bevel=0.024, seg=3))
    o.append(lib.box('shell', (0.76, 0.1, 0.6), (0, 0.36, 0.66), (math.radians(-8), 0, 0), m['cream'], 0.045, 4))
    o.append(lib.box('base', (0.72, 0.66, 0.1), (0, 0.02, 0.33), material=m['cream'], bevel=0.03, seg=3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            o.append(lib.cyl('leg', 0.022, 0.014, 0.3, (0.3 * sx, 0.26 * sy, 0.0),
                             (math.radians(-8 * sy), math.radians(8 * sx), 0), material=m['wood'], seg=12))
    return finish(name, o)


def bench(name='bench', seats=3):
    m = M()
    o = []
    w = 0.55
    for i in range(seats):
        x = (i - (seats - 1) / 2) * w
        o.append(lib.box('seat', (0.5, 0.48, 0.08), (x, 0, 0.45), material=m['leather'], bevel=0.035, seg=3))
        o.append(lib.box('back', (0.5, 0.07, 0.42), (x, 0.24, 0.75), (math.radians(-10), 0, 0), m['leather'], 0.03, 3))
    for i in range(seats + 1):
        x = (i - seats / 2) * w
        o.append(lib.box('arm', (0.05, 0.5, 0.05), (x, 0, 0.62), material=m['cream'], bevel=0.02))
        o.append(lib.box('frame', (0.05, 0.05, 0.6), (x, -0.2, 0.32), material=m['cream'], bevel=0.02))
        o.append(lib.box('frame', (0.05, 0.05, 0.6), (x, 0.2, 0.32), material=m['cream'], bevel=0.02))
    o.append(lib.box('rail', (w * seats, 0.06, 0.05), (0, 0, 0.38), material=m['cream'], bevel=0.02))
    return finish(name, o)


def stool(name='stool'):
    m = M()
    o = [lib.cyl('seat', 0.22, 0.22, 0.09, (0, 0, 0.55), material=m['leather'], seg=32),
         lib.torus('rim', 0.215, 0.03, (0, 0, 0.59), material=m['leather'], seg=32, mseg=10),
         lib.cyl('post', 0.025, 0.025, 0.48, (0, 0, 0.08), material=m['steel']),
         lib.cyl('collar', 0.04, 0.04, 0.05, (0, 0, 0.5), material=m['gold'])]
    for i in range(5):
        a = 2 * math.pi * i / 5
        o.append(lib.box('foot', (0.26, 0.035, 0.03), (0.12 * math.cos(a), 0.12 * math.sin(a), 0.08), (0, 0, a), m['cream'], 0.012))
        o.append(lib.sphere('caster', 0.03, (0.25 * math.cos(a), 0.25 * math.sin(a), 0.03), material=m['rubber'], seg=12, rings=8))
    return finish(name, o)


# ------------------------------------------------------------------ tables & decor
def fluted_table(name='coffee_table', r=0.42, h=0.42, base_col=None, top_col=None):
    m = M()
    bc = base_col or m['fabric_sky']
    o = []
    o.append(lib.cyl('core', r * 0.78, r * 0.78, h - 0.06, (0, 0, 0.03), material=bc, seg=40))
    n = 28
    for i in range(n):
        a = 2 * math.pi * i / n
        o.append(lib.cyl('flute', 0.03, 0.03, h - 0.08, (r * 0.78 * math.cos(a), r * 0.78 * math.sin(a), 0.04),
                         material=bc, seg=10))
    o.append(lib.cyl('goldbase', r * 0.86, r * 0.86, 0.04, (0, 0, 0), material=m['gold'], seg=40))
    o.append(lib.cyl('top', r, r, 0.05, (0, 0, h - 0.02), material=top_col or m['marbletop'], seg=48))
    o.append(lib.torus('edge', r, 0.012, (0, 0, h + 0.005), material=m['gold'], seg=48, mseg=8))
    return finish(name, o)


def ribbed_vase(name, r=0.07, h=0.18, material=None, ribs=14):
    m = M()
    prof = []
    for k in range(13):
        t = k / 12
        rr = r * (0.55 + 0.6 * math.sin(math.pi * (0.15 + 0.8 * t))) * (1 - 0.3 * t * t)
        prof.append((rr, h * t))
    ob = lib.lathe(name, prof, 48, material=material or m['ivory'], cap_bottom=True)
    # ribs: modulate radius
    for v in ob.data.vertices:
        a = math.atan2(v.co.x, -v.co.y)
        k = 1 + 0.05 * abs(math.sin(ribs * a / 2))
        v.co.x *= k; v.co.y *= k
    lib.solidify(ob, 0.004)
    return ob


def hydrangea(name='flowers', colors=('pink', 'pink2'), r=0.13, vase=True, vase_h=0.16, seed=0):
    m = M()
    rng = random.Random(seed)
    o = []
    if vase:
        o.append(ribbed_vase('vase', 0.065, vase_h))
    heads = [(0, 0, vase_h + r * 0.75), (-r * 0.8, 0.02, vase_h + r * 0.45), (r * 0.8, -0.02, vase_h + r * 0.5),
             (0.0, -r * 0.6, vase_h + r * 0.4)]
    for hi, hcen in enumerate(heads):
        items = {c: [] for c in colors}
        hr = r * (0.75 if hi else 0.85)
        for i in range(70):
            u = rng.uniform(-0.2, 1); th = rng.uniform(0, 2 * math.pi)
            q = math.sqrt(1 - u * u)
            p = Vector((q * math.cos(th), q * math.sin(th), u)) * hr
            c = colors[rng.randrange(len(colors))]
            items[c].append((Vector(hcen) + p, hr * rng.uniform(0.16, 0.22), (1, 1, 0.6)))
        for c, it in items.items():
            o.append(lib.multi_ico(f'florets_{c}', it, m[c], 1))
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        o.append(lib.sphere('leaf', 1.0, (math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, vase_h + 0.02),
                            (0.05, 0.022, 0.006), (0.4, 0, a), m['leaf'], 12, 6))
    return finish(name, o)


def plant(name='plant', h=1.3, pot_r=0.2, seed=1, kind='fig'):
    m = M()
    rng = random.Random(seed)
    o = [ribbed_vase('pot', pot_r, pot_r * 2.2, m['ivory'], 18)]
    soil = lib.cyl('soil', pot_r * 0.8, pot_r * 0.8, 0.01, (0, 0, pot_r * 2.0), material=mat('soil', hexcol('#4a3a2c'), 0.9))
    o.append(soil)
    base = pot_r * 2.0
    if kind == 'fig':
        trunk = lib.curve_tube('trunk', [(0, 0, base), (0.02, 0.01, base + h * 0.4), (-0.02, 0, base + h * 0.75)], 0.018,
                               mat('bark', hexcol('#6e5a45'), 0.8))
        o.append(trunk)
        for i in range(38):
            t = rng.uniform(0.35, 1.0)
            a = rng.uniform(0, 2 * math.pi)
            rad = 0.08 + 0.25 * math.sin(math.pi * t)
            c = (math.cos(a) * rad, math.sin(a) * rad, base + h * t)
            o.append(lib.sphere('leaf', 1.0, c, (0.075, 0.035, 0.008), (rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), a),
                                m['leaf'] if i % 3 else m['leaf2'], 12, 6))
    else:  # banana / bird of paradise style broad leaves
        for i in range(9):
            a = 2 * math.pi * i / 9 + rng.uniform(-0.2, 0.2)
            L = h * rng.uniform(0.55, 0.9)
            tilt = rng.uniform(0.25, 0.6)
            tip = Vector((math.cos(a) * math.sin(tilt) * L, math.sin(a) * math.sin(tilt) * L, base + math.cos(tilt) * L))
            mid = Vector((0, 0, base)) + (tip - Vector((0, 0, base))) * 0.55
            o.append(lib.curve_tube('stem', [(0, 0, base), tuple(mid), tuple(tip)], 0.008, m['leaf2']))
            leaf = lib.sphere('blade', 1.0, tuple(tip + Vector((0, 0, 0.12))), (0.1, 0.02, 0.24),
                              (0, tilt * 0.8, a + math.pi / 2), m['leaf'], 16, 8)
            o.append(leaf)
    return finish(name, o)


def books(name='books', cols=('bluebook', 'pinkbook')):
    m = M()
    o = []
    z = 0
    for i, c in enumerate(cols):
        o.append(lib.box('book', (0.2, 0.15, 0.03), (0.005 * i, 0.004 * i, z + 0.015), (0, 0, 0.1 * i), m[c], 0.004))
        o.append(lib.box('pages', (0.19, 0.145, 0.024), (0.005 * i + 0.006, 0.004 * i, z + 0.015), (0, 0, 0.1 * i), m['paper'], 0.002))
        z += 0.03
    return finish(name, o)


def tissue_box(name='tissues'):
    m = M()
    o = [lib.box('box', (0.12, 0.12, 0.1), (0, 0, 0.05), material=mat('tissue_box', hexcol('#a9d3d4'), 0.5), bevel=0.01),
         lib.sphere('tissue', 0.035, (0, 0, 0.115), (1, 0.6, 0.8), material=m['paper'], seg=12, rings=8)]
    return finish(name, o)


# ------------------------------------------------------------------ desk items
def monitor(name='monitor'):
    m = M()
    o = [lib.box('body', (0.5, 0.04, 0.32), (0, 0, 0.3), material=m['cream'], bevel=0.015),
         lib.box('screen', (0.46, 0.005, 0.27), (0, -0.021, 0.305), material=m['screen'], bevel=0.0),
         lib.box('neck', (0.06, 0.03, 0.16), (0, 0.03, 0.1), (math.radians(-10), 0, 0), m['cream'], 0.01),
         lib.box('foot', (0.2, 0.16, 0.015), (0, 0.04, 0.008), material=m['cream'], bevel=0.006)]
    return finish(name, o)


def keyboard(name='keyboard'):
    m = M()
    o = [lib.box('kb', (0.36, 0.12, 0.015), (0, 0, 0.008), material=m['cream'], bevel=0.005)]
    keys = []
    for r in range(4):
        for c in range(12):
            keys.append(lib.box('key', (0.022, 0.02, 0.006), (-0.15 + c * 0.0275, -0.04 + r * 0.027, 0.018),
                                material=m['white'], bevel=0.002, seg=1))
    o.append(lib.join(keys, 'keys'))
    return finish(name, o)


def telephone(name='phone'):
    """Vintage cream desk phone; returns the handset as a separate part."""
    m = M()
    body = [lib.box('base', (0.2, 0.22, 0.07), (0, 0, 0.035), (math.radians(-6), 0, 0), m['cream'], 0.025),
            lib.cyl('dial', 0.055, 0.055, 0.01, (0, -0.03, 0.074), (math.radians(-12), 0, 0), material=m['gold'], seg=24),
            lib.cyl('dialc', 0.025, 0.025, 0.013, (0, -0.03, 0.075), (math.radians(-12), 0, 0), material=m['cream'], seg=20),
            lib.box('cradle', (0.17, 0.05, 0.03), (0, 0.06, 0.085), material=m['cream'], bevel=0.012)]
    hs = [lib.box('grip', (0.17, 0.035, 0.025), (0, 0, 0), material=m['cream'], bevel=0.012),
          lib.sphere('ear', 0.03, (0.085, 0, -0.012), (1, 0.8, 0.6), material=m['cream'], seg=14, rings=8),
          lib.sphere('mouth', 0.03, (-0.085, 0, -0.012), (1, 0.8, 0.6), material=m['cream'], seg=14, rings=8)]
    handset = lib.join(hs, 'handset')
    handset.location = (0, 0.06, 0.112)
    root, _ = finish(name, body)
    handset.parent = root
    return root, {'handset': handset}


def desk_lamp(name='lamp'):
    m = M()
    o = [lib.cyl('base', 0.08, 0.08, 0.02, material=m['gold'], seg=24),
         lib.curve_tube('arm', [(0, 0, 0.02), (0, 0.02, 0.25), (0, -0.05, 0.42), (0, -0.14, 0.45)], 0.008, m['gold']),
         lib.sphere('shade', 0.1, (0, -0.17, 0.42), (1, 1, 0.7), material=m['skydeep'], seg=24, rings=12),
         lib.sphere('bulb', 0.05, (0, -0.17, 0.38), material=m['bulb'], seg=12, rings=8)]
    root, _ = finish(name, o)
    # cut the shade bottom visually: a cream disc
    return root, {}


def binders(name='binders', n=4):
    m = M()
    o = []
    cols = [m['skydeep'], m['white'], m['skydeep'], m['white'], m['skydeep']]
    for i in range(n):
        o.append(lib.box('binder', (0.05, 0.25, 0.3), (i * 0.055, 0, 0.15), material=cols[i % len(cols)], bevel=0.006))
        o.append(lib.box('label', (0.002, 0.04, 0.08), (i * 0.055, -0.126, 0.2), material=m['paper']))
    return finish(name, o)


def pen_cup(name='pencup'):
    m = M()
    o = [lib.cyl('cup', 0.035, 0.035, 0.09, material=mat('cup_blue', hexcol('#86bcc6'), 0.4), seg=20)]
    for i in range(3):
        o.append(lib.cyl('pencil', 0.004, 0.004, 0.14, (0.01 * (i - 1), 0.006 * (i % 2), 0.03), (0.1 * (i - 1), 0.08, 0), material=m['gold'], seg=6))
    return finish(name, o)


def folder(name='folder', col='#8fc1cc'):
    """A patient file: clipboard + sheet. Origin at its grip edge."""
    m = M()
    o = [lib.box('board', (0.23, 0.31, 0.008), (0, -0.155, 0), material=mat('folder_' + col, hexcol(col), 0.5), bevel=0.003),
         lib.box('sheet', (0.2, 0.27, 0.002), (0, -0.165, 0.005), material=m['paper']),
         lib.box('clip', (0.08, 0.03, 0.012), (0, -0.02, 0.008), material=m['gold'], bevel=0.003)]
    for i in range(6):
        o.append(lib.box('line', (0.14, 0.004, 0.001), (0, -0.07 - i * 0.03, 0.0065), material=m['navy']))
    root, _ = finish(name, o)
    return root, {}


# ------------------------------------------------------------------ reception desk
def reception_desk(name='reception', R=2.2, span=110, h=1.08):
    m = M()
    o = []
    a0 = math.radians(-span / 2)
    a1 = math.radians(span / 2)
    n = int(span * 0.9)
    # fluted cream front (ribs along an arc, desk faces -Y)
    ribs = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        x, y = R * math.sin(a), -R * math.cos(a) + R
        ribs.append(lib.cyl('rib', 0.024, 0.024, h - 0.1, (x, y, 0.06), material=m['cream'], seg=10))
    o.append(lib.join(ribs, 'ribs'))
    # inner body
    gap = (a1, a1 + (2 * math.pi - (a1 - a0)))

    def ring(nm, r_in, r_out, z0, z1, mt):
        prof = [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0)]
        ob = lib.lathe(nm, prof, 64, material=mt, gap=(a1 - 2 * math.pi + (a1 - a0) - (a1 - a0), 0))
        return ob
    # build arc slabs by bmesh directly (clean ends)
    def arc_slab(nm, r_in, r_out, z0, z1, mt, segs=64):
        bm = bmesh.new()
        prof = [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)]
        rows = []
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            rows.append([bm.verts.new((r * math.sin(a), -r * math.cos(a) + R, z)) for r, z in prof])
        for i in range(segs):
            for k in range(4):
                bm.faces.new((rows[i][k], rows[i][(k + 1) % 4], rows[i + 1][(k + 1) % 4], rows[i + 1][k]))
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = lib._finish(bm, nm, mt, True)
        md = ob.modifiers.new('bev', 'BEVEL'); md.width = 0.012; md.segments = 3
        lib._autosmooth(ob)
        return ob
    o.append(arc_slab('body', R - 0.4, R - 0.02, 0.05, h - 0.05, m['cream']))
    o.append(arc_slab('top', R - 0.45, R + 0.07, h - 0.05, h + 0.01, m['sky']))
    o.append(arc_slab('goldbase', R - 0.03, R + 0.01, 0.0, 0.06, m['gold']))
    o.append(arc_slab('goldtop', R + 0.04, R + 0.075, h - 0.06, h - 0.04, m['gold']))
    return finish(name, o)


# ------------------------------------------------------------------ doors / windows / walls
def arched_door(name='door', w=1.1, h=2.3, double=False, col='sky'):
    """Arched door in a cream frame. parts['leaf'] (or leafL/leafR) pivot at hinges."""
    m = M()
    o = []
    fr = m['cream']
    t = 0.09
    # frame: two jambs + arch
    o.append(lib.box('jambL', (t, 0.22, h - w / 2), (-w / 2 - t / 2, 0, (h - w / 2) / 2), material=fr, bevel=0.02))
    o.append(lib.box('jambR', (t, 0.22, h - w / 2), (w / 2 + t / 2, 0, (h - w / 2) / 2), material=fr, bevel=0.02))
    arch = lib.torus('arch', w / 2 + t / 2, t / 2, (0, 0, h - w / 2), (math.pi / 2, 0, 0), (1, 1, 2.2), fr, 32, 10, arc=math.pi)
    o.append(arch)
    root, _ = finish(name, o)
    parts = {}

    def leaf(nm, x0, width, sign):
        piv = lib.empty(nm, (x0, 0, 0), 0.1)
        piv.parent = root
        pts = []
        # panel with arched top (only the part under the arch)
        bm = bmesh.new()
        prof = []
        N = 16
        for i in range(N + 1):
            x = x0 + sign * width * i / N
            # height under the arch circle
            dx = x
            top = h - w / 2 + math.sqrt(max(0.0, (w / 2) ** 2 - dx * dx))
            prof.append((x - x0, top))
        verts_b = [bm.verts.new((px, -0.025, 0)) for px, _ in prof]
        verts_t = [bm.verts.new((px, -0.025, pz)) for px, pz in prof]
        for i in range(N):
            bm.faces.new((verts_b[i], verts_b[i + 1], verts_t[i + 1], verts_t[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        panel = lib._finish(bm, 'panel', m[col], False)
        lib.solidify(panel, 0.05)
        panel.parent = piv
        cx = sign * width * 0.5
        port = lib.torus('porthole', 0.15 if not double else 0.12, 0.022, (cx, -0.06, 1.55), (math.pi / 2, 0, 0), material=m['gold'], seg=32, mseg=10)
        port.parent = piv
        glass = lib.cyl('portglass', 0.15 if not double else 0.12, None, 0.01, (cx, -0.03, 1.55), (math.pi / 2, 0, 0),
                        material=mat('porthole_glass', hexcol('#e9eef0'), 0.1, coat=1.0), seg=32)
        glass.parent = piv
        knob = lib.sphere('knob', 0.035, (sign * (width - 0.12), -0.1, 1.0), material=m['gold'], seg=16, rings=10)
        knob.parent = piv
        kp = lib.cyl('knobstem', 0.012, 0.012, 0.06, (sign * (width - 0.12), -0.04, 1.0), (math.pi / 2, 0, 0), material=m['gold'])
        kp.parent = piv
        kick = lib.box('kick', (width * 0.85, 0.01, 0.2), (cx, -0.055, 0.14), material=mat('kickplate', hexcol('#e6dccb'), 0.3))
        kick.parent = piv
        return piv
    if double:
        parts['leafL'] = leaf('leafL', -w / 2, w / 2, 1)
        parts['leafR'] = leaf('leafR', w / 2, w / 2, -1)
    else:
        parts['leaf'] = leaf('leaf', -w / 2, w, 1)
    return root, parts


def arched_window(name='window', w=1.3, h=2.6, sill=0.6, view='garden'):
    m = M()
    o = []
    t = 0.07
    fr = mat('window_frame', hexcol('#8fbccb'), 0.4)
    top = sill + h - w / 2
    o.append(lib.box('jambL', (t, 0.18, h - w / 2), (-w / 2, 0, sill + (h - w / 2) / 2), material=m['cream'], bevel=0.02))
    o.append(lib.box('jambR', (t, 0.18, h - w / 2), (w / 2, 0, sill + (h - w / 2) / 2), material=m['cream'], bevel=0.02))
    o.append(lib.torus('arch', w / 2, t / 2, (0, 0, top), (math.pi / 2, 0, 0), (1, 1, 2.5), m['cream'], 32, 8, arc=math.pi))
    o.append(lib.box('sill', (w + 0.2, 0.26, 0.05), (0, -0.04, sill), material=m['cream'], bevel=0.015))
    # mullions
    for i in range(1, 3):
        x = -w / 2 + w * i / 3
        hh = top + math.sqrt(max(0, (w / 2) ** 2 - x * x)) - sill
        o.append(lib.box('mull', (0.025, 0.03, hh), (x, 0, sill + hh / 2), material=fr))
    for k in range(1, 6):
        z = sill + (h - 0.1) * k / 6
        half = w / 2 if z < top else math.sqrt(max(0, (w / 2) ** 2 - (z - top) ** 2))
        if half > 0.05:
            o.append(lib.box('trans', (2 * half, 0.03, 0.025), (0, 0, z), material=fr))
    # bright exterior backdrop: soft sky->foliage gradient, emissive
    bd = backdrop_mat(view)
    bg = lib.box('outside', (w + 0.6, 0.01, h + 0.6), (0, 0.6, sill + h / 2), material=bd)
    o.append(bg)
    return finish(name, o)


def backdrop_mat(view='garden'):
    name = 'backdrop_' + view
    if name in lib._MATS:
        return lib._MATS[name]
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    nt = mm.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 2.2
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 3.5
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 2.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = hexcol('#8fbf86')
    ramp.color_ramp.elements[1].color = hexcol('#d9ecf2')
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[0].position = 0.35
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'
    add.inputs[1].default_value = 0.35
    nt.links.new(sep.outputs['Z'], add.inputs[0])
    nt.links.new(nz.outputs['Fac'], add.inputs[2])
    nt.links.new(add.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs[0])
    lib._MATS[name] = mm
    return mm


def sconce(name='sconce', light=True, power=18):
    m = M()
    o = [lib.cyl('plate', 0.05, 0.05, 0.015, (0, 0, 0), (math.pi / 2, 0, 0), material=m['gold'], seg=20),
         lib.curve_tube('arm', [(0, -0.01, 0), (0, -0.08, 0.02), (0, -0.13, 0.08)], 0.009, m['gold']),
         lib.cyl('cup', 0.035, 0.045, 0.03, (0, -0.13, 0.07), material=m['gold'], seg=16),
         lib.sphere('globe', 0.085, (0, -0.13, 0.16), material=m['bulb'], seg=20, rings=12)]
    root, _ = finish(name, o)
    if light:
        ld = bpy.data.lights.new(name + '_L', 'POINT')
        ld.energy = power
        ld.color = (1.0, 0.86, 0.68)
        ld.shadow_soft_size = 0.1
        lo = bpy.data.objects.new(name + '_L', ld)
        lib.link(lo)
        lo.location = (0, -0.18, 0.16)
        lo.parent = root
    return root, {}


def handrail(name='rail', length=3.0):
    m = M()
    o = [lib.box('rail', (length, 0.07, 0.09), (0, -0.07, 0), material=m['cream'], bevel=0.035, seg=4)]
    for x in (-length / 2 + 0.2, length / 2 - 0.2):
        o.append(lib.box('bracket', (0.04, 0.06, 0.04), (x, -0.03, -0.02), material=m['cream'], bevel=0.01))
    return finish(name, o)


def wall_art(name='art', w=0.5, h=0.7, kind='eye'):
    m = M()
    o = [lib.box('frame', (w, 0.03, h), (0, 0, 0), material=m['gold'], bevel=0.01),
         lib.box('canvas', (w - 0.06, 0.005, h - 0.06), (0, -0.016, 0), material=mat('canvas', hexcol('#f5efe6'), 0.8))]
    if kind == 'eye':
        o.append(lib.sphere('eyeshape', 1.0, (0, -0.02, 0.03), (w * 0.33, 0.004, h * 0.13), material=mat('art_sky', P('sky'), 0.7), seg=24, rings=10))
        o.append(lib.cyl('iris', h * 0.085, None, 0.004, (0, -0.022, 0.03), (math.pi / 2, 0, 0), material=m['skydeep'], seg=24))
        o.append(lib.cyl('pupil', h * 0.035, None, 0.004, (0, -0.025, 0.03), (math.pi / 2, 0, 0), material=m['navy'], seg=16))
    else:
        o.append(lib.sphere('circle', h * 0.25, (0, -0.02, 0.02), (1, 0.05, 1), material=mat('art_sky', P('sky'), 0.7), seg=24, rings=10))
        o.append(lib.box('half', (w * 0.6, 0.004, h * 0.25), (0, -0.024, -0.12), material=mat('art_cream', hexcol('#e8dcc5'), 0.7)))
    return finish(name, o)


def sanitizer(name='sanitizer'):
    m = M()
    o = [lib.box('body', (0.12, 0.08, 0.2), (0, -0.04, 0), material=m['white'], bevel=0.02),
         lib.box('btn', (0.05, 0.02, 0.05), (0, -0.085, -0.04), material=m['skydeep'], bevel=0.008)]
    return finish(name, o)


def ceiling_light(name='dl', r=0.16):
    m = M()
    o = [lib.cyl('ring', r + 0.03, r + 0.03, 0.01, (0, 0, -0.01), material=m['white'], seg=32),
         lib.cyl('disc', r, r, 0.005, (0, 0, -0.016), material=m['ceil_light'], seg=32)]
    return finish(name, o)


# ------------------------------------------------------------------ medical
def wheelchair(name='wheelchair'):
    m = M()
    o = []
    frame = m['cream']
    o.append(lib.box('seat', (0.46, 0.44, 0.06), (0, 0, 0.5), material=m['leather'], bevel=0.02))
    o.append(lib.box('back', (0.46, 0.05, 0.45), (0, 0.24, 0.78), (math.radians(-8), 0, 0), m['leather'], 0.02))
    for sx in (-1, 1):
        o.append(lib.curve_tube('side', [(0.25 * sx, -0.22, 0.5), (0.25 * sx, 0.2, 0.5), (0.25 * sx, 0.27, 0.95),
                                          (0.25 * sx, 0.38, 1.0)], 0.014, frame))
        o.append(lib.cyl('grip', 0.02, 0.02, 0.1, (0.25 * sx, 0.36, 1.0), (math.pi / 2, 0, 0), material=m['black']))
        o.append(lib.box('armrest', (0.06, 0.34, 0.04), (0.25 * sx, 0.02, 0.7), material=m['leather'], bevel=0.015))
        o.append(lib.curve_tube('armpost', [(0.25 * sx, -0.12, 0.5), (0.25 * sx, -0.12, 0.69)], 0.012, frame))
        o.append(lib.curve_tube('leg', [(0.24 * sx, -0.2, 0.5), (0.22 * sx, -0.33, 0.12)], 0.012, frame))
        o.append(lib.box('footrest', (0.16, 0.12, 0.015), (0.13 * sx, -0.38, 0.1), material=m['navy'], bevel=0.005))
    o.append(lib.box('crossbar', (0.5, 0.025, 0.025), (0, 0.0, 0.42), material=frame, bevel=0.008))
    root, _ = finish(name, o)
    wheels = []
    for sx in (-1, 1):
        w = lib.empty(f'wheel_{sx}', (0.3 * sx, 0.1, 0.3), 0.1)
        w.parent = root
        rim = lib.torus('tyre', 0.28, 0.018, (0, 0, 0), (0, math.pi / 2, 0), material=m['rubber'], seg=40, mseg=8)
        rim.parent = w
        hr = lib.torus('handrim', 0.25, 0.008, (0.03 * sx, 0, 0), (0, math.pi / 2, 0), material=m['steel'], seg=40, mseg=6)
        hr.parent = w
        for k in range(12):
            a = math.pi * k / 12
            sp = lib.cyl('spoke', 0.003, 0.003, 0.52, (0, -0.26 * math.cos(a), -0.26 * math.sin(a)), (a + math.pi / 2, 0, 0), material=m['steel'], seg=4)
            sp.rotation_euler = (a - math.pi / 2, 0, 0)
            sp.location = (0, 0.26 * math.cos(a), 0.26 * math.sin(a))
            sp.parent = w
        hub = lib.cyl('hub', 0.03, 0.03, 0.06, (-0.03, 0, 0), (0, math.pi / 2, 0), material=m['gold'])
        hub.parent = w
        wheels.append(w)
        for yy in (-0.33,):
            c = lib.sphere('caster', 0.05, (0.22 * sx, yy, 0.05), (0.5, 1, 1), material=m['rubber'], seg=14, rings=8)
            c.parent = root
    return root, {'wheels': wheels}


def nurse_cart(name='cart'):
    m = M()
    o = [lib.box('top', (0.6, 0.45, 0.04), (0, 0, 0.9), material=m['cream'], bevel=0.015),
         lib.box('body', (0.56, 0.42, 0.75), (0, 0, 0.5), material=m['sky'], bevel=0.02)]
    for i in range(3):
        z = 0.75 - i * 0.24
        o.append(lib.box('drawer', (0.5, 0.01, 0.2), (0, -0.215, z), material=m['skydeep'], bevel=0.01))
        o.append(lib.box('handle', (0.16, 0.02, 0.02), (0, -0.235, z + 0.05), material=m['gold'], bevel=0.008))
    o.append(lib.box('bottom', (0.6, 0.45, 0.04), (0, 0, 0.1), material=m['cream'], bevel=0.015))
    for sx in (-1, 1):
        for sy in (-1, 1):
            o.append(lib.sphere('wheel', 0.04, (0.24 * sx, 0.18 * sy, 0.04), (0.6, 1, 1), material=m['rubber'], seg=12, rings=8))
    o.append(lib.cyl('bottle', 0.035, 0.035, 0.16, (-0.18, 0.05, 0.92), material=m['white']))
    o.append(lib.cyl('pump', 0.01, 0.01, 0.05, (-0.18, 0.05, 1.08), material=m['skydeep']))
    o.append(lib.cyl('jar', 0.045, 0.045, 0.09, (0.0, 0.08, 0.92), material=m['steel']))
    o.append(lib.cyl('jar2', 0.04, 0.04, 0.07, (0.1, 0.1, 0.92), material=m['steel']))
    o.append(lib.box('towels', (0.22, 0.16, 0.06), (0.12, -0.08, 0.95), material=m['sheet'], bevel=0.02))
    o.append(lib.box('towels2', (0.22, 0.16, 0.05), (0.12, -0.08, 1.0), material=mat('towel_blue', hexcol('#a7cde0'), 0.9, sheen=0.8), bevel=0.02))
    return finish(name, o)


def exam_chair(name='exam_chair'):
    m = M()
    lea = m['leather']
    o = [lib.box('base', (0.55, 0.7, 0.2), (0, 0.05, 0.1), material=m['cream'], bevel=0.05),
         lib.box('column', (0.3, 0.35, 0.28), (0, 0.05, 0.32), material=m['cream'], bevel=0.05),
         lib.box('seat', (0.58, 0.58, 0.14), (0, 0, 0.53), material=lea, bevel=0.06, seg=4),
         lib.box('seatshell', (0.66, 0.66, 0.08), (0, 0.0, 0.45), material=m['cream'], bevel=0.035),
         lib.box('back', (0.56, 0.16, 0.7), (0, 0.32, 0.95), (math.radians(-12), 0, 0), lea, 0.07, 4),
         lib.box('backshell', (0.62, 0.1, 0.74), (0, 0.4, 0.94), (math.radians(-12), 0, 0), m['cream'], 0.04),
         lib.box('head', (0.3, 0.14, 0.2), (0, 0.42, 1.42), (math.radians(-12), 0, 0), lea, 0.06),
         lib.box('legrest', (0.5, 0.42, 0.1), (0, -0.42, 0.38), (math.radians(-35), 0, 0), lea, 0.045),
         lib.box('footplate', (0.46, 0.18, 0.05), (0, -0.62, 0.18), (math.radians(-10), 0, 0), m['cream'], 0.02)]
    for sx in (-1, 1):
        o.append(lib.box('arm', (0.1, 0.42, 0.07), (0.36 * sx, 0.02, 0.76), material=lea, bevel=0.03))
        o.append(lib.box('armpost', (0.06, 0.12, 0.18), (0.36 * sx, 0.12, 0.66), material=m['cream'], bevel=0.02))
    return finish(name, o)


def slit_lamp(name='slitlamp'):
    """Ophthalmic table + slit lamp. parts: knob (rotates), body (slides)."""
    m = M()
    o = [lib.box('tabletop', (0.95, 0.5, 0.05), (0, 0, 0.88), material=m['sky'], bevel=0.04, seg=4),
         lib.box('tableedge', (0.97, 0.52, 0.02), (0, 0, 0.855), material=m['cream'], bevel=0.01),
         lib.box('pedestal', (0.22, 0.22, 0.8), (0, 0.05, 0.43), material=m['cream'], bevel=0.04),
         lib.box('stripe', (0.05, 0.01, 0.6), (0, -0.065, 0.45), material=m['navy']),
         lib.box('foot', (0.5, 0.4, 0.05), (0, 0.05, 0.025), material=m['sky'], bevel=0.02)]
    # chin-rest frame (patient side = -Y)
    fr = m['cream']
    for sx in (-1, 1):
        o.append(lib.cyl('post', 0.016, 0.016, 0.42, (0.16 * sx, -0.18, 0.9), material=m['black']))
    o.append(lib.curve_tube('headband', [(-0.16, -0.18, 1.3), (-0.1, -0.18, 1.34), (0.1, -0.18, 1.34), (0.16, -0.18, 1.3)], 0.016, fr))
    o.append(lib.box('chin', (0.1, 0.06, 0.02), (0, -0.2, 1.08), material=fr, bevel=0.008))
    root, _ = finish(name, o)
    body = lib.empty('lamp_body', (0, 0.05, 0.9), 0.1)
    body.parent = root
    bo = [lib.box('slide', (0.24, 0.22, 0.06), (0, 0, 0.03), material=fr, bevel=0.02),
          lib.cyl('column', 0.03, 0.03, 0.32, (0.0, 0.0, 0.06), material=fr),
          lib.box('scopebox', (0.12, 0.16, 0.12), (0, 0.0, 0.33), material=fr, bevel=0.03),
          lib.cyl('scope', 0.04, 0.035, 0.12, (0, -0.06, 0.33), (math.pi / 2, 0, 0), material=fr)]
    for sx in (-1, 1):
        bo.append(lib.cyl('eyepiece', 0.022, 0.022, 0.1, (0.035 * sx, 0.06, 0.36), (-math.pi / 2, 0, 0), material=m['black']))
    bo.append(lib.cyl('illum', 0.02, 0.02, 0.24, (0.1, 0.0, 0.1), material=m['black']))
    bo.append(lib.box('lamphead', (0.06, 0.08, 0.1), (0.1, 0.0, 0.36), material=fr, bevel=0.02))
    for b in bo:
        b.parent = body
    knob = lib.empty('knob', (0.0, 0.14, 0.07), 0.05)
    knob.parent = body
    k = lib.cyl('knobcap', 0.03, 0.03, 0.03, (0, 0, 0), (math.pi / 2, 0, 0), material=m['gold'], seg=20)
    k.parent = knob
    jst = lib.cyl('joystick', 0.008, 0.008, 0.12, (0.0, 0.1, 0.06), material=m['black'])
    jst.parent = body
    jb = lib.sphere('joyball', 0.02, (0.0, 0.1, 0.18), material=m['black'], seg=12, rings=8)
    jb.parent = body
    return root, {'body': body, 'knob': knob}


def phoropter(name='phoropter', reach=0.8, drop=0.57):
    """Wall column + swing arm with the refractor head. parts['arm'] swings."""
    m = M()
    fr = m['cream']
    o = [lib.cyl('pillar', 0.08, 0.08, 2.1, material=fr, seg=24),
         lib.cyl('pillarband', 0.085, 0.085, 0.04, (0, 0, 1.2), material=m['gold'], seg=24)]
    root, _ = finish(name, o)
    arm = lib.empty('arm', (0, 0, 1.95), 0.1)
    arm.parent = root
    ao = [lib.box('beam', (0.08, reach + 0.05, 0.07), (0, -reach / 2, 0), material=fr, bevel=0.03),
          lib.cyl('drop', 0.025, 0.025, drop, (0, -reach, -drop), material=m['steel'])]
    head = lib.empty('head', (0, -reach, -drop - 0.02), 0.1)
    head.parent = arm
    for a in ao:
        a.parent = arm
    hd = [lib.box('bridge', (0.12, 0.08, 0.06), (0, 0, -0.01), material=fr, bevel=0.02)]
    for sx in (-1, 1):
        hd.append(lib.cyl('housing', 0.13, 0.13, 0.07, (0.15 * sx, 0.035, -0.12), (math.pi / 2, 0, 0), material=fr, seg=36))
        hd.append(lib.torus('bezel', 0.13, 0.012, (0.15 * sx, -0.036, -0.12), (math.pi / 2, 0, 0), material=m['gold'], seg=36, mseg=6))
        for k, (dx, dz, r) in enumerate(((0, 0, 0.035), (0.07 * sx, 0.05, 0.022), (-0.06 * sx, 0.06, 0.02), (0.05 * sx, -0.07, 0.02))):
            hd.append(lib.cyl('lens', r, r, 0.012, (0.15 * sx + dx, -0.045, -0.12 + dz), (math.pi / 2, 0, 0), material=m['steel'] if k else m['black'], seg=20))
        hd.append(lib.cyl('dial', 0.04, 0.04, 0.03, (0.15 * sx + 0.1 * sx, 0.04, -0.02), (math.pi / 2, 0, 0), material=m['gold'], seg=20))
    for h in hd:
        h.parent = head
    return root, {'arm': arm, 'head': head}


def eye_model(name='eyemodel'):
    m = M()
    o = [lib.cyl('base', 0.06, 0.07, 0.02, material=m['gold'], seg=20),
         lib.cyl('stem', 0.01, 0.01, 0.07, (0, 0, 0.02), material=m['gold']),
         lib.sphere('ball', 0.075, (0, 0, 0.16), material=mat('eye_ball', hexcol('#fbf8f2'), 0.2, coat=1.0), seg=28, rings=16),
         lib.cyl('iris', 0.032, None, 0.004, (0, -0.074, 0.16), (math.pi / 2, 0, 0), material=m['skydeep'], seg=24),
         lib.cyl('pupil', 0.014, None, 0.004, (0, -0.077, 0.16), (math.pi / 2, 0, 0), material=m['black'], seg=16)]
    for i in range(6):
        a = 2 * math.pi * i / 6
        o.append(lib.curve_tube('vein', [(0.07 * math.cos(a), 0.06 * math.sin(a) + 0.03, 0.16 + 0.02 * math.sin(a)),
                                         (0.065 * math.cos(a + 0.2), 0.07 * math.sin(a + 0.2), 0.16 + 0.04 * math.sin(a))], 0.0015,
                                 mat('vein', hexcol('#c94a4a'), 0.5)))
    return finish(name, o)


def hospital_bed(name='bed'):
    m = M()
    fr = m['cream']
    o = [lib.box('frame', (0.95, 2.05, 0.12), (0, 0, 0.48), material=fr, bevel=0.04),
         lib.box('mattress', (0.88, 1.95, 0.16), (0, 0, 0.62), material=m['sheet'], bevel=0.06, seg=4),
         lib.box('under', (0.7, 1.7, 0.12), (0, 0, 0.3), material=fr, bevel=0.03),
         lib.box('pillow', (0.62, 0.36, 0.14), (0, 0.74, 0.76), (math.radians(20), 0, 0), m['sheet'], 0.06, 4),
         lib.box('pillow2', (0.42, 0.24, 0.1), (0, 0.6, 0.79), (math.radians(30), 0, 0), m['blanket'], 0.045, 4)]
    # head & foot boards (rounded, cream with turquoise inset)
    for y, hgt, nm in ((1.05, 1.05, 'headboard'), (-1.05, 0.85, 'footboard')):
        o.append(lib.box(nm, (1.0, 0.06, hgt - 0.2), (0, y, 0.2 + (hgt - 0.2) / 2), material=fr, bevel=0.03))
        o.append(lib.torus(nm + '_rail', 0.5, 0.03, (0, y, hgt - 0.05), (math.pi / 2, 0, 0), (1, 0.35, 1), fr, 32, 10, arc=math.pi))
        o.append(lib.box(nm + '_inset', (0.7, 0.07, 0.22), (0, y, 0.55), material=m['sky'], bevel=0.04))
    for sx in (-1, 1):
        o.append(lib.box('siderail', (0.04, 0.8, 0.22), (0.5 * sx, 0.35, 0.78), material=fr, bevel=0.018))
        o.append(lib.box('railinset', (0.045, 0.5, 0.08), (0.5 * sx, 0.35, 0.78), material=m['sky'], bevel=0.015))
        for sy in (-1, 1):
            o.append(lib.torus('wheel', 0.06, 0.02, (0.38 * sx, 0.85 * sy, 0.07), (0, math.pi / 2, 0), material=m['navy'], seg=20, mseg=8))
            o.append(lib.cyl('hub', 0.04, 0.04, 0.05, (0.38 * sx - 0.025, 0.85 * sy, 0.07), (0, math.pi / 2, 0), material=fr))
            o.append(lib.cyl('wleg', 0.02, 0.02, 0.24, (0.38 * sx, 0.85 * sy, 0.1), material=fr))
    root, _ = finish(name, o)
    # blanket: draped quilt (subdivided plane with fold) as a part
    bm = bmesh.new()
    nx, ny = 14, 20
    vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = -0.55 + 1.1 * i / nx
            y = -1.0 + 1.25 * j / ny
            z = 0.72
            ax = abs(x)
            if ax > 0.44:
                z -= (ax - 0.44) * 2.2  # drape over the side
                x = math.copysign(0.46 + (ax - 0.44) * 0.15, x)
            z += 0.012 * math.sin(i * 1.3 + j * 0.7)
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    blanket = lib._finish(bm, 'blanket', m['blanket'], True)
    lib.solidify(blanket, 0.02)
    lib.subsurf(blanket, 1, 2)
    blanket.parent = root
    return root, {'blanket': blanket}


def iv_pole(name='iv'):
    m = M()
    o = [lib.cyl('pole', 0.012, 0.012, 1.9, (0, 0, 0.08), material=m['steel'])]
    for i in range(5):
        a = 2 * math.pi * i / 5
        o.append(lib.box('leg', (0.28, 0.03, 0.025), (0.13 * math.cos(a), 0.13 * math.sin(a), 0.08), (0, 0, a), m['sky'], 0.01))
        o.append(lib.sphere('caster', 0.03, (0.26 * math.cos(a), 0.26 * math.sin(a), 0.03), material=m['rubber'], seg=10, rings=6))
    o.append(lib.torus('hook', 0.05, 0.006, (0, 0, 1.98), (math.pi / 2, 0, 0), material=m['steel'], seg=16, mseg=6, arc=math.pi))
    o.append(lib.box('bag', (0.1, 0.03, 0.18), (0.05, 0, 1.85), material=m['liquid'], bevel=0.02))
    o.append(lib.box('pump', (0.12, 0.08, 0.16), (0.0, -0.04, 1.2), material=m['cream'], bevel=0.025))
    o.append(lib.box('pumpscreen', (0.07, 0.01, 0.05), (0.0, -0.085, 1.24), material=m['screen_dark'], bevel=0.005))
    o.append(lib.curve_tube('line', [(0.05, 0, 1.76), (0.06, -0.02, 1.5), (0.04, -0.05, 1.28), (0.1, -0.1, 0.9)], 0.003, m['liquid']))
    return finish(name, o)


def vitals_monitor(name='vitals'):
    m = M()
    o = [lib.box('body', (0.34, 0.12, 0.26), (0, 0, 0.13), material=m['cream'], bevel=0.035),
         lib.box('screen', (0.24, 0.01, 0.17), (-0.03, -0.062, 0.14), material=m['screen_dark'], bevel=0.008)]
    for i in range(3):
        o.append(lib.cyl('btn', 0.015, 0.015, 0.01, (0.13, -0.062, 0.2 - i * 0.05), (math.pi / 2, 0, 0),
                         material=m['skydeep'] if i else m['gold'], seg=12))
    # ECG trace (emissive)
    pts = []
    for i in range(25):
        x = -0.13 + 0.2 * i / 24
        z = 0.14
        if i in (9,):
            z += 0.05
        if i in (10,):
            z -= 0.03
        pts.append((x, -0.068, z))
    tr = lib.curve_tube('ecg', pts, 0.002, lib.emission_mat('ecg_green', hexcol('#7af0b8'), 3.0))
    tr.data.splines[0].order_u = 2
    o.append(tr)
    return finish(name, o)


def nightstand(name='nightstand'):
    m = M()
    o = [lib.box('body', (0.45, 0.42, 0.62), (0, 0, 0.36), material=m['cream'], bevel=0.03),
         lib.box('top', (0.48, 0.45, 0.04), (0, 0, 0.69), material=m['cream'], bevel=0.015)]
    for i in range(2):
        z = 0.55 - i * 0.22
        o.append(lib.box('drawer', (0.39, 0.01, 0.17), (0, -0.215, z), material=m['sky'], bevel=0.01))
        o.append(lib.box('pull', (0.14, 0.02, 0.025), (0, -0.23, z + 0.03), material=m['cream'], bevel=0.01))
    for sx in (-1, 1):
        o.append(lib.sphere('wheel', 0.035, (0.17 * sx, 0, 0.035), material=m['navy'], seg=12, rings=8))
    return finish(name, o)


def curtain(name='curtain', w=1.6, h=2.4, folds=9, material=None):
    """Pleated curtain hanging from z=h. Scale X to draw/gather it (pivot at x=0)."""
    m = M()
    bm = bmesh.new()
    nx, nz = folds * 6, 10
    rows = []
    for k in range(nz + 1):
        z = h * k / nz
        row = []
        for i in range(nx + 1):
            x = w * i / nx
            y = 0.045 * math.sin(2 * math.pi * folds * i / nx)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for k in range(nz):
        for i in range(nx):
            bm.faces.new((rows[k][i], rows[k][i + 1], rows[k + 1][i + 1], rows[k + 1][i]))
    ob = lib._finish(bm, name, material or m['curtain'], True)
    lib.solidify(ob, 0.008)
    return ob


def ambulance(name='ambulance'):
    m = M()
    red = mat('amb_red', hexcol('#d0333a'), 0.4)
    o = [lib.box('body', (1.9, 4.2, 1.8), (0, 0, 1.25), material=m['white'], bevel=0.12),
         lib.box('cab', (1.9, 1.2, 1.1), (0, -2.4, 0.9), material=m['white'], bevel=0.15),
         lib.box('stripe', (1.92, 5.2, 0.18), (0, -0.5, 1.0), material=red),
         lib.box('wind', (1.7, 0.05, 0.5), (0, -3.0, 1.25), (math.radians(-20), 0, 0), m['screen_dark'], 0.05),
         lib.box('bar', (1.2, 0.3, 0.12), (0, -1.9, 2.2), material=red, bevel=0.04)]
    for sx in (-1, 1):
        for y in (-2.3, 1.4):
            o.append(lib.torus('tyre', 0.33, 0.12, (0.9 * sx, y, 0.42), (0, math.pi / 2, 0), material=m['rubber'], seg=24, mseg=8))
    return finish(name, o)
