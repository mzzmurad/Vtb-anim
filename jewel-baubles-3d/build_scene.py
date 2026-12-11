"""
Jewellery in glass baubles on a snowy fir branch: procedural 3D rebuild of the reference photo.

Run:  python3 build_scene.py            (needs `pip install bpy`, Blender 5.x as a module)
      python3 build_scene.py --preview  (also renders preview.png with Cycles)

Writes, next to this script: jewel_baubles.fbx (Cinema 4D), split/*.fbx, jewel_baubles.abc,
jewel_baubles.usdc, jewel_baubles.obj, jewel_baubles.blend and textures/.
Units: real-world size, metres in Blender, which C4D reads as centimetres.
"""
import math, os, sys, random
import numpy as np
import bpy
from mathutils import Vector, Matrix
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
os.makedirs(TEX, exist_ok=True)
rng = np.random.default_rng(11)
random.seed(11)

# The photo is 1024 x 1280. The camera looks along +Y from y = -D; the plane y = 0 shows W metres across.
D, W = 1.0, 0.37
MPP = W / 1024.0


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



def bend_path(a, b, bend, steps=10):
    """Slightly curved twig from a to b (Vectors)."""
    m = (a + b) / 2 + bend
    return [((1 - t) ** 2) * a + 2 * (1 - t) * t * m + t * t * b for t in np.linspace(0, 1, steps)]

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

def glassy(m, ior=1.45, rough=0.0):
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = ior
    b.inputs["Roughness"].default_value = rough
    return m


def torus(R, r, n_major=64, n_minor=12, arc=(0, 2 * math.pi), r_func=None, closed=True):
    """Torus in the XZ plane (axis Y). r_func(theta, phi) -> tube radius, for ridges.
    With an open arc the ends are capped."""
    a0, a1 = arc
    rows = n_major if closed else n_major + 1
    verts, faces = [], []
    for i in range(rows):
        th = a0 + (a1 - a0) * i / n_major
        c = Vector((R * math.sin(th), 0, R * math.cos(th)))
        radial = Vector((math.sin(th), 0, math.cos(th)))
        for j in range(n_minor):
            ph = 2 * math.pi * j / n_minor
            rr = r_func(th, ph) if r_func else r
            verts.append(tuple(c + rr * (math.cos(ph) * radial + math.sin(ph) * Vector((0, 1, 0)))))
    for i in range(n_major if closed else n_major):
        i2 = (i + 1) % rows
        for j in range(n_minor):
            j2 = (j + 1) % n_minor
            faces.append((i * n_minor + j, i * n_minor + j2, i2 * n_minor + j2, i2 * n_minor + j))
    if not closed:
        faces.append(tuple(range(n_minor))[::-1])
        faces.append(tuple(range((rows - 1) * n_minor, rows * n_minor)))
    return verts, faces


def gem(r, n=16, at=Vector((0, 0, 0)), up=Vector((0, 0, 1))):
    """Round brilliant: table, crown, girdle, pavilion. Returns verts, faces."""
    q = Vector((0, 0, 1)).rotation_difference(up.normalized())
    rings = [(0.56 * r, 0.32 * r), (r, 0.03 * r), (r, -0.03 * r)]
    verts = []
    for k, (rr, z) in enumerate(rings):
        off = math.pi / n if k == 0 else 0
        for i in range(n):
            a = 2 * math.pi * i / n + off
            verts.append(tuple(at + q @ Vector((rr * math.cos(a), rr * math.sin(a), z))))
    verts.append(tuple(at + q @ Vector((0, 0, -0.86 * r))))
    faces = [tuple(range(n))]
    for k in range(2):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            faces.append((b, a, a + n, b + n))
    cul = 3 * n
    for i in range(n):
        faces.append((2 * n + (i + 1) % n, 2 * n + i, cul))
    return verts, faces


def merge(parts):
    V, F = [], []
    for v, f in parts:
        o = len(V)
        V += list(v)
        F += [tuple(i + o for i in fc) for fc in f]
    return V, F


def noise3(p, seed=0):
    x, y, z = p
    return (math.sin(x * 431 + seed) * math.sin(y * 517 + 1.3 * seed) * math.sin(z * 389 + 0.7 * seed)
            + 0.5 * math.sin(x * 1130 + 2 + seed) * math.sin(z * 970 + 1) + 0.3 * math.sin(y * 1500 + x * 800 + seed))


