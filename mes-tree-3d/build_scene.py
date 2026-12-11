"""
mes° holiday ornaments on a pine branch: procedural 3D rebuild of the reference photo.

Run:  python3 build_scene.py            (needs `pip install bpy`, Blender 5.x as a module)
      python3 build_scene.py --preview  (also renders preview.png with Cycles)

Writes, next to this script:
  textures/*.png        label / card textures
  mes_tree.fbx          main file for Cinema 4D (File > Open or Merge)
  mes_tree.usdc         USD alternative (C4D 2024+ imports materials better from USD)
  mes_tree.obj/.mtl     fallback, one object per mesh
  mes_tree.blend        source scene
Units: real-world size, metres in Blender, which C4D reads as centimetres (1 m = 100 cm).
"""
import math, os, sys, random
import numpy as np
import bpy
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
os.makedirs(TEX, exist_ok=True)
rng = np.random.default_rng(7)
random.seed(7)

# ----------------------------------------------------------------------------- camera / photo mapping
# The photo is 1024 x 1280. The camera looks along +Y from y = -D; the plane y = 0 shows W metres across.
D, W = 1.3, 0.50
MPP = W / 1024.0                       # metres per photo pixel at y = 0


def P(px, py, y=0.0):
    """Photo pixel (px, py) at depth y (metres, + is away from camera) -> world point."""
    s = (D + y) / D
    return Vector(((px - 512) * MPP * s, y, (640 - py) * MPP * s))


# ----------------------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.unit_settings.system = 'METRIC'
scn.unit_settings.scale_length = 1.0

