"""Perforated bistro chair, real-world dimensions (metres; 1 Blender unit = 1 m,
Cinema 4D reads the FBX in cm).

  Overall height   82 cm      Seat height      45 cm
  Seat width       44 cm front / 40 cm back    Seat depth 41 cm
  Backrest         40 x 27 cm panel, top at 81 cm, ~10 deg recline
  Legs             Ø 2.8 cm at the seat, tapering to Ø 2.2 cm at the floor
  Perforations     Ø 3.2 cm holes: 5 x 4 in the seat, 4 x 4 in the back

Origin: floor, centre of the footprint. Front of the chair faces -Y.
"""
import math
import bpy  # noqa: F401  (must come before bmesh)
import bmesh
from mathutils import Vector, Matrix

SEAT_H = 0.45
SEAT_T = 0.018
SEAT_FRONT_W = 0.44
SEAT_BACK_W = 0.40
SEAT_D = 0.41
SEAT_Y0 = -0.205          # front edge
SEAT_Y1 = SEAT_Y0 + SEAT_D  # back edge
HOLE_D = 0.032
LEG_R_TOP = 0.014
LEG_R_BOT = 0.011


def _link(obj, coll):
    coll.objects.link(obj)
    return obj


def rounded_poly(pts, radius, seg=8):
    """Round the corners of a closed 2D polygon (list of (x,y))."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        r = radius[i] if isinstance(radius, (list, tuple)) else radius
        a = (p0 - p1).normalized()
        b = (p2 - p1).normalized()
        ang = a.angle(b)
        d = r / math.tan(ang / 2)
        s = p1 + a * d
        e = p1 + b * d
        bis = (a + b).normalized()
        c = p1 + bis * (r / math.sin(ang / 2))
        a0 = math.atan2(s.y - c.y, s.x - c.x)
        a1 = math.atan2(e.y - c.y, e.x - c.x)
        da = a1 - a0
        while da > math.pi:
            da -= 2 * math.pi
        while da < -math.pi:
            da += 2 * math.pi
        for k in range(seg + 1):
            t = a0 + da * k / seg
            out.append((c.x + r * math.cos(t), c.y + r * math.sin(t)))
    return out


def slab(name, outline, thickness, holes, hole_r, coll, cuts_x=None):
    """Extrude a 2D outline (XY) by thickness (+Z, from z=0) and punch round holes."""
    bm = bmesh.new()
    vb = [bm.verts.new((x, y, 0)) for x, y in outline]
    f = bm.faces.new(vb)
    if f.normal.z < 0:
        f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    top = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, thickness))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # extra vertical cut lines so the panel can be bent smoothly later
    if cuts_x:
        for x in cuts_x:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = _link(bpy.data.objects.new(name, me), coll)

    # cutter: one mesh holding every hole cylinder
    bmc = bmesh.new()
    for hx, hy in holes:
        bmesh.ops.create_cone(bmc, cap_ends=True, segments=20, radius1=hole_r, radius2=hole_r,
                              depth=thickness * 4,
                              matrix=Matrix.Translation((hx, hy, thickness / 2)))
    mc = bpy.data.meshes.new(name + "_cut")
    bmc.to_mesh(mc)
    bmc.free()
    cutter = _link(bpy.data.objects.new(name + "_cut", mc), coll)
    mod = obj.modifiers.new("holes", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    apply_mods(obj)
    bpy.data.objects.remove(cutter)
    bpy.data.meshes.remove(mc)
    return obj


def apply_mods(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    old = obj.data
    obj.modifiers.clear()
    obj.data = me
    bpy.data.meshes.remove(old)


def bevel(obj, width, segs=2, angle=40):
    m = obj.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = segs
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(angle)
    m.harden_normals = False
    apply_mods(obj)


def tube(name, pts, radii, coll, res=10):
    """Tapered tube along a smooth path through pts."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    cu.resolution_u = res
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = r
    obj = _link(bpy.data.objects.new(name, cu), coll)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(cu)
    return _link(bpy.data.objects.new(name, me), coll)


