"""
Build the "AMORE" interior as a 3D scene, measured from textures/reference.jpg.

Run with the `bpy` Python module (Blender 5.x as a module) and shapely:
    python build_scene.py            # writes export/*.blend, *.fbx, *.obj

Conventions
- Every dimension in this file is in centimetres.
- X runs along the wall (left -> right), Z is up, `d` is the distance in front
  of the wall into the room. In Blender the room lies at -Y (Y = -d).
- X = 0 is the camera's centre line, Z = 0 is the finished floor, d = 0 is
  the wall surface.
- Measurements were taken from the photo (1200 x 1600 px): objects on the
  wall at 6.2 px/cm; objects in front of the wall at the scale of their depth
  for a camera 380 cm from the wall, 74 cm above the floor, 70.7 mm lens on a
  36 mm wide sensor, horizon 128 px below the image centre.
"""
import math
import os
import random
import sys

import bpy  # noqa: F401  (must be imported before bmesh)
import bmesh
from mathutils import Matrix, Vector
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "export")
TEX = os.path.join(ROOT, "textures")
os.makedirs(OUT, exist_ok=True)

CM = 0.01
random.seed(7)

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "CENTIMETERS"


def W(x, d, z):
    """Scene point in cm -> Blender metres."""
    return Vector((x * CM, -d * CM, z * CM))


# ---------------------------------------------------------------- materials
MATS = {}


def mat(name, rgb, rough=0.5, metal=0.0, alpha=1.0, transmission=0.0, emission=None):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if transmission:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = 1.5
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 3.0
    m.diffuse_color = (*rgb, alpha)
    MATS[name] = m
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


M = {
    "wall": mat("Wall_Plaster", srgb("#e9e2d8"), 0.9),
    "baseboard": mat("Baseboard_White", srgb("#ece8e1"), 0.45),
    "floor": mat("Floor_Oak", srgb("#c9a27a"), 0.45),
    "rug": mat("Rug_Wool_Knit", srgb("#cbb79c"), 0.95),
    "lacquer": mat("Sideboard_Red_Lacquer", srgb("#e8341c"), 0.3),
    "win_frame": mat("Window_Frame_Black", srgb("#141a1d"), 0.4),
    "glass": mat("Glass", (1, 1, 1), 0.0, transmission=1.0),
    "oak_frame": mat("Frame_Oak", srgb("#a57b4f"), 0.5),
    "dark_frame": mat("Frame_Dark_Wood", srgb("#3b2a20"), 0.5),
    "paper": mat("Poster_Paper_Cream", srgb("#efe3cf"), 0.85),
    "poster_red": mat("Poster_Ink_Red", srgb("#d8261c"), 0.8),
    "mat_board": mat("Mat_Board_Cream", srgb("#e6d6bd"), 0.9),
    "print_tree": mat("Print_Tree", srgb("#d9c7a8"), 0.85),
    "print_dark": mat("Print_Left_Artwork", srgb("#4a4a44"), 0.85),
    "backing": mat("Frame_Backing", srgb("#8a7a66"), 0.9),
    "lamp_shade": mat("Lamp_Shade_Blue_Gloss", srgb("#0f4a6e"), 0.12),
    "lamp_white": mat("Lamp_Diffuser_White", srgb("#f4f2ee"), 0.4, emission=srgb("#fff3dc")),
    "metal_dark": mat("Metal_Dark", srgb("#2a2a2a"), 0.35, 1.0),
    "metal_chrome": mat("Metal_Chrome", srgb("#d0d0d0"), 0.12, 1.0),
    "tt_body": mat("Turntable_Body_Cream", srgb("#ece6da"), 0.35),
    "tt_black": mat("Turntable_Black_Plastic", srgb("#1a1a1a"), 0.45),
    "tt_platter": mat("Turntable_Platter_Alu", srgb("#b9b6b0"), 0.25, 1.0),
    "vinyl": mat("Vinyl_Black", srgb("#0c0c0c"), 0.25),
    "label": mat("Vinyl_Label", srgb("#e7dfcf"), 0.7),
    "rubber": mat("Rubber_Black", srgb("#1b1b1b"), 0.8),
    "yellow": mat("Art_Board_Yellow", srgb("#f0a21c"), 0.7),
    "ceramic": mat("Cup_Ceramic_Stone", srgb("#cfc8bb"), 0.6),
    "ceramic_in": mat("Cup_Glaze_Dark", srgb("#2e3a34"), 0.2),
    "coffee": mat("Coffee", srgb("#2a1a10"), 0.05),
    "saucer": mat("Saucer_Ceramic_White", srgb("#ebe7df"), 0.3),
    "pot": mat("Pot_Concrete", srgb("#c4bdb2"), 0.85),
    "soil": mat("Soil", srgb("#2b2119"), 1.0),
    "stem": mat("Plant_Stem", srgb("#4f5a2c"), 0.7),
    "leaf": mat("Plant_Leaf_Glossy", srgb("#1f5a2a"), 0.3),
    "book_cream": mat("Book_Pages_Cream", srgb("#e8dcc6"), 0.9),
    "book_cover_a": mat("Book_Cover_Cream", srgb("#e4d7c0"), 0.7),
    "book_cover_b": mat("Book_Cover_Sand", srgb("#cdbfa5"), 0.7),
    "box_dark": mat("Storage_Box_Charcoal", srgb("#2c2f2e"), 0.8),
    "sleeve_black": mat("Record_Sleeve_Black", srgb("#161616"), 0.6),
    "sleeve_red": mat("Record_Sleeve_Red", srgb("#a3241b"), 0.6),
    "sleeve_cream": mat("Record_Sleeve_Cream", srgb("#d9c9ac"), 0.6),
    "sleeve_brown": mat("Record_Sleeve_Brown", srgb("#6b4a2e"), 0.6),
    "sleeve_orange": mat("Record_Sleeve_Ochre", srgb("#c07a32"), 0.6),
    "cable": mat("Cable_Black", srgb("#121212"), 0.4),
    "socket": mat("Socket_White_Plastic", srgb("#efede8"), 0.35),
    "ext_wood": mat("Exterior_Wood_Slats", srgb("#7a4b2a"), 0.7),
    "ext_white": mat("Exterior_Pergola_White", srgb("#f2f0ea"), 0.6),
    "ext_floor": mat("Exterior_Deck", srgb("#8c6a4e"), 0.8),
    "steel": mat("Exterior_Steel_Dark", srgb("#222222"), 0.4, 1.0),
}

# ---------------------------------------------------------------- hierarchy
GROUPS = {}


def group(name, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.1
    scene.collection.objects.link(e)
    if parent:
        e.parent = GROUPS[parent]
    GROUPS[name] = e
    return e


# ---------------------------------------------------------------- mesh helpers
def new_obj(name, bm, material, parent, smooth_angle=35, origin="BOTTOM"):
    me = bpy.data.meshes.new(name)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    if isinstance(material, (list, tuple)):
        for m_ in material:
            me.materials.append(m_)
    else:
        me.materials.append(material)
    set_origin(ob, origin)
    if parent:
        ob.parent = GROUPS[parent]
    smooth(ob, smooth_angle)
    return ob


def set_origin(ob, mode="BOTTOM"):
    me = ob.data
    if not len(me.vertices):
        return
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2,
                min(zs) if mode == "BOTTOM" else (min(zs) + max(zs)) / 2))
    me.transform(Matrix.Translation(-c))
    ob.location = ob.location + c