# ----------------------------------------------------------------------------- materials
def hexrgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def material(name, color, rough=0.5, metal=0.0, tex=None, sheen=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.15
    if tex:
        img = bpy.data.images.load(tex)
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        n.location = (-400, 200)
        nt.links.new(n.outputs["Color"], b.inputs["Base Color"])
    m.diffuse_color = hexrgb(color)
    return m


# ----------------------------------------------------------------------------- mesh helpers
def mesh_obj(name, verts, faces, uvs=None, parent=None, loc=(0, 0, 0), smooth=True, sharp_deg=None,
             mats=(), mat_idx=None):
    me = bpy.data.meshes.new(name)
    verts = np.asarray(verts, dtype=np.float32).reshape(-1, 3)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    sizes = np.array([len(f) for f in faces], dtype=np.int32)
    flat = np.fromiter((i for f in faces for i in f), dtype=np.int32, count=int(sizes.sum()))
    me.loops.add(len(flat))
    me.loops.foreach_set("vertex_index", flat)
    me.polygons.add(len(faces))
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    me.polygons.foreach_set("loop_start", starts)
    me.update(calc_edges=True)
    if uvs is not None:
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", np.asarray(uvs, dtype=np.float32).ravel())
    for m in mats:
        me.materials.append(m)
    if mat_idx is not None:
        me.polygons.foreach_set("material_index", np.asarray(mat_idx, dtype=np.int32))
    if smooth:
        me.shade_smooth()
        if sharp_deg is not None:
            me.set_sharp_from_angle(angle=math.radians(sharp_deg))
    me.validate()
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 0.02
    scn.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    e.rotation_euler = rot
    return e


def lathe(profile, n=96):
    """Revolve [(r, z), ...] around Z. Returns verts, faces, per-loop uvs and the arc length table.
    u = 0.5 faces the camera (-Y) and grows to the right; v = arc length from the first point."""
    prof = [(float(r), float(z)) for r, z in profile]
    seg = [math.dist(prof[i], prof[i + 1]) for i in range(len(prof) - 1)]
    arc = np.concatenate([[0], np.cumsum(seg)])
    L = arc[-1]
    verts, ring = [], []
    for r, z in prof:
        if r < 1e-6:
            ring.append([len(verts)])
            verts.append((0, 0, z))
        else:
            idx = []
            for i in range(n):
                a = -1.5 * math.pi + 2 * math.pi * i / n
                idx.append(len(verts))
                verts.append((r * math.cos(a), r * math.sin(a), z))
            ring.append(idx)
    faces, uvs = [], []
    for k in range(len(prof) - 1):
        A, B = ring[k], ring[k + 1]
        v0, v1 = arc[k] / L, arc[k + 1] / L
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n
            if len(A) == 1 and len(B) > 1:
                faces.append((A[0], B[(i + 1) % n], B[i]))
                uvs += [((u0 + u1) / 2, v0), (u1, v1), (u0, v1)]
            elif len(B) == 1 and len(A) > 1:
                faces.append((A[i], A[(i + 1) % n], B[0]))
                uvs += [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)]
            elif len(A) > 1:
                faces.append((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
                uvs += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return verts, faces, uvs, arc


def arc_pts(cx, cz, rad, a0, a1, steps=10):
    return [(cx + rad * math.cos(math.radians(a0 + (a1 - a0) * t / steps)),
             cz + rad * math.sin(math.radians(a0 + (a1 - a0) * t / steps))) for t in range(steps + 1)]


def tube(points, radii, sides=8):
    """Tube along a polyline (list of Vector) with per-point radii. Returns verts, faces (capped tip)."""
    pts = [Vector(p) for p in points]
    verts, faces = [], []
    prev_n = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            prev_n = t.cross(ref).normalized()
        nrm = (prev_n - t * prev_n.dot(t)).normalized()
        prev_n = nrm
        bin_ = t.cross(nrm)
        for s in range(sides):
            a = 2 * math.pi * s / sides
            verts.append(tuple(p + float(radii[i]) * (math.cos(a) * nrm + math.sin(a) * bin_)))
    for i in range(len(pts) - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    tip = len(verts)
    verts.append(tuple(pts[-1] + (pts[-1] - pts[-2]).normalized() * float(radii[-1])))
    base = (len(pts) - 1) * sides
    for s in range(sides):
        faces.append((base + s, base + (s + 1) % sides, tip))
    return verts, faces


def catmull(points, samples=80):
    p = [Vector(x) for x in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    segs = len(p) - 3
    for i in range(samples + 1):
        t = i / samples * segs
        k = min(int(t), segs - 1)
        u = t - k
        a, b, c, d = p[k], p[k + 1], p[k + 2], p[k + 3]
        out.append(0.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3))
    return out


# ----------------------------------------------------------------------------- label textures
K = 10000                                  # texture pixels per metre (1 mm = 10 px)
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"
MONO_B = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
MONO_I = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Italic.ttf"
SANS = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
SANS_M = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"


def logo(draw, x, y_base, size_m, color, font=SANS):
    """'mes' plus the raised degree ring. x = left edge, y_base = baseline (pixels)."""
    f = ImageFont.truetype(font, int(size_m * K))
    draw.text((x, y_base), "mes", font=f, fill=color, anchor="ls")
    w = draw.textlength("mes", font=f)
    r = size_m * K * 0.085
    cx, cy = x + w + r * 1.9, y_base - size_m * K * 0.66
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=max(2, int(r * 0.42)))


def label_texture(fname, rmax, arc_total, bg, items):
    """Paint a wrap texture. Each item: (kind, text, s_m, l_m, size_m, font, color).
    s = arc offset from the front centre (m, + right), l = arc length from the bottom (m, baseline)."""
    w, h = int(2 * math.pi * rmax * K), int(arc_total * K)
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    for kind, text, s, l, size, font, col in items:
        x = w * 0.5 + s * K
        y = h - l * K
        if kind == "logo":
            logo(d, x, y, size, col, font)
        else:
            d.text((x, y), text, font=ImageFont.truetype(font, int(size * K)), fill=col, anchor="ls")
    path = os.path.join(TEX, fname)
    im.save(path)
    return path


def s_of(x, r):
    """Horizontal offset in the photo (m) -> arc length on a cylinder of radius r."""
    return r * math.asin(max(-0.99, min(0.99, x / r)))


def arc_at_z(profile, arc, z):
    """Arc length along a lathe profile at height z (first crossing going up the side)."""
    for i in range(len(profile) - 1):
        z0, z1 = profile[i][1], profile[i + 1][1]
        if z0 <= z <= z1 and z1 > z0:
            return arc[i] + (arc[i + 1] - arc[i]) * (z - z0) / (z1 - z0)
    return arc[-1] / 2


# ============================================================================= PRODUCTS
root = empty("MES_Scene")
products = []           # (world centre x, y, zmin, zmax, radius) for needle culling


def ribbon(name, parent, a, b, top, mat, width=0.009, thick=0.0012, twist=0.35):
    """Velvet ribbon loop: from a up over the twig at `top` and down to b (world points)."""
    up = Vector((0, 0, 1))
    pts = [a, a + up * 0.012, a.lerp(top, 0.5) + Vector((0, (a - top).y * 0.1, 0)),
           top + Vector((-0.004, 0.0, -0.006)), top + Vector((0, 0.0, 0.003)), top + Vector((0.004, 0.0, -0.006)),
           b.lerp(top, 0.5), b + up * 0.012, b]
    path = catmull(pts, 140)
    verts, faces = [], []
    nseg = len(path)
    Y = Vector((0, 1, 0))
    for i, p in enumerate(path):
        t = (path[min(i + 1, nseg - 1)] - path[max(i - 1, 0)]).normalized()
        w = t.cross(Y)
        if w.length < 1e-4:
            w = Vector((1, 0, 0))
        w.normalize()
        n = w.cross(t).normalized()
        ang = twist * math.sin(math.pi * i / (nseg - 1) * 2)
        w, n = w * math.cos(ang) + n * math.sin(ang), n * math.cos(ang) - w * math.sin(ang)
        for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append(tuple(p + w * (width / 2 * sw) + n * (thick / 2 * sn) - parent.location))
    for i in range(nseg - 1):
        for k in range(4):
            a0, a1 = i * 4 + k, i * 4 + (k + 1) % 4
            faces.append((a0, a1, a1 + 4, a0 + 4))
    faces.append((3, 2, 1, 0))
    last = (nseg - 1) * 4
    faces.append((last, last + 1, last + 2, last + 3))
    return mesh_obj(name, verts, faces, parent=parent, mats=[mat], sharp_deg=40)


def ring_band(name, parent, loc, r, z0, z1, mat):
    prof = [(r - 0.0006, z0), (r, z0), (r + 0.0006, (z0 + z1) / 2), (r, z1), (r - 0.0006, z1)]
    v, f, uv, _ = lathe(prof, 64)
    return mesh_obj(name, v, f, uv, parent=parent, loc=loc, mats=[mat], sharp_deg=50)


M_RIB = material("Ribbon_Velvet", "#3c0911", rough=0.7)

# ------------------------------------------------------------------ 1. MULTITASK repair mask (purple jar)
JAR_C = "#3f0f24"
o_jar = P(437.5, 742, 0.0)
hang_jar = P(461, 292, 0.012)
g_jar = empty("Ornament_MULTITASK_Jar", hang_jar, root)
jar_prof = ([(0, 0.0012), (0.018, 0.0008), (0.034, 0.0)] + arc_pts(0.034, 0.016, 0.016, -90, 0, 10)[1:]
            + [(0.0503, 0.030)] + arc_pts(0.040, 0.046, 0.010, 0, 90, 10) + [(0.022, 0.0560), (0.0, 0.0562)])
v, f, uv, arc = lathe(jar_prof, 128)
lb = lambda py: arc_at_z(jar_prof, arc, (742 - py) * MPP)
R = 0.0503
xs = lambda px: s_of((px - 437.5) * MPP, R)
W_TXT = "#ece4e8"
jar_tex = label_texture("jar_multitask_label.png", R, arc[-1], JAR_C, [
    ("logo", "", xs(350), lb(677), 0.0100, SANS, W_TXT),
    ("t", "MULTITASK", xs(425), lb(651), 0.0047, MONO_B, W_TXT),
    ("t", "Repair Mask", xs(425), lb(661), 0.0045, MONO, W_TXT),
    ("t", "Masque Réparateur", xs(425), lb(671), 0.0045, MONO, W_TXT),
    ("t", "[Biomimetic Tri-Lipid Complex]", xs(425), lb(686), 0.0040, MONO, W_TXT),
    ("t", "[Olive Squalane]", xs(425), lb(695), 0.0040, MONO, W_TXT),
    ("t", "140 mL e 5.0 fl. oz.", xs(425), lb(709), 0.0040, MONO, W_TXT),
])
mesh_obj("Jar_Body", v, f, uv, g_jar, o_jar - hang_jar, sharp_deg=60,
         mats=[material("Jar_Body_Label", JAR_C, 0.32, tex=jar_tex, coat=0.3)])
M_JAR = material("Jar_Plastic", JAR_C, 0.32, coat=0.3)
v, f, uv, _ = lathe([(0, 0.0550), (0.0118, 0.0550), (0.0121, 0.0588), (0.0118, 0.0626), (0, 0.0626)], 64)
mesh_obj("Jar_Collar", v, f, uv, g_jar, o_jar - hang_jar, sharp_deg=50, mats=[material("Jar_Collar", "#6b1424", 0.35)])
v, f, uv, _ = lathe([(0, 0.0626), (0.0112, 0.0626), (0.0112, 0.0700), (0.0126, 0.0745), (0.0143, 0.0770),
                     (0.0146, 0.0782), (0.0140, 0.0794), (0.0100, 0.0798), (0, 0.0799)], 64)
mesh_obj("Jar_Cap", v, f, uv, g_jar, o_jar - hang_jar, sharp_deg=50, mats=[M_JAR])
ring_band("Jar_Ribbon_Tie", g_jar, o_jar - hang_jar, 0.0118, 0.0640, 0.0715, M_RIB)
ribbon("Jar_Ribbon", g_jar, o_jar + Vector((-0.002, -0.0118, 0.0705)), o_jar + Vector((0.003, 0.0118, 0.0705)),
       hang_jar, M_RIB)
products.append((o_jar.x, o_jar.y, o_jar.z - 0.002, o_jar.z + 0.08, 0.053))

# ------------------------------------------------------------------ 2. GOOD ROOTS volume mist (white bottle)
WB_C = "#c8d0c7"
o_wb = P(677, 598, 0.0)
hang_wb = P(698, -40, 0.03)
g_wb = empty("Ornament_GOOD_ROOTS_Mist", hang_wb, root)
R = 0.0293
wb_prof = ([(0, 0.0012), (0.025, 0.0)] + arc_pts(0.025, 0.0045, 0.0045, -90, 0, 6)[1:] + [(R, 0.060)]
           + [(0.0175 + 0.0118 * math.cos(math.radians(a)), 0.104 + 0.027 * math.sin(math.radians(a)))
              for a in range(0, 91, 6)] + [(0.0, 0.1312)])
v, f, uv, arc = lathe(wb_prof, 128)
lb = lambda py: arc_at_z(wb_prof, arc, (598 - py) * MPP)
xs = lambda px: s_of((px - 677) * MPP, R)
D_TXT = "#3b423e"
wb_tex = label_texture("bottle_good_roots_label.png", R, arc[-1], WB_C, [
    ("t", "GOOD ROOTS", xs(646), lb(427), 0.0045, MONO_B, D_TXT),
    ("t", "Volume Mist", xs(646), lb(438), 0.0045, MONO, D_TXT),
    ("t", "Brume volumisante", xs(646), lb(449), 0.0045, MONO, D_TXT),
    ("logo", "", xs(627), lb(505), 0.0135, SANS, D_TXT),
    ("t", "[ARC-5° Technology]", xs(646), lb(529), 0.0038, MONO, D_TXT),
    ("t", "[Mediterranean Microbiome]", xs(646), lb(539), 0.0038, MONO, D_TXT),
    ("t", "140 mL e 5.0 fl. oz.", xs(646), lb(553), 0.0038, MONO, D_TXT),
])
mesh_obj("Mist_Body", v, f, uv, g_wb, o_wb - hang_wb, sharp_deg=60,
         mats=[material("Mist_Body_Label", WB_C, 0.55, tex=wb_tex)])
v, f, uv, _ = lathe([(0, 0.1295), (0.0176, 0.1295), (0.0180, 0.1345), (0.0176, 0.1395), (0, 0.1395)], 64)
mesh_obj("Mist_Collar", v, f, uv, g_wb, o_wb - hang_wb, sharp_deg=50, mats=[material("Mist_Collar", "#5c0a16", 0.4)])
v, f, uv, _ = lathe([(0, 0.1395), (0.0127, 0.1395)] + arc_pts(0.0092, 0.1585, 0.0035, 0, 90, 6) + [(0, 0.1622)], 64)
mesh_obj("Mist_Cap", v, f, uv, g_wb, o_wb - hang_wb, sharp_deg=50, mats=[material("Mist_Cap", WB_C, 0.5)])
ring_band("Mist_Ribbon_Tie", g_wb, o_wb - hang_wb, 0.0181, 0.1305, 0.1385, M_RIB)
ribbon("Mist_Ribbon", g_wb, o_wb + Vector((-0.012, -0.010, 0.137)), o_wb + Vector((0.0135, 0.008, 0.137)),
       hang_wb, M_RIB, twist=0.2)
products.append((o_wb.x, o_wb.y, o_wb.z - 0.002, o_wb.z + 0.165, 0.031))

# ------------------------------------------------------------------ 3. OFF-DUTY restyling serum (red egg)
RD_C = "#b31f17"
o_rd = P(810, 1052, -0.01)
hang_rd = P(826, 515, 0.02)
g_rd = empty("Ornament_OFF_DUTY_Serum", hang_rd, root)
R, ZC = 0.0268, 0.050
def egg_r(z):
    t = (ZC - z) / 0.052 if z < ZC else (z - ZC) / 0.078
    t = min(abs(t), 1.0)
    return R * (1 - t ** 2.5) ** (1 / 2.5)
egg_prof = [(0, 0.0)] + [(egg_r(z), z) for z in np.linspace(0.0, 0.1005, 48)] + [(0, 0.1007)]
egg_prof[1] = (egg_r(0.0005), 0.0)
v, f, uv, arc = lathe(egg_prof, 128)
lb = lambda py: arc_at_z(egg_prof, arc, (1052 - py) * MPP)
xs = lambda px: s_of((px - 810) * MPP, R)
E_TXT = "#f6e9e4"
rd_tex = label_texture("serum_off_duty_label.png", R, arc[-1], RD_C, [
    ("logo", "", xs(766), lb(969), 0.0100, SANS, E_TXT),
    ("t", "OFF-DUTY", xs(822), lb(960), 0.0040, MONO_B, E_TXT),
    ("t", "Restyling Serum", xs(822), lb(975), 0.0038, MONO, E_TXT),
    ("t", "Sérum de remodelage", xs(822), lb(990), 0.0038, MONO_I, E_TXT),
    ("t", "50 mL e 1.7 fl. oz.", xs(822), lb(1014), 0.0031, MONO, E_TXT),
])
mesh_obj("Serum_Body", v, f, uv, g_rd, o_rd - hang_rd, sharp_deg=70,
         mats=[material("Serum_Body_Label", RD_C, 0.22, tex=rd_tex, coat=0.6)])
v, f, uv, _ = lathe([(0, 0.0990), (0.0148, 0.0990), (0.0151, 0.1050), (0.0148, 0.1110), (0, 0.1110)], 64)
mesh_obj("Serum_Neck", v, f, uv, g_rd, o_rd - hang_rd, sharp_deg=50, mats=[material("Serum_Neck", "#7a0f10", 0.3)])
v, f, uv, _ = lathe([(0, 0.1110), (0.0152, 0.1110), (0.0175, 0.1140), (0.0200, 0.1185), (0.0211, 0.1212),
                     (0.0206, 0.1230), (0.0150, 0.1240), (0, 0.1242)], 64)
mesh_obj("Serum_Cap", v, f, uv, g_rd, o_rd - hang_rd, sharp_deg=50, mats=[material("Serum_Cap", "#a0170f", 0.25, coat=0.6)])
ring_band("Serum_Ribbon_Tie", g_rd, o_rd - hang_rd, 0.0151, 0.1010, 0.1090, M_RIB)
ribbon("Serum_Ribbon", g_rd, o_rd + Vector((-0.0185, -0.004, 0.1205)), o_rd + Vector((0.0195, 0.003, 0.1205)),
       hang_rd, M_RIB, twist=0.15)
products.append((o_rd.x, o_rd.y, o_rd.z - 0.002, o_rd.z + 0.126, 0.026))

# ------------------------------------------------------------------ 4. Card + binder clip
CW, CH, CT = 0.142, 0.108, 0.0006
hang_card = P(397, 884, -0.035)
CARD_ROT = (0.0, math.radians(-17), math.radians(-8))
g_card = empty("Card_with_Clip", hang_card, root, rot=CARD_ROT)
ctex = os.path.join(TEX, "card_mes_logo.png")
im = Image.new("RGB", (int(CW * K), int(CH * K)), "#b7c0ba")
logo(ImageDraw.Draw(im), int(0.026 * K), int(0.078 * K), 0.052, "#6c777c")
im.save(ctex)
top = -0.018                                    # card top edge below the hang point
x0, x1, z0, z1 = -CW / 2, CW / 2, top - CH, top
cv = [(x0, -CT, z0), (x1, -CT, z0), (x1, -CT, z1), (x0, -CT, z1), (x0, CT, z0), (x1, CT, z0), (x1, CT, z1), (x0, CT, z1)]
cf = [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)]
cuv = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0), (1, 0), (1, 1), (0, 1)] + [(0, 0)] * 16
mesh_obj("Card", cv, cf, cuv, g_card, smooth=False,
         mats=[material("Card_Paper", "#b7c0ba", 0.9, tex=ctex)])
