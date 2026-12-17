# Builds the "open gift box workshop / chair Christmas tree" diorama in Blender,
# matched to the reference image through a fitted camera, then exports it for Cinema 4D.
# Units: metres (the figure is 1.64 m tall). Z is up in Blender; the FBX export converts to C4D's Y-up.
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Euler, Quaternion
import lib3d as L
from lib3d import mat, box, cyl, sphere, limb, tube, ribbon, trs, group, polygon_slab, catmull, instance, between
import cam as C

OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.abspath('out')
L.TEX = os.path.join(OUT, 'textures')
random.seed(3)
L.reset()
sc = bpy.context.scene

HX, HY = 2.2, 2.115          # half extents of the wooden floor
BASE = 0.25                  # box thickness

# ------------------------------------------------------------------ materials
M = dict(
    paper=mat('Paper_Stripes', '#9db0de', 0.65, tex='paper_stripes'),
    card=mat('Cardboard', '#c98c55', 0.8, tex='cardboard'),
    band=mat('Paper_SnowflakeBand', '#1d4fb6', 0.55, tex='snowflake_band'),
    floor=mat('Wood_Floor', '#e9a256', 0.4, tex='floor_parquet', coat=0.15),
    wood=mat('Wood_Light', '#e3b06d', 0.5, tex='wood_light'),
    woodm=mat('Wood_Medium', '#cf9150', 0.5, tex='wood_medium'),
    peg=mat('Pegboard', '#e7a65a', 0.6, tex='pegboard'),
    fabric=mat('Chair_Fabric_Blue', '#3f6cbd', 0.8, sheen=0.2),
    core=mat('Tree_Core_Navy', '#24488f', 0.9),
    steel=mat('Steel', '#c4c8d0', 0.3, metal=1.0),
    copper=mat('Copper', '#d08a4a', 0.35, metal=0.7),
    bluepaint=mat('Blue_Paint', '#1f4fb0', 0.35),
    sweater=mat('Sweater_Nordic', '#eef0f6', 0.9, tex='sweater', sheen=0.4),
    jeans=mat('Denim', '#22355c', 0.85),
    apron=mat('Apron_Leather', '#7b4a27', 0.6),
    boots=mat('Boots', '#5b3720', 0.55),
    skin=mat('Skin', '#e0a47c', 0.5),
    beanie=mat('Beanie_Navy', '#2d4d8c', 0.95, sheen=0.5),
    satin=mat('Ribbon_Satin_White', '#f3f5fc', 0.22, sheen=0.3),
    gift=mat('Gift_Blue', '#1f52bb', 0.4),
    bulb=mat('FairyLight_Bulb', '#ffd27a', 0.3, emit='#ffb347', emit_strength=9),
    wire=mat('FairyLight_Wire', '#6b5428', 0.5),
    lampbulb=mat('Lamp_Bulb', '#fff2cf', 0.2, emit='#ffd89a', emit_strength=60),
    bg=mat('Backdrop_Blue', '#0b4fd0', 0.95),
    dark=mat('Dark_Hole', '#0d1b3d', 0.8),
    pencil=mat('Pencil_Yellow', '#e8b63a', 0.5),
)

# ------------------------------------------------------------------ box: floor, flaps, walls
group('GiftBox_Workshop')
for g in ('Box', 'Workshop', 'ChairTree', 'Carpenter', 'Ladder', 'FairyLights', 'Props', 'Ribbons', 'Backdrop', 'Lights'):
    group(g, 'GiftBox_Workshop')

# base: parquet on top, cardboard sides
bm = L.bm_box(HX * 2, HY * 2, BASE, center=(0, 0, -BASE / 2))
L.box_uv(bm, 1 / 4.4)
L.mat_by_normal(bm, lambda n, f: 0 if n.z > 0.9 else 1)
L.obj_from_bm('Floor_Base', bm, [M['floor'], M['card']], 'Box')


def flap(name, pts, axis):
    """two layers: a 2 cm paper top (cardboard edges) on a slab whose sides carry the snowflake band"""
    def top_fn(n, f):
        return 0 if n.z > 0.9 else 1
    polygon_slab(name + '_Top', pts, 0.022, trs((0, 0, -0.022)), [M['paper'], M['card']], 'Box', top_fn, uv=1 / 1.6)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -BASE)) for x, y in pts]
    f = bm.faces.new(vs); bm.normal_update()
    if f.normal.z < 0: f.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += BASE - 0.022
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.verify(); bm.normal_update()
    for fc in bm.faces:
        if abs(fc.normal.z) > 0.9:
            fc.material_index = 1
            for l in fc.loops: l[uv].uv = (l.vert.co.x, l.vert.co.y)
            continue
        # sides: u along the edge, v across the thickness -> the band runs along every outer edge
        d = Vector((-fc.normal.y, fc.normal.x, 0))
        hinge = (axis == 'x' and abs(fc.normal.x) > 0.9 and fc.calc_center_median().x > -2.25 and fc.calc_center_median().x < 0) or \
                (axis == 'y' and abs(fc.normal.y) > 0.9 and fc.calc_center_median().y > -2.2)
        fc.material_index = 1 if hinge else 0
        for l in fc.loops:
            l[uv].uv = (l.vert.co.to_2d().dot(d.to_2d()) / 1.9, (l.vert.co.z + BASE) / (BASE - 0.022))
    L.obj_from_bm(name + '_Rim', bm, [M['band'], M['card']], 'Box')


