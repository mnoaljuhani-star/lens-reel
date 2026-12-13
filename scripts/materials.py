"""Procedural, image-free materials (portable .blend files, no missing textures)."""
import bpy
from .core import hexcol

_CACHE = {}


class NB:
    """Tiny node-building helper."""

    def __init__(self, mat):
        self.m = mat
        self.nt = mat.node_tree
        self.x = -200

    def node(self, kind, **inputs):
        n = self.nt.nodes.new(kind)
        n.location = (self.x, len(self.nt.nodes) * -40)
        for k, v in inputs.items():
            if k.startswith('_'):
                setattr(n, k[1:], v)
                continue
            self.set(n.inputs[k], v)
        return n

    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.nt.links.new(v.outputs[0], sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self.nt.nodes.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
        self.set(n.inputs[0], a)
        self.set(n.inputs[1], b)
        if c is not None:
            self.set(n.inputs[2], c)
        return n.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        n = self.nt.nodes.new('ShaderNodeVectorMath')
        n.operation = op
        self.set(n.inputs[0], a)
        if b is not None:
            self.set(n.inputs[1], b)
        if scale is not None:
            self.set(n.inputs[3], scale)
        out = 'Value' if op in ('LENGTH', 'DISTANCE', 'DOT_PRODUCT') else 'Vector'
        return n.outputs[out]

    def sep(self, v):
        n = self.nt.nodes.new('ShaderNodeSeparateXYZ')
        self.set(n.inputs[0], v)
        return n.outputs

    def comb(self, x, y, z=0.0):
        n = self.nt.nodes.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)):
            self.set(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, fac, a, b):
        n = self.nt.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        self.set(n.inputs['Factor'], fac)
        self.set(n.inputs[6], a)
        self.set(n.inputs[7], b)
        return n.outputs[2]

    def smoothstep(self, x, e0, e1):
        n = self.nt.nodes.new('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHERSTEP'
        self.set(n.inputs['Value'], x)
        n.inputs['From Min'].default_value = e0
        n.inputs['From Max'].default_value = e1
        return n.outputs[0]

    def coords(self, kind='UV'):
        tc = self.nt.nodes.new('ShaderNodeTexCoord')
        return tc.outputs[kind]

    def bsdf(self):
        for n in self.nt.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                return n

    def bump(self, height, strength, dist=0.002):
        b = self.node('ShaderNodeBump', Strength=strength, Distance=dist, Height=height)
        self.nt.links.new(b.outputs[0], self.bsdf().inputs['Normal'])
        return b


def _new(name):
    if name in _CACHE:
        return None, _CACHE[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    _CACHE[name] = m
    return NB(m), m


def principled(name, color, rough=0.5, metal=0.0, coat=0.0, coat_rough=0.1, sss=0.0,
               sheen=0.0, spec=0.5, alpha=1.0, transmission=0.0, ior=1.45, emit=None,
               emit_strength=0.0):
    nb, m = _new(name)
    if nb is None:
        return m
    b = nb.bsdf()
    col = hexcol(color) if isinstance(color, str) else color
    b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['IOR'].default_value = ior
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = coat_rough
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.45, 0.3)
        b.inputs['Subsurface Scale'].default_value = 0.004
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
        b.inputs['Sheen Roughness'].default_value = 0.4
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit)
        b.inputs['Emission Strength'].default_value = emit_strength
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND'
        m.shadow_method = 'HASHED'
        m.show_transparent_back = False
    m.diffuse_color = col
    return m