M_METAL = material("Clip_Steel", "#cfcac2", 0.22, metal=1.0)
# jaws: two slanted plates from the spring roll down to the card
cw2 = 0.0125
jv, jf = [], []
for side in (-1, 1):
    b = len(jv)
    yr, yj = 0.0042 * side, (CT + 0.0004) * side
    for (y, z) in ((yr, -0.0100), (yj, -0.0270)):
        for x in (-cw2, cw2):
            jv.append((x, y, z))
            jv.append((x, y + 0.0005 * side, z))
    q = [b + i for i in range(8)]
    jf += [(q[0], q[2], q[6], q[4]), (q[1], q[5], q[7], q[3]), (q[0], q[1], q[3], q[2]),
           (q[4], q[6], q[7], q[5]), (q[0], q[4], q[5], q[1]), (q[2], q[3], q[7], q[6])]
mesh_obj("Clip_Jaws", jv, jf, parent=g_card, smooth=False, mats=[M_METAL])
rv, rf = tube([Vector((-cw2, 0, -0.0095)), Vector((cw2, 0, -0.0095))], [0.0046, 0.0046], 16)
mesh_obj("Clip_Spring_Roll", rv, rf, parent=g_card, mats=[M_METAL], sharp_deg=45)
for side, nm in ((-1, "Clip_Lever_Front"), (1, "Clip_Lever_Back")):
    lp = catmull([Vector((-0.0085, 0.0052 * side, -0.0085)), Vector((-0.008, 0.004 * side, -0.003)),
                  Vector((-0.004, 0.0015 * side, 0.0)), Vector((0.004, 0.0015 * side, 0.0)),
                  Vector((0.008, 0.004 * side, -0.003)), Vector((0.0085, 0.0052 * side, -0.0085))], 40)
    lv, lf = tube(lp, [0.0006] * len(lp), 6)
    mesh_obj(nm, lv, lf, parent=g_card, mats=[M_METAL])
