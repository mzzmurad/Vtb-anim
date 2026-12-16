"""Load a chair model from an FBX and describe it for the pile simulation.

Built for the "Armchair 01" model (chairdv.fbx: Seat + Legs, 62 x 65 x 78 cm,
front facing -Y). The collision proxy is fitted to that model: seat block,
back, two arms, four angled legs.

The FBX is used as exported from C4D: the meshes are the subdivision *cages*
(C4D's Subdivision Surface generators come through as empty nulls), already
smooth enough at tree distance. Wrap the chairs in a Subdivision Surface in
C4D if you want them smoother.
"""
import math

import bpy  # noqa: F401  (must come before bmesh)
import bmesh
from mathutils import Matrix, Vector


def load_chair(path, coll, name="Chair_Master"):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]

    # bake world transforms into one mesh
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for o in meshes:
        me = o.evaluated_get(dg).to_mesh()
        me.transform(o.matrix_world)
        slot_map = []
        for s in o.material_slots:
            if s.material not in mats:
                mats.append(s.material)
            slot_map.append(mats.index(s.material))
        for p in me.polygons:   # remap material indices before merging
            p.material_index = slot_map[p.material_index] if slot_map else 0
        bm.from_mesh(me)
        o.evaluated_get(dg).to_mesh_clear()

    # origin: floor, centre of the bounding box; front stays -Y
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    shift = Vector((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, -min(zs)))
    bmesh.ops.translate(bm, verts=bm.verts, vec=shift)

    # the model routes its colour textures into alpha too; drop that so C4D
    # does not read the dark upholstery as transparency
    for m in mats:
        if m and m.node_tree:
            for link in list(m.node_tree.links):
                if link.to_socket.name == "Alpha":
                    m.node_tree.links.remove(link)
            if hasattr(m, "blend_method"):
                m.blend_method = "OPAQUE"

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    me.shade_smooth()
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)

    for o in new:
        bpy.data.objects.remove(o)
    dims = Vector((max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
    return obj, dims


# Fitted to the armchair (metres, chair frame: origin on the floor, front -Y)
FEET = [(0.26, -0.265), (-0.26, -0.265), (0.229, 0.134), (-0.229, 0.134)]
CENTER_H = 0.45          # height of the chair's middle above its feet
REACH = 0.45             # horizontal half-extent from the centre (corner to corner)

_LEGS = [((0.261, -0.265, 0.0), (0.200, -0.245, 0.35)),
         ((-0.261, -0.265, 0.0), (-0.200, -0.245, 0.35)),
         ((0.229, 0.134, 0.0), (0.156, 0.045, 0.32)),
         ((-0.229, 0.134, 0.0), (-0.156, 0.045, 0.32))]
_BOXES = [  # (centre, size, rot_x_deg)
    ((0.0, -0.01, 0.37), (0.60, 0.60, 0.13), 0),     # seat cushion + base
    ((0.0, 0.25, 0.60), (0.56, 0.12, 0.34), -8),     # back
    ((0.275, 0.02, 0.53), (0.06, 0.50, 0.20), 0),    # arms
    ((-0.275, 0.02, 0.53), (0.06, 0.50, 0.20), 0),
]


def _box_mesh(name, size):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def build_proxy(coll, name):
    objs = []
    for i, (c, s, rx) in enumerate(_BOXES):
        o = bpy.data.objects.new(f"{name}_p{i}", _box_mesh(f"{name}_p{i}", s))
        coll.objects.link(o)
        o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(rx), 4, "X")
        objs.append(o)
    for j, (a, b) in enumerate(_LEGS):
        a, b = Vector(a), Vector(b)
        ln = (b - a).length
        o = bpy.data.objects.new(f"{name}_l{j}", _box_mesh(f"{name}_l{j}", (0.04, 0.04, ln)))
        coll.objects.link(o)
        rot = (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
        o.matrix_world = Matrix.Translation((a + b) / 2) @ rot
        objs.append(o)
    return objs