# ============================================================================= SCENE
root = empty("Jewel_Baubles_Scene")
M_GOLD = material("Gold_Polished", "#e8b65a", 0.16, metal=1.0)
M_GOLD_CAP = material("Gold_Cap_Brushed", "#d9a94e", 0.3, metal=1.0)
M_GLASS = glassy(material("Glass_Clear", "#ffffff", 0.0), 1.45)
M_DIAM = glassy(material("Diamond", "#ffffff", 0.0), 2.42)
M_PEARL = material("Mother_of_Pearl", "#f2ede2", 0.28, coat=0.8)
M_SNOW = material("Snow", "#f3f5fa", 0.65)
M_RIB = material("Ribbon_Satin_Blue", "#0a2bd0", 0.28)

BR = 0.0448                       # bauble outer radius (photo: 248 px across)
BALLS = [(247, 715, 762), (511, 812, 868), (767, 887, 930)]   # centre px, py, snow surface py

# branch centreline in photo pixels, depth y
BRANCH_PX = [(-60, 270), (0, 287), (120, 312), (250, 346), (380, 397), (511, 449), (640, 490), (762, 524),
             (880, 568), (1024, 598), (1090, 610)]
BR_Y = 0.016
BR_R = 0.0045


def branch_py(px):
    for (x0, y0), (x1, y1) in zip(BRANCH_PX, BRANCH_PX[1:]):
        if x0 <= px <= x1:
            return y0 + (y1 - y0) * (px - x0) / (x1 - x0)
    return BRANCH_PX[-1][1]