def foot_cap(name, co, r, coll):
    """Small rounded glide under a leg."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r * 0.95, radius2=r,
                          depth=0.006, matrix=Matrix.Translation((co[0], co[1], 0.003)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _link(bpy.data.objects.new(name, me), coll)


def build_chair(coll, name="Chair_Master"):
    parts = []

    # ---- seat ---------------------------------------------------------------
    hw0, hw1 = SEAT_FRONT_W / 2, SEAT_BACK_W / 2
    seat_outline = rounded_poly(
        [(-hw0, SEAT_Y0), (hw0, SEAT_Y0), (hw1, SEAT_Y1), (-hw1, SEAT_Y1)],
        [0.06, 0.06, 0.045, 0.045])
    holes = []
    cols, rows, pitch = 5, 4, 0.066
    for j in range(rows):
        for i in range(cols):
            holes.append(((i - (cols - 1) / 2) * pitch, -0.015 + (j - (rows - 1) / 2) * pitch))
    seat = slab("seat", seat_outline, SEAT_T, holes, HOLE_D / 2, coll)
    seat.data.transform(Matrix.Translation((0, 0, SEAT_H - SEAT_T)))
    bevel(seat, 0.004, 2)
    parts.append(seat)

    # apron: 3.5 cm band under the seat, inset 1.5 cm
    inner = rounded_poly(
        [(-hw0 + 0.015, SEAT_Y0 + 0.015), (hw0 - 0.015, SEAT_Y0 + 0.015),
         (hw1 - 0.015, SEAT_Y1 - 0.015), (-hw1 + 0.015, SEAT_Y1 - 0.015)],
        [0.05, 0.05, 0.035, 0.035])
    bm = bmesh.new()
    top = [bm.verts.new((x, y, SEAT_H - SEAT_T)) for x, y in inner]
    bot = [bm.verts.new((x, y, SEAT_H - SEAT_T - 0.035)) for x, y in inner]
    n = len(inner)
    for i in range(n):
        bm.faces.new((top[i], top[(i + 1) % n], bot[(i + 1) % n], bot[i]))
    me = bpy.data.meshes.new("apron")
    bm.to_mesh(me)
    bm.free()
    apron = _link(bpy.data.objects.new("apron", me), coll)
    sol = apron.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.012
    sol.offset = 1
    apply_mods(apron)
    bevel(apron, 0.002, 1)
    parts.append(apron)

    # ---- legs ---------------------------------------------------------------
    leg_top_z = SEAT_H - SEAT_T - 0.03
    for s in (-1, 1):
        # front legs: straight, slight splay
        parts.append(tube(f"leg_front_{s}",
                          [Vector((s * 0.200, -0.200, 0.0)), Vector((s * 0.178, -0.165, leg_top_z))],
                          [LEG_R_BOT, LEG_R_TOP], coll, res=2))
        # rear legs run up into the back uprights
        rear = [Vector((s * 0.190, 0.245, 0.0)),
                Vector((s * 0.172, 0.180, leg_top_z)),
                Vector((s * 0.170, 0.190, 0.56)),
                Vector((s * 0.168, 0.230, 0.79))]
        parts.append(tube(f"leg_rear_{s}", rear, [LEG_R_BOT, LEG_R_TOP, LEG_R_TOP * 0.95, LEG_R_TOP * 0.85],
                          coll, res=12))
        parts.append(foot_cap(f"glide_f_{s}", (s * 0.200, -0.200), LEG_R_BOT, coll))
        parts.append(foot_cap(f"glide_r_{s}", (s * 0.190, 0.245), LEG_R_BOT, coll))

    # ---- backrest -----------------------------------------------------------
    BW, BH = 0.40, 0.27
    back_outline = rounded_poly(
        [(-BW / 2, 0), (BW / 2, 0), (BW / 2, BH), (-BW / 2, BH)],
        [0.03, 0.03, 0.065, 0.065])
    bholes = []
    cols, rows, pitch = 4, 4, 0.072
    for j in range(rows):
        for i in range(cols):
            bholes.append(((i - (cols - 1) / 2) * pitch, BH / 2 - 0.005 + (j - (rows - 1) / 2) * 0.058))
    back = slab("back", back_outline, 0.014, bholes, HOLE_D / 2, coll,
                cuts_x=[x / 100 for x in range(-18, 19, 3)])
    bevel(back, 0.004, 2)
    # stand it up: outline XY -> XZ, thickness along +Y (towards the uprights)
    back.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    # after the rotation the thickness runs -Y; flip so it runs back (+Y)
    for v in back.data.vertices:
        v.co.y = -v.co.y
    back.data.flip_normals()
    # bend around the sitter: edges stay on the uprights, the centre bows back
    R = 0.70
    for v in back.data.vertices:
        v.co.y += -(R - math.sqrt(R * R - v.co.x ** 2)) + (R - math.sqrt(R * R - 0.17 ** 2))
    # recline ~9.5 deg and sit in front of the uprights
    rec = Matrix.Rotation(math.radians(-9.5), 4, "X")
    back.data.transform(Matrix.Translation((0, 0.160, 0.535)) @ rec)
    parts.append(back)

    # ---- join ---------------------------------------------------------------
    for p in parts:
        p.select_set(False)
    ctx = {"active_object": parts[0], "selected_editable_objects": parts, "selected_objects": parts}
    with bpy.context.temp_override(**ctx):
        bpy.ops.object.join()
    chair = parts[0]
    chair.name = name
    chair.data.name = name
    chair.data.shade_smooth()
    chair.data.set_sharp_from_angle(angle=math.radians(35))
    return chair


def build_proxy(coll, name):
    """Collision proxy: boxes for seat, back and legs (compound rigid body)."""
    boxes = [
        # (centre, size, rot_x_deg)
        ((0, 0.0, 0.415), (0.42, 0.40, 0.05), 0),          # seat + apron
        ((0, 0.205, 0.67), (0.40, 0.03, 0.28), -9.5),      # back panel
        ((0.19, -0.183, 0.21), (0.028, 0.028, 0.42), -5),  # front legs
        ((-0.19, -0.183, 0.21), (0.028, 0.028, 0.42), -5),
        ((0.18, 0.213, 0.21), (0.028, 0.028, 0.42), 9),    # rear legs
        ((-0.18, 0.213, 0.21), (0.028, 0.028, 0.42), 9),
    ]
    objs = []
    for i, (c, s, rx) in enumerate(boxes):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=s, verts=bm.verts)
        me = bpy.data.meshes.new(f"{name}_p{i}")
        bm.to_mesh(me)
        bm.free()
        o = _link(bpy.data.objects.new(f"{name}_p{i}", me), coll)
        o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(rx), 4, "X")
        objs.append(o)
    return objs