def smooth(ob, angle_deg):
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            if e.calc_face_angle(0) > lim:
                e.smooth = False
        else:
            e.smooth = False
    bm.to_mesh(me)
    bm.free()


def bevel(ob, width_cm, segments=3, angle=40):
    if width_cm <= 0:
        return ob
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width = width_cm * CM
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle)
    mod.miter_outer = "MITER_ARC"
    mod.harden_normals = False
    apply_mods(ob)
    smooth(ob, 35)
    return ob


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = ob.name
    bpy.data.meshes.remove(old)


def bm_box(bm, x0, x1, d0, d1, z0, z1, matrix=None):
    res = bmesh.ops.create_cube(bm, size=1.0)
    vs = res["verts"]
    for v in vs:
        x = x0 if v.co.x < 0 else x1
        d = d0 if v.co.y < 0 else d1
        z = z0 if v.co.z < 0 else z1
        v.co = W(x, d, z)
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=vs)
    return vs


def box(name, x0, x1, d0, d1, z0, z1, material, parent, bev=0.15, seg=3, origin="BOTTOM"):
    bm = bmesh.new()
    bm_box(bm, x0, x1, d0, d1, z0, z1)
    ob = new_obj(name, bm, material, parent, origin=origin)
    return bevel(ob, bev, seg)


def bm_lathe(bm, profile, seg=64, closed=False, center=(0, 0, 0), axis="Z", mat_index=0):
    """Revolve a (r, h) profile in cm around an axis through `center` (cm, scene coords x,d,z)."""
    rings = []
    for (r, h) in profile:
        if r < 1e-4:
            rings.append([None])
            continue
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring.append((r * math.cos(a), r * math.sin(a), h))
        rings.append(ring)
    cx, cd, cz = center
    verts = []
    for ring, (r, h) in zip(rings, profile):
        if ring == [None]:
            loc = (0, 0, h)
            vv = [loc]
        else:
            vv = ring
        out = []
        for (u, v, w) in vv:
            if axis == "Z":
                p = W(cx + u, cd + v, cz + w)
            elif axis == "Y":  # axis along d (towards camera)
                p = W(cx + u, cd + w, cz + v)
            else:  # X
                p = W(cx + w, cd + u, cz + v)
            out.append(bm.verts.new(p))
        verts.append(out)
    pairs = list(zip(range(len(verts) - 1), range(1, len(verts))))
    if closed:
        pairs.append((len(verts) - 1, 0))
    for a, b in pairs:
        A, B = verts[a], verts[b]
        if len(A) == 1 and len(B) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(A) == 1:
                f = [A[0], B[i], B[j]]
            elif len(B) == 1:
                f = [A[i], B[0], A[j]]
            else:
                f = [A[i], B[i], B[j], A[j]]
            try:
                face = bm.faces.new(f)
                face.material_index = mat_index
            except ValueError:
                pass
    return verts


def lathe(name, profile, material, parent, seg=64, closed=False, center=(0, 0, 0), axis="Z",
          smooth_angle=50):
    bm = bmesh.new()
    bm_lathe(bm, profile, seg, closed, center, axis)
    return new_obj(name, bm, material, parent, smooth_angle=smooth_angle)


def cyl(name, x, d, z0, z1, r, material, parent, seg=48, bev=0.0):
    prof = [(0, 0), (r, 0), (r, z1 - z0), (0, z1 - z0)]
    ob = lathe(name, prof, material, parent, seg, center=(x, d, z0), axis="Z", smooth_angle=35)
    return bevel(ob, bev, 2) if bev else ob


def extrude_poly(name, poly, d0, d1, material, parent, bev=0.0, seg=3, plane="XZ"):
    """Extrude a shapely polygon drawn in the wall plane (x, z in cm) from d0 to d1."""
    cu = bpy.data.curves.new(name + "_crv", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    polys = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    for pg in polys:
        for ring in [pg.exterior] + list(pg.interiors):
            pts = list(ring.coords)[:-1]
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for p, (x, z) in zip(sp.points, pts):
                p.co = (x * CM, z * CM, 0, 1)
            sp.use_cyclic_u = True
    cu.extrude = abs(d1 - d0) * CM / 2
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    # curve local: x -> X, y -> Z, z -> towards room (d)
    dm = (d0 + d1) / 2
    if plane == "XZ":
        mtx = Matrix(((1, 0, 0, 0), (0, 0, -1, -dm * CM), (0, 1, 0, 0), (0, 0, 0, 1)))
    else:  # "XD": polygon drawn in plan (x, d), extruded in z from d0 to d1
        mtx = Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, dm * CM), (0, 0, 0, 1)))
    me.transform(mtx)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges,
                             delimit={"NORMAL"})
    ob = new_obj(name, bm, material, parent)
    return bevel(ob, bev, seg) if bev else ob


def rrect(x0, z0, x1, z1, r=(0, 0, 0, 0), res=24):
    """Rounded rectangle; r = (bottom-left, bottom-right, top-right, top-left)."""
    bl, br, tr, tl = r
    pts = []

    def arc(cx, cz, rad, a0, a1):
        if rad <= 0:
            pts.append((cx, cz))
            return
        for i in range(res + 1):
            a = math.radians(a0 + (a1 - a0) * i / res)
            pts.append((cx + rad * math.cos(a), cz + rad * math.sin(a)))

    arc(x0 + bl, z0 + bl, bl, 180, 270) if bl else pts.append((x0, z0))
    arc(x1 - br, z0 + br, br, 270, 360) if br else pts.append((x1, z0))
    arc(x1 - tr, z1 - tr, tr, 0, 90) if tr else pts.append((x1, z1))
    arc(x0 + tl, z1 - tl, tl, 90, 180) if tl else pts.append((x0, z1))
    clean = []
    for p in pts:  # full radii make neighbouring arcs share an end point
        if not clean or (abs(p[0] - clean[-1][0]) + abs(p[1] - clean[-1][1])) > 1e-6:
            clean.append(p)
    if (abs(clean[0][0] - clean[-1][0]) + abs(clean[0][1] - clean[-1][1])) < 1e-6:
        clean.pop()
    return Polygon(clean).buffer(0)


def ring_rect(x0, z0, x1, z1, t):
    return sbox(x0, z0, x1, z1).difference(sbox(x0 + t, z0 + t, x1 - t, z1 - t))


# ================================================================ GROUPS
group("AMORE_Interior")
for g in ["Architecture", "Sideboard", "Wall_Art", "Lamp", "Turntable", "Tabletop",
          "Books", "Records", "Plant", "Rug", "Exterior"]:
    group(g, "AMORE_Interior")

# ================================================================ ARCHITECTURE
WALL_X0, WALL_X1, WALL_H, WALL_T = -260.0, 170.0, 280.0, 25.0
WIN_X0, WIN_X1, WIN_Z0, WIN_Z1 = 37.9, 86.5, 10.0, 215.3

wall_shape = sbox(WALL_X0, 0, WALL_X1, WALL_H).difference(sbox(WIN_X0, WIN_Z0, WIN_X1, WIN_Z1))
extrude_poly("Wall_Back", wall_shape, -WALL_T, 0, M["wall"], "Architecture")