flap('Flap_Left', [(-HX, HY), (-HX, -HY), (-3.6, -HY), (-3.47, 1.74)], 'x')
flap('Flap_Right', [(-HX, -HY), (HX, -HY), (1.86, -3.5), (-HX, -3.5)], 'y')

WT = 0.04  # wall thickness


def wall_fn(n, f):
    return 0 if n.z > 0.9 else 1


# left wall: stands on the back-left edge (y = +HY), paper facing the room
LW = [(-2.24, 0), (1.12, 0), (0.84, 3.38), (-2.48, 3.08), (-2.78, 2.78)]
LWM = Matrix(((1, 0, 0, 0), (0, 0, -1, HY + WT), (0, 1, 0, 0), (0, 0, 0, 1)))
polygon_slab('Wall_Left', LW, WT, LWM, [M['paper'], M['card']], 'Box', wall_fn, uv=1 / 1.6)
# punched hole near the top-left with a metal eyelet
hole = Vector(C.hit(190, 603, (0, 1, 0), HY)); hole.y = HY - 0.002
o = cyl('Wall_Left_Hole', 0.045, 0.045, 0.004, hole, (90, 0, 0), M['dark'], 'Box', segs=24)
bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.009, location=hole, rotation=(math.pi / 2, 0, 0))
t = bpy.context.active_object; t.name = 'Wall_Left_Eyelet'; t.data.materials.append(M['steel']); t.parent = group('Box')

