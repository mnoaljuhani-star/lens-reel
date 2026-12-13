"""Assemble one complete, rigged character from its spec."""
import math
import time
import bpy
import bmesh
from mathutils import Vector, Matrix

from .core import collection, obj_from_bm, parent_to_bone
from . import materials as MT
from . import face as FACE
from . import hair as HAIR
from . import body as BODY
from . import rig as RIG
from . import face_keys as FK
from . import garments as GA


def _move_armature_first(ob):
    am = ob.modifiers.get('Armature')
    if am is None:
        return
    # deform after Solidify (shell built at rest), before Subsurf
    names = [m.type for m in ob.modifiers]
    target = 0
    for i, m in enumerate(ob.modifiers):
        if m.type in ('SOLIDIFY', 'BEVEL'):
            target = i + 1
    target = min(target, len(ob.modifiers) - 1)
    if list(ob.modifiers).index(am) == target:
        return
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_move_to_index(modifier='Armature', index=target)


def skin_to(ob, arm, segs, **kw):
    BODY.assign_weights(ob, segs, **kw)
    am = ob.modifiers.new('Armature', 'ARMATURE')
    am.object = arm
    am.use_deform_preserve_volume = True
    _move_armature_first(ob)
    mw = ob.matrix_world.copy()
    ob.parent = arm
    ob.matrix_world = mw


def split_by_material(ob, mat_names, new_name, coll):
    """Move faces using the given material slots into a new object."""
    me = ob.data
    idx = {i for i, m in enumerate(me.materials) if m and any(m.name.startswith(n) for n in mat_names)}
    if not idx:
        return None
    bm = bmesh.new()
    bm.from_mesh(me)
    keep = bmesh.new()
    keep.from_mesh(me)
    # new object: delete faces NOT in idx
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in idx], context='FACES')
    bmesh.ops.delete(keep, geom=[f for f in keep.faces if f.material_index in idx], context='FACES')
    new = obj_from_bm(bm, new_name, coll, list(me.materials))
    keep.to_mesh(me)
    keep.free()
    return new


