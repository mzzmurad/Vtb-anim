"""Build the chair Christmas tree and export it for Cinema 4D.

Run with the `bpy` module (Blender as a Python package, 5.x):
    python build_scene.py [--seed 7] [--out ../]

Steps
  1. Model one chair at real size (chair.py), plus a box collision proxy.
  2. Pile chairs into a cone with Bullet rigid bodies: a hidden cone-shaped mould
     holds them, chairs are dropped a few at a time and each batch is frozen
     once it settles. A ring of upright chairs stands at the base and one
     upright chair crowns the top, as in the reference.
  3. Drape a globe-bulb festoon garland around the finished pile (ray-cast
     onto the chairs, with sag between the contact points).
  4. Studio: dark green cyclorama, camera matched to the reference, key light.
  5. Export FBX (for C4D), glTF, and save a .blend.
"""
import argparse
import math
import os
import random
import sys

import bpy  # noqa: F401  (must come before bmesh)
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chair import build_chair, build_proxy  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ap.add_argument("--target", type=float, default=2.35, help="pile height before the top chair (m)")
ap.add_argument("--max-chairs", type=int, default=95)
ap.add_argument("--tree-scale", type=float, default=None,
                help="scale the tree envelope (default 1.0, or 1.3 with --chair for the armchair)")
ap.add_argument("--chair", help="use this chair model (FBX) instead of the built-in one")
ap.add_argument("--render", action="store_true", help="also render a Cycles preview")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
rng = random.Random(args.seed)
OUT = os.path.abspath(args.out)

# Tree envelope (from the reference: ~3.3 m tall, ~2.5 m across the base)
BASE_R = 1.20
# chair description used by the pile: feet (x, y), centre height, horizontal reach
if args.chair:
    import user_chair as CH
else:
    class CH:  # built-in bistro chair
        FEET = [(0.2, -0.2), (-0.2, -0.2), (0.19, 0.245), (-0.19, 0.245)]
        CENTER_H = 0.42
        REACH = 0.33
        build_proxy = staticmethod(build_proxy)
REACH = CH.REACH
MIN_R = max(0.44, REACH + 0.08)   # mould never narrower than this (room for one chair)


# radius vs height, measured off the reference photo (chair = 82 cm for scale)
TREE_S = args.tree_scale or (1.3 if args.chair else 1.0)   # bigger chairs need a bigger tree
BASE_R *= TREE_S
args.target *= TREE_S
PROFILE = [(z * TREE_S, max(MIN_R, r * TREE_S))
           for z, r in [(0.0, 1.20), (0.9, 1.02), (1.9, 0.76), (2.5, 0.50), (2.9, 0.44)]] + [(99.0, MIN_R)]


def cone_r(z):
    z = max(0.0, z)
    for (z0, r0), (z1, r1) in zip(PROFILE[:-1], PROFILE[1:]):
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return MIN_R


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.length_unit = "CENTIMETERS"


def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or sc.collection).children.link(c)
    return c


root = new_coll("ChairTree")
c_chairs = new_coll("Chairs", root)
c_garland = new_coll("Garland", root)
c_studio = new_coll("Studio")
c_work = new_coll("_sim")          # proxies + mould, deleted before export
c_src = new_coll("_source")

# ---------------------------------------------------------------- materials
def principled(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*color, 1)
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


M_CHAIR = principled("Chair_GreenPaint", srgb("#1f3b2c"), rough=0.42)
M_BG = principled("Backdrop_Green", srgb("#173326"), rough=0.9)
M_WIRE = principled("Garland_Wire", srgb("#141414"), rough=0.5)
M_BULB = principled("Bulb_Glow", srgb("#fff3dc"), rough=0.2, emit=srgb("#ffe2b0"), strength=12.0)
M_SOCKET = principled("Bulb_Socket", srgb("#202020"), rough=0.4)

# ---------------------------------------------------------------- chair
if args.chair:
    chair_master, dims = CH.load_chair(args.chair, c_src)
    print(f"chair model: {dims.x * 100:.1f} x {dims.y * 100:.1f} x {dims.z * 100:.1f} cm, "
          f"{len(chair_master.data.polygons)} polygons, materials "
          f"{[m.name for m in chair_master.data.materials]}")
else:
    chair_master = build_chair(c_src)
    chair_master.data.materials.clear()
    chair_master.data.materials.append(M_CHAIR)