# right wall: stands on the back-right edge (x = +HX)
RW = [(-0.92, 0), (2.08, 0), (2.44, 2.3), (2.34, 2.56), (-0.56, 3.12)]
RWM = Matrix(((0, 0, -1, HX + WT), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
polygon_slab('Wall_Right', RW, WT, RWM, [M['paper'], M['card']], 'Box', wall_fn, uv=1 / 1.6)


def quad_slab(name, P, thick, mats, parent, top_index=0):
    """slab from 4 coplanar world points, extruded along their normal"""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in P]
    f = bm.faces.new(vs); bm.normal_update()
    nrm = f.normal.copy()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co -= nrm * thick
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    L.box_uv(bm, 1 / 1.6)
    bm.normal_update()
    for fc in bm.faces:
        fc.material_index = top_index if fc.normal.dot(nrm) > 0.9 else 1 - top_index
    return L.obj_from_bm(name, bm, mats, parent)


# folded-back top flap of the right wall (its kraft inside faces the camera)
a = RWM @ Vector((-0.56, 3.12, 0)); b = RWM @ Vector((2.34, 2.56, 0))
e = (b - a).normalized(); up = Vector((0, 0, 1)); up = (up - e * up.dot(e)).normalized()
back = Vector((1, 0, 0))
fold = (up * math.cos(math.radians(62)) + back * math.sin(math.radians(62))).normalized() * 0.42
quad_slab('Wall_Right_TopFlap', [a, b, b + fold + e * -0.18, a + fold + e * 0.12], 0.03, [M['card'], M['paper']], 'Box')

# ------------------------------------------------------------------ workshop (left wall)
WS = 'Workshop'
# pegboards
box('Pegboard_Main', (1.72, 0.022, 0.98), (-1.12, HY - 0.03, 1.55), m=M['peg'], parent=WS, uv=1 / 1.0)
box('Pegboard_Side', (0.72, 0.022, 0.72), (0.2, HY - 0.03, 1.6), m=M['peg'], parent=WS, uv=1 / 1.0)
PY = HY - 0.05  # tool plane
# saw
bm = bmesh.new()
for p in [(-0.05, 0, 0.0), (0.06, 0, 0.04), (0.1, 0, 0.62), (-0.08, 0, 0.62)]:
    bm.verts.new(p)
bm.faces.new(bm.verts); L.box_uv(bm, 2)
sol = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
for v in [x for x in sol['geom'] if isinstance(x, bmesh.types.BMVert)]: v.co.y -= 0.004
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
L.obj_from_bm('Saw_Blade', bm, M['steel'], WS, matrix=trs((-1.82, PY, 1.18), (0, -6, 0)))
box('Saw_Handle', (0.16, 0.035, 0.2), (-1.81, PY - 0.01, 1.9), (0, -6, 0), M['woodm'], WS, bevel=0.015)
# chisels
for i, x in enumerate((-1.55, -1.45, -1.35, -1.25)):
    cyl(f'Chisel_{i+1}_Handle', 0.028, 0.034, 0.24, (x, PY - 0.02, 1.86), m=M['woodm'], parent=WS, segs=12)
    box(f'Chisel_{i+1}_Blade', (0.03, 0.008, 0.26), (x, PY - 0.02, 1.62), m=M['steel'], parent=WS)
# mallet
box('Mallet_Head', (0.2, 0.11, 0.11), (-1.03, PY - 0.05, 1.92), m=M['woodm'], parent=WS, bevel=0.015, uv=3)
cyl('Mallet_Handle', 0.02, 0.02, 0.4, (-1.03, PY - 0.05, 1.66), m=M['wood'], parent=WS, segs=10)
# square frame + two blue clamps on the side board
for nm, sz, loc in (('Frame_Top', (0.36, 0.03, 0.04), (0.06, 0, 1.86)), ('Frame_Bottom', (0.36, 0.03, 0.04), (0.06, 0, 1.5)),
                    ('Frame_Left', (0.04, 0.03, 0.4), (-0.1, 0, 1.68)), ('Frame_Right', (0.04, 0.03, 0.4), (0.22, 0, 1.68))):
    box(nm, sz, (loc[0], PY - 0.01, loc[2]), m=M['wood'], parent=WS, uv=3)
for i, x in enumerate((0.33, 0.47)):
    box(f'Clamp_{i+1}_Spine', (0.03, 0.03, 0.26), (x, PY - 0.03, 1.72), m=M['bluepaint'], parent=WS, bevel=0.008)
    box(f'Clamp_{i+1}_JawTop', (0.09, 0.03, 0.03), (x + 0.045, PY - 0.03, 1.84), m=M['bluepaint'], parent=WS, bevel=0.008)
    box(f'Clamp_{i+1}_JawBottom', (0.09, 0.03, 0.03), (x + 0.045, PY - 0.03, 1.6), m=M['bluepaint'], parent=WS, bevel=0.008)
    cyl(f'Clamp_{i+1}_Screw', 0.008, 0.008, 0.16, (x + 0.08, PY - 0.03, 1.66), m=M['steel'], parent=WS, segs=8)

# wall lamp: plate, goose-neck arm, copper shade, bulb
plate = Vector((-0.47, HY - 0.01, 2.97))
shade_c = Vector((-0.33, 1.68, 2.42))
cyl('Lamp_WallPlate', 0.05, 0.05, 0.02, plate, (90, 0, 0), M['copper'], WS)
arm = catmull([plate, plate + Vector((0, -0.12, 0.08)), Vector((-0.38, 1.82, 3.02)), Vector((-0.34, 1.7, 2.9)), shade_c + Vector((0, 0, 0.17))], 10)
tube('Lamp_Arm', arm, 0.014, M['copper'], WS)
bm = L.bm_cyl(0.3, 0.06, 0.2, 40, caps=False)
for v in bm.verts:  # dome profile
    k = min(1.0, max(0.0, (v.co.z + 0.1) / 0.2))
    r = 0.3 * (1 - k ** 1.7) + 0.06 * k ** 1.7
    l = Vector((v.co.x, v.co.y)).length
    if l > 0: v.co.x *= r / l; v.co.y *= r / l
L.box_uv(bm, 3)
o = L.obj_from_bm('Lamp_Shade', bm, M['copper'], WS, smooth=True, matrix=trs(shade_c + Vector((0, 0, 0.06))))
o.modifiers.new('Solidify', 'SOLIDIFY').thickness = 0.008
cyl('Lamp_Socket', 0.04, 0.04, 0.06, shade_c + Vector((0, 0, 0.16)), m=M['copper'], parent=WS)
sphere('Lamp_Bulb', 0.055, shade_c + Vector((0, 0, 0.0)), m=M['lampbulb'], parent=WS)

# workbench
bx0, bx1, by0, by1, bz = -2.02, -0.42, 1.4, 2.06, 0.95
box('Bench_Top', (bx1 - bx0, by1 - by0, 0.08), ((bx0 + bx1) / 2, (by0 + by1) / 2, bz - 0.04), m=M['wood'], parent=WS, bevel=0.01, uv=1 / 1.2)
for i, (x, y) in enumerate(((bx0 + 0.08, by0 + 0.06), (bx1 - 0.08, by0 + 0.06), (bx0 + 0.08, by1 - 0.06), (bx1 - 0.08, by1 - 0.06))):
    box(f'Bench_Leg_{i+1}', (0.08, 0.08, bz - 0.08), (x, y, (bz - 0.08) / 2), m=M['wood'], parent=WS, bevel=0.006, uv=1 / 1.2)
box('Bench_Apron', (bx1 - bx0 - 0.1, 0.03, 0.12), ((bx0 + bx1) / 2, by0 + 0.05, bz - 0.14), m=M['wood'], parent=WS, uv=1 / 1.2)
box('Bench_Shelf', (bx1 - bx0 - 0.08, by1 - by0 - 0.06, 0.04), ((bx0 + bx1) / 2, (by0 + by1) / 2, 0.24), m=M['wood'], parent=WS, uv=1 / 1.2)
for i, x in enumerate((-1.72, -1.27, -0.82)):  # open storage boxes on the shelf
    g = f'Bench_Box_{i+1}'
    box(g + '_Bottom', (0.36, 0.42, 0.02), (x, 1.73, 0.27), m=M['wood'], parent=WS, uv=2)
    box(g + '_Front', (0.36, 0.02, 0.16), (x, 1.53, 0.35), m=M['wood'], parent=WS, uv=2)
    box(g + '_Back', (0.36, 0.02, 0.16), (x, 1.93, 0.35), m=M['wood'], parent=WS, uv=2)
    box(g + '_SideL', (0.02, 0.42, 0.16), (x - 0.17, 1.73, 0.35), m=M['wood'], parent=WS, uv=2)
    box(g + '_SideR', (0.02, 0.42, 0.16), (x + 0.17, 1.73, 0.35), m=M['wood'], parent=WS, uv=2)
    box(g + '_Handle', (0.1, 0.01, 0.025), (x, 1.515, 0.38), m=M['woodm'], parent=WS)
# vice (front left of the top)
box('Vise_Body', (0.2, 0.14, 0.12), (-1.55, by0 + 0.02, bz + 0.02), m=M['bluepaint'], parent=WS, bevel=0.015)
box('Vise_Jaw', (0.22, 0.04, 0.1), (-1.55, by0 - 0.08, bz + 0.03), m=M['bluepaint'], parent=WS, bevel=0.012)
cyl('Vise_Screw', 0.014, 0.014, 0.2, (-1.55, by0 - 0.13, bz), (90, 0, 0), M['steel'], WS, segs=10)
cyl('Vise_Handle', 0.008, 0.008, 0.22, (-1.55, by0 - 0.22, bz), (0, 0, 0), M['steel'], WS, segs=8)
# hand plane on the bench
box('Plane_Body', (0.3, 0.08, 0.06), (-0.95, 1.72, bz + 0.03), (0, 0, 8), M['woodm'], WS, bevel=0.012, uv=3)
box('Plane_Sole', (0.32, 0.085, 0.012), (-0.95, 1.72, bz + 0.006), (0, 0, 8), M['steel'], WS)
sphere('Plane_Knob', 0.03, (-1.07, 1.7, bz + 0.08), m=M['bluepaint'], parent=WS)
box('Plane_Tote', (0.05, 0.03, 0.08), (-0.86, 1.73, bz + 0.09), (0, 0, 8), M['bluepaint'], WS, bevel=0.01)
# pencil cups
for i, (x, y) in enumerate(((-1.88, 1.75), (-1.76, 1.82))):
    cyl(f'PencilCup_{i+1}', 0.045, 0.045, 0.12, (x, y, bz + 0.06), m=M['steel'], parent=WS)
    for k in range(5):
        a = k * 1.3
        p1 = Vector((x + 0.015 * math.cos(a), y + 0.015 * math.sin(a), bz + 0.02))
        p2 = p1 + Vector((0.03 * math.cos(a), 0.03 * math.sin(a), 0.2 + 0.03 * (k % 2)))
        limb(f'Pencil_{i+1}_{k+1}', p1, p2, 0.006, 0.006, M['pencil'] if k % 2 else M['woodm'], WS, segs=6, end_caps=False)

# ------------------------------------------------------------------ chair model (tub armchair, faces +X)
def make_tub_chair():
    parts = []
    bm = bmesh.new()
    segs, rows = 36, 6
    a0, a1 = math.radians(62), math.radians(298)
    R_out, R_in, zb = 0.29, 0.235, 0.36
    def top(a):
        k = (1 + math.cos(a - math.pi)) / 2
        return 0.56 + 0.2 * k ** 1.4
    grid = []
    for side, R in (('out', R_out), ('in', R_in)):
        layer = []
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            col = []
            for j in range(rows + 1):
                zt = top(a) - (0.0 if side == 'out' else 0.0)
                z = zb + (zt - zb) * j / rows if side == 'out' else 0.44 + (zt - 0.44) * j / rows
                bulge = 1 + 0.06 * math.sin(math.pi * j / rows)
                col.append(bm.verts.new((R * bulge * math.cos(a), R * bulge * math.sin(a) * 1.05, z)))
            layer.append(col)
        grid.append(layer)
    out, inn = grid
    for i in range(segs):
        for j in range(rows):
            bm.faces.new((out[i][j], out[i + 1][j], out[i + 1][j + 1], out[i][j + 1]))
            bm.faces.new((inn[i][j], inn[i][j + 1], inn[i + 1][j + 1], inn[i + 1][j]))
        bm.faces.new((out[i][rows], out[i + 1][rows], inn[i + 1][rows], inn[i][rows]))  # rolled top
        bm.faces.new((out[i][0], inn[i][0], inn[i + 1][0], out[i + 1][0]))
    for i in (0, segs):
        q = [out[i][j] for j in range(rows + 1)] + [inn[i][j] for j in range(rows, -1, -1)]
        bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    L.box_uv(bm, 2)
    shell = L.obj_from_bm('Chair_Shell', bm, M['fabric'], None, smooth=True, subsurf=1)
    # seat cushion + base pan
    cbm = L.bm_box(0.44, 0.46, 0.1, bevel=0.035, segs=3, center=(0.03, 0, 0.42))
    L.box_uv(cbm, 2)
    cushion = L.obj_from_bm('Chair_Cushion', cbm, M['fabric'], None, smooth=True)
    pbm = L.bm_cyl(0.28, 0.27, 0.07, 36, z0=0.33)
    for v in pbm.verts: v.co.y *= 1.05
    L.box_uv(pbm, 2)
    pan = L.obj_from_bm('Chair_Base', pbm, M['fabric'], None, smooth=True)
    L.sharpen_caps(pan)
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p1 = Vector((0.15 * sx, 0.15 * sy, 0.34)); p2 = Vector((0.22 * sx, 0.22 * sy, 0.0))
            legs.append(limb('Chair_Leg', p1, p2, 0.022, 0.013, M['wood'], None, segs=10, end_caps=False))
    # merge into one mesh (keeps subdivision only on the shell, which is applied first)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(shell.evaluated_get(dg))
    bm = bmesh.new(); bm.from_mesh(me)
    for o in [cushion, pan] + legs:
        m2 = o.data.copy(); m2.transform(o.matrix_world)
        # material index: 0 fabric, 1 wood
        for p in m2.polygons: p.material_index = 1 if o in legs else 0
        bm.from_mesh(m2); bpy.data.meshes.remove(m2)
    for o in [shell, cushion, pan] + legs:
        bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    chair = L.obj_from_bm('Chair_Source', bm, [M['fabric'], M['wood']], None, smooth=True)
    return chair


chair_src = make_tub_chair()
chair_src.hide_render = True; chair_src.hide_viewport = True

# ------------------------------------------------------------------ chair tree
TC = Vector((0.32, -0.42, 0))
tiers = [  # (z, ring radius, count, scale)
    (0.00, 0.98, 10, 1.08),
    (0.37, 0.83, 9, 1.04),
    (0.74, 0.68, 8, 1.0),
    (1.11, 0.53, 7, 0.96),
    (1.48, 0.38, 5, 0.93),
    (1.84, 0.22, 4, 0.9),
]
n_chair = 0
for ti, (z, r, n, s) in enumerate(tiers):
    off = (ti % 2) * math.pi / n + 0.35
    for k in range(n):
        a = off + 2 * math.pi * k / n
        pos = TC + Vector((r * math.cos(a), r * math.sin(a), z))
        R = Euler((0, math.radians(-4 if ti else 0), a)).to_matrix().to_4x4()
        n_chair += 1
        instance(f'TreeChair_T{ti+1}_{k+1:02d}', chair_src, Matrix.Translation(pos) @ R @ Matrix.Diagonal((s, s, s, 1)), 'ChairTree')
# dark fabric core hides the gaps between the rings
o = cyl('Tree_Core', 0.92, 0.12, 2.25, TC + Vector((0, 0, 1.12)), m=M['core'], parent='ChairTree', segs=32)

# chair being placed on top, held by the carpenter
HELD = Vector((-0.24, -0.58, 2.3))
held_yaw = math.degrees(math.atan2(C.POS[1] - HELD.y, C.POS[0] - HELD.x)) + 8
instance('TreeChair_Top_Held', chair_src, trs(HELD, (0, 6, held_yaw), (0.95, 0.95, 0.95)), 'ChairTree')

# ------------------------------------------------------------------ fairy lights
FL = 'FairyLights'
def tree_r(z):
    return max(0.2, 1.38 - 0.42 * z)

path = []
turns = 4.6
N = 900
for i in range(N + 1):
    t = i / N
    a = math.radians(140) + 2 * math.pi * turns * t
    z = 0.36 + 1.95 * t
    sag = abs(math.sin(a * 2.5))  # scallops between hook points
    rr = tree_r(z) + 0.02 + 0.05 * (1 - sag)
    z -= 0.07 * (1 - sag)
    path.append(TC + Vector((rr * math.cos(a), rr * math.sin(a), z)))
# up to the top
tube('FairyLights_Wire_Tree', path, 0.005, M['wire'], FL)
bulbs = []
acc = 0
for p, q in zip(path, path[1:]):
    acc += (q - p).length
    if acc > 0.042:
        acc = 0; bulbs.append(q)
# strands lying on the floor around the base
floor_strands = [
    [(545, 1050), (575, 1068), (610, 1080), (650, 1078), (690, 1070)],
    [(520, 1040), (505, 1065), (540, 1088), (590, 1095), (640, 1090)],
    [(760, 1010), (790, 1000), (820, 992), (800, 1012)],
]
for si, st in enumerate(floor_strands):
    pts = [Vector(C.floor(px, py, 0.012)) for px, py in st]
    pts = catmull(pts, 14)
    tube(f'FairyLights_Wire_Floor_{si+1}', pts, 0.005, M['wire'], FL)
    acc = 0
    for p, q in zip(pts, pts[1:]):
        acc += (q - p).length
        if acc > 0.06:
            acc = 0; bulbs.append(q + Vector((0, 0, 0.01)))
# scattered loose bulbs / sparkles on the floor near the base
for i in range(40):
    a = random.uniform(math.radians(190), math.radians(300)); r = random.uniform(1.0, 1.3)
    bulbs.append(TC + Vector((r * math.cos(a), r * math.sin(a), 0.015)))
bm = bmesh.new()
tmp = bmesh.new(); bmesh.ops.create_icosphere(tmp, subdivisions=1, radius=0.012)
me_b = bpy.data.meshes.new('b'); tmp.to_mesh(me_b); tmp.free()
for p in bulbs:
    m2 = me_b.copy(); m2.transform(Matrix.Translation(p)); bm.from_mesh(m2); bpy.data.meshes.remove(m2)
bpy.data.meshes.remove(me_b)
L.obj_from_bm('FairyLights_Bulbs', bm, M['bulb'], FL, smooth=True)
print('bulbs', len(bulbs), 'chairs', n_chair + 1)

# ------------------------------------------------------------------ step ladder (front faces -X before rotation)
LC = Vector((-0.98, -0.52, 0)); lyaw = 192  # front of the ladder points to -X rotated
LM = trs(LC, (0, 0, lyaw - 180))
def lp(x, y, z): return LM @ Vector((x, y, z))
LG = 'Ladder'
def plank(name, p1, p2, w, t, m=M['wood']):
    Mx, Ln = between(p1, p2)
    bm = L.bm_box(t, w, Ln, center=(0, 0, Ln / 2)); L.box_uv(bm, 2)
    # keep the board's width roughly along the ladder's Y
    return L.obj_from_bm(name, bm, m, LG, matrix=Mx @ Matrix.Rotation(math.radians(-(lyaw - 180)) * 0, 4, 'Z'))
for s in (-1, 1):
    tag = 'L' if s > 0 else 'R'
    plank(f'Ladder_FrontRail_{tag}', lp(-0.4, 0.26 * s, 0), lp(-0.1, 0.21 * s, 0.98), 0.07, 0.03)
    plank(f'Ladder_BackLeg_{tag}', lp(0.36, 0.25 * s, 0), lp(0.1, 0.21 * s, 0.98), 0.06, 0.03)
for i, z in enumerate((0.25, 0.5, 0.75)):
    x = -0.4 + 0.3 * z / 0.98
    box(f'Ladder_Step_{i+1}', (0.13, 0.5 - 0.04 * i, 0.03), lp(x, 0, z), (0, 0, lyaw - 180), M['wood'], LG, uv=2)
box('Ladder_Top', (0.34, 0.5, 0.04), lp(0.0, 0, 1.0), (0, 0, lyaw - 180), M['wood'], LG, uv=2)
box('Ladder_BackBrace', (0.03, 0.46, 0.05), lp(0.27, 0, 0.35), (0, 0, lyaw - 180), M['wood'], LG, uv=2)

# ------------------------------------------------------------------ carpenter
CG = 'Carpenter'
MP = lp(0.02, 0.0, 1.02)            # soles
fwd = (Vector((HELD.x, HELD.y, 0)) - Vector((MP.x, MP.y, 0))).normalized()
side = Vector((0, 0, 1)).cross(fwd)  # his left
def bp(f, s, z): return MP + fwd * f + side * s + Vector((0, 0, z))
H = 0.94  # body scale: 1.64 m figure
for s, tag in ((1, 'L'), (-1, 'R')):
    # boots
    bmb = L.bm_box(0.27, 0.11, 0.12, bevel=0.035, segs=3, center=(0.04, 0, 0.06))
    L.box_uv(bmb, 3)
    L.obj_from_bm(f'Boot_{tag}', bmb, M['boots'], CG, smooth=True, matrix=Matrix.Translation(bp(0, 0.1 * s, 0)) @ fwd.to_track_quat('X', 'Z').to_matrix().to_4x4())
    limb(f'Leg_{tag}', bp(0.0, 0.1 * s, 0.1), bp(0.0, 0.1 * s, 0.82 * H), 0.06, 0.085, M['jeans'], CG)
    cyl(f'Boot_{tag}_Cuff', 0.065, 0.065, 0.05, bp(0, 0.1 * s, 0.13), m=M['jeans'], parent=CG, segs=16)
# torso (sweater): tapered, slightly leaning toward the tree
hip = bp(0.0, 0, 0.82 * H); chest = bp(0.06, 0, 1.38 * H)
limb('Torso', hip, chest, 0.16, 0.19, M['sweater'], CG, segs=24)
o = bpy.data.objects['Torso']
o.matrix_world = o.matrix_world @ Matrix.Diagonal((1.0, 0.72, 1, 1)) if abs(side.x) < abs(side.y) else o.matrix_world
limb('Hips', bp(0, 0, 0.8 * H), bp(0, 0, 0.92 * H), 0.165, 0.16, M['jeans'], CG, segs=24)
# apron (front) and its crossed straps (back)
apz0, apz1 = 0.48 * H, 1.32 * H
bm = L.bm_box(0.012, 0.36, apz1 - apz0, center=(0, 0, (apz1 - apz0) / 2)); L.box_uv(bm, 2)
L.obj_from_bm('Apron', bm, M['apron'], CG, matrix=Matrix.Translation(bp(0.19, 0, apz0)) @ fwd.to_track_quat('X', 'Z').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(-6), 4, 'Y'))
for s, tag in ((1, 'A'), (-1, 'B')):
    limb(f'Apron_Strap_{tag}', bp(-0.17, 0.15 * s, 1.36 * H), bp(-0.16, -0.13 * s, 0.98 * H), 0.012, 0.012, M['apron'], CG, segs=6)
    limb(f'Apron_Strap_Side_{tag}', bp(-0.15, -0.13 * s, 0.98 * H), bp(0.15, -0.17 * s, 0.98 * H), 0.012, 0.012, M['apron'], CG, segs=6)
