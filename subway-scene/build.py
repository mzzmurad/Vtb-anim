"""Builds the subway-car scene in Blender and exports it for Cinema 4D.

Everything is laid out in the pixel coordinates of the 800x450 reference
frame plus a depth in metres in front of the back wall, so that the scene
camera reproduces the original framing.

    pip install bpy pillow numpy
    python build.py [--render]
"""
import math, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import textures
textures.make()

S = 0.0045        # metres per reference pixel on the back wall
D = 5.0           # camera distance from the back wall
FLOOR = 525       # floor line, in reference pixels (below the 450 px frame)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def P(px, py, d=0.0):
    """World point that projects to reference pixel (px,py) at depth d."""
    f = S * (D - d) / D
    return Vector(((px - 400) * f, -d, (225 - py) * f))

# ---------------------------------------------------------------- materials
def lin(c):
    return tuple(((v / 255) / 12.92 if v / 255 <= .04045 else (((v / 255) + .055) / 1.055) ** 2.4) for v in c) + (1,)

MATS = {}
def mat(name, rgb=(128, 128, 128), rough=.5, metal=0.0, tex=None, emit=0.0, coat=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(rgb)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if name == "Window_Glass":
        b.inputs["Specular IOR Level"].default_value = .2
    if emit:
        b.inputs["Emission Color"].default_value = lin(rgb)
        b.inputs["Emission Strength"].default_value = emit
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(ROOT / "textures" / f"{tex}.png"))
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    MATS[name] = m
    return m

ochre = mat("Wall_Ochre", rough=.55, tex="wall_ochre")
lower = mat("Wall_Lower", rough=.55, tex="wall_lower")
beige = mat("Band_Beige", rough=.4, tex="band_beige")
steel = mat("Door_Steel", rough=.42, metal=.75, tex="door_steel")
chrome = mat("Chrome", (205, 200, 192), .2, 1.0)
alu = mat("Brushed_Aluminium", (150, 144, 134), .38, 1.0)
dark_alu = mat("Dark_Aluminium", (96, 90, 82), .45, .9)
rubber = mat("Rubber_Black", (26, 22, 20), .6)
glass = mat("Window_Glass", (27, 22, 20), .3)
reflect = mat("Glass_Reflection", (62, 56, 52), .25)
red = mat("Seat_Red", rough=.42, tex="seat_red")
leather = mat("Stool_Leather", (38, 34, 32), .4)
case = mat("Case_Black", (40, 36, 34), .55)
wood = mat("Drumstick_Wood", (148, 102, 62), .45)
white = mat("Print_White", (225, 222, 214), .6)
tan = mat("Sticker_Tan", (196, 146, 96), .55)
crimson = mat("Sticker_Crimson", (138, 30, 34), .5)
plum = mat("Sticker_Plum", (126, 74, 128), .5)
ink = mat("Graffiti_Ink", (92, 54, 34), .7)
light = mat("Ceiling_Light", (255, 246, 228), .5, emit=2.2)

# ---------------------------------------------------------------- helpers
groups = {}
def group(name):
    if name not in groups:
        e = bpy.data.objects.new(name, None)
        scene.collection.objects.link(e)
        groups[name] = e
    return groups[name]

def link(ob, grp):
    scene.collection.objects.link(ob)
    ob.parent = group(grp)
    return ob

def planar_uv(me, rect=None):
    """Front-projected UVs: fitted to rect=(x0,z0,x1,z1), else 1 tile per 2 m."""
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if rect:
                x0, z0, x1, z1 = rect
                uv.data[li].uv = ((v.x - x0) / (x1 - x0), (v.z - z0) / (z1 - z0))
            else:
                side = abs(poly.normal.x) > .7
                top = abs(poly.normal.z) > .7
                uv.data[li].uv = ((v.y if side else v.x) / 2.0 + .5, (v.y if top else v.z) / 2.0 + .5)

