# Christmas roller conveyor: galvanised roller conveyor running diagonally through frame,
# silver tinsel along both rails, a tinsel Christmas tree with blue-green baubles and fairy
# lights behind it. Matched to the reference through a fitted 160 mm camera.
# Units: metres. Conveyor runs along X, rollers along Y, roller tops at z = 0.
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, HERE)
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
import lib3d as L
import camc as C

OUT = sys.argv[sys.argv.index('--out') + 1]
L.TEX = os.path.join(OUT, 'textures')
L.reset()
os.makedirs(L.TEX, exist_ok=True)
from PIL import Image
_g = Image.new('RGB', (8, 256))
for _y in range(256):
    _t = (_y / 255) ** 1.7  # top (v=1) blue -> bottom lime green
    _c = [int(a + (b - a) * _t) for a, b in zip((25, 60, 205), (165, 225, 40))]
    for _x in range(8): _g.putpixel((_x, _y), tuple(_c))
_g.save(os.path.join(L.TEX, 'bauble_gradient.png'))
sc = bpy.context.scene
rng = np.random.default_rng(5); random.seed(5)

HW = 0.21            # half the inner width between the rails
RR = 0.0215          # roller radius
PITCH = 0.0466       # roller pitch
X0, X1 = -1.6, 1.9   # conveyor length in the scene
root = L.group('ChristmasConveyor')
for g in ('Conveyor', 'Rollers', 'Tinsel', 'Tree', 'Baubles', 'FairyLights', 'Studio'):
    L.group(g, root)

# ---------------------------------------------------------------- materials
M = dict(
    roller=L.mat('Steel_Roller', '#b4bcc6', 0.28, metal=1.0),
    rollerend=L.mat('Steel_Roller_EndCap', '#5d636c', 0.35, metal=1.0),
    rail=L.mat('Steel_Galvanised_Rail', '#a8b0b8', 0.32, metal=1.0),
    bolt=L.mat('Steel_Bolts', '#7f868e', 0.3, metal=1.0),
    tinsel=L.mat('Tinsel_Silver_Lilac', '#e8cfe9', 0.2, metal=1.0),
    treetinsel=L.mat('Tree_Tinsel_SilverBlue', '#8796aa', 0.32, metal=0.85),
    needles=L.mat('Tree_Needles_Dark', '#17332c', 0.7),
    bauble=L.mat('Bauble_BlueGreen', '#3fa06a', 0.16, metal=0.25, tex='bauble_gradient', coat=1.0),
    cap=L.mat('Bauble_Cap', '#9a8a5a', 0.3, metal=1.0),
    bulb=L.mat('FairyLight_Bulb', '#ffb060', 0.3, emit='#ff8c2e', emit_strength=25),
    wire=L.mat('FairyLight_Wire', '#2a2a22', 0.5),
    teal=L.mat('Backdrop_Teal', '#06302e', 0.9),
    dark=L.mat('Tree_Interior', '#0b1c19', 0.9),
)

# ---------------------------------------------------------------- rollers (one mesh instanced)
bm = L.bm_cyl(RR, RR, 2 * HW - 0.006, 32, caps=False)
for v in bm.verts:  # cylinder along Y
    v.co = Vector((v.co.x, v.co.z, v.co.y))