limb('Neck', bp(0.05, 0, 1.38 * H), bp(0.06, 0, 1.48 * H), 0.05, 0.05, M['skin'], CG)
head = bp(0.08, 0, 1.58 * H)
sphere('Head', 0.105, head, (1.0, 0.92, 1.08), M['skin'], CG)
sphere('Beanie', 0.112, head + Vector((0, 0, 0.035)), (1.0, 0.95, 1.05), M['beanie'], CG)
bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.028, location=head + Vector((0, 0, 0.0)))
t = bpy.context.active_object; t.name = 'Beanie_Cuff'; t.data.materials.append(M['beanie']); t.parent = group(CG)
for p in t.data.polygons: p.use_smooth = True
# arms raised to the held chair
cf = Vector((C.POS[0] - HELD.x, C.POS[1] - HELD.y, 0)).normalized()
cs = Vector((0, 0, 1)).cross(cf)
grips = {'L': HELD + cs * 0.27 + Vector((0, 0, 0.42)), 'R': HELD - cs * 0.27 + Vector((0, 0, 0.42))}
for s, tag in ((1, 'L'), (-1, 'R')):
    sh = bp(0.05, 0.2 * s, 1.34 * H)
    g = grips['L'] if (grips['L'] - sh).length < (grips['R'] - sh).length or (s > 0 and tag == 'L') else grips['R']
    g = grips[tag] if (grips[tag] - sh).length < 0.9 else sh + (grips[tag] - sh).normalized() * 0.72
    el = sh.lerp(g, 0.5) + side * 0.09 * s + Vector((0, 0, -0.05))
    limb(f'UpperArm_{tag}', sh, el, 0.058, 0.05, M['sweater'], CG)
    limb(f'Forearm_{tag}', el, g, 0.05, 0.042, M['sweater'], CG)
    sphere(f'Hand_{tag}', 0.045, g + (g - el).normalized() * 0.03, (1, 1, 1.2), M['skin'], CG)