# ---------------------------------------------------------------- porcelain
def porcelain(name, base, tints=(), lines=None, rough=0.36):
    """Satin porcelain skin.

    tints: [(center(x,y,z) object space, radius, hex, strength)] soft circular
           blush / eye-shadow gradients.
    lines: optional dict(z0, z1, y_max, freq, depth) for horizontal age lines.
    """
    nb, m = _new(name)
    if nb is None:
        return m
    b = nb.bsdf()
    co = nb.coords('Object')
    # gentle mottling so the porcelain is not a flat colour
    nz = nb.node('ShaderNodeTexNoise', Vector=co, Scale=55.0, Detail=3.0)
    base_c = nb.mix(nb.math('MULTIPLY', nz.outputs[0], 0.12), hexcol(base),
                    hexcol(base, 1) and tuple(c * 0.93 for c in hexcol(base)[:3]) + (1,))
    col = base_c
    for (c, r, hx, s) in tints:
        d = nb.vmath('DISTANCE', co, c)
        f = nb.math('MULTIPLY', nb.math('SUBTRACT', 1.0, nb.smoothstep(d, r * 0.25, r)), s)
        col = nb.mix(f, col, hexcol(hx))
    nb.set(b.inputs['Base Color'], col)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Subsurface Weight'].default_value = 0.18
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.4, 0.25)
    b.inputs['Subsurface Scale'].default_value = 0.003
    b.inputs['Coat Weight'].default_value = 0.22
    b.inputs['Coat Roughness'].default_value = 0.28
    b.inputs['Specular IOR Level'].default_value = 0.45
    h = nb.math('MULTIPLY', nz.outputs[0], 0.15)
    if lines:
        xyz = nb.sep(co)
        w = nb.node('ShaderNodeTexWave', Vector=co, Scale=lines['freq'],
                    Distortion=1.5, Detail=1.0, _wave_type='BANDS', _bands_direction='Z')
        mask = nb.math('MULTIPLY', nb.smoothstep(xyz[2], lines['z0'], lines['z0'] + 0.01),
                       nb.math('SUBTRACT', 1.0, nb.smoothstep(xyz[2], lines['z1'] - 0.01, lines['z1'])))
        front = nb.math('SUBTRACT', 1.0, nb.smoothstep(xyz[1], lines['y_max'], lines['y_max'] + 0.03))
        mask = nb.math('MULTIPLY', mask, front)
        h = nb.math('ADD', h, nb.math('MULTIPLY', nb.math('MULTIPLY', w.outputs[1], mask), lines['depth']))
    nb.bump(h, 0.25, 0.002)
    m.diffuse_color = hexcol(base)
    return m


# ---------------------------------------------------------------- hair
def hair(name, color, freq=60.0, rough=0.32, along='V', grey=False):
    """Sculpted-resin hair: fine grooves running along the lock (UV v)."""
    nb, m = _new(name)
    if nb is None:
        return m
    b = nb.bsdf()
    uv = nb.coords('UV')
    s = nb.sep(uv)
    across = s[0] if along == 'V' else s[1]
    alongc = s[1] if along == 'V' else s[0]
    # grooves: bands across the lock, slightly wavering along it
    nz = nb.node('ShaderNodeTexNoise', Vector=uv, Scale=6.0, Detail=2.0)
    a2 = nb.math('ADD', nb.math('MULTIPLY', across, freq),
                 nb.math('MULTIPLY', nz.outputs[0], 2.5))
    g = nb.math('SINE', a2)
    g = nb.math('MULTIPLY', nb.math('ADD', g, 1.0), 0.5)
    fine = nb.math('MULTIPLY', nb.math('ADD', nb.math('SINE', nb.math('MULTIPLY', a2, 3.3)), 1.0), 0.5)
    height = nb.math('ADD', nb.math('MULTIPLY', g, 0.7), nb.math('MULTIPLY', fine, 0.3))
    c = hexcol(color)
    dark = tuple(x * (0.7 if not grey else 0.8) for x in c[:3]) + (1,)
    lite = tuple(min(1, x * (1.25 if not grey else 1.06)) for x in c[:3]) + (1,)
    col = nb.mix(height, dark, lite)
    nb.set(b.inputs['Base Color'], col)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = 0.12
    b.inputs['Coat Roughness'].default_value = 0.3
    b.inputs['Specular IOR Level'].default_value = 0.42
    nb.bump(height, 0.18, 0.0012)
    m.diffuse_color = c
    return m