def bauble(i, name, cpx, cpy, snow_py):
    c = P(cpx, cpy)
    hang = P(cpx, branch_py(cpx), BR_Y) + Vector((0, 0, BR_R))
    g = empty(f"Bauble_{i}_{name}", hang, root)
    loc = c - hang
    # glass shell with its neck opening, as one closed solid (outer + inner wall)
    rn, th = 0.0082, 0.0012
    zo = math.sqrt(BR ** 2 - rn ** 2)
    zi = math.sqrt((BR - th) ** 2 - (rn - th) ** 2)
    prof = [(BR * math.sin(a), -BR * math.cos(a)) for a in np.linspace(0, math.pi - math.asin(rn / BR), 48)]
    prof[0] = (0, -BR)
    prof += [(rn, zo + 0.003), (rn - th, zo + 0.003)]
    ri = BR - th
    prof += [(ri * math.sin(a), -ri * math.cos(a)) for a in np.linspace(math.pi - math.asin((rn - th) / ri), 0, 48)]
    prof[-1] = (0, -ri)
    v, f, uv, _ = lathe(prof, 96)
    mesh_obj(f"B{i}_Glass", v, f, uv, g, loc, mats=[M_GLASS], sharp_deg=60)
    # gold cap with vertical flutes and a domed top
    cz = zo - 0.002
    cap_prof = [(0, cz - 0.0005), (0.0098, cz - 0.0005), (0.0108, cz), (0.0108, cz + 0.0072),
                (0.0102, cz + 0.0084), (0.0080, cz + 0.0094), (0.0040, cz + 0.0099), (0, cz + 0.0100)]
    v, f, uv, _ = lathe(cap_prof, 120)
    v = [(x * (1 + 0.045 * math.cos(24 * math.atan2(y, x))), y * (1 + 0.045 * math.cos(24 * math.atan2(y, x))), z)
         if cz + 0.0005 < z < cz + 0.0075 else (x, y, z) for x, y, z in v]
    mesh_obj(f"B{i}_Cap", v, f, uv, g, loc, mats=[M_GOLD_CAP], sharp_deg=50)
    # wire hanging loop
    lr = 0.0045
    lz = cz + 0.0100 + lr - 0.0006
    v, f = torus(lr, 0.00075, 40, 10)
    mesh_obj(f"B{i}_Loop", v, f, None, g, loc + Vector((0, 0, lz)), mats=[M_GOLD])
    # satin ribbon: hangs down behind the branch, over it, down the front, through the loop and back up
    wire_top = c + Vector((0, 0, lz + lr))
    top = hang
    pts = [top + Vector((0, 0.010, -0.014)), top + Vector((0, 0.0058, -0.002)), top + Vector((0, 0.0, 0.0012)),
           top + Vector((0, -0.0058, -0.004)), top.lerp(wire_top, 0.5) + Vector((0, -0.0016, 0)),
           wire_top + Vector((0, -0.0016, 0.004)), wire_top + Vector((0, -0.0012, 0.0006)),
           wire_top + Vector((0, 0, 0.0016)), wire_top + Vector((0, 0.0012, 0.0006)),
           wire_top + Vector((0, 0.0016, 0.004)), top.lerp(wire_top, 0.5) + Vector((0, 0.0016, 0)),
           top + Vector((0, 0.0050, -0.006))]
    path = catmull(pts, 220)
    rv, rf = [], []
    wv, wid, thk = Vector((1, 0, 0)), 0.0090, 0.0004
    for k, p in enumerate(path):
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        n = t.cross(wv).normalized()
        for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            rv.append(tuple(p + wv * (wid / 2 * sw) + n * (thk / 2 * sn) - hang))
    for k in range(len(path) - 1):
        for s in range(4):
            a0, a1 = k * 4 + s, k * 4 + (s + 1) % 4
            rf.append((a0, a1, a1 + 4, a0 + 4))
    rf += [(3, 2, 1, 0), tuple((len(path) - 1) * 4 + s for s in range(4))]
    mesh_obj(f"B{i}_Ribbon", rv, rf, None, g, mats=[M_RIB], sharp_deg=40)
    # snow bed: spherical bottom inside the glass plus a lumpy top
    h = (cpy - snow_py) * MPP                           # snow surface height relative to centre (negative)
    rs = ri - 0.0003
    rho_max = math.sqrt(rs ** 2 - h ** 2)
    NR, NA = 28, 120
    sv, sf = [(0, 0, h + 0.0045)], []
    for j in range(1, NR + 1):
        rho = rho_max * j / NR
        for a in range(NA):
            ang = 2 * math.pi * a / NA
            x, y = rho * math.cos(ang), rho * math.sin(ang)
            fall = 1 - (rho / rho_max) ** 2
            z = h + 0.0045 * fall ** 0.8 + 0.0022 * fall * noise3((x, y, h), 3 * i) + (0.0006 * noise3((x * 3, y * 3, 0), i) if j < NR else 0)
            sv.append((x, y, z))
    for a in range(NA):
        sf.append((0, 1 + a, 1 + (a + 1) % NA))
    for j in range(NR - 1):
        for a in range(NA):
            p0 = 1 + j * NA + a
            p1 = 1 + j * NA + (a + 1) % NA
            sf.append((p0, p1, p1 + NA, p0 + NA))
    edge0 = 1 + (NR - 1) * NA
    zs = np.linspace(h, -rs, 14)[1:]
    base = len(sv)
    for k, z in enumerate(zs):
        rr = math.sqrt(max(rs ** 2 - z ** 2, 0))
        for a in range(NA):
            ang = 2 * math.pi * a / NA
            sv.append((rr * math.cos(ang), rr * math.sin(ang), z))
    rows = [list(range(edge0, edge0 + NA))] + [list(range(base + k * NA, base + (k + 1) * NA)) for k in range(len(zs))]
    for r0, r1 in zip(rows, rows[1:]):
        for a in range(NA):
            sf.append((r0[(a + 1) % NA], r0[a], r1[a], r1[(a + 1) % NA]))
    mesh_obj(f"B{i}_Snow", sv, sf, None, g, loc, mats=[M_SNOW])
    return g, c, h


# ------------------------------------------------------------------ bauble 1: solitaire + pavé band
g1, c1, h1 = bauble(1, "Rings", *BALLS[0])
gr = empty("Ring_Solitaire", P(241, 749) - g1.location, g1, rot=(math.radians(-42), 0, math.radians(-6)))
R1 = 0.0205
band = torus(R1, 0.0, 128, 16, r_func=lambda th, ph: 0.0013 * (1.35 if abs(math.cos(ph)) < 0.7 else 1.0))
mesh_obj("Solitaire_Band", *band, None, gr, mats=[M_GOLD])
gz = R1 + 0.0062
gv, gf = gem(0.0064, 16, Vector((0, 0, gz)), Vector((0, 0, 1)))
mesh_obj("Solitaire_Diamond", gv, gf, None, gr, smooth=False, mats=[M_DIAM])
head = []
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    d = Vector((math.cos(a), math.sin(a), 0))
    head.append(tube([Vector((0, 0, R1 + 0.0008)) + d * 0.0016, Vector((0, 0, gz - 0.002)) + d * 0.0042,
                      Vector((0, 0, gz + 0.0012)) + d * 0.0056, Vector((0, 0, gz + 0.0018)) + d * 0.0049],
                     [0.00065, 0.0006, 0.00055, 0.0005], 8))