# ------------------------------------------------------------------ right side props
PG = 'Props'
for i, (yb, yt, w, h) in enumerate(((-0.4, -0.5, 0.27, 2.0), (-0.68, -0.76, 0.3, 2.45), (-0.98, -1.04, 0.27, 2.1))):
    p1 = Vector((1.84 - 0.03 * i, yb, 0)); p2 = Vector((HX - 0.04, yt, h))
    Mx, Ln = between(p1, p2)
    bm = L.bm_box(0.035, w, Ln, center=(0, 0, Ln / 2)); L.box_uv(bm, 1 / 1.3)
    L.obj_from_bm(f'Plank_{i+1}', bm, M['wood'], PG, matrix=Mx)

# windsor chair facing the camera
WC = Vector((1.62, -1.72, 0)); wyaw = math.degrees(math.atan2(C.POS[1] - WC.y, C.POS[0] - WC.x))
WM = trs(WC, (0, 0, wyaw), (1.25, 1.25, 1.25))
def wp(x, y, z): return WM @ Vector((x, y, z))
bm = L.bm_cyl(0.23, 0.23, 0.045, 32)
for v in bm.verts: v.co.x *= 0.9
L.box_uv(bm, 2)
L.obj_from_bm('Windsor_Seat', bm, M['wood'], PG, smooth=True, matrix=WM @ trs((0, 0, 0.45)))
for sx in (-1, 1):
    for sy in (-1, 1):
        limb(f'Windsor_Leg_{sx}{sy}', wp(0.12 * sx, 0.14 * sy, 0.43), wp(0.19 * sx, 0.21 * sy, 0), 0.018, 0.014, M['wood'], PG, segs=10)