card_inv = None  # filled after transforms are evaluated

# ============================================================================= PINE TREE
g_tree = empty("Pine_Tree", (0, 0, 0), root)
M_BARK = material("Pine_Bark", "#3a2a1f", 0.85)
M_BUD = material("Pine_Bud", "#8a5634", 0.7)
M_CONE = material("Pine_Cone", "#5b3a26", 0.8)
M_NEED = [material("Pine_Needle_Dark", "#14210f", 0.45), material("Pine_Needle_Mid", "#203519", 0.42),
          material("Pine_Needle_Light", "#34492a", 0.48)]
bpy.context.view_layer.update()
card_inv = g_card.matrix_world.inverted()

prod_arr = np.array(products)


def blocked(pts):
    """True where a point sits inside a product (cylinder) or pokes through the card."""
    bad = np.zeros(len(pts), bool)
    for cx, cy, z0_, z1_, r in prod_arr:
        d = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
        bad |= (d < r + 0.004) & (pts[:, 2] > z0_ - 0.004) & (pts[:, 2] < z1_ + 0.004)
    M = np.array(card_inv)
    loc = pts @ M[:3, :3].T + M[:3, 3]
    bad |= (np.abs(loc[:, 0]) < CW / 2 + 0.003) & (loc[:, 2] < top + 0.002) & (loc[:, 2] > top - CH - 0.003) \
        & (np.abs(loc[:, 1]) < 0.006)
    bad |= (np.abs(loc[:, 0]) < CW / 2) & (loc[:, 2] < top) & (loc[:, 2] > top - CH) & (loc[:, 1] < 0.0)
    return bad