chair_master.data.name = "Chair_Mesh"

# ---------------------------------------------------------------- rigid body world
bpy.ops.rigidbody.world_add()
rbw = sc.rigidbody_world
rbw.substeps_per_frame = 20
rbw.solver_iterations = 30
rbw.collection = bpy.data.collections.new("RigidBodyWorld")
STAGE_FRAMES = 110
sc.frame_start = 1
sc.frame_end = STAGE_FRAMES
rbw.point_cache.frame_start = 1
rbw.point_cache.frame_end = STAGE_FRAMES


def add_rb(obj, typ, shape, mass=1.0):
    rbw.collection.objects.link(obj)
    rb = obj.rigid_body
    rb.type = typ
    rb.collision_shape = shape
    rb.mass = mass
    rb.friction = 0.6
    rb.restitution = 0.0
    rb.collision_margin = 0.002
    rb.linear_damping = 0.35
    rb.angular_damping = 0.6
    rb.use_deactivation = False
    return rb


# floor
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1)
bmesh.ops.scale(bm, vec=(8, 8, 0.2), verts=bm.verts)
me = bpy.data.meshes.new("floor_col")
bm.to_mesh(me)
bm.free()
floor = bpy.data.objects.new("floor_col", me)
c_work.objects.link(floor)
floor.location.z = -0.1   # Bullet boxes are centred on the object origin
add_rb(floor, "PASSIVE", "BOX")

# mould: open cone wall, inward-facing triangles (mesh collider)
bm = bmesh.new()
rings, seg, top = 24, 48, 3.6
grid = []
for i in range(rings + 1):
    z = top * i / rings
    r = cone_r(z) + 0.02
    grid.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z))
                 for k in range(seg)])
for i in range(rings):
    for k in range(seg):
        bm.faces.new((grid[i][k], grid[i][(k + 1) % seg], grid[i + 1][(k + 1) % seg], grid[i + 1][k]))
me = bpy.data.meshes.new("mould")
bm.to_mesh(me)
bm.free()
mould = bpy.data.objects.new("mould", me)
c_work.objects.link(mould)
add_rb(mould, "PASSIVE", "MESH").collision_margin = 0.01

# ---------------------------------------------------------------- chairs
chairs = []  # (visual, proxy_parent)


def make_chair(matrix):
    i = len(chairs) + 1
    vis = bpy.data.objects.new(f"Chair_{i:03d}", chair_master.data)   # linked mesh = instance
    c_chairs.objects.link(vis)
    boxes = CH.build_proxy(c_work, f"px{i:03d}")
    parent = boxes[0]
    for b in boxes[1:]:
        b.parent = parent
        b.matrix_parent_inverse = parent.matrix_world.inverted()
    parent.matrix_world = matrix @ parent.matrix_world
    add_rb(parent, "ACTIVE", "COMPOUND", mass=4.0)
    for b in boxes[1:]:
        add_rb(b, "ACTIVE", "BOX", mass=0.5)
    # offset between proxy parent and chair origin
    vis["_off"] = [list(r) for r in (parent.matrix_world.inverted() @ matrix)]
    chairs.append((vis, parent, boxes))
    return vis


def proxy_to_visual(vis, parent_world):
    off = Matrix(vis["_off"])
    vis.matrix_world = parent_world @ off


_sim_runs = [0]