def finish(ob, bevel=0.0, smooth=True):
    if bevel:
        m = ob.modifiers.new("Bevel", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 3, "ANGLE", math.radians(40)
        m.harden_normals = False
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
        ob.data.set_sharp_from_angle(angle=math.radians(38))
    return ob

def prism(name, grp, outline, d, thick, m, holes=(), bevel=0.0, fit_uv=False):
    """Extrude a 2D pixel outline: front face at depth d, going back by thick."""
    loops = [list(outline)] + [list(h) for h in holes]
    flat = [p for lp in loops for p in lp]
    tris = tessellate_polygon([[Vector((x, -y, 0)) for x, y in lp] for lp in loops])
    bm = bmesh.new()
    front = [bm.verts.new(P(x, y, d)) for x, y in flat]
    back = [bm.verts.new(Vector((v.co.x, v.co.y + thick, v.co.z))) for v in front]
    for t in tris:
        bm.faces.new([front[i] for i in t])
        bm.faces.new([back[i] for i in reversed(t)])
    o = 0
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a, b = o + i, o + (i + 1) % n
            bm.faces.new([front[a], front[b], back[b], back[a]])
        o += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.dissolve_limit(bm, angle_limit=.002, verts=bm.verts, edges=bm.edges)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    rect = None
    if fit_uv:
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        a, b = P(min(xs), max(ys), d), P(max(xs), min(ys), d)
        rect = (a.x, a.z, b.x, b.z)
    planar_uv(me, rect)
    return finish(link(bpy.data.objects.new(name, me), grp), bevel)

def rr(x0, y0, x1, y1, r=0, n=8):
    """Rounded rectangle outline; r is one radius or (tl,tr,br,bl)."""
    r = (r,) * 4 if isinstance(r, (int, float)) else r
    pts = []
    for (cx, cy, a0), rad in zip([(x0, y0, 180), (x1, y0, 270), (x1, y1, 0), (x0, y1, 90)], r):
        if rad == 0:
            pts.append((cx, cy))
            continue
        ox = cx + (rad if cx == x0 else -rad)
        oy = cy + (rad if cy == y0 else -rad)
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((ox + rad * math.cos(a), oy + rad * math.sin(a)))
    return pts

def box(name, grp, x0, y0, x1, y1, d, thick, m, bevel=.004, r=0, fit_uv=False):
    return prism(name, grp, rr(x0, y0, x1, y1, r), d, thick, m, bevel=bevel, fit_uv=fit_uv)

def tube(name, grp, pts, radius, m, closed=False, res=6):
    """Tube through world points, radius in reference pixels."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = radius * S, res, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1)
    sp.use_cyclic_u = closed
    tmp = bpy.data.objects.new(name + "_c", cu)
    scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    me.name = name
    me.materials.clear()
    me.materials.append(m)
    return finish(link(bpy.data.objects.new(name, me), grp))

def bend(pts, r=.05, n=6):
    """Round the corners of a polyline."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, v = a - b, c - b
        s, e = b + u.normalized() * min(r, u.length / 2), b + v.normalized() * min(r, v.length / 2)
        out += [s.lerp(b, i / n).lerp(b.lerp(e, i / n), i / n) for i in range(n + 1)]
    return out + [pts[-1]]

def pipe(name, grp, pix, radius, m=chrome, r=.05):
    """Tube through (px,py,depth) points with rounded bends."""
    return tube(name, grp, bend([P(*p) for p in pix], r), radius, m)

def disc(name, grp, cx, cy, radius, d, thick, m, bevel=.003, n=40):
    pts = [(cx + radius * math.cos(i / n * math.tau), cy + radius * math.sin(i / n * math.tau)) for i in range(n)]
    return prism(name, grp, pts, d, thick, m, bevel=bevel)

FONTS = {k: bpy.data.fonts.load(str(ROOT / "fonts" / f)) for k, f in
         dict(sans="LiberationSans-Bold.ttf", script="pacifico.ttf", marker="marker.ttf").items()}

def text(name, grp, s, px, py, d, width, m, face="sans", angle=0, extrude=.0008):
    """Text converted to mesh, fitted to a width given in reference pixels."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.font, cu.align_x, cu.align_y = s, FONTS[face], "CENTER", "CENTER"
    cu.extrude, cu.resolution_u = extrude, 4
    tmp = bpy.data.objects.new(name + "_c", cu)
    scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    xs, ys = [v.co.x for v in me.vertices], [v.co.y for v in me.vertices]
    k = width * S * (D - d) / D / (max(xs) - min(xs))
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    origin = P(px, py, d)
    a = math.radians(angle)
    for v in me.vertices:
        x, y = (v.co.x - mx) * k, (v.co.y - my) * k
        v.co = Vector((x * math.cos(a) - y * math.sin(a), -v.co.z, x * math.sin(a) + y * math.cos(a))) + origin
    me.name = name
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me), grp)

# ---------------------------------------------------------------- wall shell
DOOR = rr(251, 88, 550, FLOOR, (30, 30, 0, 0))
WIN_L = rr(-70, 78, 72, 278, 32)
WIN_R = rr(731, 78, 873, 278, 32)

prism("Wall_Left", "Walls", [(-90, 75), (251, 75), (251, 289), (-90, 289)], 0, .08, ochre, holes=[WIN_L])
prism("Wall_Right", "Walls", [(550, 75), (890, 75), (890, 289), (550, 289)], 0, .08, ochre, holes=[WIN_R])
# piece above the door, wrapping its rounded corners
top = [(251, 75), (550, 75), (550, 118)] + list(reversed(rr(251, 88, 550, 200, (30, 30, 0, 0))[:18])) + [(251, 118)]
prism("Wall_AboveDoor", "Walls", top, 0, .08, ochre)
box("Wall_Lower_Left", "Walls", -90, 289, 251, FLOOR, 0, .08, lower)
box("Wall_Lower_Right", "Walls", 550, 289, 890, FLOOR, 0, .08, lower)
box("Trim_Black_Left", "Walls", -90, 285, 251, 293, .028, .028, rubber)
box("Trim_Black_Right", "Walls", 550, 285, 890, 293, .028, .028, rubber)
box("Trim_Alu_Left", "Walls", -90, 283.5, 251, 285.5, .032, .032, alu, .001)
box("Trim_Alu_Right", "Walls", 550, 283.5, 890, 285.5, .032, .032, alu, .001)

for side, outline, x0, x1 in (("L", WIN_L, -70, 72), ("R", WIN_R, 731, 873)):
    box(f"Window_{side}_Glass", "Windows", x0 - 2, 76, x1 + 2, 280, -.02, .02, glass, 0)
    tube(f"Window_{side}_Frame", "Windows", [P(x, y, .014) for x, y in outline], 4.2, alu, closed=True)
    inner = rr(x0 + 5, 83, x1 - 5, 273, 27)
    tube(f"Window_{side}_Gasket", "Windows", [P(x, y, .008) for x, y in inner], 2.2, rubber, closed=True)
    tube(f"Window_{side}_Bar", "Windows", [P(x0 + 3, 143, .006), P(x1 - 3, 143, .006)], 2.0, alu)

# upper band with seams
for i, (a, b) in enumerate([(-90, 29), (31, 194), (196, 399), (401, 604), (606, 769), (771, 890)]):
    box(f"Band_Panel_{i+1}", "Walls", a, 13, b, 76, .02, .1, beige, .004)
box("Band_Backing", "Walls", -90, 10, 890, 80, -.05, .03, rubber, 0)
box("Ceiling_Trim", "Ceiling", -90, -30, 890, 2, .12, .2, dark_alu, .01)
box("Light_Housing", "Ceiling", -90, 1, 890, 17, .07, .1, alu, .006)
for i, (a, b) in enumerate([(-90, 190), (226, 394), (406, 575), (612, 890)]):
    box(f"Light_Strip_{i+1}", "Ceiling", a, 4.5, b, 12, .085, .02, light, .003)
for x in (208, 400, 594):
    box(f"Light_Joint_{x}", "Ceiling", x - 7, 2, x + 7, 17, .095, .04, dark_alu, .004)

# ---------------------------------------------------------------- doors
box("Door_Recess", "Doors", 248, 86, 553, FLOOR, -.09, .02, rubber, 0)
for side, x0, x1, radii, wx0, wx1 in (("L", 254, 392, (27, 0, 0, 0), 270, 377),
                                      ("R", 408, 547, (0, 27, 0, 0), 421.5, 529)):
    hole = rr(wx0, 110, wx1, 298, 23)
    prism(f"Door_{side}_Panel", "Doors", rr(x0, 91, x1, FLOOR - 3, radii), -.022, .045, steel, holes=[hole], bevel=.006)
    box(f"Door_{side}_Glass", "Doors", wx0 - 3, 107, wx1 + 3, 301, -.05, .012, glass, 0)
    tube(f"Door_{side}_Window_Surround", "Doors",
         [P(x, y, -.022) for x, y in rr(wx0 - 4, 106, wx1 + 4, 302, 27)], 2.6, steel, closed=True)
    tube(f"Door_{side}_Window_Gasket", "Doors",
         [P(x, y, -.028) for x, y in rr(wx0 + 2, 112, wx1 - 2, 296, 21)], 3.0, rubber, closed=True)
    box(f"Door_{side}_Reflection", "Doors", wx0 + 6, 239, wx1 - 6, 242.5, -.047, .002, reflect, 0)
    for j, y in enumerate((391, 439, 497)):
        box(f"Door_{side}_Rail_{j+1}", "Doors", x0 + 2, y - 2, x1 - 2, y + 2, -.012, .012, alu, .003)
        for k in range(9):
            disc(f"Door_{side}_Rivet_{j+1}_{k+1}", "Doors", x0 + 9 + k * (x1 - x0 - 18) / 8, y, 1.1, -.009, .004, chrome, .001, 12)
    ex = x1 - 1.5 if side == "L" else x0 + 1.5
    tube(f"Door_{side}_Edge", "Doors", [P(ex, 92, -.018), P(ex, FLOOR - 3, -.018)], 1.7, chrome)
box("Door_Centre_Seal", "Doors", 392, 90, 408, FLOOR - 1, -.045, .03, rubber, .006)
tube("Door_Frame", "Doors", [P(x, y, .006) for x, y in [(250, FLOOR)] + rr(250, 87, 551, 300, (31, 31, 0, 0))[:18] + [(551, FLOOR)]], 2.6, alu)
text("Text_KeepYour", "Doors", "KEEP YOUR", 323, 176.5, -.036, 51, white)
text("Text_HeadInTune", "Doors", "HEAD IN TUNE", 474.5, 176.5, -.036, 63, white)

# tic-tac-toe scratched on the left door
def scribble(name, grp, pts, d, radius=.9):
    return tube(name, grp, [P(x, y, d) for x, y in pts], radius, ink, res=2)
for i, ln in enumerate([[(338, 328), (371, 315)], [(340, 340), (375, 329)], [(345, 314), (355, 347)], [(357, 309), (365, 348)]]):
    scribble(f"TicTacToe_Line_{i+1}", "Graffiti", ln, -.02)
def ring_pts(cx, cy, rx, ry): return [(cx + rx * math.cos(i / 18 * 6.6), cy + ry * math.sin(i / 18 * 6.6)) for i in range(19)]
for i, o in enumerate([(348, 335, 3, 4), (355, 318, 4, 4.5), (352, 343, 4.5, 5)]):
    scribble(f"TicTacToe_O_{i+1}", "Graffiti", ring_pts(*o), -.02)
for i, (x, y) in enumerate([(362, 312), (370, 340)]):
    scribble(f"TicTacToe_X_{i+1}a", "Graffiti", [(x - 3, y - 4), (x + 3, y + 4)], -.02)
    scribble(f"TicTacToe_X_{i+1}b", "Graffiti", [(x + 3, y - 4), (x - 3, y + 4)], -.02)
scribble("TicTacToe_A", "Graffiti", [(339, 325), (343, 312), (346, 325)], -.02, 1.5)
text("Graffiti_PunksNotDead", "Graffiti", "PUNKS NOT DEAD", 123, 269, .002, 88, ink, "marker", angle=9)

# ---------------------------------------------------------------- posters, signs, fittings
for name, x0, y0, x1, y1 in (("poster_left", 117, 116, 204, 250), ("poster_right", 606, 122, 703, 262),
                             ("sign_blue", 273, 36, 392, 69), ("sign_pink", 408, 36, 523, 69),
                             ("sign_white", 687, 29, 794, 57)):
    d = .008 if name.startswith("poster") else .028
    m = mat(name.title(), rough=.5, tex=name)
    box(name.title(), "Signs", x0, y0, x1, y1, d, .007, m, .0015, fit_uv=True)
for i, (cx, cy, a) in enumerate([(260, 66, 24), (292.5, 66, 2), (317, 75.5, 20)]):
    a = math.radians(-a)
    pts = [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))
           for x, y in ((-9, -5), (9, -5), (9, 5), (-9, 5))]
    prism(f"Ticket_{i+1}", "Signs", pts, .165 + i * .001, .004, mat("Ticket", tex="ticket"), fit_uv=True)

for side, cx in (("L", 166), ("R", 632)):
    box(f"Speaker_{side}", "Fittings", cx - 12, 26, cx + 12, 49, .045, .03, dark_alu, .005, r=2)
    for i in range(5):
        for j in range(5):
            disc(f"Speaker_{side}_Stud_{i}{j}", "Fittings", cx - 7 + i * 3.5, 30.5 + j * 3.5, 1.3, .05, .006, alu, .001, 10)
for side, cx in (("L", 231), ("R", 574)):
    disc(f"Knob_{side}_Ring", "Fittings", cx, 57, 8, .04, .022, chrome, .006)
    disc(f"Knob_{side}_Cap", "Fittings", cx, 57, 5, .055, .02, dark_alu, .005)

# ---------------------------------------------------------------- handrails
pipe("Rail_Top", "Handrails", [(-90, 73.5, .13), (890, 73.5, .13)], 3.8)
for side, s, X in (("L", 1, 175), ("R", -1, 625)):
    def x(px): return px if s == 1 else 800 - px      # mirror about the centre
    pipe(f"Pole_{side}", "Handrails", [(X, 75, .42), (X, FLOOR, .42)], 4.6)
    for j, (a, b, r) in enumerate([(81, 95, 5.8), (262, 280, 5.8), (438, 446, 6.5), (FLOOR - 7, FLOOR, 8)]):
        pipe(f"Pole_{side}_Collar_{j+1}", "Handrails", [(X, a, .42), (X, b, .42)], r, alu)
    pipe(f"Pole_{side}_Tee", "Handrails", [(x(148), 72.5, .42), (x(209), 72.5, .42)], 6.6)
    pipe(f"Pole_{side}_Tee_Sleeve", "Handrails", [(x(147), 72.5, .42), (x(178), 72.5, .42)], 7.2, alu)
    pipe(f"Pole_{side}_Tee_Arm", "Handrails", [(x(192), 72.5, .42), (x(192), 72.5, .13)], 4.5)
    pipe(f"Ceiling_Hanger_{side}", "Handrails", [(x(192), 72, .4), (x(192), 46, .4), (x(220), 17, .3), (x(220), 6, .2)], 4.8)
    pipe(f"Ceiling_Hanger_{side}_Foot", "Handrails", [(x(220), 14, .27), (x(220), 6, .2)], 7, alu)
    pipe(f"Brace_{side}", "Handrails", [(x(180), 84, .42), (x(212), 101, .01)], 3.6, alu)
    box(f"Brace_{side}_Plate", "Handrails", x(212) - 8, 94, x(212) + 8, 108, .014, .014, dark_alu, .003)
    lx0, lx1 = (-90, 100) if side == "L" else (700, 890)
    box(f"Shelf_Lip_{side}", "Handrails", lx0, 63, lx1, 68, .1, .07, white, .006)

# chrome grab loops at the inner end of each bench
pipe("Grab_Loop_L", "Handrails", [(175, 274, .42), (192, 274, .45), (206, 267, .48), (208, 275, .5),
                                  (196, 345, .53), (184, 428, .55), (176, 444, .44)], 3.4, r=.03)
pipe("Grab_Loop_R", "Handrails", [(625, 274, .42), (608, 274, .45), (594, 267, .48), (592, 275, .5),
                                  (604, 345, .53), (616, 428, .55), (624, 444, .44)], 3.4, r=.03)

# ---------------------------------------------------------------- benches
for side, x0, x1 in (("L", -90, 172), ("R", 603, 890)):
    box(f"Bench_{side}_Back", "Benches", x0, 293, x1, 402, .17, .17, red, .045)
    box(f"Bench_{side}_Seat", "Benches", x0, 404, x1, 450, .50, .45, red, .035)
    tube(f"Bench_{side}_Piping_Back", "Benches", [P(x0, 298.5, .165), P(x1 - 4, 298.5, .165)], 1.0, red)
    tube(f"Bench_{side}_Piping_Seat", "Benches", [P(x0, 409, .493), P(x1 - 4, 409, .493)], 1.0, red)
    box(f"Bench_{side}_Base", "Benches", x0, 449, x1 - 3, FLOOR, .36, .34, dark_alu, .008)
    box(f"Bench_{side}_Kick", "Benches", x0, FLOOR - 9, x1 - 3, FLOOR, .385, .03, rubber, .004)
    gx0, gx1 = (-60, 140) if side == "L" else (640, 860)
    box(f"Bench_{side}_Heater", "Benches", gx0, 462, gx1, 505, .368, .012, rubber, .003)
    for i in range(6):
        box(f"Bench_{side}_Heater_Slat_{i+1}", "Benches", gx0 + 4, 466 + i * 6.3, gx1 - 4, 469 + i * 6.3, .378, .012, alu, .002)
for side, x0, x1 in (("L", 170, 188), ("R", 594, 605)):
    box(f"Bench_{side}_EndPanel", "Benches", x0, 296, x1 + 2, FLOOR, .2, .2, lower, .012)
def slab(name, grp, x0, x1, y0, y1, z0, z1, m, bevel=0.0):
    """Axis-aligned box in world metres."""
    co = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(co, [], faces)
    me.materials.append(m)
    planar_uv(me)
    return finish(link(bpy.data.objects.new(name, me), grp), bevel)

XL, XR = P(-90, 0).x, P(890, 0).x
FZ = P(0, FLOOR).z
FRONT = 3.2          # how far the floor and ceiling reach towards the camera

floor_m = mat("Floor_Lino", rough=.5, tex="floor")
slab("Floor_Slab", "Floor", XL, XR, -FRONT, .12, FZ - .08, FZ, floor_m)
slab("Floor_Threshold", "Floor", P(250, 0).x, P(551, 0).x, -.16, .1, FZ, FZ + .012, alu, .004)
for i in range(4):
    slab(f"Floor_Threshold_Groove_{i+1}", "Floor", P(254, 0).x, P(547, 0).x,
         -.14 + i * .035, -.128 + i * .035, FZ + .012, FZ + .016, dark_alu)
slab("Floor_Warning_Strip", "Floor", P(250, 0).x, P(551, 0).x, -.26, -.19, FZ, FZ + .004,
     mat("Warning_Yellow", (196, 156, 52), .55))
for side, x in (("L", -1), ("R", 1)):
    slab(f"Floor_Seam_{side}", "Floor", x * 1.02 - .008, x * 1.02 + .008, -FRONT, -.6, FZ, FZ + .004, dark_alu)

def vault(a):
    """(depth, height) on the curved ceiling, a in 0..90 degrees."""
    a = math.radians(a)
    return .12 + (FRONT - .12) * (1 - math.cos(a)), 1.11 + .78 * math.sin(a)

def arc_strip(name, x0, x1, a0, a1, m, lift=0.0, thick=.02, n=24):
    """Curved panel following the vault, lift metres below it."""
    pts = [vault(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    prof = [(-d, z - lift) for d, z in pts] + [(-d, z - lift + thick) for d, z in reversed(pts)]
    k = len(prof)
    co = [(x, y, z) for x in (x0, x1) for y, z in prof]
    faces = [[i, (i + 1) % k, (i + 1) % k + k, i + k] for i in range(k)]
    faces += [list(range(k - 1, -1, -1)), list(range(k, 2 * k))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(co, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    planar_uv(me)
    return finish(link(bpy.data.objects.new(name, me), "Ceiling"))

cream = mat("Ceiling_Cream", rough=.45, tex="ceiling")
arc_strip("Ceiling_Vault", XL, XR, 0, 90, cream, thick=.04)
for i, x in enumerate((-1.45, -.55, .55, 1.45)):
    arc_strip(f"Ceiling_Rib_{i+1}", x - .018, x + .018, 0, 90, alu, lift=.012)
for i, (a0, a1) in enumerate([(17, 19), (44, 46), (73, 75)]):
    arc_strip(f"Ceiling_Moulding_{i+1}", XL, XR, a0, a1, alu, lift=.01, n=4)
for i, (x0, x1) in enumerate([(-1.38, -.62), (-.48, .48), (.62, 1.38)]):
    arc_strip(f"Ceiling_Lamp_Housing_{i+1}", x0, x1, 49, 61, dark_alu, lift=.016, n=8)
    arc_strip(f"Ceiling_Lamp_{i+1}", x0 + .04, x1 - .04, 51, 59, light, lift=.022, n=8)
for i, (x0, x1) in enumerate([(-1.32, -.68), (-.32, .32), (.68, 1.32)]):
    arc_strip(f"Ceiling_Vent_{i+1}", x0, x1, 25, 39, rubber, lift=.008, n=8)
    for j in range(6):
        arc_strip(f"Ceiling_Vent_{i+1}_Slat_{j+1}", x0 + .025, x1 - .025, 26 + j * 2.2, 27 + j * 2.2, alu, lift=.018, n=2)
for side, x in (("L", -1.0), ("R", 1.0)):
    zr = vault(52)[1] - .2
    yr = -vault(52)[0]
    tube(f"Ceiling_Rail_{side}", "Handrails", [Vector((x, -.8, zr)), Vector((x, -FRONT, zr))], 3.4, chrome)
    for j, y in enumerate((-.85, -1.85, -2.85)):
        a = math.degrees(math.acos(1 - (-y - .12) / (FRONT - .12)))
        tube(f"Ceiling_Rail_{side}_Hanger_{j+1}", "Handrails", [Vector((x, y, zr)), Vector((x, y, vault(a)[1]))], 2.6, chrome)

# ---------------------------------------------------------------- drum stool + sticks
SD = .46
def ring3(cx, cy, d, radius, n=48):
    c, r = P(cx, cy, d), radius * S * (D - d) / D
    return [c + Vector((r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), 0)) for i in range(n)]

def cylinder(name, grp, cx, y0, y1, d, radius, m, bevel):
    """Upright round cushion."""
    n = 48
    top, bot = ring3(cx, y0, d, radius, n), ring3(cx, y1, d, radius, n)
    me = bpy.data.meshes.new(name)
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    faces += [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    me.from_pydata(top + bot, [], faces)
    me.materials.append(m)
    planar_uv(me)
    return finish(link(bpy.data.objects.new(name, me), grp), bevel)

cylinder("Stool_Cushion", "DrumStool", 241, 383, 401, SD, 41, leather, .022)
tube("Stool_Cushion_Piping", "DrumStool", ring3(241, 386, SD, 41.3), .9, leather, closed=True)
tube("Stool_Rim", "DrumStool", ring3(241, 401, SD, 40), 1.6, chrome, closed=True)
for i, (a, b) in enumerate([((215, 402, .56), (274, FLOOR - 5, .34)), ((267, 402, .56), (208, FLOOR - 5, .34)),
                            ((215, 402, .34), (274, FLOOR - 5, .56)), ((267, 402, .34), (208, FLOOR - 5, .56))]):
    pipe(f"Stool_Leg_{i+1}", "DrumStool", [a, b], 2.4, dark_alu)
    pipe(f"Stool_Foot_{i+1}", "DrumStool", [(b[0], FLOOR - 6, b[2]), (b[0], FLOOR, b[2])], 3.6, rubber)
pipe("Drumstick_1", "DrumStool", [(194, 381.5, .53), (283, 372.5, .50)], 2.1, wood)
pipe("Drumstick_2", "DrumStool", [(199, 379.5, .45), (288, 374, .44)], 2.1, wood)

# ---------------------------------------------------------------- guitar case
def smooth(pts, n=6):
    out = []
    for i in range(len(pts)):
        p0, p1, p2, p3 = (Vector(pts[(i + k - 1) % len(pts)]) for k in range(4))
        for j in range(n):
            t = j / n
            q = .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
            out.append((q.x, q.y))
    return out

body = [(631.5, 183), (636, 179.5), (652, 179.5), (657, 183), (661, 215), (666, 258), (669, 270),
        (687, 276), (697, 291), (697, 306), (690, 320), (692, 333), (706, 347), (714, 364), (713, 386),
        (703, 400), (680, 406), (652, 406), (634, 400), (627, 387), (627, 362), (633, 345), (641, 331),
        (637, 318), (628, 305), (628, 289), (633, 278), (640, 270), (640, 258), (636, 215)]
prism("Case_Shell", "GuitarCase", smooth(body), .38, .15, case, bevel=.022)
tube("Case_Seam", "GuitarCase", [P(x, y, .325) for x, y in smooth(body)], .9, rubber, closed=True)
disc("Case_Sticker_Round", "GuitarCase", 673, 298, 19.5, .383, .003, crimson, .0008, 56)
prism("Case_Sticker_Stripe", "GuitarCase", [(628.5, 312), (662, 299.5), (664, 305), (630, 318.5)], .3835, .002, tan)
text("Case_Text_Stay", "GuitarCase", "stay", 671, 286.5, .386, 15, white, "script", angle=10)
text("Case_Text_Awesome", "GuitarCase", "Awesomer", 675, 298.5, .387, 40, white, "script", angle=14)
tube("Case_Text_Swash", "GuitarCase", [P(*p, .385) for p in [(657, 309), (668, 311), (680, 306), (691, 304)]], .8, white)
prism("Case_Sticker_Triangle", "GuitarCase", [(645, 337), (656, 332), (654, 346)], .383, .002, plum)
prism("Case_Sticker_Square", "GuitarCase", [(658, 340), (674, 333), (680, 347), (664, 354)], .3835, .002,
      mat("Sticker_Maroon", (104, 40, 44), .5))
prism("Case_Sticker_Hex", "GuitarCase", [(653, 355), (660, 349), (667, 354), (664, 361), (656, 361)], .384, .002, tan)
for i, seg in enumerate([[(684, 367), (707, 354)], [(689, 376), (711, 363)], [(684, 367), (689, 376)],
                         [(701, 357.5), (706, 366)]]):
    tube(f"Case_Buckle_{i+1}", "GuitarCase", [P(*p, .385) for p in seg], 1.3, tan)

# ---------------------------------------------------------------- camera, lights, world
cam = bpy.data.cameras.new("Camera")
cam.sensor_width = 36
cam.lens = 36 * D / (800 * S)
co = bpy.data.objects.new("Camera", cam)
scene.collection.objects.link(co)
co.location, co.rotation_euler = (0, -D, 0), (math.pi / 2, 0, 0)
wide = bpy.data.cameras.new("Camera_Wide")
wide.sensor_width, wide.lens = 36, 20
wo = bpy.data.objects.new("Camera_Wide", wide)
scene.collection.objects.link(wo)
wo.location, wo.rotation_euler = (0, -3.0, 0), (math.pi / 2, 0, 0)
scene.camera = co

def area(name, loc, target, energy, sx, sy, rgb):
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.shape, l.size, l.size_y, l.color = energy, "RECTANGLE", sx, sy, lin(rgb)[:3]
    o = link(bpy.data.objects.new(name, l), "Lights")
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

area("Light_Ceiling", (0, -.75, 1.12), (0, -.1, 0), 34, 3.6, .25, (255, 236, 206))
area("Light_Fill", (-1.2, -3.2, .5), (0, 0, -.1), 36, 2.0, 1.4, (255, 244, 232))
area("Light_Side", (2.4, -1.8, .2), (.4, 0, -.1), 9, .8, 1.2, (255, 226, 190))

w = bpy.data.worlds.new("World")
scene.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (.30, .27, .24, 1)
bg.inputs["Strength"].default_value = .9

scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = -.28
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.cycles.use_denoising = True

# ---------------------------------------------------------------- export
OUT = ROOT / "export"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "subway_car.blend"), relative_remap=True)
bpy.ops.export_scene.fbx(filepath=str(OUT / "subway_car.fbx"), path_mode="COPY", embed_textures=True,
                         apply_scale_options="FBX_SCALE_ALL", object_types={"EMPTY", "MESH", "CAMERA", "LIGHT"},
                         mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_anim=False)
bpy.ops.export_scene.gltf(filepath=str(OUT / "subway_car.glb"), export_apply=True,
                          export_cameras=True, export_lights=True)
tris = 0
dg = bpy.context.evaluated_depsgraph_get()
meshes = [o for o in scene.objects if o.type == "MESH"]
for o in meshes:
    me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
print(f"OBJECTS {len(meshes)}  TRIANGLES {tris}")

if "--render" in sys.argv:
    for camera, file in ((co, "preview.png"), (wo, "preview_wide.png")):
        scene.camera = camera
        scene.render.filepath = str(ROOT / file)
        bpy.ops.render.render(write_still=True)
