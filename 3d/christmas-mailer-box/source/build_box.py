# Opened Christmas mailer box, matched to the reference photo through a fitted camera.
# Every panel is its own object whose pivot sits on its real fold line: rotate it about its
# local X axis in C4D to fold or unfold the box. Kraft on the inside (+Z), red print outside.
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
import lib3d as L

OUT = sys.argv[sys.argv.index('--out') + 1]
L.TEX = os.path.join(OUT, 'textures')
fit = json.load(open(os.path.join(os.path.dirname(__file__), 'fit.json')))
L.reset()
sc = bpy.context.scene
T = 0.003                       # board thickness (B-flute)
HX, HY = 0.15, fit['hy']        # base half extents: 30 x 20 cm
DEG = math.degrees

KRAFT = L.mat('Kraft_Inside', '#cea276', 0.75, tex='kraft')
PRINT = L.mat('Print_Christmas_Red', '#c41624', 0.5, tex='print_christmas_red')
FLUTE = L.mat('Corrugated_Edge', '#8a6040', 0.85, tex='corrugated_edge')
MATS = [KRAFT, PRINT, FLUTE]
root = L.group('ChristmasMailerBox')


def slab_mesh(name, outline):
    """outline in (u, v): hinge on v = 0, panel in +v; inner face at z = 0, outer at z = -T"""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
    top = [bm.verts.new((u, v, 0)) for u, v in outline]
    bot = [bm.verts.new((u, v, -T)) for u, v in outline]
    n = len(outline)
    f = bm.faces.new(top); bm.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    fb = bm.faces.new(bot[::-1])
    bm.normal_update()
    if fb.normal.z > 0:
        fb.normal_flip()
    for i in range(n):
        a, b = i, (i + 1) % n
        bm.faces.new((top[a], bot[a], bot[b], top[b]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z > 0.9:
            f.material_index = 0
            for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.3, l.vert.co.y / 0.3)
        elif f.normal.z < -0.9:
            f.material_index = 1
            for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.17, l.vert.co.y / 0.17)
        else:
            f.material_index = 2
            dvec = Vector((-f.normal.y, f.normal.x)).normalized()
            for l in f.loops: l[uvl].uv = (l.vert.co.xy.dot(dvec) / 0.012, (l.vert.co.z + T) / T)
    return bm


def cutters_apply(obj, cutters):
    """boolean the cutter meshes out of obj and bake the result"""
    for c in cutters:
        md = obj.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c
        md.solver = 'EXACT'; md.material_mode = 'TRANSFER'
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.clear(); old = obj.data; obj.data = me; me.name = obj.name
    bpy.data.meshes.remove(old)
    for c in cutters:
        bpy.data.objects.remove(c)


def panel(name, parent, origin, outward, angle, outline, parent_z=Vector((0, 0, 1))):
    """origin/outward in the parent's local space; the hinge runs along X = outward x Z.
    angle (deg): 0 = flat, continuing the parent; positive folds toward the parent's inner (+Z) side."""
    Y = Vector(outward).normalized(); Z = Vector(parent_z); X = Y.cross(Z).normalized()
    frame = Matrix((X, Y, Z)).transposed().to_4x4(); frame.translation = Vector(origin)
    bm = slab_mesh(name, outline)
    o = L.obj_from_bm(name, bm, MATS, None)
    o.parent = parent
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = frame @ Matrix.Rotation(math.radians(angle), 4, 'X')
    return o


def rect(w, h): return [(0, 0), (w, 0), (w, h), (0, h)]
def trap(w, h, c0, c1): return [(0, 0), (w, 0), (w - c1, h), (c0, h)]


# ---------------------------------------------------------------- base
bm = slab_mesh('Base', [(-HX, -HY), (HX, -HY), (HX, HY), (-HX, HY)])
base = L.obj_from_bm('Base', bm, MATS, root)

# ---------------------------------------------------------------- back wall + hanger tab (left in the photo)
h1, h2 = fit['h1'], fit['h2']
a1 = (DEG(fit['a1']) + 360) % 360
a2 = (DEG(fit['a2']) + 180) % 360 - 180
wall = panel('Wall_Back', base, (-HX, HY, 0), (0, 1, 0), a1, rect(2 * HX, h1))
tab = panel('Wall_Back_HangerTab', wall, (0, h1, 0), (0, 1, 0), a2, rect(2 * HX, h2))
# two round hanger holes, each with a Y-shaped slit, punched through the tab
cut = []
for k, (fu, fv) in enumerate(((0.25, 0.52), (0.77, 0.52))):
    cu, cv = 2 * HX * fu, h2 * fv
    c = L.cyl(f'cut_hole_{k}', 0.0065, 0.0065, 0.02, (cu, cv, 0), m=FLUTE, segs=32, smooth=False)
    cut.append(c)
    j = Vector((cu + 0.0065 + 0.006, cv))
    for nm, p, q in (('stem', Vector((cu + 0.0055, cv)), j),
                     ('armA', j, j + Vector((math.cos(0.9), math.sin(0.9))) * 0.009),
                     ('armB', j, j + Vector((math.cos(-0.9), math.sin(-0.9))) * 0.009)):
        d = q - p; mid = (p + q) / 2
        c = L.box(f'cut_{nm}_{k}', (d.length + 0.0008, 0.0009, 0.02), (mid.x, mid.y, 0), (0, 0, math.degrees(math.atan2(d.y, d.x))), FLUTE)
        cut.append(c)