head.append(torus(0.0040, 0.0005, 48, 8))     # basket ring, rotated flat below
hv, hf = merge(head[:4])
bv_, bf_ = head[4]
bv_ = [(x, z, y + gz - 0.0028) for x, y, z in bv_]
hv, hf = merge([(hv, hf), (bv_, bf_)])
mesh_obj("Solitaire_Prongs", hv, hf, None, gr, mats=[M_GOLD])

gp = empty("Ring_Pave_Band", P(272, 752, -0.012) - g1.location, g1,
           rot=(math.radians(-62), math.radians(-14), math.radians(4)))
R2 = 0.0182
mesh_obj("Pave_Band", *torus(R2, 0.0017, 128, 14), None, gp, mats=[M_GOLD])
stones = []
for k in range(26):
    th = -math.pi * 0.55 + math.pi * 1.1 * k / 25
    out = Vector((math.sin(th), 0, math.cos(th)))
    stones.append(gem(0.0011, 10, out * (R2 + 0.0009), out))
sv, sf = merge(stones)
mesh_obj("Pave_Diamonds", sv, sf, None, gp, smooth=False, mats=[M_DIAM])

# ------------------------------------------------------------------ bauble 2: chain + quatrefoil pendant
g2, c2, h2 = bauble(2, "Necklace", *BALLS[1])
gn = empty("Necklace", (0, 0, 0), g2)


def chain(name, pts_px, parent, link=0.0030, wire=0.00058):
    path = catmull([P(x, y) for x, y in pts_px], 400)
    L = sum((path[k + 1] - path[k]).length for k in range(len(path) - 1))
    n = int(L / (link * 0.78))
    links = []
    cum = [0]
    for k in range(len(path) - 1):
        cum.append(cum[-1] + (path[k + 1] - path[k]).length)
    for m in range(n):
        s = m * L / n
        k = min(np.searchsorted(cum, s), len(path) - 1)
        p = path[k]
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        v, f = torus(link / 2, wire, 16, 6)
        v = [(x * 0.62, y, z) for x, y, z in v]           # oval link, long axis Z
        q = Vector((0, 0, 1)).rotation_difference(t)
        rot = q @ Matrix.Rotation(math.pi / 2 * (m % 2), 3, 'Z').to_quaternion()
        links.append(([tuple(rot @ Vector(x) + p - parent.matrix_world.translation) for x in v], f))
    V, F = merge(links)
    return mesh_obj(name, V, F, None, parent, mats=[M_GOLD])


bpy.context.view_layer.update()
chain("Chain_Left", [(506, 690), (480, 694), (458, 706), (470, 735), (492, 768), (509, 799)], gn)
chain("Chain_Right", [(516, 690), (545, 694), (575, 708), (560, 738), (533, 770), (514, 799)], gn)
pc = P(513, 846, 0.0)
gq = empty("Quatrefoil_Pendant", pc - g2.matrix_world.translation, g2, rot=(0, 0, math.radians(3)))


def clover_r(a, lobe=0.0062, d=0.0058):
    """Outline radius of four circles (radius lobe, centres at distance d on the diagonals... axes)."""
    best = 0.0
    for k in range(4):
        ca = k * math.pi / 2
        # ray from origin at angle a hitting circle centred at d*(cos ca, sin ca)
        cx, cy = d * math.cos(ca), d * math.sin(ca)
        ux, uy = math.cos(a), math.sin(a)
        b = ux * cx + uy * cy
        disc = b * b - (cx * cx + cy * cy - lobe * lobe)
        if disc >= 0:
            best = max(best, b + math.sqrt(disc))
    return best