L.box_uv(bm, 3)
tube_o = L.obj_from_bm('Roller_Tube_src', bm, M['roller'], None, smooth=True)
cap_bm = bmesh.new()
for s in (-1, 1):
    t = L.bm_cyl(RR * 0.92, RR * 0.92, 0.008, 32)
    me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free()
    me.transform(Matrix.Translation((0, s * (HW - 0.004), 0)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
    cap_bm.from_mesh(me); bpy.data.meshes.remove(me)
    t = L.bm_cyl(0.006, 0.006, 0.03, 6)  # hex axle stub through the rail
    me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free()
    me.transform(Matrix.Translation((0, s * (HW + 0.005), 0)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
    cap_bm.from_mesh(me); bpy.data.meshes.remove(me)
L.box_uv(cap_bm, 3)
# merge tube + caps into one roller mesh with two materials
me = tube_o.data; bm = bmesh.new(); bm.from_mesh(me)
cm = bpy.data.meshes.new('c'); cap_bm.to_mesh(cm); cap_bm.free()
for p in cm.polygons: p.material_index = 1
bm.from_mesh(cm); bpy.data.meshes.remove(cm); bpy.data.objects.remove(tube_o)
roller_src = L.obj_from_bm('Roller_src', bm, [M['roller'], M['rollerend']], None, smooth=True)
for p in roller_src.data.polygons:
    if p.material_index == 1: p.use_smooth = False
roller_src.hide_render = roller_src.hide_viewport = True
n_roll = 0
x = X0 + 0.05
while x < X1 - 0.05:
    L.instance(f'Roller_{n_roll+1:03d}', roller_src, Matrix.Translation((x, 0, -RR)), 'Rollers')
    n_roll += 1; x += PITCH

# ---------------------------------------------------------------- rails: angle-iron frame with bolts and splice plates
RT = 0.004
for s, tag in ((1, 'Back'), (-1, 'Front')):
    yw = s * (HW + 0.002 + RT / 2)
    L.box(f'Rail_{tag}_Web', (X1 - X0, RT, 0.09), ((X0 + X1) / 2, yw, -0.025), m=M['rail'], parent='Conveyor', uv=4)
    L.box(f'Rail_{tag}_TopFlange', (X1 - X0, 0.045, RT), ((X0 + X1) / 2, yw + s * 0.0225, 0.02 - RT / 2), m=M['rail'], parent='Conveyor', uv=4)
    L.box(f'Rail_{tag}_BottomFlange', (X1 - X0, 0.035, RT), ((X0 + X1) / 2, yw + s * 0.0175, -0.07 + RT / 2), m=M['rail'], parent='Conveyor', uv=4)
    # splice plates and bolts on the top flange
    for k, xb in enumerate(np.arange(X0 + 0.3, X1, 0.62)):
        L.box(f'Rail_{tag}_Splice_{k+1}', (0.07, 0.04, 0.003), (xb, yw + s * 0.024, 0.0215), m=M['rail'], parent='Conveyor', bevel=0.001)
        for dx in (-0.022, 0.022):
            L.cyl(f'Rail_{tag}_Bolt_{k+1}_{"a" if dx < 0 else "b"}', 0.0055, 0.0055, 0.004, (xb + dx, yw + s * 0.024, 0.0245), m=M['bolt'], parent='Conveyor', segs=6, smooth=False)

# ---------------------------------------------------------------- tinsel generator
def tinsel(name, ctrl, core_r, len_rng, density, m, parent, width=0.0022, segs=3, curl=0.35, spread=1.0, up_bias=0.0):
    pts = [Vector(p) for p in L.catmull(ctrl, 24)]
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    cum = np.concatenate([[0], np.cumsum(seg)]); Ltot = cum[-1]
    n = int(Ltot * density)
    verts, faces = [], []
    for k in range(n):
        s = rng.uniform(0, Ltot); i = min(int(np.searchsorted(cum, s)) - 1, len(pts) - 2); i = max(i, 0)
        f = (s - cum[i]) / max(seg[i], 1e-9)
        P = pts[i].lerp(pts[i + 1], f); T = (pts[i + 1] - pts[i]).normalized()
        a = rng.uniform(0, 2 * math.pi)
        ref = Vector((0, 0, 1)) if abs(T.z) < 0.9 else Vector((1, 0, 0))
        n1 = T.cross(ref).normalized(); n2 = T.cross(n1)
        dirv = (n1 * math.cos(a) + n2 * math.sin(a) + T * rng.normal(0, 0.35 * spread) + Vector((0, 0, up_bias))).normalized()
        ln = rng.uniform(*len_rng)
        wv = dirv.cross(Vector(rng.normal(0, 1, 3))).normalized() * width / 2
        bend = Vector(rng.normal(0, 1, 3)).normalized() * curl * ln
        base = len(verts)
        for j in range(segs + 1):
            t = j / segs
            c = P + dirv * (core_r + ln * t) + bend * (t * t) - Vector((0, 0, 0.25 * ln * t * t))
            ww = wv * (1 - 0.5 * t)
            verts += [tuple(c - ww), tuple(c + ww)]
        for j in range(segs):
            a0 = base + 2 * j
            faces.append((a0, a0 + 2, a0 + 3, a0 + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.parent = L.group(parent) if isinstance(parent, str) else parent
    L.tube(name + '_Core', pts, core_r * 0.6, m, parent, segs=6)
    return o, n


# tinsel along the front rail (big, fluffy) and the back rail (smaller)
def onplane_pix(pix, y, z):
    """pixel points -> 3D on the vertical plane y = const, then set z"""
    out = []
    for px, py in pix:
        p = C.hit(px, py, (0, 1, 0), y); out.append((p[0], y, z if z is not None else p[2]))
    return out

front_ctrl = [(X0, -HW - 0.11, 0.0), (-0.9, -HW - 0.1, 0.01), (-0.5, -HW - 0.12, 0.0), (-0.1, -HW - 0.1, 0.02), (0.3, -HW - 0.11, 0.0), (0.8, -HW - 0.1, 0.01), (X1, -HW - 0.1, 0.0)]
_, nf = tinsel('Tinsel_Front', front_ctrl, 0.016, (0.03, 0.07), 10000, M['tinsel'], 'Tinsel', width=0.0026, curl=0.6)
back_ctrl = [(X0, HW + 0.07, 0.0), (-0.9, HW + 0.065, 0.005), (-0.4, HW + 0.07, 0.0), (0.0, HW + 0.075, 0.01), (0.3, HW + 0.08, 0.015)]
_, nb = tinsel('Tinsel_Back', back_ctrl, 0.008, (0.03, 0.06), 4200, M['tinsel'], 'Tinsel', width=0.002)

# ---------------------------------------------------------------- the tree behind the back rail
TY = HW + 0.32   # tree plane
def tp(px, py, y=TY):
    p = C.hit(px, py, (0, 1, 0), y); return Vector(p)
def px_size(P):   # metres per pixel at a point
    return (Vector(P) - Vector(C.POS)).length * 36 / C.FL / 1024

# silver-blue tinsel branches (rows across the frame)
branch_rows = [
    [(-40, 95), (120, 80), (300, 95), (450, 70), (600, 60), (720, 40)],
    [(820, 40), (900, 30), (1060, 20)],
    [(-40, 330), (80, 320), (200, 345), (320, 360), (420, 345), (520, 310), (600, 290)],
    [(-40, 400), (60, 395), (160, 410), (260, 400)],
    [(360, 0), (480, -10), (620, -5)],
]
nt = 0
for i, row in enumerate(branch_rows):
    yv = TY + 0.03 * (i % 2)
    ctrl = [tuple(tp(px, py, yv)) for px, py in row]
    _, n = tinsel(f'Tree_Branch_{i+1}', ctrl, 0.01, (0.035, 0.075), 3800, M['treetinsel'], 'Tree', width=0.0016, curl=0.2, spread=1.4)
    nt += n
# dark interior behind the branches
bm = bmesh.new()
for px, py in ((-200, -200), (1250, -200), (1250, 560), (-200, 700)):
    bm.verts.new(tp(px, py, TY + 0.25))
bm.faces.new(bm.verts); L.box_uv(bm, 2)
L.obj_from_bm('Tree_Interior', bm, M['dark'], 'Tree')
for i, row in enumerate(([(-40, 210), (200, 220), (480, 230), (700, 200), (1060, 190)], [(-40, 470), (150, 480), (320, 440)])):
    ctrl = [tuple(tp(px, py, TY + 0.12)) for px, py in row]
    tinsel(f'Tree_DarkBranch_{i+1}', ctrl, 0.012, (0.04, 0.08), 3000, M['needles'], 'Tree', width=0.0016, curl=0.2, spread=1.4)

# baubles: (pixel centre, pixel radius, depth offset)
baubles = [((62, 240), 70, 0.0), ((372, 268), 76, -0.02), ((770, 52), 75, 0.02), ((675, 222), 38, 0.12), ((150, 470), 42, -0.08),
           ((350, -10), 45, 0.05), ((900, -5), 45, 0.06), ((805, 235), 28, 0.18), ((0, 130), 22, 0.1)]
vd = Vector(C.d)
pole = (-Vector(C.RIGHT) * 0.6 + Vector(C.UP) * 0.8).normalized()   # blue side faces up-left in frame
for i, ((px, py), pr, dy) in enumerate(baubles):
    P = tp(px, py, TY - 0.06 + dy)
    r = pr * px_size(P)
    rot = Vector((0, 0, 1)).rotation_difference(pole).to_matrix().to_4x4()
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=r)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (0.5, (l.vert.co.z / r + 1) / 2)
    L.obj_from_bm(f'Bauble_{i+1}', bm, M['bauble'], 'Baubles', smooth=True, matrix=Matrix.Translation(P) @ rot)
    top = P + pole * r
    L.cyl(f'Bauble_{i+1}_Cap', r * 0.18, r * 0.2, r * 0.18, top, m=M['cap'], parent='Baubles', segs=16,
          rot=tuple(math.degrees(a) for a in Vector((0, 0, 1)).rotation_difference(pole).to_euler()))

# fairy lights: bulbs on a sagging wire
light_px = [(-10, 120), (75, 135), (130, 170), (240, 172), (330, 155), (435, 170), (510, 180), (575, 175), (625, 180), (700, 165), (780, 170), (865, 155), (950, 140), (995, 128), (1040, 120)]
light2_px = [(-10, 410), (18, 415), (90, 432), (160, 440)]
bulbs = []
for j, chain in enumerate((light_px, light2_px)):
    P = [tp(px, py, TY - 0.03) for px, py in chain]
    wire = []
    for a, b in zip(P, P[1:]):
        for k in range(10):
            t = k / 10; wire.append(a.lerp(b, t) - Vector((0, 0, 0.012 * math.sin(math.pi * t))))
    wire.append(P[-1])
    L.tube(f'FairyLights_Wire_{j+1}', wire, 0.0012, M['wire'], 'FairyLights', segs=6)
    bulbs += P
bm = bmesh.new()
for p in bulbs + [tp(525, 265, TY - 0.03)]:
    t = bmesh.new(); bmesh.ops.create_uvsphere(t, u_segments=12, v_segments=8, radius=0.0055)
    me = bpy.data.meshes.new('b'); t.to_mesh(me); t.free(); me.transform(Matrix.Translation(p)); bm.from_mesh(me); bpy.data.meshes.remove(me)
L.obj_from_bm('FairyLights_Bulbs', bm, M['bulb'], 'FairyLights', smooth=True)

# ---------------------------------------------------------------- studio: teal floor + backdrop, lights
bm = bmesh.new()
for v in ((-20, -20, -1.5), (20, -20, -1.5), (20, 20, -1.5), (-20, 20, -1.5)):
    bm.verts.new(v)
bm.faces.new(bm.verts); L.box_uv(bm, 1)
L.obj_from_bm('Studio_Floor_Teal', bm, M['teal'], 'Studio')

def light(name, kind, loc, energy, color, size, aim=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = L.hexrgb(color)[:3]
    if kind == 'AREA': ld.size = size
    else: ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    if aim is not None:
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.parent = L.group('Studio')
light('Warm_Glow_Right', 'AREA', (3.0, 0.4, 1.0), 1800, '#ffb83c', 1.2, aim=(1.2, 0, 0))
light('Teal_Fill_Left', 'AREA', (-1.6, -1.6, 0.8), 160, '#4fd6c8', 2.0, aim=(0, 0, 0))
light('Key_Top', 'AREA', (-0.3, -0.5, 1.6), 140, '#cfe0ff', 0.6, aim=(0, 0, 0))
light('Soft_Reflection_Card', 'AREA', tuple(Vector(C.POS) + Vector((0.6, -0.4, 1.4))), 260, '#7fc8e0', 3.0, aim=(0.2, 0, 0))
light('Tree_Back', 'POINT', tuple(tp(400, 150, TY + 0.15)), 8, '#ffb45a', 0.3)

# ---------------------------------------------------------------- camera
cd = bpy.data.cameras.new('Camera_Reference'); cd.lens = C.FL; cd.sensor_fit = 'AUTO'; cd.sensor_width = 36
cd.shift_x = -C.SX; cd.shift_y = -C.SY; cd.clip_start = 0.05; cd.clip_end = 100
co = bpy.data.objects.new('Camera_Reference', cd); sc.collection.objects.link(co)
co.matrix_world = Matrix.Translation(Vector(C.POS)) @ Matrix((C.RIGHT, C.UP, -C.d)).transposed().to_4x4()
sc.camera = co
sc.render.resolution_x = sc.render.resolution_y = 1024
w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.12, 0.15, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'christmas_conveyor.blend'))
print('saved rollers', n_roll, 'tinsel strands', nf, nb, nt)