limb('Windsor_Stretcher_L', wp(-0.16, 0.18, 0.18), wp(0.16, 0.18, 0.18), 0.011, 0.011, M['wood'], PG, segs=8)
limb('Windsor_Stretcher_R', wp(-0.16, -0.18, 0.18), wp(0.16, -0.18, 0.18), 0.011, 0.011, M['wood'], PG, segs=8)
limb('Windsor_Stretcher_M', wp(0, -0.18, 0.18), wp(0, 0.18, 0.18), 0.011, 0.011, M['wood'], PG, segs=8)
bow = [wp(-0.12 - 0.04 * math.sin(a), 0.19 * math.cos(a), 0.47 + 0.6 * math.sin(a)) for a in np.linspace(0, math.pi, 40)]
tube('Windsor_Bow', bow, 0.016, M['wood'], PG, segs=8)
for k in range(7):
    yy = -0.15 + 0.3 * k / 6
    a = math.acos(max(-1, min(1, yy / 0.19)))
    top = 0.47 + 0.6 * math.sin(a) - 0.01
    limb(f'Windsor_Spindle_{k+1}', wp(-0.14, yy, 0.47), wp(-0.12 - 0.04 * math.sin(a), yy, top), 0.008, 0.007, M['wood'], PG, segs=6, end_caps=False)