def plate(scale, y0, y1, n=160, inset=0.0):
    """Extruded clover outline in the XZ plane, from depth y0 to y1 (camera looks along +Y)."""
    ring = [(clover_r(2 * math.pi * k / n) * scale - inset, 2 * math.pi * k / n) for k in range(n)]
    v = [(0, y0, 0), (0, y1, 0)]
    for y in (y0, y1):
        v += [(r * math.cos(a), y, r * math.sin(a)) for r, a in ring]
    f = []
    for k in range(n):
        k2 = (k + 1) % n
        f.append((0, 2 + k2, 2 + k))
        f.append((1, 2 + n + k, 2 + n + k2))
        f.append((2 + k, 2 + k2, 2 + n + k2, 2 + n + k))
    return v, f


mesh_obj("Pendant_Gold_Frame", *plate(1.0, -0.0008, 0.0012), None, gq, mats=[M_GOLD], sharp_deg=35)
mesh_obj("Pendant_Pearl_Inlay", *plate(1.0, -0.0013, -0.0006, inset=0.0017), None, gq, mats=[M_PEARL], sharp_deg=35)
beads = []
for k in range(64):
    a = 2 * math.pi * k / 64
    r = clover_r(a) - 0.00055
    bv2, bf2, _, _ = lathe([(0, -0.00035)] + [(0.00035 * math.sin(t), -0.00035 * math.cos(t)) for t in np.linspace(0.3, 2.8, 5)] + [(0, 0.00035)], 8)
    beads.append(([(x + r * math.cos(a), z - 0.0011, y + r * math.sin(a)) for x, y, z in bv2], bf2))
mesh_obj("Pendant_Bead_Rim", *merge(beads), None, gq, mats=[M_GOLD])
bail = torus(0.0021, 0.00055, 32, 8)
mesh_obj("Pendant_Bail", [(x, y, z + 0.0132) for x, y, z in bail[0]], bail[1], None, gq, mats=[M_GOLD])

# ------------------------------------------------------------------ bauble 3: ribbed hoop earrings
g3, c3, h3 = bauble(3, "Earrings", *BALLS[2])


def hoop(name, px, py, rz, rx=0.0):
    gh = empty(name, P(px, py) - g3.location, g3, rot=(math.radians(rx), 0, math.radians(rz)))
    Rm, rt = 0.0138, 0.0036
    rib = lambda th, ph: rt * (1 + 0.13 * math.cos(5 * ph + 26 * th)) * (0.82 + 0.18 * math.sin(min(max(th, 0.3), 2 * math.pi - 0.3) / 2) ** 0.5)
    v, f = torus(Rm, rt, 220, 20, arc=(0.22, 2 * math.pi - 0.22), r_func=rib, closed=False)
    mesh_obj(f"{name}_Hoop", v, f, None, gh, mats=[M_GOLD])
    pv, pf = tube([Vector((Rm * math.sin(-0.22), 0, Rm * math.cos(-0.22))),
                   Vector((Rm * math.sin(0.1), 0, Rm * math.cos(0.1) + 0.0006))], [0.0005, 0.0005], 8)
    mesh_obj(f"{name}_Post", pv, pf, None, gh, mats=[M_GOLD])


hoop("Earring_Left", 739, 902, 52, -6)
hoop("Earring_Right", 806, 898, 38, 5)

# ============================================================================= BRANCH
g_br = empty("Snowy_Branch", (0, 0, 0), root)
M_BARK = material("Branch_Bark", "#3f2615", 0.85)
M_NEED = [material("Fir_Needle_Dark", "#1c3a1f", 0.45), material("Fir_Needle_Mid", "#2d5530", 0.42),
          material("Fir_Needle_Light", "#4c7a45", 0.5)]
M_CONE = material("Pine_Cone", "#3e2112", 0.75)
bpath = catmull([P(x, y, BR_Y) for x, y in BRANCH_PX], 260)
radii = [BR_R * (1 + 0.15 * math.sin(k * 0.37) + 0.08 * math.sin(k * 1.9)) for k in range(len(bpath))]
bv, bf = tube(bpath, radii, 14)
bv = [tuple(Vector(p) + Vector((0, 0, 0.0004 * noise3(p, 1)))) for p in bv]
mesh_obj("Branch_Wood", bv, bf, None, g_br, mats=[M_BARK])