# floor: oak planks running away from the wall (13.6 cm wide, staggered)
PLANK_W, PLANK_T, GAP = 13.6, 1.5, 0.15
bm = bmesh.new()
x = WALL_X0
col = 0
while x < WALL_X1:
    d = -WALL_T + 1
    d_end = 430.0
    first = random.uniform(40, 160)
    seg_len = first
    while d < d_end:
        L = min(seg_len, d_end - d)
        bm_box(bm, x + GAP / 2, x + PLANK_W - GAP / 2, d + GAP / 2, d + L - GAP / 2, -PLANK_T, 0)
        d += L
        seg_len = random.uniform(120, 220)
    x += PLANK_W
    col += 1
floor = new_obj("Floor_Oak_Planks", bm, M["floor"], "Architecture")
bevel(floor, 0.12, 2, 60)

# baseboard with a rounded top edge, along the wall (also under the window)
bb = Polygon([(0, 0), (1.6, 0), (1.6, 8.6)] +
             [(1.6 - 0.9 + 0.9 * math.cos(math.radians(a)), 8.6 + 0.9 * math.sin(math.radians(a)))
              for a in range(0, 91, 10)] + [(0.0, 10.0)])
# polygon is in (d, z); extrude along X by drawing in the YZ plane: build via bmesh
bm = bmesh.new()
coords = list(bb.exterior.coords)[:-1]
left = [bm.verts.new(W(WALL_X0, dd, zz)) for dd, zz in coords]
right = [bm.verts.new(W(WALL_X1, dd, zz)) for dd, zz in coords]
n = len(coords)
bm.faces.new(left[::-1])
bm.faces.new(right)
for i in range(n):
    j = (i + 1) % n
    bm.faces.new([left[i], left[j], right[j], right[i]])
new_obj("Baseboard", bm, M["baseboard"], "Architecture", smooth_angle=30)

# window: black frame set 6 cm into the reveal, transom, sash beads, glass
FR, FR_D0, FR_D1 = 4.6, -12.0, -6.0
TR_Z0, TR_Z1 = 152.1, 156.8
frame = ring_rect(WIN_X0, WIN_Z0, WIN_X1, WIN_Z1, FR).union(
    sbox(WIN_X0, TR_Z0, WIN_X1, TR_Z1))
extrude_poly("Window_Frame", frame, FR_D0, FR_D1, M["win_frame"], "Architecture", bev=0.15)
for nm, z0, z1 in (("Lower", WIN_Z0 + FR, TR_Z0), ("Upper", TR_Z1, WIN_Z1 - FR)):
    bead = ring_rect(WIN_X0 + FR, z0, WIN_X1 - FR, z1, 1.0)
    extrude_poly(f"Window_Sash_Bead_{nm}", bead, FR_D0 + 1.5, FR_D1 + 1.0, M["win_frame"],
                 "Architecture", bev=0.1)
    box(f"Window_Glass_{nm}", WIN_X0 + FR + 0.2, WIN_X1 - FR - 0.2, -9.4, -8.6, z0 + 0.2, z1 - 0.2,
        M["glass"], "Architecture", bev=0)
# handle on the lower sash
box("Window_Handle_Base", WIN_X1 - FR + 0.9, WIN_X1 - 0.9, FR_D1, FR_D1 + 1.2, 98, 106,
    M["win_frame"], "Architecture", bev=0.3)
box("Window_Handle_Lever", WIN_X1 - FR + 1.6, WIN_X1 - 1.6, FR_D1 + 1.2, FR_D1 + 2.4, 92, 103,
    M["win_frame"], "Architecture", bev=0.3)

# wall socket behind the left sideboard box (the plug and cable hang from it)
SOCK = (-72.0, 23.4)
lathe("Wall_Socket_Plate", [(0, 0), (4.0, 0), (4.0, 0.6), (3.7, 0.9), (0, 0.9)], M["socket"],
      "Architecture", seg=48, center=(SOCK[0], 0.0, SOCK[1]), axis="Y")

# ================================================================ SIDEBOARD
# Two open lacquered boxes, no back panel. Measured outer extents (cm):
SB_H, SB_D0, SB_D1, SB_T = 36.0, 2.0, 40.0, 2.5
BOXES = (("Left", -91.2, -4.9), ("Right", -4.0, 72.2))
for nm, x0, x1 in BOXES:
    shape = ring_rect(x0, 0, x1, SB_H, SB_T)
    extrude_poly(f"Sideboard_Box_{nm}", shape, SB_D0, SB_D1, M["lacquer"], "Sideboard", bev=0.25)

TOP = SB_H  # top surface of the sideboard

# ================================================================ WALL ART
def picture_frame(prefix, x0, z0, x1, z1, face, depth, frame_mat, parent):
    extrude_poly(f"{prefix}_Frame", ring_rect(x0, z0, x1, z1, face), 0, depth, frame_mat, parent,
                 bev=0.12)
    box(f"{prefix}_Backing", x0 + face - 0.4, x1 - face + 0.4, 0.05, 0.4, z0 + face - 0.4,
        z1 - face + 0.4, M["backing"], parent, bev=0)
    box(f"{prefix}_Glass", x0 + face - 0.3, x1 - face + 0.3, depth - 0.75, depth - 0.55,
        z0 + face - 0.3, z1 - face + 0.3, M["glass"], parent, bev=0)
    # hidden hanging wire / nail
    cyl(f"{prefix}_Nail", (x0 + x1) / 2, -2.0, z1 - 6, z1 - 5.6, 0.25, M["metal_dark"], parent, seg=12)


def uv_planar(ob, x0, z0, x1, z1):
    """Planar UVs in the wall plane: maps the (x, z) rectangle to 0..1."""
    me = ob.data
    uv = me.uv_layers.new(name="UVMap")
    mw = ob.matrix_basis  # matrix_world is not updated until the depsgraph runs
    for loop in me.loops:
        p = mw @ me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((p.x / CM - x0) / (x1 - x0), (p.z / CM - z0) / (z1 - z0))


# --- AMORE poster, 68.2 x 100.8 cm oak frame
PX0, PX1, PZ0, PZ1 = -42.7, 25.5, 51.1, 151.9
picture_frame("Poster_AMORE", PX0, PZ0, PX1, PZ1, 1.3, 3.0, M["oak_frame"], "Wall_Art")
paper = box("Poster_AMORE_Paper", PX0 + 1.0, PX1 - 1.0, 0.4, 0.5, PZ0 + 1.0, PZ1 - 1.0,
            [M["paper"]], "Wall_Art", bev=0)


def ppx(x):  # photo px -> cm (wall plane)
    return (x - 640.0) / 6.2


def ppz(y):
    return (1385.0 - y) / 6.2


# letter outlines measured in photo pixels
TOPY, BOTY = 485.0, 1030.0
SLIT_W = 4.2
SLIT_TOP = 521.0


def slit(xc, y_top, y_bot, round_top=True, round_bot=False):
    x0, x1 = ppx(xc - SLIT_W / 2), ppx(xc + SLIT_W / 2)
    r = (x1 - x0) / 2
    return rrect(x0, ppz(y_bot), x1, ppz(y_top),
                 (r if round_bot else 0, r if round_bot else 0, r if round_top else 0,
                  r if round_top else 0), res=10)


def letter_A():
    x0, x1 = ppx(408.7), ppx(473.3)
    hw = (x1 - x0) / 2
    outer = rrect(x0, ppz(BOTY), x1, ppz(TOPY), (0, 0, hw, hw))
    cut = unary_union([slit(442.7, SLIT_TOP, 718), slit(442.7, 758, BOTY + 20, round_top=True)])
    return outer.difference(cut)


