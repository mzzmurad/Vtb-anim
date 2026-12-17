# Small modelling helpers on top of bmesh, so every object is real mesh data
# (no Blender-only procedural nodes) and exports cleanly to FBX / glTF for Cinema 4D.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, Quaternion

TEX = None  # set by build.py: folder with the PNG textures
_mats = {}
_parents = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear(); _parents.clear()


def group(name, parent=None):
    """An empty used as a null/group in C4D."""
    if name in _parents:
        return _parents[name]
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.3
    bpy.context.scene.collection.objects.link(e)
    if parent is not None:
        e.parent = group(parent) if isinstance(parent, str) else parent
    _parents[name] = e
    return e


# ---------------------------------------------------------------- materials
def hexrgb(h):
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, 1.0)


def mat(name, color='#ffffff', rough=0.5, metal=0.0, tex=None, emit=None, emit_strength=0.0,
        sheen=0.0, coat=0.0, alpha=1.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = hexrgb(color)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if sheen:
        bsdf.inputs['Sheen Weight'].default_value = sheen
    if coat:
        bsdf.inputs['Coat Weight'].default_value = coat
    if tex:
        img = bpy.data.images.load(f'{TEX}/{tex}.png', check_existing=True)
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        t.location = (-400, 200)
        nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    if emit:
        bsdf.inputs['Emission Color'].default_value = hexrgb(emit)
        bsdf.inputs['Emission Strength'].default_value = emit_strength
    m.diffuse_color = hexrgb(color)
    _mats[name] = m
    return m


# ---------------------------------------------------------------- objects
def obj_from_bm(name, bm, mats, parent=None, smooth=False, matrix=None, subsurf=0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if not isinstance(mats, (list, tuple)):
        mats = [mats]
    for m in mats:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if matrix is not None:
        o.matrix_world = matrix
    if parent is not None:
        o.parent = group(parent) if isinstance(parent, str) else parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    if subsurf:
        md = o.modifiers.new('Subdivision', 'SUBSURF')
        md.levels = subsurf; md.render_levels = subsurf
    return o


def instance(name, src, matrix, parent=None):
    """Linked duplicate: same mesh data, own transform."""
    o = bpy.data.objects.new(name, src.data)
    bpy.context.scene.collection.objects.link(o)
    for md in src.modifiers:
        if md.type == 'SUBSURF':
            n = o.modifiers.new(md.name, 'SUBSURF'); n.levels = md.levels; n.render_levels = md.render_levels
    o.matrix_world = matrix
    if parent is not None:
        o.parent = group(parent) if isinstance(parent, str) else parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    return o


def trs(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    if isinstance(rot, (Quaternion,)):
        R = rot.to_matrix().to_4x4()
    elif isinstance(rot, Matrix):
        R = rot.to_4x4()
    else:
        R = Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
    S = Matrix.Diagonal((*scale, 1))
    return Matrix.Translation(loc) @ R @ S


def box_uv(bm, scale=1.0, offset=(0, 0)):
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            u, v = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax]
            l[uv].uv = (u * scale + offset[0], v * scale + offset[1])


def mat_by_normal(bm, fn):
    """fn(normal, face) -> material index"""
    bm.normal_update()
    for f in bm.faces:
        f.material_index = fn(f.normal, f)


def bm_box(sx, sy, sz, bevel=0.0, segs=2, center=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx + center[0], v.co.y * sy + center[1], v.co.z * sz + center[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    return bm


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, bevel=0.0, uv=1.0, smooth=None):
    bm = bm_box(*size, bevel=bevel)
    box_uv(bm, uv)
    return obj_from_bm(name, bm, m, parent, smooth=bevel > 0 if smooth is None else smooth, matrix=trs(loc, rot))


def bm_cyl(r1, r2, depth, segs=24, caps=True, z0=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    if z0 is not None:  # put the base at z0 instead of centred
        for v in bm.verts:
            v.co.z += depth / 2 + z0
    return bm


def cyl(name, r1, r2, depth, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, segs=24, caps=True, uv=1.0, smooth=True):
    bm = bm_cyl(r1, r2, depth, segs, caps)
    box_uv(bm, uv)
    o = obj_from_bm(name, bm, m, parent, smooth=smooth, matrix=trs(loc, rot))
    if smooth:
        sharpen_caps(o)
    return o


def sharpen_caps(o):
    """keep cylinder caps flat-shaded so smooth shading doesn't smear them"""
    for p in o.data.polygons:
        if abs(p.normal.z) > 0.95 and len(p.vertices) > 4:
            p.use_smooth = False


def sphere(name, r, loc=(0, 0, 0), scale=(1, 1, 1), m=None, parent=None, segs=24, rings=12, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    box_uv(bm, 1.0)
    return obj_from_bm(name, bm, m, parent, smooth=True, matrix=trs(loc, rot, scale))


def between(p1, p2):
    """matrix placing a +Z unit object from p1 to p2 (location at p1)"""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return Matrix.Translation(p1) @ q.to_matrix().to_4x4(), d.length


def limb(name, p1, p2, r1, r2, m, parent=None, segs=16, end_caps=True):
    """tapered capsule between two points"""
    M, L = between(p1, p2)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=segs, radius1=r1, radius2=r2, depth=L)
    for v in bm.verts:
        v.co.z += L / 2
    if end_caps:
        for r, z in ((r1, 0.0), (r2, L)):
            s = bmesh.new()
            bmesh.ops.create_uvsphere(s, u_segments=segs, v_segments=8, radius=r)
            me = bpy.data.meshes.new('tmp'); s.to_mesh(me); s.free()
            me.transform(Matrix.Translation((0, 0, z)))
            bm.from_mesh(me); bpy.data.meshes.remove(me)
    box_uv(bm, 2.0)
    return obj_from_bm(name, bm, m, parent, smooth=True, matrix=M)


def polygon_slab(name, pts2d, thickness, plane_matrix, mats, parent=None, mat_fn=None, uv=1.0):
    """extrude a 2D outline (x,y) by thickness along +z, then place with plane_matrix"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in pts2d]
    f = bm.faces.new(vs)
    bm.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += thickness
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    box_uv(bm, uv)
    if mat_fn:
        mat_by_normal(bm, mat_fn)
    return obj_from_bm(name, bm, mats, parent, matrix=plane_matrix)


# ---------------------------------------------------------------- curves
def catmull(pts, n=12, closed=False):
    P = [Vector(p) for p in pts]
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return out


def tube(name, pts, radius, m, parent=None, segs=6):
    """thin tube (wire) through points, as mesh"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    cu.bevel_depth = radius; cu.bevel_resolution = max(0, segs // 2 - 2); cu.use_fill_caps = True
    co = bpy.data.objects.new(name + '_c', cu); bpy.context.scene.collection.objects.link(co)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(co.evaluated_get(dg))
    bpy.data.objects.remove(co); bpy.data.curves.remove(cu)
    me.name = name
    me.materials.clear(); me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = group(parent) if isinstance(parent, str) else parent
    return o


def ribbon(name, pts, widths, wdirs, m, parent=None, thick=0.004):
    """flat satin ribbon: centre line pts, a width and a 'width direction' hint per point"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
    rows = []
    n = len(pts)
    for i, (p, w, wd) in enumerate(zip(pts, widths, wdirs)):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        wd = Vector(wd); wd = (wd - t * wd.dot(t)).normalized()
        nrm = t.cross(wd)
        row = []
        for s in (-1, 1):
            for o in (-thick / 2, thick / 2):
                row.append(bm.verts.new(p + wd * (w / 2 * s) + nrm * o))
        rows.append(row)  # [-w back, -w front, +w back, +w front]
    L = 0.0
    for i in range(n - 1):
        a, b = rows[i], rows[i + 1]
        seg = (pts[i + 1] - pts[i]).length
        for q in ((a[1], b[1], b[3], a[3]), (a[2], b[2], b[0], a[0]), (a[0], b[0], b[1], a[1]), (a[3], b[3], b[2], a[2])):
            f = bm.faces.new(q)
            for l, (uu, vv) in zip(f.loops, ((L, 0), (L + seg, 0), (L + seg, 1), (L, 1))):
                l[uv].uv = (uu, vv)
        L += seg
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, m, parent, smooth=True)