# snow ridge along the top of the branch
sv, sf = [], []
NS = 18
for k, p in enumerate(bpath):
    t = (bpath[min(k + 1, len(bpath) - 1)] - bpath[max(k - 1, 0)]).normalized()
    side = t.cross(Vector((0, 0, 1))).normalized()
    upv = side.cross(t).normalized()
    amt = 0.55 + 0.45 * math.sin(k * 0.21 + 1) * math.sin(k * 0.063) + 0.25 * math.sin(k * 0.9)
    amt = max(0.25, min(1.3, amt * 1.25))
    ctr = p + upv * (BR_R * 0.75 + 0.0022 * amt)
    for j in range(NS):
        ph = 2 * math.pi * j / NS
        rr = (0.0042 + 0.0040 * amt) * (1 + 0.25 * noise3(tuple(ctr * 3 + Vector((ph, 0, 0))), 5))
        off = side * math.cos(ph) * rr * 1.35 + upv * math.sin(ph) * rr * (0.75 if math.sin(ph) > 0 else 0.4)
        sv.append(tuple(ctr + off))
for k in range(len(bpath) - 1):
    for j in range(NS):
        a, b = k * NS + j, k * NS + (j + 1) % NS
        sf.append((a, b, b + NS, a + NS))
sf.append(tuple(range(NS))[::-1])
sf.append(tuple(range((len(bpath) - 1) * NS, len(bpath) * NS)))
mesh_obj("Branch_Snow", sv, sf, None, g_br, mats=[M_SNOW])