def letter_M():
    x0, x1 = ppx(478.7), ppx(582.0)
    outer = rrect(x0, ppz(BOTY), x1, ppz(TOPY), (0, 0, 4.6, 4.6))
    cut = unary_union([slit(512.0, SLIT_TOP, BOTY + 20), slit(546.0, SLIT_TOP, BOTY + 20)])
    return outer.difference(cut)


def letter_O():
    x0, x1 = ppx(583.8), ppx(648.0)
    hw = (x1 - x0) / 2
    outer = rrect(x0, ppz(BOTY), x1, ppz(TOPY), (hw, hw, hw, hw))
    return outer.difference(slit(616.0, SLIT_TOP, 993, True, True))


def letter_R():
    x0, x1 = ppx(650.7), ppx(716.7)
    outer = rrect(x0, ppz(BOTY), x1, ppz(TOPY), (0, 0, 5.0, 1.0))
    notch = Polygon([(ppx(716.7) + 0.5, ppz(716)), (ppx(708.0), ppz(728)), (ppx(706.5), ppz(740)),
                     (ppx(709.0), ppz(752)), (ppx(716.7) + 0.5, ppz(762))])
    cut = unary_union([slit(687.3, SLIT_TOP, 718), slit(687.3, 760, BOTY + 20), notch])
    return outer.difference(cut)


def letter_E():
    x0, x1 = ppx(718.7), ppx(770.0)
    outer = sbox(x0, ppz(BOTY), x1, ppz(TOPY))
    n1 = rrect(ppx(758.7), ppz(747), x1 + 1, ppz(718), (0.35, 0, 0, 0.35), res=6)
    n2 = rrect(ppx(763.0), ppz(993), x1 + 1, ppz(977), (0.3, 0, 0, 0.3), res=6)
    return outer.difference(unary_union([n1, n2]))


letters = {"A": letter_A(), "M": letter_M(), "O": letter_O(), "R": letter_R(), "E": letter_E()}
for k, poly in letters.items():
    ob = extrude_poly(f"Poster_AMORE_Letter_{k}", poly.simplify(0.01), 0.5, 0.52,
                      M["poster_red"], "Wall_Art")
uv_planar(paper, PX0 + 1.0, PZ0 + 1.0, PX1 - 1.0, PZ1 - 1.0)

# --- tree print (dark thin frame, cream backing, print sheet), and the frame cut off at left
TX0, TX1, TZ0, TZ1 = -91.3, -53.1, 94.2, 151.3
picture_frame("Print_Tree", TX0, TZ0, TX1, TZ1, 0.9, 2.6, M["dark_frame"], "Wall_Art")
box("Print_Tree_MatBoard", TX0 + 0.6, TX1 - 0.6, 0.4, 0.8, TZ0 + 0.6, TZ1 - 0.6, M["mat_board"],
    "Wall_Art", bev=0)
box("Print_Tree_Sheet", -87.9, -56.1, 0.8, 0.85, 99.2, 138.4, M["mat_board"], "Wall_Art", bev=0)
art = box("Print_Tree_Image", -86.8, -57.3, 0.85, 0.87, 100.8, 136.3, M["print_tree"], "Wall_Art",
          bev=0)
uv_planar(art, -86.8, 100.8, -57.3, 136.3)

LX1 = -98.0
LX0 = LX1 - (TX1 - TX0)
picture_frame("Print_Left", LX0, TZ0, LX1, TZ1, 0.9, 2.6, M["dark_frame"], "Wall_Art")
box("Print_Left_MatBoard", LX0 + 0.6, LX1 - 0.6, 0.4, 0.8, TZ0 + 0.6, TZ1 - 0.6, M["mat_board"],
    "Wall_Art", bev=0)
box("Print_Left_Sheet", LX0 + 3.4, LX1 - 3.4, 0.8, 0.85, TZ0 + 5.0, TZ1 - 12.9, M["mat_board"],
    "Wall_Art", bev=0)
box("Print_Left_Image", LX0 + 4.5, LX1 - 4.5, 0.85, 0.87, TZ0 + 6.6, TZ1 - 15.0, M["print_dark"],
    "Wall_Art", bev=0)

# ================================================================ LAMP (wall-mounted dome)
LAMP_X, LAMP_D, LAMP_RIM, LAMP_R, LAMP_TOP = -59.5, 18.0, 78.0, 15.3, 102.4
cyl_h = (LAMP_TOP - LAMP_RIM) - LAMP_R  # straight part below the hemisphere
t = 0.35
outer = [(LAMP_R, 0.0), (LAMP_R, cyl_h)]
for i in range(1, 33):
    a = math.radians(90 * i / 32)
    outer.append((LAMP_R * math.cos(a), cyl_h + LAMP_R * math.sin(a)))
# outer from the top pole down to the rim, rolled lip, inner surface back up to the pole
shade_prof = list(reversed(outer)) + [(LAMP_R - t / 2, -0.12)] + \
    [(LAMP_R - t, 0.0), (LAMP_R - t, cyl_h)] + \
    [((LAMP_R - t) * math.cos(math.radians(90 * i / 32)),
      cyl_h + (LAMP_R - t) * math.sin(math.radians(90 * i / 32))) for i in range(1, 33)]
shade = lathe("Lamp_Shade", shade_prof, M["lamp_shade"], "Lamp", seg=96,
              center=(LAMP_X, LAMP_D, LAMP_RIM))
# white inner reflector lining (shows as the thin white line at the rim) + diffuser + bulb
lining = [(LAMP_R - t - 0.02, 0.3), (LAMP_R - t - 0.02, cyl_h)] + \
    [((LAMP_R - t - 0.02) * math.cos(math.radians(90 * i / 32)),
      cyl_h + (LAMP_R - t - 0.02) * math.sin(math.radians(90 * i / 32))) for i in range(1, 32)]
lathe("Lamp_Inner_Reflector", lining, M["lamp_white"], "Lamp", seg=96,
      center=(LAMP_X, LAMP_D, LAMP_RIM))
lathe("Lamp_Diffuser", [(0, 0), (LAMP_R - 1.2, 0), (LAMP_R - 1.2, 0.3), (0, 0.3)],
      M["lamp_white"], "Lamp", seg=96, center=(LAMP_X, LAMP_D, LAMP_RIM + 2.5))
lathe("Lamp_Bulb", [(0, 0)] + [(3.0 * math.sin(math.radians(a)), 3.0 - 3.0 * math.cos(math.radians(a)))
                               for a in range(10, 181, 10)],
      M["lamp_white"], "Lamp", seg=48, center=(LAMP_X, LAMP_D, LAMP_RIM + 6.5))
cyl("Lamp_Socket", LAMP_X, LAMP_D, LAMP_RIM + 12.0, LAMP_RIM + 16.5, 1.8, M["metal_dark"], "Lamp",
    bev=0.2)
# wall arm (hidden behind the shade in the reference view)
arm_z = LAMP_RIM + 14.0
lathe("Lamp_Wall_Canopy", [(0, 0), (5.0, 0), (5.0, 1.2), (4.2, 1.8), (0, 1.8)], M["metal_dark"],
      "Lamp", seg=48, center=(LAMP_X, 0.0, arm_z), axis="Y")
lathe("Lamp_Arm", [(0, 0), (0.8, 0), (0.8, LAMP_D - 1.8), (0, LAMP_D - 1.8)], M["metal_dark"],
      "Lamp", seg=24, center=(LAMP_X, 1.8, arm_z), axis="Y")