def needle_brush(axis_pts, density, length, start=0.12, tip_angle=28, base_angle=68):
    """Pine needles radiating around a twig polyline. Returns verts (N*7,3), faces, material idx."""
    ap = np.array([tuple(p) for p in axis_pts])
    seg = np.linalg.norm(np.diff(ap, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1]
    n = int(L * (1 - start) * density)
    t = np.sort(rng.uniform(start, 1.0, n))
    sl = t * L
    k = np.clip(np.searchsorted(cum, sl) - 1, 0, len(seg) - 1)
    f = ((sl - cum[k]) / seg[k])[:, None]
    base = ap[k] + (ap[k + 1] - ap[k]) * f
    T = (ap[k + 1] - ap[k]) / seg[k][:, None]
    ref = np.where(np.abs(T[:, 2:3]) < 0.9, [[0, 0, 1]], [[1, 0, 0]])
    N1 = np.cross(T, ref); N1 /= np.linalg.norm(N1, axis=1)[:, None]
    N2 = np.cross(T, N1)
    az = rng.uniform(0, 2 * np.pi, n)
    th = np.radians(base_angle + (tip_angle - base_angle) * t ** 2.5 + rng.normal(0, 9, n))
    radial = np.cos(az)[:, None] * N1 + np.sin(az)[:, None] * N2
    d = np.cos(th)[:, None] * T + np.sin(th)[:, None] * radial
    d[:, 2] -= 0.12
    d /= np.linalg.norm(d, axis=1)[:, None]
    ln = length * rng.uniform(0.75, 1.15, n) * (0.75 + 0.25 * np.minimum(1, (1 - t) * 6 + 0.3))
    mid = base + d * (ln * 0.5)[:, None] + radial * (ln * 0.03)[:, None]
    tipp = base + d * ln[:, None] + radial * (ln * 0.10)[:, None] - np.array([0, 0, 1]) * (ln * 0.06)[:, None]
    keep = ~(blocked(tipp) | blocked(mid))
    base, mid, tipp, d, ln = base[keep], mid[keep], tipp[keep], d[keep], ln[keep]
    n = len(base)
    ref = np.where(np.abs(d[:, 2:3]) < 0.9, [[0, 0, 1]], [[1, 0, 0]])
    u = np.cross(d, ref); u /= np.linalg.norm(u, axis=1)[:, None]
    w = np.cross(d, u)
    rb, rm = 0.0007, 0.00055
    V = np.zeros((n, 7, 3))
    for j in range(3):
        a = 2 * np.pi * j / 3
        off = np.cos(a) * u + np.sin(a) * w
        V[:, j] = base + off * rb
        V[:, 3 + j] = mid + off * rm
    V[:, 6] = tipp
    o = (np.arange(n) * 7)[:, None]
    quads = np.array([[0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]])
    tris = np.array([[3, 4, 6], [4, 5, 6], [5, 3, 6]])
    F = [tuple(r) for r in (o[:, None, :] + quads[None]).reshape(-1, 4)]
    F += [tuple(r) for r in (o[:, None, :] + tris[None]).reshape(-1, 3)]
    mi = rng.choice(3, n, p=[0.45, 0.4, 0.15])
    midx = np.concatenate([np.repeat(mi, 3), np.repeat(mi, 3)])
    return V.reshape(-1, 3), F, midx


def bend_path(a, b, bend, steps=10):
    """Slightly curved twig from a to b (Vectors)."""
    m = (a + b) / 2 + bend
    return [((1 - t) ** 2) * a + 2 * (1 - t) * t * m + t * t * b for t in np.linspace(0, 1, steps)]


# main shoots: (photo start px, py, depth) -> (end px, py, depth), needle length
SHOOTS = [
    ((560, 520, 0.09), (330, 330, 0.07), 0.045),
    ((585, 430, 0.07), (380, 215, 0.04), 0.045),   # jar ribbon hangs here
    ((610, 900, 0.02), (95, 600, -0.04), 0.050),   # big left spray
    ((560, 880, -0.01), (170, 905, -0.05), 0.048),  # clip twig
    ((470, 980, 0.03), (140, 1030, 0.0), 0.045),
    ((420, 760, 0.06), (170, 690, 0.03), 0.042),
    ((660, 1250, -0.05), (40, 1180, -0.07), 0.050),
    ((560, 1300, -0.02), (290, 1150, -0.04), 0.045),
    ((900, 1300, -0.06), (690, 1140, -0.08), 0.050),
    ((1060, 1160, -0.04), (800, 1090, -0.07), 0.050),
    ((1060, 930, -0.02), (880, 830, -0.05), 0.048),
    ((1060, 720, 0.02), (900, 760, -0.01), 0.045),
    ((990, 200, 0.12), (640, 60, 0.10), 0.050),
    ((1010, 430, 0.10), (700, 250, 0.08), 0.050),
    ((970, 565, 0.05), (690, 470, 0.03), 0.050),   # serum ribbon hangs here
    ((1060, 60, 0.12), (840, -40, 0.10), 0.050),
    ((860, 700, 0.12), (560, 560, 0.10), 0.048),
    ((820, 1000, 0.06), (560, 820, 0.04), 0.048),
    ((720, 1120, 0.03), (500, 1000, 0.01), 0.046),
    ((920, 360, 0.10), (760, 250, 0.09), 0.046),
    ((780, -10, 0.06), (600, 40, 0.05), 0.045),    # mist ribbon hangs here
    ((760, 640, 0.10), (640, 720, 0.08), 0.045),
    ((1040, 300, 0.10), (980, 120, 0.08), 0.045),
    ((1060, 1000, 0.08), (960, 1250, 0.06), 0.048),
]
TRUNK_PX = lambda py: 965 - (py - 640) * 0.03
trunk_pts = [P(TRUNK_PX(py), py, 0.24) for py in np.linspace(1400, -150, 14)]
tv, tf = tube(trunk_pts, list(np.linspace(0.022, 0.012, len(trunk_pts))), 12)
mesh_obj("Trunk", tv, tf, parent=g_tree, mats=[M_BARK])

cone_spots = []
for i, (s, e, nl) in enumerate(SHOOTS, 1):
    a, b = P(*s), P(*e)
    L = (b - a).length
    bend = Vector((0, 0, L * 0.06)) + Vector(rng.normal(0, L * 0.04, 3))
    axis = bend_path(a, b, bend, 12)
    gname = f"Branch_{i:02d}"
    g = empty(gname, a, g_tree)
    # wood: connector from trunk + the shoot itself
    tp = P(TRUNK_PX(s[1] + 40), s[1] + 40, 0.24)
    conn = bend_path(tp, a, Vector((0, 0.04, 0.01)), 8)
    wood = conn[:-1] + axis
    wv, wf = tube([p - a for p in wood], list(np.linspace(0.0055, 0.0018, len(wood))), 7)
    mesh_obj(f"{gname}_Wood", wv, wf, parent=g, mats=[M_BARK])
    allV, allF, allM, nv = [], [], [], 0
    V, F, Mi = needle_brush(axis, 7500, nl * 1.15)
    allV.append(V); allF += F; allM.append(Mi); nv += len(V)
    T = (b - a).normalized()
    # side shoots
    nside = max(2, int(L / 0.07))
    for j in range(nside):
        tt = 0.25 + 0.6 * (j + rng.uniform(0, 0.6)) / nside
        k = min(int(tt * (len(axis) - 1)), len(axis) - 2)
        p0 = axis[k]
        side = 1 if j % 2 else -1
        rot_axis = Vector((rng.normal(0, 0.35), 1.0, rng.normal(0, 0.35))).normalized()
        dvec = (Matrix.Rotation(math.radians(side * rng.uniform(35, 55)), 3, rot_axis) @ T).normalized()
        sl = L * rng.uniform(0.28, 0.5) * (1 - tt * 0.4)
        p1 = p0 + dvec * sl
        sax = bend_path(p0, p1, Vector((0, 0, sl * 0.08)), 8)
        sv, sf = tube([p - a for p in sax], list(np.linspace(0.0022, 0.0012, len(sax))), 6)
        mesh_obj(f"{gname}_Twig_{j + 1:02d}", sv, sf, parent=g, mats=[M_BARK])
        V, F, Mi = needle_brush(sax, 6500, nl * 1.0, start=0.15)
        allV.append(V); allF += [tuple(x + nv for x in fc) for fc in F]; allM.append(Mi); nv += len(V)
        bv, bf = tube([p1 - a, p1 + dvec * 0.010 - a], [0.0024, 0.0008], 8)
        mesh_obj(f"{gname}_Bud_{j + 1:02d}", bv, bf, parent=g, mats=[M_BUD])
    V = np.concatenate(allV) - np.array(tuple(a))
    mesh_obj(f"{gname}_Needles", V, allF, parent=g, mats=M_NEED, mat_idx=np.concatenate(allM))
    bv, bf = tube([axis[-1] - a, axis[-1] + T * 0.014 - a], [0.0032, 0.0010], 8)
    mesh_obj(f"{gname}_Bud_Tip", bv, bf, parent=g, mats=[M_BUD])

# pine cones
def pine_cone(length=0.03, radius=0.011, nscale=90):
    prof = [(0, 0)] + [(radius * 0.8 * math.sin(math.pi * min(1, t) * 0.92) ** 0.8, t * length)
                       for t in np.linspace(0.02, 1, 14)] + [(0, length * 1.02)]
    v, f, uv, _ = lathe(prof, 16)
    v = list(v); f = list(f)
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(nscale):
        t = 0.08 + 0.86 * i / nscale
        z = t * length
        r = radius * 0.8 * math.sin(math.pi * t * 0.92) ** 0.8
        a = i * golden
        out = Vector((math.cos(a), math.sin(a), 0))
        tan = Vector((-math.sin(a), math.cos(a), 0))
        c = Vector((r * math.cos(a), r * math.sin(a), z))
        sw, sh = 0.0055 * (0.6 + 0.6 * math.sin(math.pi * t)), 0.0045
        tip = c + out * (0.0045 + 0.004 * math.sin(math.pi * t)) + Vector((0, 0, -0.0035))
        b = len(v)
        v += [tuple(c + tan * sw / 2 + Vector((0, 0, sh / 2))), tuple(c - tan * sw / 2 + Vector((0, 0, sh / 2))),
              tuple(c - tan * sw / 2 - Vector((0, 0, sh / 2))), tuple(c + tan * sw / 2 - Vector((0, 0, sh / 2))),
              tuple(tip + tan * sw * 0.3), tuple(tip - tan * sw * 0.3)]
        f += [(b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 5), (b + 2, b + 3, b + 4, b + 5), (b + 3, b, b + 4)]
    return v, f


CONES = [(790, 255, 0.08, 0.034), (912, 430, 0.06, 0.03), (962, 300, 0.10, 0.026), (283, 745, 0.02, 0.028),
         (567, 505, 0.07, 0.024), (395, 322, 0.08, 0.02), (657, 888, 0.03, 0.022), (976, 842, -0.03, 0.022)]
g_cones = empty("Pine_Cones", (0, 0, 0), g_tree)
for i, (px, py, y, ln) in enumerate(CONES, 1):
    v, f = pine_cone(ln, ln * 0.36)
    ob = mesh_obj(f"Pine_Cone_{i:02d}", v, f, parent=g_cones, mats=[M_CONE], sharp_deg=50)
    top_ = P(px, py - ln / MPP * 0.45, y)
    ob.location = top_
    ob.rotation_euler = (math.radians(rng.uniform(150, 200)), math.radians(rng.uniform(-35, 35)), rng.uniform(0, 6.28))

# ============================================================================= BACKDROP, CAMERA, LIGHTS
bv = [(-2, 0, -2), (2, 0, -2), (2, 0, 2), (-2, 0, 2)]
mesh_obj("Backdrop", bv, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], root, (0, 0.75, 0), smooth=False,
         mats=[material("Backdrop_Taupe", "#4a3d36", 0.95)])

cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 93.6
cam_data.sensor_width = 36
cam_data.sensor_fit = 'HORIZONTAL'
cam = bpy.data.objects.new("Camera_Photo_Match", cam_data)
scn.collection.objects.link(cam)
cam.parent = root
cam.location = (0, -D, 0)
cam.rotation_euler = (math.radians(90), 0, 0)
scn.camera = cam
scn.render.resolution_x, scn.render.resolution_y = 1024, 1280


def area_light(name, loc, target, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.size = size
    ld.energy = power
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(ob)
    ob.parent = root
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


area_light("Light_Key", (-0.9, -1.0, 0.9), (0, 0, 0), 0.9, 95, (1.0, 0.95, 0.88))
area_light("Light_Fill", (1.0, -1.2, 0.0), (0, 0, 0), 1.2, 22, (0.9, 0.95, 1.0))
area_light("Light_Rim", (0.6, 0.9, 0.8), (0, 0, 0), 0.6, 40, (1.0, 0.92, 0.85))
scn.world = bpy.data.worlds.new("World")
scn.world.use_nodes = True
scn.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.028, 0.026, 1)

# ============================================================================= EXPORT
bpy.context.view_layer.update()
tris = sum(len(o.data.polygons) for o in scn.objects if o.type == 'MESH')
print(f"objects: {len(scn.objects)}  polygons: {tris}")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "mes_tree.blend"), relative_remap=True)
def export_fbx(path, objects=None):
    """Cinema-4D-safe FBX: textures as separate files next to it (not embedded), no lights,
    plain vertex normals instead of smoothing groups, no custom properties."""
    for o in scn.objects:
        o.select_set(False)
    if objects:
        for o in objects:
            for c in [o] + list(o.children_recursive):
                c.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=bool(objects),
                             object_types={'EMPTY', 'CAMERA', 'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='OFF', use_mesh_modifiers=True, use_custom_props=False,
                             use_tspace=False, add_leaf_bones=False, path_mode='RELATIVE',
                             embed_textures=False, bake_anim=False)