def fir_needles(axis, density, length):
    """Flat fir spray: needles in two rows to the sides of the twig plus a few on top."""
    ap = np.array([tuple(p) for p in axis])
    seg = np.linalg.norm(np.diff(ap, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1]
    n = int(L * density)
    t = np.sort(rng.uniform(0.04, 1.0, n))
    k = np.clip(np.searchsorted(cum, t * L) - 1, 0, len(seg) - 1)
    f = ((t * L - cum[k]) / seg[k])[:, None]
    base = ap[k] + (ap[k + 1] - ap[k]) * f
    T = (ap[k + 1] - ap[k]) / seg[k][:, None]
    S = np.cross(T, [[0, 1, 0]]); S /= np.linalg.norm(S, axis=1)[:, None]
    U = np.cross(S, T)
    side = np.where(rng.random(n) < 0.5, -1.0, 1.0)
    tilt = np.radians(rng.normal(0, 22, n)) + np.where(rng.random(n) < 0.2, np.radians(70), 0) * -side
    radial = side[:, None] * (np.cos(tilt)[:, None] * S) + np.sin(np.abs(tilt))[:, None] * U * 0.9 \
        + rng.normal(0, 0.25, (n, 1)) * np.array([[0, -1, 0]])
    radial /= np.linalg.norm(radial, axis=1)[:, None]
    th = np.radians(rng.uniform(48, 66, n))
    d = np.cos(th)[:, None] * T + np.sin(th)[:, None] * radial
    ln = length * rng.uniform(0.8, 1.1, n) * np.minimum(1, 0.55 + (1 - t) * 3)
    tipp = base + d * ln[:, None] - np.array([0, 0, 1]) * (ln * 0.08)[:, None]
    mid = base + d * (ln * 0.5)[:, None]
    ref = np.where(np.abs(d[:, 2:3]) < 0.9, [[0, 0, 1]], [[1, 0, 0]])
    u = np.cross(d, ref); u /= np.linalg.norm(u, axis=1)[:, None]
    w = np.cross(d, u)
    V = np.zeros((n, 7, 3))
    for j in range(3):
        a = 2 * np.pi * j / 3
        off = np.cos(a) * u * 1.6 + np.sin(a) * w        # flattened needle cross-section
        V[:, j] = base + off * 0.00055
        V[:, 3 + j] = mid + off * 0.0005
    V[:, 6] = tipp
    o = (np.arange(n) * 7)[:, None]
    quads = np.array([[0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]])
    tris = np.array([[3, 4, 6], [4, 5, 6], [5, 3, 6]])
    F = [tuple(r) for r in (o[:, None, :] + quads[None]).reshape(-1, 4)]
    F += [tuple(r) for r in (o[:, None, :] + tris[None]).reshape(-1, 3)]
    mi = rng.choice(3, n, p=[0.35, 0.45, 0.2])
    return V.reshape(-1, 3), F, np.concatenate([np.repeat(mi, 3), np.repeat(mi, 3)])


# sprays: start on the branch (photo x), end point px, depth y, needle length
SPRAYS = [
    (170, (85, 170, 0.02), 0.014), (215, (190, 195, 0.03), 0.013), (240, (330, 255, 0.025), 0.014),
    (125, (160, 440, -0.004), 0.015), (60, (15, 380, 0.0), 0.013), (330, (470, 325, 0.02), 0.015),
    (390, (455, 545, 0.0), 0.015), (300, (205, 395, 0.01), 0.012), (590, (705, 575, 0.004), 0.015),
    (610, (660, 428, 0.03), 0.012), (735, (895, 440, 0.025), 0.015), (835, (965, 628, 0.006), 0.014),
    (900, (1010, 515, 0.03), 0.013), (460, (420, 470, 0.026), 0.011), (690, (780, 470, 0.03), 0.011),
    (980, (1040, 640, 0.01), 0.012),
]
for i, (sx, (ex, ey, ey_d), nl) in enumerate(SPRAYS, 1):
    a = P(sx, branch_py(sx), BR_Y)
    b = P(ex, ey, ey_d)
    g = empty(f"Fir_Sprig_{i:02d}", a, g_br)
    L = (b - a).length
    axis = bend_path(a, b, Vector((0, 0, L * 0.05)) + Vector(rng.normal(0, L * 0.03, 3)), 10)
    parts_v, parts_f, parts_m, nv = [], [], [], 0
    wood = [tube([p - a for p in axis], list(np.linspace(0.0016, 0.0007, len(axis))), 6)]
    V, F, Mi = fir_needles(axis, 6000, nl * 1.3)
    parts_v.append(V); parts_f += F; parts_m.append(Mi); nv += len(V)
    T = (b - a).normalized()
    for j in range(max(2, int(L / 0.03))):
        tt = 0.2 + 0.65 * (j + 0.5) / max(2, int(L / 0.03))
        kk = min(int(tt * (len(axis) - 1)), len(axis) - 2)
        side = 1 if j % 2 else -1
        dvec = (Matrix.Rotation(math.radians(side * rng.uniform(35, 50)), 3, Vector((0, 1, 0))) @ T).normalized()
        sl = L * rng.uniform(0.25, 0.42) * (1 - tt * 0.3)
        sax = bend_path(axis[kk], axis[kk] + dvec * sl, Vector((0, 0, sl * 0.05)), 6)
        wood.append(tube([p - a for p in sax], list(np.linspace(0.0009, 0.0005, len(sax))), 5))
        V, F, Mi = fir_needles(sax, 5500, nl * 1.1)
        parts_v.append(V); parts_f += [tuple(x + nv for x in fc) for fc in F]; parts_m.append(Mi); nv += len(V)
    mesh_obj(f"Fir_Sprig_{i:02d}_Twigs", *merge(wood), None, g, mats=[M_BARK])
    mesh_obj(f"Fir_Sprig_{i:02d}_Needles", np.concatenate(parts_v) - np.array(tuple(a)), parts_f, None, g,
             mats=M_NEED, mat_idx=np.concatenate(parts_m))

for i, (px, py, ln, rot) in enumerate([(265, 312, 0.021, (95, 0, 70)), (834, 508, 0.016, (95, 0, 60))], 1):
    v, f = pine_cone(ln, ln * 0.4)
    ob = mesh_obj(f"Pine_Cone_{i:02d}", v, f, None, g_br, mats=[M_CONE], sharp_deg=50)
    ob.location = P(px, py + ln / MPP * 0.35, BR_Y - 0.006)
    ob.rotation_euler = tuple(math.radians(x) for x in rot)
    # snow cap on the cone
    v, f, _, _ = lathe([(0, ln * 1.02)] + [(ln * 0.33 * math.sin(t), ln * (1.0 - 0.28 * (1 - math.cos(t)))) for t in np.linspace(0.2, 1.5, 6)] + [(0, ln * 0.8)], 24)
    v = [(x, y, z + 0.0006 * noise3((x * 9, y * 9, z), i)) for x, y, z in v]
    sc = mesh_obj(f"Pine_Cone_{i:02d}_Snow", v, f, None, ob, mats=[M_SNOW])

# ============================================================================= BACKDROP, CAMERA, LIGHTS
BD_Y = 0.45
s = (D + BD_Y) / D * 1.3
bw, bh = W * s / 2, W * 1.25 * s / 2
gtex = os.path.join(TEX, "backdrop_blue_gradient.png")
gx, gy = np.meshgrid(np.linspace(-1.3, 1.3, 1040), np.linspace(-1.3, 1.3, 1300))
dist = np.sqrt(((gx + 0.05) / 1.0) ** 2 + ((gy - 0.25) / 1.15) ** 2)
mix = np.clip(dist / 1.25, 0, 1) ** 1.2
c_in, c_out = np.array([16, 62, 190]), np.array([1, 6, 40])
img = (c_in[None, None] * (1 - mix[..., None]) + c_out[None, None] * mix[..., None]).astype(np.uint8)
Image.fromarray(img).save(gtex)
mesh_obj("Backdrop", [(-bw, 0, -bh), (bw, 0, -bh), (bw, 0, bh), (-bw, 0, bh)], [(0, 1, 2, 3)],
         [(0, 0), (1, 0), (1, 1), (0, 1)], root, (0, BD_Y, 0), smooth=False,
         mats=[material("Backdrop_Blue_Gradient", "#0b2a8a", 1.0, tex=gtex)])

cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 18 * D / (W / 2)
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
    ld.shape = 'DISK'
    ld.size, ld.energy, ld.color = size, power, color
    ob = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(ob)
    ob.parent = root
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = False


area_light("Light_Key", (-0.6, -0.8, 0.6), (0, 0, 0), 0.5, 40, (1.0, 0.96, 0.9))
area_light("Light_Strip_Left", (-0.5, -0.3, 0.0), (0, 0, 0), 0.25, 30)
area_light("Light_Strip_Right", (0.6, -0.4, 0.1), (0, 0, 0), 0.25, 25, (0.85, 0.9, 1.0))
area_light("Light_Back_Glow", (0, 0.30, -0.1), (0, BD_Y, 0), 0.4, 6, (0.4, 0.6, 1.0))
scn.world = bpy.data.worlds.new("World")
scn.world.use_nodes = True
scn.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.004, 0.008, 0.03, 1)