# gift box on the left flap
GC = Vector((-2.98, -0.3, 0))
gR = (0, 0, 28)
box('Gift_Box', (0.36, 0.36, 0.32), GC + Vector((0, 0, 0.16)), gR, M['gift'], PG, bevel=0.006, uv=3)
box('Gift_Ribbon_A', (0.366, 0.06, 0.326), GC + Vector((0, 0, 0.16)), gR, M['satin'], PG, uv=3)
box('Gift_Ribbon_B', (0.06, 0.366, 0.326), GC + Vector((0, 0, 0.16)), gR, M['satin'], PG, uv=3)
for s in (-1, 1):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.065, minor_radius=0.018, location=GC + Vector((0, 0, 0.36)))
    t = bpy.context.active_object; t.name = f'Gift_Bow_Loop_{"L" if s > 0 else "R"}'
    t.rotation_euler = (math.radians(90), math.radians(35 * s), math.radians(gR[2] + 10))
    t.location = GC + Vector((0, 0, 0.37)) + (Matrix.Rotation(math.radians(gR[2] + 10), 3, 'Z') @ Vector((0.06 * s, 0, 0)))
    t.scale = (1.0, 0.7, 1.0); t.data.materials.append(M['satin']); t.parent = group(PG)
    for p in t.data.polygons: p.use_smooth = True
sphere('Gift_Bow_Knot', 0.03, GC + Vector((0, 0, 0.335)), m=M['satin'], parent=PG)

# ------------------------------------------------------------------ satin ribbons
def proj_pts(pix, plane_n, plane_c, dz=None):
    return [Vector(C.hit(px, py, plane_n, plane_c)) for px, py in pix]

