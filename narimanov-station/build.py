"""Nariman Narimanov metro station (Baku), modelled from one reference photo.

Units are metres. +Y runs down the platform, Z is up, platform floor at Z=0.

    pip install bpy pillow numpy
    python build.py [--render]
"""
import math, sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(ROOT))
import textures
textures.make()

PI, TAU = math.pi, math.tau
FIRST, BAY, ROWS = 3.8, 4.35, 14          # first column pair, spacing, pairs
COL_X = 1.66                              # column centre lines
EDGE = 3.5                                # platform half width
WALL = 7.0                                # track walls
TRACK_Z = -1.15
CEIL = 4.15
START, END = -5.0, FIRST + BAY * ROWS + 1.5

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- materials
def lin(c):
    return tuple((v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c) + (1,)

def mat(name, rgb=(200, 200, 200), rough=.5, metal=0.0, tex=None, emit=0.0, spec=.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(rgb)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = lin(rgb)
        b.inputs["Emission Strength"].default_value = emit
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(ROOT / "textures" / f"{tex}.png"))
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m

green = mat("Column_Green", (166, 168, 118), .3, .45)
groove = mat("Column_Groove", (104, 110, 74), .4, .5)
bronze = mat("Capital_Bronze", (152, 134, 92), .34, .65)
crown = mat("Capital_Crown", (112, 98, 72), .4, .6)
steel = mat("Steel", (190, 190, 192), .28, 1.0)
plinth = mat("Plinth_White", (214, 214, 212), .4)
ceil_m = mat("Ceiling_White", (244, 246, 250), .6, emit=.12)
vault_m = mat("Vault_White", (248, 248, 246), .65, emit=.42)
rib_m = mat("Vault_Rib", (244, 244, 242), .5, emit=.18)
lamp = mat("Downlight", (255, 250, 240), .4, emit=9.0)
screen = mat("Screen_White", (236, 240, 252), .3, emit=.75)
slat = mat("Fascia_Brown", (108, 90, 66), .4, .4)
dark = mat("Dark_Void", (20, 18, 18), .7)
gold = mat("Cornice_Gold", (196, 152, 50), .33, .6)
granite = mat("Floor_Granite", rough=.18, tex="floor_granite")
edge_m = mat("Floor_Edge", rough=.25, tex="floor_edge")
line_m = mat("Floor_Line", (232, 232, 232), .25)
marble = mat("Wall_Marble", rough=.3, tex="wall_marble")
black = mat("Black_Granite", rough=.14, tex="black_granite")
bed = mat("Track_Bed", rough=.9, tex="track_bed")
rail_m = mat("Rail_Steel", (130, 112, 96), .35, .9)
wood = mat("Sleeper", (66, 50, 38), .8)
unit_m = mat("Kiosk_Grey", (206, 208, 212), .35, .3)
red = mat("Sign_Red", (168, 44, 40), .45)
brass = mat("Sign_Brass", (150, 112, 52), .3, .8)
ink = mat("Sign_Ink", (30, 34, 48), .5)

# ---------------------------------------------------------------- mesh builder
class Mesh:
    """Collects quads/triangles for one object (no n-gons)."""
    def __init__(self):
        self.v, self.f, self.uv, self.m, self.smooth, self.mats = [], [], [], [], [], []

    def slot(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def face(self, pts, m, facing=None, uv=None, smooth=False, tile=2.0):
        pts = [Vector(p) for p in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.length < 1e-9:
            n = (pts[2] - pts[0]).cross(pts[-1] - pts[0])
        if uv is None:
            a = [abs(c) for c in n]
            i, j = (0, 1) if a[2] >= max(a[:2]) else ((1, 2) if a[0] >= a[1] else (0, 2))
            uv = [(p[i] / tile, p[j] / tile) for p in pts]
        if facing is not None and n.dot(Vector(facing)) < 0:
            pts, uv = pts[::-1], uv[::-1]
        k = len(self.v)
        self.v += pts
        self.f.append(list(range(k, k + len(pts))))
        self.uv.append(uv)
        self.m.append(self.slot(m))
        self.smooth.append(smooth)

    def grid(self, fn, nu, nv, m, facing, smooth=True, wrap=False, tile=2.0):
        """Surface fn(u,v), u,v in 0..1, with shared vertices. facing(point)->direction."""
        cols = nu if wrap else nu + 1
        base = len(self.v)
        P = [[Vector(fn(i / nu, j / nv)) for i in range(cols)] for j in range(nv + 1)]
        for row in P:
            self.v += row
        a, b = P[0][0], P[nv][0]
        flip = None
        slot = self.slot(m)
        for j in range(nv):
            for i in range(nu):
                i2 = (i + 1) % cols
                q = [P[j][i], P[j][i2], P[j + 1][i2], P[j + 1][i]]
                if flip is None:
                    n = (q[2] - q[0]).cross(q[3] - q[1])
                    if n.length > 1e-7:
                        flip = n.dot(Vector(facing(sum(q, Vector()) / 4))) < 0
                ix = [base + j * cols + i, base + j * cols + i2, base + (j + 1) * cols + i2, base + (j + 1) * cols + i]
                uv = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
                if flip:
                    ix, uv = ix[::-1], uv[::-1]
                self.f.append(ix)
                self.uv.append(uv)
                self.m.append(slot)
                self.smooth.append(smooth)

    def box(self, x0, x1, y0, y1, z0, z1, m, tile=2.0):
        c = [[(x, y, z) for x in (x0, x1)] for z in (z0, z1) for y in (y0, y1)]
        p = lambda i, j, k: (x0 if i == 0 else x1, y0 if j == 0 else y1, z0 if k == 0 else z1)
        for axis in range(3):
            for side in (0, 1):
                o = [a for a in range(3) if a != axis]
                q = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    ix = [0, 0, 0]
                    ix[axis], ix[o[0]], ix[o[1]] = side, a, b
                    q.append(p(*ix))
                facing = [0, 0, 0]
                facing[axis] = 1 if side else -1
                self.face(q, m, facing, tile=tile)

    def lathe(self, cx, cy, profile, n, m, radius=None, smooth=True):
        """Surface of revolution from [(r,z),...]; radius(r,z,angle) may ripple it."""
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            def fn(u, v, r0=r0, z0=z0, r1=r1, z1=z1):
                t = u * TAU
                z = z0 + (z1 - z0) * v
                r = r0 + (r1 - r0) * v
                if radius:
                    r = radius(r, z, t)
                return (cx + r * math.cos(t), cy + r * math.sin(t), z)
            outward = (z1 - z0, -(r1 - r0))
            self.grid(fn, n, 1, m, lambda p, o=outward: ((p.x - cx) * o[0] / (math.hypot(p.x - cx, p.y - cy) or 1),
                                                         (p.y - cy) * o[0] / (math.hypot(p.x - cx, p.y - cy) or 1), o[1]),
                      smooth=smooth, wrap=True)

    def tube(self, pts, r, m, n=8):
        pts = [Vector(p) for p in pts]
        rings = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = d.orthogonal().normalized() if not rings else (rings[-1][1] - d * rings[-1][1].dot(d)).normalized()
            rings.append((p, a, d.cross(a)))
        def fn(u, v):
            p, a, b = rings[round(v * (len(pts) - 1))]
            return p + (a * math.cos(u * TAU) + b * math.sin(u * TAU)) * r
        def facing(q):
            c = min(pts, key=lambda p: (p - q).length)
            return q - c
        self.grid(fn, n, len(pts) - 1, m, facing, wrap=True)

    def data(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        layer = me.uv_layers.new(name="UVMap")
        for poly, uv, mi, sm in zip(me.polygons, self.uv, self.m, self.smooth):
            poly.material_index, poly.use_smooth = mi, sm
            for li, c in zip(poly.loop_indices, uv):
                layer.data[li].uv = c
        if any(self.smooth):
            me.set_sharp_from_angle(angle=math.radians(34))
        return me

groups = {}
def group(name):
    if name not in groups:
        e = bpy.data.objects.new(name, None)
        scene.collection.objects.link(e)
        groups[name] = e
    return groups[name]

def put(name, grp, data, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    ob.parent, ob.location = group(grp), loc
    return ob

def obj(name, grp, mesh):
    return put(name, grp, mesh.data(name))

rows = [FIRST + BAY * k for k in range(ROWS)]

# ---------------------------------------------------------------- columns
def column():
    c = Mesh()
    FLUTES = 24
    def ripple(depth):
        # narrow grooves between broad rounded ribs
        return lambda r, z, t: r * (1 - depth + depth * min(1.0, abs(math.sin(t * FLUTES / 2)) * 2.2) ** .5)
    # plinth and steel foot
    c.lathe(0, 0, [(.40, 0), (.40, .025), (.33, .045), (.0, .045)], 8, plinth, smooth=False)
    c.lathe(0, 0, [(.27, .045), (.27, .19), (.245, .2)], 48, steel)
    c.lathe(0, 0, [(.242, .2), (.228, 1.74)], FLUTES * 6, green, ripple(.085))
    c.lathe(0, 0, [(.236, 1.74), (.236, 1.775)], 64, groove)
    c.lathe(0, 0, [(.228, 1.775), (.215, 3.02)], FLUTES * 6, green, ripple(.085))
    c.lathe(0, 0, [(.222, 3.02), (.226, 3.06), (.218, 3.09)], 64, bronze)
    flare = [(.215 + .30 * (i / 9) ** 2.1, 3.09 + .53 * i / 9) for i in range(10)]
    c.lathe(0, 0, flare, FLUTES * 6, bronze, ripple(.11))

    def petal(angle, r0, r1, z0, z1, half, m, belly):
        """One rounded, cupped tongue of the lotus capital."""
        def fn(u, v):
            s = u * 2 - 1
            tip = r1 - (r1 - r0) * .24 * (1 - math.sqrt(max(0, 1 - s * s)))
            r = r0 + (tip - r0) * v
            a = angle + s * half * (.55 + .45 * min(1, v * 1.6))
            z = z0 + (z1 - z0) * v ** 1.5 - belly * math.sqrt(max(0, 1 - s * s)) * (.3 + .7 * v)
            return (r * math.cos(a), r * math.sin(a), z)
        c.grid(fn, 6, 6, m, lambda p: (0, 0, -1))
        rim = [fn(i / 10, 1) for i in range(11)]
        c.tube(rim, .014, m, 5)

    for k in range(FLUTES):
        petal(TAU * k / FLUTES, .38, .65, 3.52, 3.80, PI / FLUTES * .98, bronze, .055)
    for k in range(FLUTES):
        petal(TAU * (k + .5) / FLUTES, .52, .87, 3.76, 4.04, PI / FLUTES * .98, crown, .06)
    c.lathe(0, 0, [(.41, 3.59), (.52, 3.78), (.68, 3.93), (.77, 4.05), (.81, 4.09), (.80, CEIL + .01)], 64, crown)
    return c.data("Column")

shared = column()
for k, y in enumerate(rows):
    for side, x in (("L", -COL_X), ("R", COL_X)):
        put(f"Column_{side}{k+1:02d}", "Columns", shared, (x, y, 0))

# ---------------------------------------------------------------- platform floor
floor = Mesh()
def plane(msh, x0, x1, y0, y1, z, m, up=1, tile=2.0, step=None):
    ys = [y0]
    while step and ys[-1] + step < y1:
        ys.append(ys[-1] + step)
    ys.append(y1)
    for a, b in zip(ys, ys[1:]):
        msh.face([(x0, a, z), (x1, a, z), (x1, b, z), (x0, b, z)], m, (0, 0, up), tile=tile)

plane(floor, -2.75, 2.75, START, END, 0, granite, tile=2.4)
for s in (-1, 1):
    plane(floor, s * 2.75, s * EDGE, START, END, 0, edge_m, tile=2.0)
    floor.box(min(s * 2.75, s * 2.82), max(s * 2.75, s * 2.82), START, END, -.01, .002, line_m)
    floor.box(min(s * EDGE, s * (EDGE + .06)), max(s * EDGE, s * (EDGE + .06)), START, END, -.09, .004, edge_m)
    floor.face([(s * EDGE, START, -.08), (s * EDGE, END, -.08), (s * EDGE, END, TRACK_Z), (s * EDGE, START, TRACK_Z)],
               dark, (s, 0, 0))
obj("Platform", "Floor", floor)

lines = Mesh()
def stripe(x0, y0, x1, y1, z, w=.085):
    d = Vector((x1 - x0, y1 - y0, 0)).normalized()
    n = Vector((-d.y, d.x, 0)) * w / 2
    a, b = Vector((x0, y0, z)), Vector((x1, y1, z))
    lines.face([a + n, b + n, b - n, a - n], line_m, (0, 0, 1))
reach = BAY / 2
for k, y in enumerate([FIRST - BAY] + rows):
    stripe(-reach, y - reach, reach, y + reach, .0025)
    stripe(-reach, y + reach, reach, y - reach, .003)
obj("Floor_Lines", "Floor", lines)

# ---------------------------------------------------------------- central ceiling
ceiling = Mesh()
for s in (-1, 1):
    plane(ceiling, 0, s * 3.22, START, END, CEIL, ceil_m, up=-1, step=BAY)
obj("Ceiling_Flat", "Ceiling", ceiling)

rings, discs = Mesh(), Mesh()
y = FIRST - 1.7
while y < END - 1:
    for x in (-2.75, -.46, .46, 2.75):
        rings.lathe(x, y, [(.082, CEIL), (.105, CEIL - .014), (.125, CEIL)], 20, steel)
        discs.lathe(x, y, [(0, CEIL - .006), (.083, CEIL - .006)], 20, lamp, smooth=False)
    y += .97
obj("Downlight_Rims", "Ceiling", rings)
obj("Downlight_Lenses", "Ceiling", discs)

fascia = Mesh()
for s in (-1, 1):
    a, b = sorted((s * 3.2, s * 3.62))
    fascia.box(a, b, START, END, CEIL + .02, CEIL + .09, dark)
    for i in range(5):
        x = s * (3.235 + i * .085)
        fascia.box(x - .026, x + .026, START, END, CEIL - .055 + i * .004, CEIL + .03, slat)
    fascia.box(min(s * 3.62, s * 3.69), max(s * 3.62, s * 3.69), START, END, CEIL - .09, CEIL + .1, dark)
obj("Ceiling_Fascia", "Ceiling", fascia)

# ---------------------------------------------------------------- side vaults
SPRING = 2.98
bays = []
y = FIRST - BAY * 2.5
while y < END:
    bays.append((max(y, START), min(y + BAY, END), y))
    y += BAY

def vault_point(s, t, u, y0):
    """t: 0 wall .. 1 centre; u: -1..1 along the bay."""
    arch = math.sqrt(max(0.0, 1 - u * u))
    x = s * (WALL - (WALL - 3.62) * t)
    z = SPRING + 1.55 * math.sin(t * PI / 2) + .62 * (1 - .55 * t) * arch
    return Vector((x, y0 + BAY * (u + 1) / 2, z))

shell, ribs, tymp = Mesh(), Mesh(), Mesh()
for s, side in ((-1, "L"), (1, "R")):
    for ya, yb, y0 in bays:
        ua, ub = (max(-1.0, min(1.0, 2 * (v - y0) / BAY - 1)) for v in (ya, yb))
        if ub - ua < .05:
            continue
        def uu(v, ua=ua, ub=ub):
            # denser samples near the springings, where the arch turns fastest
            a = math.asin(ua) + (math.asin(ub) - math.asin(ua)) * v
            return math.sin(a)
        shell.grid(lambda a, v: vault_point(s, a, uu(v), y0), 16, 20, vault_m, lambda p: (-s, 0, -1))
        # end wall of each arch, above the cornice
        for i in range(20):
            p, q = vault_point(s, 0, uu(i / 20), y0), vault_point(s, 0, uu((i + 1) / 20), y0)
            if max(p.z, q.z) - SPRING > .01:
                pts = [(p.x, p.y, SPRING), (q.x, q.y, SPRING), q, p]
                tymp.face(pts, vault_m, (-s, 0, 0))
    for _, _, y0 in bays:
        if START < y0 < END:
            path = [vault_point(s, i / 18, -1, y0) + Vector((0, 0, -.015)) for i in range(19)]
            ribs.tube(path, .075, rib_m, 10)
    for ya, yb, y0 in bays:
        path = [vault_point(s, 0, math.sin(-PI / 2 + PI * i / 24), y0) + Vector((-s * .03, 0, 0)) for i in range(25)]
        path = [p for p in path if START <= p.y <= END]
        if len(path) > 2:
            ribs.tube(path, .05, rib_m, 8)
obj("Vault_Shell", "Vaults", shell)
obj("Vault_Arch_Walls", "Vaults", tymp)
obj("Vault_Ribs", "Vaults", ribs)

# ---------------------------------------------------------------- track walls
walls, cornice, track = Mesh(), Mesh(), Mesh()
def wall_face(msh, s, x, z0, z1, m, tile):
    msh.face([(s * x, START, z0), (s * x, END, z0), (s * x, END, z1), (s * x, START, z1)], m, (-s, 0, 0), tile=tile)

for s in (-1, 1):
    wall_face(walls, s, WALL, -.28, 2.82, marble, 2.1)
    wall_face(walls, s, WALL - .04, TRACK_Z, -.28, black, 1.8)
    walls.box(*sorted((s * WALL, s * (WALL - .06))), START, END, -.3, -.25, steel)
    walls.box(*sorted((s * WALL, s * (WALL - .05))), START, END, 2.55, 2.59, marble)
    cornice.box(*sorted((s * WALL, s * (WALL - .09))), START, END, 2.80, 3.0, gold)
    cornice.box(*sorted((s * WALL, s * (WALL - .15))), START, END, 2.95, 3.01, gold)
    y = START
    while y < 45:
        cornice.box(*sorted((s * (WALL - .09), s * (WALL - .13))), y, y + .09, 2.82, 2.93, gold)
        y += .19
    # tracks
    plane(track, s * EDGE, s * WALL, START, END, TRACK_Z, bed, tile=1.5)
    mid = s * (EDGE + WALL) / 2
    y = START + .2
    while y < END - .3:
        track.box(mid - 1.3, mid + 1.3, y, y + .24, TRACK_Z, TRACK_Z + .09, wood)
        y += .62
    for x in (mid - .76, mid + .76):
        track.box(x - .07, x + .07, START, END, TRACK_Z + .09, TRACK_Z + .11, rail_m)
        track.box(x - .018, x + .018, START, END, TRACK_Z + .11, TRACK_Z + .2, rail_m)
        track.box(x - .038, x + .038, START, END, TRACK_Z + .2, TRACK_Z + .24, rail_m)
obj("Track_Walls", "Walls", walls)
obj("Gold_Cornice", "Walls", cornice)
obj("Tracks", "Tracks", track)

# ---------------------------------------------------------------- posters and station name
ADS = ["ad_market", "ad_bakery", "ad_city", "ad_space", "ad_shoes"]
ad_mats = {a: mat(a.title(), rough=.35, tex=a, emit=0) for a in ADS}
FONT = bpy.data.fonts.load(str(ROOT / "fonts/LiberationSans-Bold.ttf"))

def text(name, grp, s, centre, height, m, right, up=(0, 0, 1), width=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.font, cu.align_x, cu.align_y, cu.resolution_u = s, FONT, "CENTER", "CENTER", 3
    tmp = bpy.data.objects.new("tmp", cu)
    scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    xs, ys = [v.co.x for v in me.vertices], [v.co.y for v in me.vertices]
    k = height / (max(ys) - min(ys))
    if width:
        k = min(k, width / (max(xs) - min(xs)))
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    R, U, C = Vector(right), Vector(up), Vector(centre)
    t = Mesh()
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        t.face([C + R * ((me.vertices[i].co.x - mx) * k) + U * ((me.vertices[i].co.y - my) * k)
                for i in tri.vertices], m, R.cross(U))
    bpy.data.meshes.remove(me)
    return obj(name, grp, t)

frames = Mesh()
def poster(name, s, y0, y1, ad):
    p = Mesh()
    x = s * (WALL - .045)
    z0, z1 = .48, 1.95
    near_first = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    # u runs left-to-right for a viewer standing on the platform
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)] if s < 0 else [(1, 0), (0, 0), (0, 1), (1, 1)]
    p.face(near_first, ad_mats[ad], (-s, 0, 0), uv=uv)
    obj(name, "Posters", p)
    xa, xb = sorted((s * WALL, s * (WALL - .07)))
    for a, b, c, d in ((y0 - .05, y1 + .05, z0 - .05, z0), (y0 - .05, y1 + .05, z1, z1 + .05),
                       (y0 - .05, y0, z0, z1), (y1, y1 + .05, z0, z1)):
        frames.box(xa, xb, a, b, c, d, steel)

# positions follow the photo: name lettering sits around 17 m down each wall
left = [(2.2, "ad_shoes"), (4.95, "ad_market"), (8.2, "ad_bakery"), (11.7, "ad_city"), (15.0, "ad_space")]
right = [(2.0, "ad_city"), (5.1, "ad_space"), (7.9, "ad_shoes"), (11.6, "ad_bakery"), (23.5, "ad_market")]
for s, side, lst in ((-1, "L", left), (1, "R", right)):
    y = 27.0
    i = 0
    while y < END - 4:
        lst = lst + [(y, ADS[(i + (s > 0) * 2) % 5])]
        y += 4.35
        i += 1
    for i, (y0, ad) in enumerate(lst):
        poster(f"Poster_{side}{i+1:02d}", s, y0, y0 + 2.75, ad)
    for i, (y0, ln) in enumerate([(18.6, 3.4), (44.0, 3.4)]):
        text(f"Station_Name_{side}{i+1}", "Signs", "NƏRİMAN NƏRİMANOV", (s * (WALL - .06), y0 + 1.7, 1.55),
             .26, brass, (0, -s, 0), width=ln)
        for j in range(9):
            a = y0 + .2 + j * .34
            frames.box(*sorted((s * WALL, s * (WALL - .06))), a, a + .2, 1.12, 1.24, red)
            frames.box(*sorted((s * WALL, s * (WALL - .06))), a + .04, a + .16, 1.84, 2.06, brass)
obj("Poster_Frames", "Posters", frames)

# ---------------------------------------------------------------- platform furniture and hanging signs
def unit(name, x, y):
    u = Mesh()
    u.box(x - .2, x + .2, y - .14, y + .14, 0, .05, steel)
    u.box(x - .07, x + .07, y - .07, y + .07, .05, .36, steel)
    u.box(x - .24, x + .24, y - .2, y + .2, .36, .46, dark)
    def shell_fn(a, b):
        t = a * TAU
        sq = lambda c: math.copysign(abs(c) ** .35, c)
        return (x + .27 * sq(math.cos(t)), y + .22 * sq(math.sin(t)), .46 + .56 * b)
    u.grid(shell_fn, 32, 1, unit_m, lambda p: (p.x - x, p.y - y, 0), wrap=True)
    u.box(x - .25, x + .25, y - .2, y + .2, 1.0, 1.035, steel)
    u.box(x - .16, x + .16, y - .226, y - .218, .82, .9, dark)
    obj(name, "Furniture", u)

for i, (x, k) in enumerate([(-COL_X, 1), (COL_X, 2), (-COL_X, 4), (COL_X, 6), (-COL_X, 8)]):
    unit(f"Platform_Unit_{i+1}", x, rows[k] - .55)

def board(name, y, zc, w, h, lines_):
    b = Mesh()
    b.box(-w / 2 - .06, w / 2 + .06, y, y + .16, zc - h / 2 - .06, zc + h / 2 + .06, steel)
    b.box(-w / 2, w / 2, y - .006, y, zc - h / 2, zc + h / 2, screen)
    b.box(-w / 2, w / 2, y - .008, y - .006, zc - h / 2, zc - h / 2 + h * .14, red)
    for x in (-w * .36, w * .36):
        b.tube([(x, y + .08, zc + h / 2), (x, y + .08, CEIL)], .025, steel)
    obj(name, "Signs", b)
    for i, (s, size, dz) in enumerate(lines_):
        text(f"{name}_Text{i+1}", "Signs", s, (0, y - .012, zc + dz), size, ink, (1, 0, 0), width=w * .9)

board("Board_Main", 17.2, 3.15, 1.85, 1.0, [("NƏRİMAN", .26, .24), ("NƏRİMANOV", .26, -.1)])
board("Board_Far", 40.0, 3.2, 1.3, .6, [("Çıxış", .22, .04)])

# far end of the hall
end = Mesh()
def endwall(x0, x1, z0, z1, m):
    end.face([(x0, END, z0), (x1, END, z0), (x1, END, z1), (x0, END, z1)], m, (0, -1, 0), tile=2.1)
endwall(-WALL, -1.0, TRACK_Z, 5.3, marble)
endwall(1.0, WALL, TRACK_Z, 5.3, marble)
endwall(-1.0, 1.0, 2.7, 5.3, marble)
endwall(-1.0, 1.0, TRACK_Z, 0, black)
for x in (-1.0, 1.0):
    end.face([(x, END, 0), (x, END + 2, 0), (x, END + 2, 2.7), (x, END, 2.7)], dark, (-x, 0, 0))
end.face([(-1, END + 2, 0), (1, END + 2, 0), (1, END + 2, 2.7), (-1, END + 2, 2.7)], dark, (0, -1, 0))
plane(end, -1, 1, END, END + 2, 0, granite)
plane(end, -1, 1, END, END + 2, 2.7, ceil_m, up=-1)
end.box(-1.12, -1.0, END - .06, END, 0, 2.82, gold)
end.box(1.0, 1.12, END - .06, END, 0, 2.82, gold)
end.box(-1.12, 1.12, END - .06, END, 2.7, 2.82, gold)
end.box(-.25, .25, END - .9, END - .7, 0, 1.3, unit_m)
obj("End_Wall", "Walls", end)

# ---------------------------------------------------------------- camera and lights
W_PX, H_PX, F_PX, VPX, VPY = 1410, 885, 650, 718, 515
cam = bpy.data.cameras.new("Camera")
cam.sensor_width, cam.lens = 36, 36 * F_PX / W_PX
cam.shift_x, cam.shift_y = (W_PX / 2 - VPX) / W_PX, (VPY - H_PX / 2) / W_PX
co = bpy.data.objects.new("Camera", cam)
scene.collection.objects.link(co)
co.location, co.rotation_euler = (-.12, 0, 1.6), (PI / 2, 0, 0)
scene.camera = co

def area(name, loc, target, energy, sx, sy, rgb=(255, 252, 246)):
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.shape, l.size, l.size_y, l.color = energy, "RECTANGLE", sx, sy, lin(rgb)[:3]
    o = put(name, "Lights", l, loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False

for i, y in enumerate((3, 16, 31, 48)):
    area(f"Light_Ceiling_{i+1}", (0, y, CEIL - .12), (0, y, 0), 130, 3.0, 10)
    for s, side in ((-1, "L"), (1, "R")):
        area(f"Light_Vault_{side}{i+1}", (s * 4.3, y, 1.9), (s * 7, y, 3.4), 85, .5, 11)
area("Light_Front", (0, -4, 2.8), (0, 6, 1), 90, 4, 2)

w = bpy.data.worlds.new("World")
scene.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (.75, .77, .8, 1)
bg.inputs["Strength"].default_value = .7

scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = .38
scene.render.resolution_x, scene.render.resolution_y = W_PX, H_PX
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = True

OUT = ROOT / "export"
OUT.mkdir(exist_ok=True)
meshes = [o for o in scene.objects if o.type == "MESH"]
print(f"OBJECTS {len(meshes)} TRIS {sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)}")

if "--render" in sys.argv:
    scene.render.filepath = str(ROOT / "preview.png")
    bpy.ops.render.render(write_still=True)

if "--no-export" not in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "narimanov.blend"), relative_remap=True)
    bpy.ops.export_scene.fbx(filepath=str(OUT / "narimanov.fbx"), path_mode="COPY", embed_textures=True,
                             apply_scale_options="FBX_SCALE_ALL", object_types={"EMPTY", "MESH", "CAMERA", "LIGHT"},
                             mesh_smooth_type="FACE", bake_anim=False)
    obj_dir = OUT / "obj"
    obj_dir.mkdir(exist_ok=True)
    for img in bpy.data.images:
        if img.source == "FILE":
            p = obj_dir / Path(img.filepath).name
            p.write_bytes(Path(bpy.path.abspath(img.filepath)).read_bytes())
            img.filepath = str(p)
    bpy.ops.wm.obj_export(filepath=str(obj_dir / "narimanov.obj"), global_scale=100,
                          export_materials=True, path_mode="STRIP")