def build_character(spec, parent=None, keys=True, log=print):
    t0 = time.time()
    sid = spec['id']
    H = spec['H']
    root = collection(sid, parent)
    cols = {n: collection('%s_%s' % (sid, n), root) for n in ('Rig', 'Body', 'Head', 'Hair', 'Eyes',
                                                            'Clothing', 'Accessories')}
    # ------------------------------------------------ body
    skin_body = MT.porcelain('%s_skin_body' % sid, spec['skin'])
    body, J = BODY.build_body(spec, cols['Body'], skin_body)
    log('[%s] body %d verts' % (sid, len(body.data.vertices)))
    # ------------------------------------------------ head
    h = FACE.Head(spec)
    h.build_surface()
    h.carve_sockets()
    h.split_mouth()
    h.build_lids(None)
    h.build_lashes()
    h.build_mouth_parts()
    brow_mat = MT.hair('%s_brows' % sid, spec['hair']['color'] if not spec['hair'].get('grey') else '#a9a39c',
                       freq=220.0, rough=0.45, grey=spec['hair'].get('grey', False))
    h.build_brows(brow_mat)
    h.build_ears()
    HAIR.beard(h, spec)
    HAIR.mustache(h, spec)
    HAIR.build_hair(h, spec, cols['Hair'])
    s = H * spec['head_frac']
    M = Matrix.Translation((0, J['neck2'].y - 0.05 * s, H * (1 - spec['head_frac'])))
    tints = []
    for (name, (x, z), r, hx, st) in spec['face'].get('tints', []):
        for side in (1, -1):
            y = h.surface_y(x * side, z)
            tints.append((M @ (Vector((x * side, y, z)) * s), r * s, hx, st))
    lines = None
    if spec['face'].get('lines'):
        zf0 = M @ (Vector((0, 0, 0.66)) * s)
        zf1 = M @ (Vector((0, 0, 0.80)) * s)
        yf = M @ (Vector((0, -0.18, 0)) * s)
        lines = dict(z0=zf0.z, z1=zf1.z, y_max=yf.y, freq=1.0 / (0.03 * s) / 6.0 * 6, depth=0.6)
    face_mat = MT.porcelain('%s_skin_face' % sid, spec['skin'], tints=tints, lines=lines)
    head = h.to_object(cols['Head'], s, M, face_mat)
    head.name = '%s_face' % sid
    hair = split_by_material(head, ('%s_hair' % sid, '%s_headband' % sid), '%s_hair' % sid, cols['Hair'])
    eyes = h.eyeballs(cols['Eyes'], s, M, MT.iris('%s_iris' % sid, spec['iris']))
    for o in (head, hair):
        if o:
            m = o.modifiers.new('Subdivision', 'SUBSURF')
            m.levels = m.render_levels = 1
    log('[%s] head %d verts, hair %d verts' % (sid, len(head.data.vertices),
                                              len(hair.data.vertices) if hair else 0))
    # ------------------------------------------------ rig
    fi = dict(jaw_pivot=M @ (Vector((0, 0.02, 0.36)) * s), chin=M @ (Vector((0, -0.18, 0.04)) * s),
              eye_L=M @ (h.eyes[1][0] * s), eye_R=M @ (h.eyes[-1][0] * s), eye_r=h.f['eye']['r'] * s)
    arm = RIG.build_armature(spec, J, cols['Rig'], fi)
    segs = BODY.segments(J, spec)
    skin_to(body, arm, segs)
    body.modifiers.new('Subdivision', 'SUBSURF').levels = 1
    body.modifiers['Subdivision'].render_levels = 1
    # head pieces are rigid on the head bone; eyeballs on the eye bones
    for o in (head, hair):
        if o:
            parent_to_bone(o, arm, 'head')
    for side, S in ((1, 'L'), (-1, 'R')):
        parent_to_bone(eyes[side], arm, 'eye_' + S)
    # ------------------------------------------------ face shape keys
    nkeys = []
    if keys:
        nkeys = FK.build_keys(h, head, s, M)
        FK.add_jaw_driver(head, arm)
        FK.add_face_controls(head, arm, nkeys)
        log('[%s] %d facial shape keys' % (sid, len(nkeys)))
    # ------------------------------------------------ wardrobe
    W = GA.Wardrobe(spec, J, cols['Clothing'])
    out = spec['outfit']
    if out == 'doctor':
        W.scrubs(spec['scrubs'])
        W.doctor_coat(spec['coat'])
    elif out == 'gown':
        W.gown(spec['gown'])
    elif out == 'gown_trousers':
        W.trousers(spec['trousers'])
        W.gown(spec['gown'])
    elif out == 'gown_shawl':
        W.gown(spec['gown'])
        W.shawl(spec['shawl'])
    W.shoes(spec['shoes'], spec.get('slipper', '#f4f3ef'), felt=spec.get('slipper_felt', False))
    acc = spec.get('accessories', ())
    Wa = W
    Wa.coll = cols['Accessories']
    if 'stethoscope' in acc:
        W.stethoscope()
    if 'badge' in acc:
        W.badge()
    if 'pens' in acc:
        W.pens()
    if 'wristband' in acc:
        W.wristband('L')
    if 'cannula' in acc:
        W.cannula('R')
    for ob, mode, kw in W.objs:
        if 'loose' in kw:
            kw = dict(kw, loose_z=J['pelvis'].z)
        skin_to(ob, arm, segs, **kw)
    extra = []
    if 'glasses' in acc:
        g = GA.glasses(spec, h, cols['Accessories'], s, M)
        parent_to_bone(g, arm, 'head')
        extra.append(g)
    if 'earrings' in acc:
        e = GA.earrings(spec, h, cols['Accessories'], s, M)
        parent_to_bone(e, arm, 'head')
        extra.append(e)
    if 'iv_stand' in acc:
        root_iv, parts = GA.iv_stand(spec, cols['Accessories'], Vector((0.42 * (H / 1.7), 0.05, 0)))
        extra.append(root_iv)
    info = dict(spec=spec, arm=arm, body=body, head=head, hair=hair, eyes=eyes, J=J, h=h, s=s, M=M,
                keys=nkeys, objects=[o for o, _, _ in W.objs] + extra, collection=root,
                seconds=time.time() - t0)
    arm['character'] = sid
    arm['title'] = spec['title']
    log('[%s] built in %.1fs' % (sid, info['seconds']))
    return info