# left: threaded through the hole, curling over the wall top and back down in front
pix = [(190, 603), (178, 575), (170, 548), (195, 532), (232, 532), (262, 548), (266, 580), (250, 615), (222, 650), (198, 688)]
pts = proj_pts(pix, (0, 1, 0), HY - 0.03)
pts[0] = hole + Vector((0, -0.01, 0))
# push the curl behind the wall top and bring the tail forward
for i, p in enumerate(pts):
    k = i / (len(pts) - 1)
    p.y += 0.25 * math.sin(math.pi * min(1, k * 1.6)) - 0.15 * k
pts = catmull(pts, 10)
VD = Vector(C.d)
def face_cam(pts, twist):
    out = []
    for i in range(len(pts)):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        w = t.cross(VD).normalized()
        ang = twist(i / (len(pts) - 1))
        out.append(Quaternion(t, ang) @ w)
    return out
wd = face_cam(pts, lambda k: 0.5 * math.sin(k * math.pi * 2))
ribbon('Ribbon_Satin_Wall', pts, [0.16] * len(pts), wd, M['satin'], 'Ribbons')

# right: a loose curl lying on the ground beside the right flap
pix = [(890, 1270), (940, 1238), (990, 1214), (1040, 1196), (1058, 1160), (1040, 1125), (1000, 1112), (965, 1120), (950, 1150)]
gz = -BASE + 0.005
pts = [Vector(C.floor(px, py, gz)) for px, py in pix]
for i, p in enumerate(pts):
    k = i / (len(pts) - 1)
    p.z += 0.42 * math.sin(math.pi * min(1, max(0, (k - 0.25) / 0.75))) ** 1.3
pts = catmull(pts, 10)
wd = face_cam(pts, lambda k: 0.6 * math.sin(k * math.pi * 1.5))
ribbon('Ribbon_Satin_Floor', pts, [0.18] * len(pts), wd, M['satin'], 'Ribbons')

# ------------------------------------------------------------------ backdrop sweep (blue cyc)
view = Vector((C.d[0], C.d[1], 0)).normalized()
perp = Vector((0, 0, 1)).cross(view)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
prof = []
for s in np.linspace(-14, 7, 22): prof.append((s, 0))
Rc = 5
for k in range(1, 13):
    a = math.pi / 2 * k / 12; prof.append((7 + Rc * math.sin(a), Rc * (1 - math.cos(a))))
prof.append((7 + Rc, 30))
rows = []
for w in np.linspace(-30, 30, 13):
    rows.append([bm.verts.new(view * s + perp * w + Vector((0, 0, h - BASE - 0.002))) for s, h in prof])
for i in range(len(rows) - 1):
    for j in range(len(prof) - 1):
        bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    if f.normal.z < -0.1 or f.normal.dot(view) > 0.1: f.normal_flip()
L.box_uv(bm, 1 / 20)
L.obj_from_bm('Backdrop_Cyc', bm, M['bg'], 'Backdrop', smooth=True)

# ------------------------------------------------------------------ lights
def light(name, kind, loc, energy, color='#ffffff', size=0.1, rot=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = L.hexrgb(color)[:3]
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'SUN': ld.angle = math.radians(size)
    if kind == 'AREA': ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.location = loc
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    o.parent = group('Lights')
    return o

light('Key_Sun', 'SUN', (-4, -6, 8), 0.7, '#fff1e0', 8, rot=(50, 0, -30))
light('Fill_Front', 'AREA', (-6, -6, 5), 300, '#a9bfff', 6, rot=(60, 0, -45))
light('Lamp_Light', 'POINT', tuple(shade_c - Vector((0, 0, 0.06))), 160, '#ffcf8a', 0.05)
for i, z in enumerate((0.35, 0.9, 1.5, 2.05)):
    light(f'Tree_Glow_{i+1}', 'POINT', tuple(TC + Vector((-0.45 + 0.1 * i, -0.6 + 0.12 * i, z))), 140 - 25 * i, '#ffa94d', 0.3)
light('Floor_Glow', 'POINT', tuple(TC + Vector((-0.9, -1.1, 0.25))), 160, '#ffa94d', 0.4)
light('Back_Rim', 'POINT', (1.5, 3.5, 4.5), 500, '#9fbaff', 1.0)
light('Tree_Front_Warm', 'POINT', tuple(TC + Vector((-1.1, -1.0, 1.3))), 140, '#ffb866', 0.6)

# ------------------------------------------------------------------ camera (fitted to the reference)
cd = bpy.data.cameras.new('Camera_Reference')
cd.lens = C.F; cd.sensor_fit = 'AUTO'; cd.sensor_width = 36
cd.shift_x = -C.SX; cd.shift_y = -C.SY  # Blender shift moves the frame, not the image
cd.clip_start = 0.1; cd.clip_end = 200
co = bpy.data.objects.new('Camera_Reference', cd); sc.collection.objects.link(co)
R3 = Matrix((C.RIGHT, C.UP, -C.d)).transposed()
co.matrix_world = Matrix.Translation(Vector(C.POS)) @ R3.to_4x4()
sc.camera = co
sc.render.resolution_x, sc.render.resolution_y = C.Wimg, C.Himg

# world
w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = L.hexrgb('#123aa8')
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.4

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'gift_box_workshop.blend'))
print('saved')