# ============================================================================= EXPORT
bpy.context.view_layer.update()
print(f"objects: {len(scn.objects)}  polygons: {sum(len(o.data.polygons) for o in scn.objects if o.type == 'MESH')}")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "jewel_baubles.blend"), relative_remap=True)


def export_fbx(path, objects=None):
    """Cinema-4D-safe FBX: textures as separate files (not embedded), no lights, plain vertex normals."""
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
export_fbx(os.path.join(HERE, "jewel_baubles.fbx"))
split = os.path.join(HERE, "split")
os.makedirs(split, exist_ok=True)
export_fbx(os.path.join(split, "bauble_1_rings.fbx"), [obj["Bauble_1_Rings"]])
export_fbx(os.path.join(split, "bauble_2_necklace.fbx"), [obj["Bauble_2_Necklace"]])
export_fbx(os.path.join(split, "bauble_3_earrings.fbx"), [obj["Bauble_3_Earrings"]])
export_fbx(os.path.join(split, "snowy_branch.fbx"), [obj["Snowy_Branch"]])
export_fbx(os.path.join(split, "camera_backdrop.fbx"), [obj["Camera_Photo_Match"], obj["Backdrop"]])
bpy.ops.wm.alembic_export(filepath=os.path.join(HERE, "jewel_baubles.abc"), selected=False, uvs=True,
                          normals=True, face_sets=True, global_scale=100.0, start=1, end=1)
bpy.ops.wm.usd_export(filepath=os.path.join(HERE, "jewel_baubles.usdc"), export_materials=True,
                      export_textures_mode='KEEP', relative_paths=True)
bpy.ops.wm.obj_export(filepath=os.path.join(HERE, "jewel_baubles.obj"), export_materials=True,
                      path_mode='RELATIVE', forward_axis='NEGATIVE_Z', up_axis='Y')

if "--preview" in sys.argv:
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = int(os.environ.get("SAMPLES", 64))
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 16
    scn.cycles.transmission_bounces = 16
    scn.cycles.glossy_bounces = 8
    scn.view_settings.view_transform = 'Standard'
    # preview only: the backdrop glows on its own so the lights don't wash it out (not in the exports)
    bm = obj["Backdrop"].active_material.node_tree
    bsdf = bm.nodes["Principled BSDF"]
    bm.links.new(bm.nodes["Image Texture"].outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.55
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    for l in bpy.data.lights:
        l.energy *= 0.8
    scn.render.filepath = os.path.join(HERE, "preview.png")
    bpy.ops.render.render(write_still=True)
print("done")