# ================================================================ TURNTABLE
TT_X0, TT_X1, TT_D0, TT_D1 = -74.0, -43.3, 6.0, 28.0
TT_Z0, TT_Z1 = TOP + 1.0, TOP + 10.5
TTX = (TT_X0 + TT_X1) / 2
box("Turntable_Body", TT_X0, TT_X1, TT_D0, TT_D1, TT_Z0, TT_Z1, M["tt_body"], "Turntable", bev=0.6,
    seg=4)
box("Turntable_Top_Plate", TT_X0 + 0.8, TT_X1 - 0.8, TT_D0 + 0.8, TT_D1 - 0.8, TT_Z1, TT_Z1 + 0.15,
    M["tt_body"], "Turntable", bev=0.05)
for fx in (TT_X0 + 3.2, TT_X1 - 3.2):
    for fd in (TT_D0 + 3.0, TT_D1 - 3.0):
        lathe("Turntable_Foot", [(0, 0), (1.5, 0), (1.7, 0.6), (1.7, 1.0), (0, 1.0)], M["rubber"],
              "Turntable", seg=24, center=(fx, fd, TOP))
# front: two knobs and a slot
for i, kx in enumerate((-71.4, -46.0)):
    lathe(f"Turntable_Knob_{i + 1}",
          [(0, 0), (1.45, 0), (1.45, 1.0), (1.3, 1.25), (0, 1.25)],
          M["metal_chrome"], "Turntable", seg=48, center=(kx, TT_D1, 40.5), axis="Y")
    box(f"Turntable_Knob_{i + 1}_Mark", kx - 0.1, kx + 0.1, TT_D1 + 1.25, TT_D1 + 1.3, 40.6, 41.7,
        M["tt_black"], "Turntable", bev=0)
box("Turntable_Front_Slot", -65.9, -53.1, TT_D1 - 0.4, TT_D1 + 0.02, 38.0, 38.5, M["tt_black"],
    "Turntable", bev=0)
box("Turntable_LED", -58.9, -58.4, TT_D1, TT_D1 + 0.1, 43.0, 43.5, M["tt_black"], "Turntable", bev=0)
# platter, mat, record, label, spindle
PL_X, PL_D, PL_Z = TTX, (TT_D0 + TT_D1) / 2, TT_Z1 + 0.15
lathe("Turntable_Platter", [(0, 0), (10.6, 0), (10.9, 0.3), (10.9, 1.1), (10.6, 1.25), (0, 1.25)],
      M["tt_platter"], "Turntable", seg=96, center=(PL_X, PL_D, PL_Z))
rec = [(0.36, 1.25), (11.3, 1.25), (11.33, 1.3), (11.33, 1.38), (11.3, 1.43)]
for i in range(60):  # shallow groove profile on the top face
    r = 11.0 - i * (11.0 - 4.6) / 59
    rec.append((r, 1.43 - (0.006 if i % 2 else 0.0)))
rec += [(4.5, 1.45), (0.36, 1.45)]
lathe("Turntable_Record", rec, M["vinyl"], "Turntable", seg=128, closed=True,
      center=(PL_X, PL_D, PL_Z))
lathe("Turntable_Record_Label", [(0.36, 0), (4.4, 0), (4.4, 0.02), (0.36, 0.02)], M["label"],
      "Turntable", seg=96, closed=True, center=(PL_X, PL_D, PL_Z + 1.45))
cyl("Turntable_Spindle", PL_X, PL_D, PL_Z + 1.2, PL_Z + 2.6, 0.35, M["metal_chrome"], "Turntable",
    seg=16)
# tonearm: pivot base at back-right, arm across to the record edge
PV = (TT_X1 - 2.2, TT_D0 + 4.0)
lathe("Turntable_Tonearm_Base", [(0, 0), (1.8, 0), (1.8, 0.8), (1.1, 1.1), (1.1, 2.4), (0, 2.4)],
      M["metal_chrome"], "Turntable", seg=48, center=(PV[0], PV[1], TT_Z1))
bm = bmesh.new()
p0 = W(PV[0], PV[1], TT_Z1 + 2.0)
mid = W(PV[0] - 2.5, PV[1] + 8.0, TT_Z1 + 2.1)
p1 = W(PV[0] - 8.0, PV[1] + 11.5, TT_Z1 + 1.9)
r_arm = 0.28 * CM
segs = 16
pts = []
for i in range(25):  # quadratic bezier
    tt = i / 24
    pts.append((1 - tt) ** 2 * p0 + 2 * (1 - tt) * tt * mid + tt ** 2 * p1)
rings = []
for i, p in enumerate(pts):
    tan = (pts[min(i + 1, 24)] - pts[max(i - 1, 0)]).normalized()
    up = Vector((0, 0, 1))
    side = tan.cross(up).normalized()
    up2 = side.cross(tan).normalized()
    rings.append([bm.verts.new(p + r_arm * (math.cos(2 * math.pi * k / segs) * side +
                                            math.sin(2 * math.pi * k / segs) * up2))
                  for k in range(segs)])
for a, b in zip(rings[:-1], rings[1:]):
    for k in range(segs):
        bm.faces.new([a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]])
bm.faces.new(rings[0][::-1])
bm.faces.new(rings[-1])
new_obj("Turntable_Tonearm", bm, M["metal_chrome"], "Turntable", smooth_angle=60)
hx, hd = PV[0] - 8.0, PV[1] + 11.5
box("Turntable_Headshell", hx - 0.8, hx + 0.8, hd - 0.2, hd + 2.2, TT_Z1 + 1.6, TT_Z1 + 2.0,
    M["tt_black"], "Turntable", bev=0.1)
box("Turntable_Cartridge", hx - 0.6, hx + 0.6, hd + 0.4, hd + 1.8, TT_Z1 + 1.5 + 0.05, TT_Z1 + 1.65,
    M["tt_black"], "Turntable", bev=0.05)
lathe("Turntable_Counterweight", [(0, 0), (1.0, 0), (1.0, 2.2), (0, 2.2)], M["metal_dark"],
      "Turntable", seg=32, center=(PV[0], PV[1] - 3.6, TT_Z1 + 2.0), axis="Y")
lathe("Turntable_Arm_Rest", [(0, 0), (0.35, 0), (0.35, 2.4), (0, 2.4)], M["metal_chrome"],
      "Turntable", seg=16, center=(PV[0] - 1.0, PV[1] + 9.0, TT_Z1))
# lid: shallow tray (outer 30.7 x 22 x 2.6), hinged at the back edge, open ~105 deg
LID_W, LID_L, LID_H, LID_T = TT_X1 - TT_X0, TT_D1 - TT_D0, 2.6, 0.5
bm = bmesh.new()
# built closed (lying on top, opening facing down) around the hinge at origin, then rotated
# top plate
bm_box(bm, TT_X0, TT_X1, -0.0, -LID_L, LID_H - LID_T, LID_H)  # d is negative here: local frame
# rim walls
bm_box(bm, TT_X0, TT_X0 + 0.7, 0, -LID_L, 0, LID_H - LID_T)
bm_box(bm, TT_X1 - 0.7, TT_X1, 0, -LID_L, 0, LID_H - LID_T)
bm_box(bm, TT_X0 + 0.7, TT_X1 - 0.7, 0, -0.7, 0, LID_H - LID_T)
bm_box(bm, TT_X0 + 0.7, TT_X1 - 0.7, -LID_L + 0.7, -LID_L, 0, LID_H - LID_T)
# Built closed with the hinge line on X at the origin, mirrored so it covers the body, then
# rotated about the hinge so it stands up, tilted back 8 deg past vertical.
open_ang = math.radians(90 + 8)
rot = Matrix.Rotation(-open_ang, 4, "X")
mtx = Matrix.Translation(W(0, TT_D0, TT_Z1 + 0.2)) @ rot @ Matrix(((1, 0, 0, 0), (0, -1, 0, 0),
                                                                     (0, 0, 1, 0), (0, 0, 0, 1)))