# ---------------------------------------------------------------- fabric
def fabric(name, color, weave=900.0, rough=0.78, sheen=0.35, motif=None, motif_color=None,
           motif_scale=0.03, stretch=1.0, bump=0.18):
    """Woven cotton. motif in {None, 'plus', 'flower', 'diamond', 'fleur'}
    tiles over metric UVs (metres) with a staggered, randomly thinned grid."""
    nb, m = _new(name)
    if nb is None:
        return m
    b = nb.bsdf()
    uv = nb.coords('UV')
    s = nb.sep(uv)
    # weave: crossing threads
    wx = nb.math('SINE', nb.math('MULTIPLY', s[0], weave))
    wy = nb.math('SINE', nb.math('MULTIPLY', s[1], weave * stretch))
    weave_h = nb.math('MULTIPLY', nb.math('ADD', nb.math('MULTIPLY', wx, wy), 1.0), 0.5)
    nz = nb.node('ShaderNodeTexNoise', Vector=uv, Scale=180.0, Detail=4.0)
    h = nb.math('ADD', nb.math('MULTIPLY', weave_h, 0.6), nb.math('MULTIPLY', nz.outputs[0], 0.4))
    base = hexcol(color)
    col = nb.mix(nb.math('MULTIPLY', nz.outputs[0], 0.25), base,
                 tuple(c * 0.86 for c in base[:3]) + (1,))
    if motif:
        sc = motif_scale
        u = nb.math('DIVIDE', s[0], sc)
        v = nb.math('DIVIDE', s[1], sc)
        row = nb.math('FLOOR', v)
        stag = nb.math('MULTIPLY', nb.math('MODULO', row, 2.0), 0.5)
        u2 = nb.math('ADD', u, stag)
        cell = nb.comb(nb.math('FLOOR', u2), row)
        rnd = nb.node('ShaderNodeTexWhiteNoise', Vector=cell, _noise_dimensions='2D')
        fx = nb.math('SUBTRACT', nb.math('FRACT', u2), 0.5)
        fy = nb.math('SUBTRACT', nb.math('FRACT', v), 0.5)
        # random jitter rotation (45 deg flips) per cell
        dx = nb.math('ABSOLUTE', fx)
        dy = nb.math('ABSOLUTE', fy)
        if motif == 'plus':
            a = nb.math('MAXIMUM', nb.math('DIVIDE', dx, 0.07), nb.math('DIVIDE', dy, 0.26))
            c2 = nb.math('MAXIMUM', nb.math('DIVIDE', dy, 0.07), nb.math('DIVIDE', dx, 0.26))
            sh = nb.math('MINIMUM', a, c2)
            mask = nb.math('LESS_THAN', sh, 1.0)
        elif motif == 'diamond':
            sh = nb.math('ADD', dx, dy)
            core = nb.math('LESS_THAN', sh, 0.16)
            ring = nb.math('MULTIPLY', nb.math('LESS_THAN', sh, 0.3), nb.math('GREATER_THAN', sh, 0.22))
            mask = nb.math('MAXIMUM', core, ring)
        else:  # flower / fleur: four petals + centre dot
            def dot(ox, oy, r):
                d = nb.vmath('LENGTH', nb.comb(nb.math('SUBTRACT', fx, ox), nb.math('SUBTRACT', fy, oy)))
                return nb.math('LESS_THAN', d, r)
            p = 0.13 if motif == 'flower' else 0.16
            mask = dot(0, 0, 0.06)
            for ox, oy in ((p, 0), (-p, 0), (0, p), (0, -p)):
                mask = nb.math('MAXIMUM', mask, dot(ox, oy, 0.075))
            if motif == 'fleur':
                mask = nb.math('MAXIMUM', mask, dot(0.0, -0.3, 0.035))
        keep = nb.math('GREATER_THAN', rnd.outputs[0], 0.18)
        mask = nb.math('MULTIPLY', mask, keep)
        # ink is slightly mottled like printed cotton
        ink = nb.math('MULTIPLY', mask, nb.math('ADD', 0.75, nb.math('MULTIPLY', nz.outputs[0], 0.35)))
        col = nb.mix(nb.math('MINIMUM', ink, 1.0), col, hexcol(motif_color))
    nb.set(b.inputs['Base Color'], col)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Sheen Roughness'].default_value = 0.5
    b.inputs['Specular IOR Level'].default_value = 0.3
    nb.bump(h, bump, 0.0008)
    m.diffuse_color = base
    return m


# ---------------------------------------------------------------- eyes
def iris(name, color, ring='#1d2a3a', pupil=0.17, iris_r=0.46):
    """Sclera + iris + pupil painted on an eyeball whose front axis is -Y.
    Radii are |xz| distance on the unit-ish eyeball (object space / radius)."""
    nb, m = _new(name)
    if nb is None:
        return m
    b = nb.bsdf()
    co = nb.coords('Object')
    xyz = nb.sep(co)
    rad = nb.vmath('LENGTH', nb.comb(xyz[0], xyz[2]))
    front = nb.math('LESS_THAN', xyz[1], 0.0)
    ang = nb.math('ARCTAN2', xyz[2], xyz[0])
    stri = nb.node('ShaderNodeTexNoise', Vector=nb.comb(nb.math('MULTIPLY', ang, 6.0), rad), Scale=9.0, Detail=3)
    ic = hexcol(color)
    deep = tuple(c * 0.45 for c in ic[:3]) + (1,)
    lite = tuple(min(1, c * 1.5 + 0.04) for c in ic[:3]) + (1,)
    irc = nb.mix(stri.outputs[0], deep, lite)
    # darker toward the limbus
    irc = nb.mix(nb.smoothstep(rad, iris_r * 0.70, iris_r * 0.98), irc, hexcol(ring))
    sclera = (0.82, 0.80, 0.78, 1)
    in_iris = nb.math('MULTIPLY', nb.math('SUBTRACT', 1.0, nb.smoothstep(rad, iris_r * 0.97, iris_r * 1.02)), front)
    in_pupil = nb.math('MULTIPLY', nb.math('SUBTRACT', 1.0, nb.smoothstep(rad, pupil * 0.9, pupil * 1.05)), front)
    col = nb.mix(in_iris, sclera, irc)
    col = nb.mix(in_pupil, col, (0.0, 0.0, 0.0, 1))
    nb.set(b.inputs['Base Color'], col)
    b.inputs['Roughness'].default_value = 0.3
    b.inputs['Specular IOR Level'].default_value = 0.3
    m.diffuse_color = ic
    return m