bpy.context.view_layer.update()
for c in cut:  # cutters live in the tab's local space
    c.matrix_world = tab.matrix_world @ c.matrix_world
bpy.context.view_layer.update()
for c in cut:
    c.hide_render = True
cutters_apply(tab, cut)

# ---------------------------------------------------------------- lid (right in the photo) with its three flaps
hl = fit['hl']; al = DEG(fit['al'])
LW_ = 2 * HY
lid = panel('Lid', base, (HX, HY, 0), (1, 0, 0), al, rect(LW_, hl))
RW = 0.028
panel('Lid_Flap_Side_B', lid, (0, 0, 0), (-1, 0, 0), 90, trap(hl, RW, 0.003, RW))
panel('Lid_Flap_Side_R', lid, (LW_, 0, 0), (1, 0, 0), 90, trap(hl, RW, RW, 0.003))
panel('Lid_Flap_Front', lid, (0, hl, 0), (0, 1, 0), 90, trap(LW_, RW + 0.004, RW + 0.004, RW + 0.004))

# ---------------------------------------------------------------- front-left tray (side wall laid open, rims on three sides)
d1, b1 = fit['d1'], DEG(fit['b1'])
fl = panel('Tray_Left', base, (-HX, -HY, 0), (-1, 0, 0), b1, rect(2 * HY, d1))
RH, RA = 0.032, 62
panel('Tray_Left_Rim_Outer', fl, (0, d1, 0), (0, 1, 0), RA, trap(2 * HY, RH, RH * 0.75, RH * 0.75))
panel('Tray_Left_Rim_FrontEnd', fl, (0, 0, 0), (-1, 0, 0), RA, trap(d1, RH, 0.0, RH * 0.75))
panel('Tray_Left_Rim_BackEnd', fl, (2 * HY, 0, 0), (1, 0, 0), RA, trap(d1, RH, RH * 0.75, 0.0))

# ---------------------------------------------------------------- front-right tray (outer rim only)
d2, b2 = fit['d2'], DEG(fit['b2'])
fr = panel('Tray_Right', base, (HX, -HY, 0), (0, -1, 0), b2, rect(2 * HX, d2))
panel('Tray_Right_Rim_Outer', fr, (0, d2, 0), (0, 1, 0), RA, trap(2 * HX, RH, RH * 0.75, RH * 0.75))

for o in sc.objects:
    if o.type == 'MESH':
        for p in o.data.polygons:
            p.use_smooth = False

# ---------------------------------------------------------------- studio: red sweep, soft lights, fitted camera
bg = L.mat('Studio_Red', '#6a0618', 0.9)
bm = bmesh.new()
for v in [(-40, -40, -T - 0.0005), (40, -40, -T - 0.0005), (40, 40, -T - 0.0005), (-40, 40, -T - 0.0005)]:
    bm.verts.new(v)
bm.faces.new(bm.verts); L.box_uv(bm, 1)
L.obj_from_bm('Studio_Floor', bm, bg, L.group('Studio', root))


def light(name, kind, loc, energy, size, rot):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy
    if kind == 'AREA': ld.size = size
    else: ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; o.parent = L.group('Studio', root)
light('Softbox_Key', 'AREA', (-0.9, -0.9, 1.4), 30, 1.4, (40, 0, -45))
light('Fill', 'AREA', (0.9, -1.2, 0.6), 7, 1.2, (65, 0, 35))
light('Top', 'AREA', (0.2, 0.3, 1.8), 10, 1.6, (0, 0, 0))

yaw, pitch, dist = fit['yaw'], fit['pitch'], fit['dist']
d = Vector((math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch)))
right = d.cross(Vector((0, 0, 1))).normalized(); up = right.cross(d)
cd = bpy.data.cameras.new('Camera_Reference'); cd.lens = fit['f']; cd.sensor_fit = 'AUTO'; cd.sensor_width = 36
cd.shift_x = -fit['sx']; cd.shift_y = -fit['sy']; cd.clip_start = 0.01
co = bpy.data.objects.new('Camera_Reference', cd); sc.collection.objects.link(co)
co.matrix_world = Matrix.Translation(-d * dist) @ Matrix((right, up, -d)).transposed().to_4x4()
sc.camera = co
sc.render.resolution_x = sc.render.resolution_y = 1254
w = bpy.data.worlds.new('World'); sc.world = w
w.color = (0.05, 0.004, 0.01)
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.004, 0.01, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'christmas_mailer_box.blend'))
print('saved', 'a1', round(a1, 1), 'a2', round(a2, 1), 'lid', round(al, 1))