for v in bm.verts:
    v.co = mtx @ Vector((v.co.x, v.co.y, v.co.z))
lid = new_obj("Turntable_Lid", bm, M["tt_body"], "Turntable")
bevel(lid, 0.15, 2)
for hx_ in (TT_X0 + 5, TT_X1 - 5):
    lathe("Turntable_Hinge", [(0, 0), (0.45, 0), (0.45, 3.0), (0, 3.0)], M["metal_chrome"],
          "Turntable", seg=16, center=(hx_ - 1.5, TT_D0 - 0.3, TT_Z1 + 0.1), axis="X")

# ================================================================ TABLETOP props
# yellow art board leaning on the wall behind the turntable
bm = bmesh.new()
bm_box(bm, -48.5, -28.0, 0, 1.2, 0, 15.0)
lean = math.radians(9)
mtx = Matrix.Translation(W(0, 4.2, TOP)) @ Matrix.Rotation(-lean, 4, "X") @ Matrix.Translation(
    -W(0, 1.2, 0))
bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
yb = new_obj("Art_Board_Yellow_Frame", bm, M["paper"], "Tabletop")
bevel(yb, 0.1, 2)
bm = bmesh.new()
bm_box(bm, -47.7, -28.8, 1.2, 1.3, 0.8, 14.2)
bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
new_obj("Art_Board_Yellow_Panel", bm, M["yellow"], "Tabletop")

# cup on saucer (ribbed stoneware)
CUP_X, CUP_D = -29.7, 14.0
lathe("Saucer", [(0, 0), (4.0, 0), (5.6, 0.55), (6.1, 0.95), (6.0, 1.05), (5.4, 0.75),
                 (3.6, 0.45), (3.4, 0.5), (0, 0.5)], M["saucer"], "Tabletop", seg=96, closed=False,
      center=(CUP_X, CUP_D, TOP))
cup = [(0, 0), (3.1, 0), (3.2, 0.15)]
H_CUP = 5.8
for i in range(1, 49):
    z = 0.15 + (H_CUP - 0.3) * i / 48
    r = 3.2 + 0.25 * (z / H_CUP) + (0.05 if i % 2 else 0.0)
    cup.append((r, z))
cup += [(3.47, H_CUP), (3.2, H_CUP), (3.05, 0.6), (0, 0.6)]
lathe("Cup", cup, M["ceramic"], "Tabletop", seg=96, center=(CUP_X, CUP_D, TOP + 0.5))
lathe("Cup_Coffee", [(0, 0), (3.15, 0), (3.15, 0.05), (0, 0.05)], M["coffee"], "Tabletop",
      seg=64, center=(CUP_X, CUP_D, TOP + 0.5 + H_CUP - 1.1))

# ================================================================ PLANT (pot, soil, stem, leaves)
POT_X, POT_D, POT_H = 55.0, 18.0, 16.0
pot = [(0, 0.0), (7.9, 0.0), (8.1, 0.3), (8.75, POT_H - 0.2), (8.7, POT_H), (8.15, POT_H),
       (7.6, 1.2), (0, 1.2)]
lathe("Plant_Pot", pot, M["pot"], "Plant", seg=96, center=(POT_X, POT_D, TOP))
lathe("Plant_Soil", [(0, 0), (8.25, 0), (8.25, 0.2), (0, 0.6)], M["soil"], "Plant", seg=64,
      center=(POT_X, POT_D, TOP + POT_H - 2.0))