def cornea(name='cornea'):
    nb, m = _new(name)
    if nb is None:
        return m
    nt = nb.nt
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED':
            nt.nodes.remove(n)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.03
    fr = nt.nodes.new('ShaderNodeFresnel')
    fr.inputs['IOR'].default_value = 1.6
    mx = nt.nodes.new('ShaderNodeMixShader')
    mf = nt.nodes.new('ShaderNodeMath')
    # capped reflection: grazing views otherwise mirror the dark lid/lash area
    # and the whole iris reads grey (seen on the camera-far eye, cast01 checks)
    mf.operation = 'MULTIPLY_ADD'
    mf.use_clamp = True
    nt.links.new(fr.outputs[0], mf.inputs[0])
    mf.inputs[1].default_value = 0.3
    mf.inputs[2].default_value = 0.03
    nt.links.new(mf.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    m.blend_method = 'BLEND'
    m.shadow_method = 'NONE'
    m.show_transparent_back = False
    m.use_screen_refraction = False
    return m


# ---------------------------------------------------------------- accessories
def brushed_metal(name='brushed_steel', color='#c8ccd0', rough=0.28):
    nb, m = _new(name)
    if nb is None:
        return m
    b = nb.bsdf()
    co = nb.coords('Object')
    xyz = nb.sep(co)
    nz = nb.node('ShaderNodeTexNoise', Vector=nb.comb(nb.math('MULTIPLY', xyz[0], 1.0),
                                                      nb.math('MULTIPLY', xyz[1], 1.0),
                                                      nb.math('MULTIPLY', xyz[2], 400.0)), Scale=30, Detail=2)
    b.inputs['Base Color'].default_value = hexcol(color)
    b.inputs['Metallic'].default_value = 1.0
    nb.set(b.inputs['Roughness'], nb.math('ADD', rough, nb.math('MULTIPLY', nz.outputs[0], 0.12)))
    nb.bump(nz.outputs[0], 0.08, 0.0005)
    return m


def library():
    """Shared accessory / prop materials."""
    return dict(
        steel=brushed_metal('brushed_steel'),
        chrome=principled('stainless_steel', '#dfe3e6', rough=0.12, metal=1.0),
        gold=principled('gold_metal', '#d4ad63', rough=0.25, metal=1.0),
        rubber_dark=principled('soft_rubber_dark', '#22252b', rough=0.55, coat=0.1),
        rubber_navy=principled('soft_rubber_navy', '#2d3550', rough=0.5, coat=0.1),
        rubber_white=principled('rubber_sole_white', '#eceae4', rough=0.7),
        glass=principled('lens_glass', '#ffffff', rough=0.02, transmission=1.0, alpha=0.12, ior=1.5),
        plastic_white=principled('medical_plastic_white', '#f2f1ec', rough=0.35, coat=0.2),
        plastic_clear=principled('clear_plastic', '#eef4f8', rough=0.08, alpha=0.35),
        plastic_blue=principled('medical_plastic_blue', '#6aa6d8', rough=0.35),
        pearl=principled('pearl', '#f3eee6', rough=0.18, coat=1.0, coat_rough=0.05, sheen=0.6),
        mouth=principled('mouth_interior', '#5a1e22', rough=0.6),
        teeth=principled('teeth', '#f1ece2', rough=0.25, coat=0.5),
        tongue=principled('tongue', '#b0545b', rough=0.5, sss=0.2),
        lash=principled('lash_black', '#140f0e', rough=0.5),
        paper=principled('paper', '#faf8f2', rough=0.85),
        ink=principled('ink_navy', '#253765', rough=0.6),
        card=principled('id_card', '#e9eef5', rough=0.4, coat=0.4),
        photo=principled('id_photo', '#8aa3bf', rough=0.5),
        lanyard=principled('lanyard_navy', '#2f3d6b', rough=0.7),
        cornea=cornea(),
        tablet=principled('tablet_body', '#3b3f46', rough=0.3, metal=0.6),
        screen=principled('tablet_screen', '#0d1622', rough=0.05, emit='#5d8fb8', emit_strength=0.4),
        wristband=principled('wristband_vinyl', '#f6f6f3', rough=0.4, coat=0.3),
        tape=principled('medical_tape', '#f5f2ea', rough=0.5, alpha=0.75),
        iv_bag=principled('iv_bag', '#e7f0f5', rough=0.1, alpha=0.4),
        cannula_blue=principled('cannula_blue', '#3b8fd9', rough=0.3, coat=0.3),
    )