def simulate(frames=STAGE_FRAMES):
    # changing the cache range invalidates the previous stage's cache; without
    # this Bullet replays the old cache and the new chairs never fall
    _sim_runs[0] += 1
    rbw.point_cache.frame_end = frames + (_sim_runs[0] % 2)
    sc.frame_set(1)
    for f in range(2, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    return dg


def freeze(active, keep_live=()):
    """Copy the settled transforms back; make the items passive unless kept live."""
    active = list(active)
    keep = {it[1].name for it in keep_live}
    dg = bpy.context.evaluated_depsgraph_get()
    worlds = {}
    for vis, parent, boxes in active:
        worlds[parent.name] = {b.name: b.evaluated_get(dg).matrix_world.copy() for b in boxes}
    sc.frame_set(1)
    for item in list(active):
        vis, parent, boxes = item
        if item not in chairs:
            continue
        t = worlds[parent.name][parent.name].translation
        if t.z < -0.05 or Vector((t.x, t.y)).length > BASE_R + 0.3:
            for b in boxes:
                bpy.data.objects.remove(b)
            bpy.data.objects.remove(vis)
            chairs.remove(item)
            active.remove(item)
            print("  culled an escaped chair")
    for vis, parent, boxes in active:
        w = worlds[parent.name]
        if parent.name not in keep:
            for b in boxes[1:]:
                b.parent = None
            for b in boxes:
                b.matrix_world = w[b.name]
                b.rigid_body.type = "PASSIVE"
                b.rigid_body.collision_shape = "BOX"
        else:
            parent.matrix_world = w[parent.name]
        proxy_to_visual(vis, w[parent.name])
    bpy.context.view_layer.update()   # refresh child box matrices


def pile_top():
    z = 0.0
    for vis, parent, boxes in chairs:
        if not boxes:
            z = max(z, max((vis.matrix_world @ Vector(c)).z for c in vis.bound_box))
        for b in boxes:
            for c in b.bound_box:
                z = max(z, (b.matrix_world @ Vector(c)).z)
    return z


def yaw_out(angle):
    """Rotation so the chair front (-Y) points outward at polar angle."""
    return Matrix.Rotation(angle + math.pi / 2, 4, "Z")


# stage 0: upright chairs standing around the base, fronts facing out
active = []
r = BASE_R - (0.9 * REACH if args.chair else 0.30)
n_base = min(7, int(2 * math.pi * r / (2 * REACH + 0.12)))
for k in range(n_base):
    a = 2 * math.pi * k / n_base + rng.uniform(-0.15, 0.15)
    m = (Matrix.Translation((r * math.cos(a), r * math.sin(a), 0.002))
         @ yaw_out(a + rng.uniform(-0.5, 0.5)))
    make_chair(m)
    active.append(chairs[-1])
simulate(40)
freeze(active)
print(f"base ring: {len(chairs)} chairs")

# stacking stages: each new chair goes to the lowest open spot inside the mould,
# so the pile fills up evenly and takes the cone shape


def proxy_bvh():
    vs, fs = [], []
    for vis, parent, boxes in chairs:
        for b in boxes:
            o = len(vs)
            vs.extend(b.matrix_world @ v.co for v in b.data.vertices)
            fs.extend([o + i for i in p.vertices] for p in b.data.polygons)
    return BVHTree.FromPolygons(vs, fs)


def surface_h(bvh, x, y):
    hit = bvh.ray_cast(Vector((x, y, 6.0)), Vector((0, 0, -1)), 7.0)
    return hit[0].z if hit[0] else 0.0


def fill_level(bvh):
    """Typical surface height over the inner part of the pile."""
    hs = sorted(surface_h(bvh, r * math.cos(a), r * math.sin(a))
                for r in (0.0, 0.25, 0.5) for a in [k * math.pi / 4 for k in range(8)])
    return hs[int(len(hs) * 0.4)]


stage = 0
misses = 0
prev = []
while True:
    bvh = proxy_bvh()
    lvl = fill_level(bvh)
    if (lvl >= args.target or surface_h(bvh, 0, 0) >= args.target + 0.1 or pile_top() >= args.target + 0.35
            or len(chairs) >= args.max_chairs):
        break
    stage += 1
    active = []
    picks = []
    n = 3
    for k in range(n):
        best = None
        for _ in range(40):
            rr = (BASE_R - REACH - 0.07) * math.sqrt(rng.random())
            a = rng.uniform(0, 2 * math.pi)
            x, y = rr * math.cos(a), rr * math.sin(a)
            close = sum(1 for p in picks if (Vector((x, y)) - Vector(p[:2])).length < 2 * REACH + 0.14)
            if close and not args.chair:
                continue
            # (imported chairs: too close to another chair of this round -> drop it from higher up)
            # highest surface under the chair's whole footprint (r = 0.45)
            hh = max(surface_h(bvh, x + dx, y + dy)
                     for dx, dy in [(0, 0)] + [((REACH + 0.12) * math.cos(t), (REACH + 0.12) * math.sin(t))
                                               for t in [j * math.pi / 4 for j in range(8)]])
            z = hh + CH.CENTER_H + 0.13 + close * (2 * CH.CENTER_H + 0.2)
            if rr > cone_r(z) - (REACH if args.chair else 0.32):      # would not fit inside the mould here
                continue
            score = surface_h(bvh, x, y) + 0.3 * hh + rng.uniform(0, 0.2)
            if best is None or score < best[0]:
                best = (score, x, y, z)
        if best is None:
            continue
        _, x, y, z = best
        picks.append((x, y))
        q = Quaternion((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        m = Matrix.Translation((x, y, z)) @ q.to_matrix().to_4x4() @ Matrix.Translation((0, 0, -CH.CENTER_H))
        make_chair(m)
        active.append(chairs[-1])
    if not active:
        misses += 1
        if misses > 6:
            print("no room left for another chair")
            break
        continue
    misses = 0
    simulate()
    # the previous batch stays live one more round so it settles under the new weight
    freeze(prev + active, keep_live=active)
    prev = [c for c in active if c in chairs]
    print(f"stage {stage}: {len(chairs)} chairs, fill {lvl:.2f} m, top {pile_top():.2f} m", flush=True)

freeze(prev)

# crown: one upright chair set on the top. Try spots near the axis until it
# lands and stays upright (seat level within ~15 deg).
bvh = proxy_bvh()
spots = [(0.0, 0.0)] + [(r * math.cos(t), r * math.sin(t)) for r in (0.12, 0.25, 0.38)
                        for t in [k * math.pi / 3 for k in range(6)]]
spots.sort(key=lambda p: -surface_h(bvh, *p) + 0.6 * Vector(p).length)
others_top = pile_top()
H_CH = chair_master.dimensions.z if chair_master.name in bpy.data.objects else 0.8
crown = None
for x, y in spots[:8]:
    # the four leg tips decide the drop height
    feet = CH.FEET
    yaw = Matrix.Rotation(math.radians(-20), 4, "Z")
    hz = max(surface_h(bvh, x + (yaw @ Vector((fx, fy, 0))).x, y + (yaw @ Vector((fx, fy, 0))).y)
             for fx, fy in feet)
    spawn = Matrix.Translation((x, y, hz + 0.03)) @ yaw
    if crown is None:
        make_chair(spawn)
        crown = chairs[-1]
        crown[1].rigid_body.angular_damping = 0.95
        base_off = crown[1].matrix_world.copy()
        base_spawn = spawn
    crown[1].matrix_world = spawn @ base_spawn.inverted() @ base_off
    crown[0]["_off"] = [list(r) for r in (crown[1].matrix_world.inverted() @ spawn)]
    bpy.context.view_layer.update()
    spawn_z = crown[1].matrix_world.translation.z
    dg = simulate(60)
    mw = crown[1].evaluated_get(dg).matrix_world
    up = mw.to_3x3() @ Vector((0, 0, 1))
    drop = spawn_z - mw.translation.z
    crown_top = mw.translation.z + (H_CH - (base_off.translation.z - base_spawn.translation.z))
    print(f"  crown try at ({x:.2f},{y:.2f}): tilt {math.degrees(math.acos(min(1, up.z))):.0f} deg, sank {drop:.2f} m, top {crown_top:.2f} vs pile {others_top:.2f}")
    if up.z > math.cos(math.radians(15)) and (drop < 0.15 or crown_top >= others_top + 0.15):
        freeze([crown])
        break
    sc.frame_set(1)
else:
    # nothing held it upright: stand it on the best spot, resting on its two
    # highest feet (the others tuck in among the chairs below)
    x, y = spots[0]
    hs = sorted(surface_h(bvh, x + (yaw @ Vector((fx, fy, 0))).x, y + (yaw @ Vector((fx, fy, 0))).y)
                for fx, fy in feet)
    m = Matrix.Translation((x, y, hs[-2])) @ yaw
    crown[0].matrix_world = m
    for b in crown[2]:
        bpy.data.objects.remove(b)
    chairs[-1] = (crown[0], None, [])
    print("  crown placed upright without simulation")
print(f"total chairs: {len(chairs)}, height {pile_top():.2f} m")

# ---------------------------------------------------------------- garland
dg = bpy.context.evaluated_depsgraph_get()
verts, polys = [], []
cm = chair_master.data
for vis, _, _ in chairs:
    off = len(verts)
    mw = vis.matrix_world
    verts.extend(mw @ v.co for v in cm.vertices)
    polys.extend([off + i for i in p.vertices] for p in cm.polygons)
bvh = BVHTree.FromPolygons(verts, polys)

TOP_Z = pile_top() - 0.12
BOT_Z = 0.18
TURNS = 5.2
supports = []
N = 260
for i in range(N + 1):
    t = i / N
    z = TOP_Z + (BOT_Z - TOP_Z) * t + 0.05 * math.sin(t * 37)
    th = 2 * math.pi * TURNS * t + 0.6
    d = Vector((math.cos(th), math.sin(th), 0))
    start = Vector((0, 0, z)) + d * 2.5
    hit = bvh.ray_cast(start, -d, 2.5)
    if hit[0] is None:
        continue
    rad = (hit[0] - Vector((0, 0, z))).length
    supports.append((t, th, z, rad))

# outer envelope: wire rests on the outermost bits (running max over a window)
pts = []
W = 7
for i, (t, th, z, rad) in enumerate(supports):
    win = [s[3] for s in supports[max(0, i - W): i + W + 1]]
    r = max(win) + 0.025
    pts.append(Vector((r * math.cos(th), r * math.sin(th), z)))

# keep every 4th point as a contact; sag the wire between contacts
contacts = pts[::6]
wire = []
for a, b in zip(contacts[:-1], contacts[1:]):
    span = (b - a).length
    sag = min(0.16, 0.2 * span)
    for k in range(12):
        u = k / 12
        p = a.lerp(b, u)
        p.z -= sag * 4 * u * (1 - u)
        wire.append(p)
wire.append(contacts[-1])

cu = bpy.data.curves.new("Garland_Wire", "CURVE")
cu.dimensions = "3D"
cu.bevel_depth = 0.0025
cu.bevel_resolution = 2
sp = cu.splines.new("POLY")
sp.points.add(len(wire) - 1)
for p, w in zip(sp.points, wire):
    p.co = (*w, 1)
wobj = bpy.data.objects.new("Garland_Wire", cu)
c_garland.objects.link(wobj)
me = bpy.data.meshes.new_from_object(wobj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bpy.data.objects.remove(wobj)
wobj = bpy.data.objects.new("Garland_Wire", me)
c_garland.objects.link(wobj)
wobj.data.materials.append(M_WIRE)
wobj.data.shade_smooth()

# bulbs: G40 globes (4.5 cm) on 1.5 cm sockets, every ~30 cm, hanging down
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.0225,
                          matrix=Matrix.Translation((0, 0, -0.035)))
for f in bm.faces:
    f.smooth = True
    f.material_index = 0
n_glob = len(bm.faces)
bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.008, radius2=0.007, depth=0.016,
                      matrix=Matrix.Translation((0, 0, -0.008)))
for f in bm.faces[n_glob:]:
    f.material_index = 1
bulb_me = bpy.data.meshes.new("Bulb_Mesh")
bm.to_mesh(bulb_me)
bm.free()
bulb_me.materials.append(M_BULB)
bulb_me.materials.append(M_SOCKET)

lengths = [0.0]
for a, b in zip(wire[:-1], wire[1:]):
    lengths.append(lengths[-1] + (b - a).length)
spacing = 0.30
s = 0.15
bulbs = []
j = 0
while s < lengths[-1]:
    while lengths[j + 1] < s:
        j += 1
    u = (s - lengths[j]) / (lengths[j + 1] - lengths[j])
    p = wire[j].lerp(wire[j + 1], u)
    b = bpy.data.objects.new(f"Bulb_{len(bulbs) + 1:03d}", bulb_me)
    c_garland.objects.link(b)
    tilt = Euler((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
    b.matrix_world = Matrix.Translation(p) @ tilt.to_matrix().to_4x4()
    bulbs.append(b)
    s += spacing
print(f"garland: {lengths[-1]:.1f} m of wire, {len(bulbs)} bulbs")

# one small point light per bulb (optional in C4D; delete the null to drop them)
c_bulb_lights = new_coll("Bulb_Lights", root)
ld = bpy.data.lights.new("Bulb_Light", "POINT")
ld.energy = 0.6   # W
ld.color = (1.0, 0.82, 0.6)
ld.shadow_soft_size = 0.02
for b in bulbs:
    lo = bpy.data.objects.new(b.name.replace("Bulb", "BulbLight"), ld)
    c_bulb_lights.objects.link(lo)
    lo.location = b.matrix_world @ Vector((0, 0, -0.035))

# ---------------------------------------------------------------- studio
# cyclorama: floor curving up into a back wall
bm = bmesh.new()
W, D, Hc, R = 12.0, 7.0, 7.0, 1.6
prof = [(-D, 0.0)]
for k in range(13):
    a = math.pi / 2 * k / 12
    prof.append((4.0 + R * math.sin(a) - R * 0 , R - R * math.cos(a)))
prof = [(-D, 0.0)] + [(2.6 + R * math.sin(math.pi / 2 * k / 12), R - R * math.cos(math.pi / 2 * k / 12))
                      for k in range(13)] + [(2.6 + R, Hc)]
cols = []
for xs in (-W / 2, W / 2):
    cols.append([bm.verts.new((xs, y, z)) for y, z in prof])
for i in range(len(prof) - 1):
    bm.faces.new((cols[0][i], cols[1][i], cols[1][i + 1], cols[0][i + 1]))
me = bpy.data.meshes.new("Cyclorama")
bm.to_mesh(me)
bm.free()
cyc = bpy.data.objects.new("Cyclorama", me)
c_studio.objects.link(cyc)
cyc.data.materials.append(M_BG)
cyc.data.shade_smooth()

# camera matched to the reference: frontal, slightly below the middle, long lens
cam_d = bpy.data.cameras.new("Camera")
cam_d.lens = 70
cam_d.sensor_width = 36
cam = bpy.data.objects.new("Camera", cam_d)
c_studio.objects.link(cam)
# fit: tree fills ~91% of the frame height, like the photo
H_ALL = pile_top()
vfov = 2 * math.atan(cam_d.sensor_width / 2 / cam_d.lens)   # sensor fit = height (portrait)
cam_dist = (H_ALL / 0.90) / 2 / math.tan(vfov / 2) + BASE_R  # front of the tree is ~BASE_R closer
cam.location = (0, -cam_dist, H_ALL * 0.47)
cam.rotation_euler = (math.radians(90), 0, 0)
cam_d.sensor_fit = "VERTICAL"
cam_d.sensor_height = cam_d.sensor_width
sc.camera = cam
sc.render.resolution_x = 1200
sc.render.resolution_y = 1460

# soft key from above-front-left; fill from the right
for name, loc, size, energy in [("Key_Softbox", (-2.0, -3.5, 6.0), 3.0, 650),
                                ("Fill_Softbox", (4.0, -3.5, 2.5), 3.0, 90)]:
    ldat = bpy.data.lights.new(name, "AREA")
    ldat.size = size
    ldat.energy = energy
    lo = bpy.data.objects.new(name, ldat)
    c_studio.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 1.4)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

world = bpy.data.worlds.new("World")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (*srgb("#0e2219"), 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.3
sc.world = world

# ---------------------------------------------------------------- clean up
for c in (c_work,):
    for o in list(c.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(c)
bpy.ops.rigidbody.world_remove()
for o in list(c_src.objects):
    bpy.data.objects.remove(o)
bpy.data.collections.remove(c_src)
for v, _, _ in chairs:
    if "_off" in v:
        del v["_off"]
sc.frame_set(1)

# parent everything under empties so C4D gets a clean null hierarchy
def null(name, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    sc.collection.objects.link(e)
    if parent:
        e.parent = parent
    return e


n_scene = null("ChairTree_Scene")   # single root: carries the FBX Z-up -> Y-up axis fix
n_root = null("ChairTree", n_scene)
n_chairs = null("Chairs", n_root)
n_gar = null("Garland", n_root)
n_bl = null("Bulb_Lights", n_gar)
n_studio = null("Studio", n_scene)
for v, _, _ in chairs:
    v.parent = n_chairs
for o in c_garland.objects:
    o.parent = n_gar
for o in c_bulb_lights.objects:
    o.parent = n_bl
for o in c_studio.objects:
    o.parent = n_studio

# every object gets its own mesh: FBX instancing does not carry the material
# links to the copies reliably, and C4D users usually want to edit chairs one by one
seen = set()
for o in bpy.data.objects:
    if o.type == "MESH":
        if o.data.as_pointer() in seen:
            o.data = o.data.copy()
        seen.add(o.data.as_pointer())
        o.data.name = o.name

# clean geometry for C4D: weld duplicate verts, drop degenerate edges/faces and
# split the big n-gons (seat and back faces around the holes) into quads/tris.
# C4D's FBX importer can crash on 200+ sided n-gons.
done = set()
for o in bpy.data.objects:
    if o.type != "MESH" or o.data.as_pointer() in done:
        continue
    done.add(o.data.as_pointer())
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    big = [f for f in bm.faces if len(f.verts) > 4]
    if big:
        bmesh.ops.triangulate(bm, faces=big, quad_method="BEAUTY", ngon_method="BEAUTY")
        bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=0.05,
                                 angle_shape_threshold=0.7, cmp_seam=False, cmp_sharp=True)
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()

print("objects:", len(bpy.data.objects))
os.makedirs(OUT, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
# textures of an imported chair: write them next to the exports (tex/), referenced relatively
# (the FBX importer loads some images twice, as "x.png" and "x.png.001": use one)
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image and n.image.name[-4:-3] == "." and n.image.name[-3:].isdigit():
                base = bpy.data.images.get(n.image.name[:-4])
                if base:
                    n.image = base
used_imgs = {n.image for m in bpy.data.materials if m.users and m.node_tree
             for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
if used_imgs:
    os.makedirs(os.path.join(OUT, "tex"), exist_ok=True)
    for im in used_imgs:
        fn = bpy.path.clean_name(os.path.splitext(im.name)[0]) + ".png"
        im.filepath_raw = os.path.join(OUT, "tex", fn)
        im.file_format = "PNG"
        im.save()
        if im.packed_file:
            im.unpack(method="REMOVE")
        im.filepath = os.path.join(OUT, "tex", fn)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "chair_tree.blend"), compress=True)
# FBX stores light intensity as energy x 100 and C4D reads it as a percentage,
# so set C4D-friendly values for the FBX only (restored afterwards)
fbx_energy = {"Key_Softbox": 1.0, "Fill_Softbox": 0.25, "Bulb_Light": 0.04}   # -> 100 %, 25 %, 4 %
saved_energy = {}
for ld in bpy.data.lights:
    if ld.name in fbx_energy:
        saved_energy[ld.name] = ld.energy
        ld.energy = fbx_energy[ld.name]
bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT, "chair_tree.fbx"),
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
    object_types={"EMPTY", "MESH", "CAMERA", "LIGHT"},
    mesh_smooth_type="OFF", use_mesh_modifiers=True, use_custom_props=False,
    add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
    path_mode="RELATIVE")
# fallback 1: geometry only (no camera, lights or empties), all triangles
bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT, "chair_tree_geometry_only.fbx"),
    apply_unit_scale=True, global_scale=1.0, object_types={"MESH"},
    mesh_smooth_type="FACE", use_triangles=True, use_custom_props=False,
    add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
# fallback 2: OBJ + MTL, 1 unit = 1 cm, Y up (C4D's own OBJ defaults)
bpy.ops.wm.obj_export(filepath=os.path.join(OUT, "chair_tree.obj"), global_scale=100.0,
                      forward_axis="NEGATIVE_Z", up_axis="Y", export_selected_objects=False,
                      export_materials=True, export_normals=True, export_uv=True,
                      export_triangulated_mesh=False, apply_modifiers=True,
                      export_object_groups=True, path_mode="RELATIVE")

for name, e in saved_energy.items():
    bpy.data.lights[name].energy = e
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "chair_tree.glb"), export_format="GLB",
                          export_lights=True, export_cameras=True, export_apply=True)

# one chair on its own, standing at the origin (front faces -Z in C4D)
single = bpy.data.objects.new("Chair", bpy.data.meshes["Chair_001"].copy())
single.data.name = "Chair"
sc.collection.objects.link(single)
for o in bpy.context.view_layer.objects:
    o.select_set(o == single)
bpy.context.view_layer.objects.active = single
bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT, "chair_single.fbx"), use_selection=True,
    apply_unit_scale=True, global_scale=1.0, object_types={"MESH"},
    mesh_smooth_type="OFF", add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
bpy.data.objects.remove(single)

if args.render:
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 96
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = os.path.join(OUT, "preview.png")
    bpy.ops.render.render(write_still=True)
print("done")