obj = bpy.data.objects
export_fbx(os.path.join(HERE, "mes_tree.fbx"))
split = os.path.join(HERE, "split")
os.makedirs(split, exist_ok=True)
export_fbx(os.path.join(split, "mes_products.fbx"),
           [obj["Ornament_MULTITASK_Jar"], obj["Ornament_GOOD_ROOTS_Mist"], obj["Ornament_OFF_DUTY_Serum"]])
export_fbx(os.path.join(split, "mes_card_clip.fbx"), [obj["Card_with_Clip"]])
export_fbx(os.path.join(split, "mes_pine_tree.fbx"), [obj["Pine_Tree"]])
export_fbx(os.path.join(split, "mes_camera_backdrop.fbx"), [obj["Camera_Photo_Match"], obj["Backdrop"]])
# Alembic: geometry, hierarchy, UVs and camera, no materials; scaled to centimetres for C4D
bpy.ops.wm.alembic_export(filepath=os.path.join(HERE, "mes_tree.abc"), selected=False, uvs=True,
                          normals=True, face_sets=True, global_scale=100.0, start=1, end=1)
bpy.ops.wm.obj_export(filepath=os.path.join(HERE, "mes_tree.obj"), export_materials=True,
                      path_mode='RELATIVE', forward_axis='NEGATIVE_Z', up_axis='Y', export_normals=True,
                      export_uv=True)
bpy.ops.wm.usd_export(filepath=os.path.join(HERE, "mes_tree.usdc"), export_materials=True,
                      export_textures_mode='KEEP', relative_paths=True)

if "--preview" in sys.argv:
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = int(os.environ.get("SAMPLES", 48))
    scn.cycles.use_denoising = True
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
    scn.render.filepath = os.path.join(HERE, "preview.png")
    bpy.ops.render.render(write_still=True)
print("done")