def tube(name, pts, r0, r1, material, parent, segs=12):
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        tan = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(tan.z) < 0.9 else Vector((1, 0, 0))
        s = tan.cross(ref).normalized()
        u = s.cross(tan).normalized()
        r = (r0 + (r1 - r0) * i / (n - 1)) * CM
        rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * k / segs) * s +
                                            math.sin(2 * math.pi * k / segs) * u))
                      for k in range(segs)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(segs):
            bm.faces.new([a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return new_obj(name, bm, material, parent, smooth_angle=70)


STEM_TOP = 73.0
SOIL_Z = TOP + POT_H - 1.8


def curve_pts(ctrl, n=14):
    """Quadratic-ish smooth path through control points (scene cm) -> Blender points."""
    pts = catmull_v([W(*c) for c in ctrl], n)
    return pts


def catmull_v(pts, n=10):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


# main cane and two side branches; each ends in a crown of leaves
BRANCHES = [  # control points (x, d, z) and the crown centre
    [(POT_X, POT_D, SOIL_Z), (POT_X + 0.4, POT_D, SOIL_Z + 8), (POT_X + 0.2, POT_D + 0.5, STEM_TOP)],
    [(POT_X + 0.3, POT_D, SOIL_Z + 9), (POT_X - 3.0, POT_D + 1.0, STEM_TOP - 3),
     (POT_X - 7.5, POT_D + 2.0, STEM_TOP + 1)],
    [(POT_X + 0.3, POT_D, SOIL_Z + 11), (POT_X + 3.5, POT_D - 1.0, STEM_TOP - 1),
     (POT_X + 7.0, POT_D - 0.5, STEM_TOP + 4)],
]
for bi, ctrl in enumerate(BRANCHES):
    tube(f"Plant_Stem_{bi + 1}", curve_pts(ctrl, 8), 1.1 if bi == 0 else 0.7, 0.45, M["stem"], "Plant",
         segs=12)


def leaf_mesh(bm, L, Wd, fold, droop, twist, base, az, el, roll, petiole=0.16):
    nu, nv = 26, 9
    grid = []
    for i in range(nu + 1):
        u = i / nu
        if u <= petiole:  # stalk
            w = 0.35
        else:
            ub = (u - petiole) / (1 - petiole)
            # elliptic blade, widest just below the middle, drawn-out tip
            w = max(0.35 * (1 - ub) ** 2, Wd * math.sin(math.pi * ub ** 0.9) ** 0.7) if ub < 1 else 0.0
        row = []
        for j in range(nv + 1):
            v = (j / nv) * 2 - 1
            y = v * w / 2
            # V-fold along the midrib and the arching droop towards the tip
            z = -fold * abs(v) * w / 2 * 0.28 - droop * L * u ** 2.2
            x = u * L
            ca, sa = math.cos(twist * u), math.sin(twist * u)
            y, z = y * ca - z * sa, y * sa + z * ca
            row.append(Vector((x, y, z)))
        grid.append(row)
    R = (Matrix.Rotation(az, 3, "Z") @ Matrix.Rotation(-el, 3, "Y") @ Matrix.Rotation(roll, 3, "X"))
    verts = [[bm.verts.new(base + (R @ p) * CM) for p in row] for row in grid]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new([verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]])


bm = bmesh.new()
golden = math.radians(137.5)
CROWNS = [(15, 0.0), (12, math.radians(160)), (13, math.radians(-20))]  # leaves, preferred heading
for bi, ((n_l, pref), ctrl) in enumerate(zip(CROWNS, BRANCHES)):
    cx, cdd, cz = ctrl[-1]
    for k in range(n_l):
        t_ = k / (n_l - 1)  # 0 = lowest/oldest leaf of the crown
        az = k * golden + random.uniform(-0.3, 0.3)
        if bi:  # side crowns lean away from the centre
            az = az * 0.75 + pref * 0.25
        el = math.radians(0 + 70 * t_ + random.uniform(-10, 10))
        L = random.uniform(19, 25) * (1.0 - 0.22 * t_)
        Wd = random.uniform(5.8, 7.2) * (1.0 - 0.12 * t_)
        droop = random.uniform(0.28, 0.5) * (1.0 - 0.55 * t_)
        back = max(0.0, math.sin(az))  # +Y in Blender points into the wall
        L *= 1.0 - 0.4 * back
        el += math.radians(15) * back
        zc = cz - 4.0 + 5.0 * t_
        base = W(cx + 0.4 * math.cos(az), cdd - 0.4 * math.sin(az), zc)
        leaf_mesh(bm, L, Wd, fold=random.uniform(0.6, 1.1), droop=droop,
                  twist=random.uniform(-0.45, 0.45), base=base, az=az, el=el,
                  roll=random.uniform(-0.35, 0.35))
leaves = new_obj("Plant_Leaves", bm, M["leaf"], "Plant", smooth_angle=80)
sol = leaves.modifiers.new("Solidify", "SOLIDIFY")
sol.thickness = 0.12 * CM
sol.offset = 0
apply_mods(leaves)
smooth(leaves, 80)

# ================================================================ BOOKS (left box)
IN_Z0 = SB_T  # inner floor of a box
stack = [  # (height, x0 photo, x1 photo, depth, cover material)
    (3.8, 378, 538, 22.0, "book_cover_a"),
    (2.7, 380, 546, 21.0, "book_cover_b"),
    (4.0, 377, 544, 23.0, "book_cover_a"),
    (2.0, 376, 541, 20.0, "book_cover_b"),
    (2.4, 378, 538, 21.0, "book_cover_a"),
    (3.8, 378, 538, 22.0, "book_cover_b"),
]
z = IN_Z0
for i, (h, xa, xb, dep, cm_) in enumerate(stack):
    x0, x1 = (xa - 640) / 6.58, (xb - 640) / 6.58
    dc = 21.0 + random.uniform(-0.8, 0.8)
    d0, d1 = dc - dep / 2, dc + dep / 2
    cov = 0.22
    box(f"Book_{i + 1}_Cover_Bottom", x0, x1, d0, d1, z, z + cov, M[cm_], "Books", bev=0.05, seg=2)
    box(f"Book_{i + 1}_Cover_Top", x0, x1, d0, d1, z + h - cov, z + h, M[cm_], "Books", bev=0.05,
        seg=2)
    # rounded spine at the back
    bm = bmesh.new()
    sd0 = d0 + 0.35
    bm_lathe(bm, [(0, 0), (h / 2, 0), (h / 2, x1 - x0), (0, x1 - x0)], 24,
             center=(x0, sd0, z + h / 2), axis="X")
    for v in bm.verts:  # flatten the round spine to 35 % depth
        dd = -v.co.y / CM
        v.co.y = -(sd0 + (dd - sd0) * 0.35) * CM
    new_obj(f"Book_{i + 1}_Spine", bm, M[cm_], "Books", smooth_angle=60)
    box(f"Book_{i + 1}_Pages", x0 + 0.25, x1 - 0.35, d0 + 0.3, d1 - 0.35, z + cov, z + h - cov,
        M["book_cream"], "Books", bev=0.05, seg=1)
    z += h
# charcoal storage box on top, with lid
bx0, bx1 = (387 - 640) / 6.58, (522 - 640) / 6.58
box("Storage_Box", bx0, bx1, 11.0, 31.0, z, z + 9.4, M["box_dark"], "Books", bev=0.2)
box("Storage_Box_Lid", bx0 - 0.25, bx1 + 0.25, 10.75, 31.25, z + 9.4 - 2.4, z + 10.4, M["box_dark"],
    "Books", bev=0.2)
box("Book_Back_Dark", bx0 + 2.0, (542 - 640) / 6.58, 4.5, 11.0, z, z + 10.2, M["box_dark"], "Books",
    bev=0.1)

# ================================================================ RECORDS (right box)
R_IN_X0 = BOXES[1][1] + SB_T + 0.2
REC_H, REC_DEP = 24.8, 26.0
REC_D0 = SB_D1 - 2.2 - REC_DEP
sleeve_mats = ["sleeve_black", "sleeve_cream", "sleeve_brown", "sleeve_black", "sleeve_red",
               "sleeve_orange", "sleeve_black", "sleeve_cream"]
N_REC = 58
thick = [random.choice([0.35, 0.4, 0.45, 0.6, 0.8, 1.0]) for _ in range(N_REC)]
angles = [math.radians(1.0 + 17.0 * (i / (N_REC - 1)) ** 2.2) for i in range(N_REC)]
# place each sleeve resting on the previous one; leaning left (top towards -X)
xb = R_IN_X0 + 0.6
for i in range(N_REC):
    a = angles[i]
    th = thick[i]
    bm = bmesh.new()
    bm_box(bm, 0, th, REC_D0, REC_D0 + REC_DEP, 0, REC_H)
    mtx = Matrix.Translation(W(xb, 0, IN_Z0 + 0.02)) @ Matrix.Rotation(-a, 4, "Y")
    bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
    mname = sleeve_mats[i % len(sleeve_mats)] if random.random() > 0.3 else "sleeve_black"
    ob = new_obj(f"Record_{i + 1:02d}", bm, M[mname], "Records")
    bevel(ob, 0.06, 1)
    # the next sleeve leans on this one: its foot moves right by the sleeve thickness
    # plus however much further it leans
    a2 = angles[min(i + 1, N_REC - 1)]
    xb += th / math.cos(a) + REC_H * (math.sin(a2) - math.sin(a)) + random.uniform(0.0, 0.08)

# ================================================================ CABLE + PLUG
lathe("Plug_Body", [(0, 0), (1.9, 0), (1.9, 1.6), (1.2, 2.6), (0.5, 3.3), (0, 3.3)], M["cable"],
      "Architecture", seg=32, center=(SOCK[0], 0.9, SOCK[1]), axis="Y")
cable = [W(SOCK[0], 4.0, SOCK[1] - 0.5), W(SOCK[0], 4.6, SOCK[1] - 4), W(SOCK[0] + 0.3, 4.8, 12),
         W(SOCK[0] + 1.0, 5.0, 5.5), W(SOCK[0] + 3.0, 6.0, 3.4), W(SOCK[0] + 7.0, 7.0, 2.86),
         W(SOCK[0] + 12.0, 8.0, 2.85), W(SOCK[0] + 20.0, 9.0, 2.85)]


def catmull(pts, n=10):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


tube("Cable_Turntable", catmull(cable, 12), 0.35, 0.35, M["cable"], "Architecture", segs=10)
# short cable from the plug up behind the sideboard to the turntable
up = [W(SOCK[0], 3.3, SOCK[1] + 0.5), W(SOCK[0] + 0.5, 1.8, SOCK[1] + 6), W(SOCK[0] + 2, 1.2, TOP - 2),
      W(SOCK[0] + 6, 1.6, TOP + 2.5), W(SOCK[0] + 9, 3.0, TT_Z0 + 2.0), W(SOCK[0] + 10.5, TT_D0 + 0.2,
                                                                         TT_Z0 + 2.0)]
tube("Cable_Power", catmull(up, 12), 0.3, 0.3, M["cable"], "Architecture", segs=10)

# ================================================================ RUG (chunky loop knit)
RUG_X0, RUG_X1, RUG_D0, RUG_D1, RUG_T = -150.0, 33.8, 91.0, 330.0, 1.0
box("Rug_Base", RUG_X0, RUG_X1, RUG_D0, RUG_D1, 0.0, RUG_T * 0.6, M["rug"], "Rug", bev=0.3)
# knotted surface: one bump per stitch (2.2 x 2.0 cm), as a single mesh
bm = bmesh.new()
sx, sd = 2.2, 2.0
proto = bmesh.new()
bmesh.ops.create_uvsphere(proto, u_segments=6, v_segments=4, radius=1.0)
pverts = [v.co.copy() for v in proto.verts]
pfaces = [[v.index for v in f.verts] for f in proto.faces]
proto.free()
nx = int((RUG_X1 - RUG_X0 - 2) / sx)
nd = int((RUG_D1 - RUG_D0 - 2) / sd)
for i in range(nx):
    for j in range(nd):
        cx = RUG_X0 + 1 + sx * (i + 0.5)
        cd = RUG_D0 + 1 + sd * (j + 0.5) + (0.5 * sd if i % 2 else 0) * 0.0
        if cd > RUG_D1 - 1.5:
            continue
        cz = RUG_T * 0.6
        vs = [bm.verts.new(W(cx + p.x * sx * 0.48, cd + p.y * sd * 0.5, cz + max(p.z, -0.2) * 0.55))
              for p in pverts]
        for f in pfaces:
            bm.faces.new([vs[k] for k in f])
rug = new_obj("Rug_Knit_Loops", bm, M["rug"], "Rug", smooth_angle=89)

# ================================================================ EXTERIOR (seen through the window)
# deck, glass balustrade, timber slat screen and a white pergola
box("Exterior_Deck", -40, 220, -WALL_T - 260, -WALL_T, -6, -1.5, M["ext_floor"], "Exterior", bev=0)
box("Exterior_Balustrade_Glass", -40, 220, -WALL_T - 120, -WALL_T - 119, -1.5, 98, M["glass"],
    "Exterior", bev=0)
box("Exterior_Balustrade_Rail", -40, 220, -WALL_T - 121.5, -WALL_T - 117.5, 98, 102, M["steel"],
    "Exterior", bev=0.2)
for i, xx in enumerate(range(-40, 221, 3)):
    if i % 2 == 0:
        box("Exterior_Slat", xx, xx + 2.2, -WALL_T - 255, -WALL_T - 251, -1.5, 210, M["ext_wood"],
            "Exterior", bev=0.1)
box("Exterior_Slat_Rail", -40, 220, -WALL_T - 251, -WALL_T - 247, 60, 66, M["ext_wood"], "Exterior",
    bev=0.1)
for i in range(7):
    xx = -30 + i * 38
    box("Exterior_Pergola_Beam", xx, xx + 6, -WALL_T - 260, -WALL_T, 262, 280, M["ext_white"],
        "Exterior", bev=0.2)
box("Exterior_Pergola_Header", -40, 220, -WALL_T - 266, -WALL_T - 254, 250, 282, M["ext_white"],
    "Exterior", bev=0.2)
lathe("Exterior_Planter", [(0, 0), (16, 0), (19, 45), (18, 46), (0, 46)], M["pot"], "Exterior",
      seg=48, center=(120, -WALL_T - 200, -1.5))

# ================================================================ CAMERA (matches the photo)
CAM_D, CAM_H = 380.0, 74.0
cam_data = bpy.data.cameras.new("Cam_Reference")
cam_data.lens = 70.7
cam_data.sensor_fit = "HORIZONTAL"
cam_data.sensor_width = 36.0
# shift is in units of the sensor-fit dimension (the 1200 px width): the horizon sits
# 128 px below the image centre and the centre line 40 px right of it
cam_data.shift_x = -40.0 / 1200.0
cam_data.shift_y = 128.0 / 1200.0
cam_data.clip_start = 0.05
cam_data.clip_end = 50
cam = bpy.data.objects.new("Cam_Reference", cam_data)
scene.collection.objects.link(cam)
cam.location = W(0.0, CAM_D, CAM_H)
cam.rotation_euler = (math.radians(90), 0, 0)
cam.parent = GROUPS["AMORE_Interior"]
scene.camera = cam
scene.render.resolution_x = 1200
scene.render.resolution_y = 1600

# reference photo as camera background (Blender only)
img_path = os.path.join(TEX, "reference.jpg")
if os.path.exists(img_path):
    img = bpy.data.images.load(img_path)
    cam_data.show_background_images = True
    bg = cam_data.background_images.new()
    bg.image = img
    bg.alpha = 0.5

# ---------------------------------------------------------------- textures
# poster_amore.png: the AMORE letters drawn from the same outlines as the letter meshes,
# print_tree.png: the tree print cut out of the reference photo (it is shot square-on)
try:
    from PIL import Image, ImageDraw

    PPC = 40  # px per cm
    px0, px1, pz0, pz1 = PX0 + 1.0, PX1 - 1.0, PZ0 + 1.0, PZ1 - 1.0
    im = Image.new("RGB", (int((px1 - px0) * PPC), int((pz1 - pz0) * PPC)), (239, 227, 207))
    dr = ImageDraw.Draw(im)

    def tp(x, z):
        return ((x - px0) * PPC, (pz1 - z) * PPC)

    for poly in letters.values():
        for pg in (list(poly.geoms) if hasattr(poly, "geoms") else [poly]):
            dr.polygon([tp(*c) for c in pg.exterior.coords], fill=(216, 38, 28))
            for hole in pg.interiors:
                dr.polygon([tp(*c) for c in hole.coords], fill=(239, 227, 207))
    im.save(os.path.join(TEX, "poster_amore.png"))
    ref = Image.open(os.path.join(TEX, "reference.jpg")).convert("RGB")
    ref.crop((102, 540, 285, 760)).resize((183 * 6, 220 * 6), Image.LANCZOS).save(
        os.path.join(TEX, "print_tree.png"))
except ImportError:
    print("Pillow not installed: textures not regenerated")

# image textures for the poster and the tree print
for mname, fname in (("Poster_Paper_Cream", "poster_amore.png"), ("Print_Tree", "print_tree.png")):
    p = os.path.join(TEX, fname)
    if not os.path.exists(p):
        continue
    m = bpy.data.materials[mname]
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(p)
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])

# ================================================================ EXPORT
if "--no-export" not in sys.argv:
    # stats
    tris = 0
    objs = [o for o in scene.objects if o.type == "MESH"]
    for o in objs:
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
    print(f"objects: {len(objs)} meshes, {tris} triangles")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "amore_interior.blend"))
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "amore_interior.fbx"),
                             use_selection=False, object_types={"EMPTY", "MESH", "CAMERA"},
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                             mesh_smooth_type="FACE", use_mesh_modifiers=True,
                             path_mode="RELATIVE", embed_textures=False, axis_forward="-Z", axis_up="Y",
                             bake_space_transform=False)
    bpy.ops.wm.obj_export(filepath=os.path.join(OUT, "amore_interior.obj"), global_scale=100.0,
                          forward_axis="NEGATIVE_Z", up_axis="Y", export_materials=True,
                          export_normals=True, export_uv=True, path_mode="RELATIVE")
    print("written to", OUT)
