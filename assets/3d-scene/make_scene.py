"""Builds the Christmas-tree tray scene (three glass baubles with filament
text, layered paper tree, star, megaphone, clapperboards, frosted branches)
as separate named objects, and writes OBJ (+MTL) and GLB for Cinema 4D.

    python3 make_scene.py            # writes into ./models

Every object is placed from its pixel position in the reference image at
S = 0.05 cm per pixel, so the 1122 x 1402 px picture is a 56.1 x 70.1 cm
flat-lay. Units are centimetres, Y is up, the scene lies on the XZ floor and
is meant to be seen from straight above (image top = -Z).
Needs numpy, trimesh, shapely, mapbox_earcut, pillow, scikit-image.
"""
import os
import sys
import numpy as np
import trimesh
import mapbox_earcut
from shapely.geometry import Polygon, LineString, Point
from shapely.geometry.polygon import orient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "3d-bulbs"))
import make_bulbs as mb                       # noqa: E402  (shared helpers)
from make_bulbs import lathe, tube, lift_crossings, bezier   # noqa: E402
from script_paths import resample             # noqa: E402
from font_paths import label_curves           # noqa: E402

OUT = os.path.join(HERE, "models")
S = 0.05                     # cm per reference-image pixel
IMG_W, IMG_H = 1122, 1402

# name: (base colour RGB 0-1, metallic, roughness, emissive RGB, opacity)
mb.MATERIALS.update({
    "Background_Blue": ((0.02, 0.42, 0.87), 0.0, 0.55, (0, 0, 0), 1.0),
    "Box_Floor":       ((0.03, 0.39, 0.84), 0.0, 0.45, (0, 0, 0), 1.0),
    "Box_Wall":        ((0.30, 0.68, 0.98), 0.0, 0.30, (0, 0, 0), 1.0),
    "Lid_Blue":       ((0.35, 0.76, 1.00), 0.0, 0.40, (0, 0, 0), 1.0),
    "Snow_White":      ((0.90, 0.93, 0.98), 0.0, 0.35, (0, 0, 0), 1.0),
    "Gold":            ((0.97, 0.78, 0.36), 1.0, 0.22, (0, 0, 0), 1.0),
    "Glass_Green":     ((0.25, 0.70, 0.08), 0.0, 0.04, (0, 0, 0), 0.65),
    "Glass_Lime":      ((0.72, 0.92, 0.10), 0.0, 0.04, (0, 0, 0), 0.65),
    "Glass_Teal":      ((0.05, 0.72, 0.72), 0.0, 0.04, (0, 0, 0), 0.65),
    "Filament_Glow":   ((1.00, 0.84, 0.36), 0.0, 0.40, (1.0, 0.76, 0.28), 1.0),
    "Hanger_Wire":     ((1.00, 0.80, 0.36), 0.5, 0.30, (0.6, 0.45, 0.15), 1.0),
    "Megaphone_Blue":  ((0.20, 0.52, 0.95), 0.0, 0.30, (0, 0, 0), 1.0),
    "Megaphone_Light": ((0.58, 0.82, 1.00), 0.0, 0.30, (0, 0, 0), 1.0),
    "Clapper_Navy":    ((0.10, 0.24, 0.55), 0.0, 0.35, (0, 0, 0), 1.0),
    "Clapper_White":   ((0.92, 0.95, 1.00), 0.0, 0.35, (0, 0, 0), 1.0),
    "Silver":          ((0.80, 0.85, 0.92), 1.0, 0.25, (0, 0, 0), 1.0),
    "Pine_Frost":      ((0.62, 0.80, 0.97), 0.0, 0.45, (0, 0, 0), 1.0),
    "Sparkle_Glow":    ((1.00, 1.00, 1.00), 0.0, 0.30, (1.0, 1.0, 1.0), 1.0),
})


# ---------------------------------------------------------------- helpers
def xz(px, py):
    """Reference-image pixel -> world (X, Z) in cm."""
    return np.array([(px - IMG_W / 2) * S, (py - IMG_H / 2) * S])


def poly_px(pts, r_px=0.0):
    """Polygon from image pixels, every corner rounded with radius r_px."""
    p = Polygon([xz(*q) for q in pts])
    if r_px > 0:
        r = r_px * S
        p = p.buffer(r, join_style=1).buffer(-2 * r, join_style=1).buffer(r, join_style=1)
    return orient(p, 1.0)


def ring(poly, step=0.12):
    """Evenly resampled CCW exterior (N, 2) and its inward normals."""
    c = np.asarray(poly.exterior.coords)[:-1]
    c = np.vstack([c, c[:1]])
    seg = np.linalg.norm(np.diff(c, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.arange(0, s[-1], step)
    pts = np.column_stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])])
    tan = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    inward = np.column_stack([-tan[:, 1], tan[:, 0]])
    return pts, inward


def cap_faces(n, base, flip):
    tri = mapbox_earcut.triangulate_float64(np.zeros((0, 2)), np.array([0], np.uint32)) if n == 0 else None
    return tri


def stitch(rings2d, heights, caps=True):
    """Mesh from stacked closed rings (each (N, 2) in XZ) at given heights."""
    n = len(rings2d[0])
    V = np.vstack([np.column_stack([r[:, 0], np.full(n, y), r[:, 1]])
                   for r, y in zip(rings2d, heights)])
    F = []
    for k in range(len(rings2d) - 1):
        a, b = k * n, (k + 1) * n
        i = np.arange(n); j = (i + 1) % n
        F += list(np.column_stack([a + i, a + j, b + j]))
        F += list(np.column_stack([a + i, b + j, b + i]))
    if caps:
        for k in (0, len(rings2d) - 1):
            tri = mapbox_earcut.triangulate_float64(rings2d[k], np.array([n], np.uint32))
            F += list(np.asarray(tri).reshape(-1, 3) + k * n)
    m = trimesh.Trimesh(V, np.array(F), process=False)
    m.merge_vertices()
    m.fix_normals()
    return m


def slab(poly, y0, h, bevel_top=0.4, bevel_bot=0.08, steps=6, step=0.12):
    """Extrude a polygon from y0 to y0+h with rounded (quarter-circle) edges."""
    pts, nin = ring(poly, step)
    prof = []                                    # (inset, y)
    for a in np.linspace(0, np.pi / 2, max(2, steps // 2)):
        prof.append((bevel_bot * (1 - np.sin(a)), y0 + bevel_bot * (1 - np.cos(a))))
    for a in np.linspace(0, np.pi / 2, steps):
        prof.append((bevel_top * (1 - np.cos(a)), y0 + h - bevel_top + bevel_top * np.sin(a)))
    rings2d = [pts + d * nin for d, _ in prof]
    return stitch(rings2d, [y for _, y in prof])


def radial_dome(poly, center, y0, h, n=240, levels=14, puff=1.0):
    """Puffy, inflated solid from a star-shaped outline (rays from center)."""
    c = np.asarray(center)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rad = []
    for t in th:
        d = np.array([np.cos(t), np.sin(t)])
        hit = poly.exterior.intersection(LineString([c, c + d * 100]))
        pts = [hit] if hit.geom_type == "Point" else list(getattr(hit, "geoms", []))
        rad.append(max(Point(c).distance(p) for p in pts))
    rad = np.array(rad)
    dirs = np.column_stack([np.cos(th), np.sin(th)])
    rings2d, ys = [], []
    for a in np.linspace(0, np.pi / 2, levels):          # bottom lip
        if a == 0:
            continue
    # bottom: slightly rounded lip, then dome
    for s, y in [(0.0, y0), (0.94, y0), (1.0, y0 + 0.08 * h)]:
        rings2d.append(c + dirs * (rad * s)[:, None]); ys.append(y)
    for a in np.linspace(0, np.pi / 2, levels)[1:]:
        s = np.cos(a) ** puff
        rings2d.append(c + dirs * (rad * s)[:, None]); ys.append(y0 + 0.08 * h + 0.92 * h * np.sin(a))
    rings2d[0] = c + dirs * 1e-4
    rings2d[-1] = c + dirs * 1e-4
    return stitch(rings2d, ys, caps=True)


def sweep_closed(path2d, nout, profile, y0=0.0):
    """Sweep a closed cross-section (offset_outward, height) along a closed
    XZ loop. Used for the tray rim."""
    n = len(path2d)
    V = []
    for off, y in profile:
        q = path2d + nout * off
        V.append(np.column_stack([q[:, 0], np.full(n, y0 + y), q[:, 1]]))
    m_ = len(profile)
    V = np.vstack(V)
    F = []
    for k in range(m_):
        a, b = k * n, ((k + 1) % m_) * n
        i = np.arange(n); j = (i + 1) % n
        F += list(np.column_stack([a + i, a + j, b + j]))
        F += list(np.column_stack([a + i, b + j, b + i]))
    m = trimesh.Trimesh(V, np.array(F), process=False)
    m.merge_vertices(); m.fix_normals()
    return m


def to_world(local, origin, R):
    return local @ R.T + origin


def rot_to(axis):
    """Rotation matrix taking +Y to the given axis."""
    a = np.array([0, 1.0, 0]); b = np.asarray(axis, float); b /= np.linalg.norm(b)
    v = np.cross(a, b); c = np.dot(a, b)
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3) if c > 0 else np.diag([1, -1, -1.0])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


def moved(m, R=np.eye(3), t=(0, 0, 0)):
    m = m.copy(); m.vertices = m.vertices @ np.asarray(R).T + np.asarray(t); return m


def cat(ms):
    return trimesh.util.concatenate([m for m in ms if m is not None])


# ---------------------------------------------------------------- layout (image px)
# Box: tip and trunk-bottom centre define its (slightly tilted) axis; the
# right half is measured from the image and mirrored for the left half.
BOX_TIP, BOX_BASE = np.array([490.0, 284.0]), np.array([433.0, 1292.0])
BOX_RIGHT = dict(R1=(757, 612), N1=(738, 662), R2=(877, 812), N2=(826, 840),
                 R3=(908, 1140), B1=(648, 1158), T=(612, 1296))
TRUNK_HALF = 183.0
# Lid (same tree shape, lifted off and slid left): where its tip and right
# tier tips land in the image, plus the slope of its tier bottom edges.
LID_FIT = dict(tip=(415, 112), R1=(452, 598), R2=(400, 862), R3=(300, 1178), edge_dir=(-0.89, -0.457),
               left_side_dir=(-178, 62))   # tip -> left tier-1 corner, along the snow cap
BOX_H = 4.5             # box wall height (cm)
SNOW = [(177, 190), (423, 95), (462, 372), (455, 380), (447, 375), (420, 340), (395, 327),
        (370, 320), (335, 312), (305, 300), (285, 285), (267, 260), (250, 235), (225, 215),
        (200, 207), (180, 200)]
STAR = dict(center=(408, 140), R=78, inner=0.50, first=-134)
ORNAMENTS = {   # sphere centre px, radius px, tilt deg (top leans right +), text, text centre px, text width px, junction px, glass
    "Ornament_100000_Manat": dict(c=(567, 595), r=122, tilt=-2.5, label="100000_manat",
                                  tc=(576, 603), tw=215, junction=(572, 543), glass="Glass_Green"),
    "Ornament_26x": dict(c=(672, 880), r=127, tilt=5.0, label="26x",
                         tc=(680, 885), tw=175, junction=(687, 822), glass="Glass_Lime"),
    "Ornament_0pct": dict(c=(450, 1068), r=130, tilt=-2.0, label="0pct",
                          tc=(455, 1060), tw=140, junction=(455, 985), glass="Glass_Teal"),
}
SPARKLES = [(258, 115), (580, 128), (1015, 428), (947, 742), (850, 1250), (562, 1362)]
FLOOR_T = 0.25          # box floor thickness
RIM_W = 0.85            # box wall thickness


# ---------------------------------------------------------------- objects
def background():
    m = trimesh.creation.box(extents=(IMG_W * S + 12, 0.6, IMG_H * S + 12))
    return moved(m, t=(0, -0.3, 0))


def _box_frame():
    a = (BOX_BASE - BOX_TIP) / np.linalg.norm(BOX_BASE - BOX_TIP)
    return a, np.array([a[1], -a[0]])          # axis (down), right


def tree_local():
    """Tier and trunk polygons in tree-local px (u right, v down, tip at 0)."""
    a, p = _box_frame()
    L = {k: np.array([(np.array(v) - BOX_TIP) @ p, (np.array(v) - BOX_TIP) @ a])
         for k, v in BOX_RIGHT.items()}

    def tier(N, R, extra=()):
        """Tier whose sides run through the notch N of the tier above to its
        tip R; its top is cut 70 px above the notch, hidden under that tier."""
        top = N[1] - 70
        t = (top - N[1]) / (R[1] - N[1])
        ut = N[0] + t * (R[0] - N[0])
        return [(-ut, top), (ut, top), tuple(R), *extra, (-R[0], R[1])]
    tw = TRUNK_HALF
    tiers = {
        "Tier_1": [(0, 0), tuple(L["R1"]), (-L["R1"][0], L["R1"][1])],
        "Tier_2": tier(L["N1"], L["R2"]),
        "Tier_3": tier(L["N2"], L["R3"], [(tw, L["B1"][1]), (-tw, L["B1"][1])]),
        "Trunk": [(-tw, L["B1"][1] - 60), (tw, L["B1"][1] - 60), (tw, L["T"][1]), (-tw, L["T"][1])],
    }
    return tiers, L


def box_map(uv):
    a, p = _box_frame()
    uv = np.asarray(uv, float)
    return BOX_TIP + uv[..., :1] * p + uv[..., 1:] * a


def lid_affine():
    """Least-squares affine map tree-local px -> image px for the lid."""
    _, L = tree_local()
    src = {"tip": np.zeros(2), "R1": L["R1"], "R2": L["R2"], "R3": L["R3"]}
    rows, rhs = [], []
    for k, u in src.items():
        x, y = LID_FIT[k]
        rows += [[u[0], u[1], 0, 0, 1, 0], [0, 0, u[0], u[1], 0, 1]]; rhs += [x, y]
    e = np.array(LID_FIT["edge_dir"]); e /= np.linalg.norm(e)
    w = 600.0                                    # A @ (-1, 0) parallel to e
    rows.append([-e[1] * w, 0, e[0] * w, 0, 0, 0]); rhs.append(0)
    f = np.array(LID_FIT["left_side_dir"], float); f /= np.linalg.norm(f)
    d = np.array([-L["R1"][0], L["R1"][1]]); d /= np.linalg.norm(d)
    w2 = 900.0                                   # A @ d parallel to f
    rows.append([d[0] * f[1] * w2, d[1] * f[1] * w2, -d[0] * f[0] * w2, -d[1] * f[0] * w2, 0, 0]); rhs.append(0)
    sol = np.linalg.lstsq(np.array(rows, float), np.array(rhs, float), rcond=None)[0]
    A = np.array([[sol[0], sol[1]], [sol[2], sol[3]]]); b = sol[4:]
    return lambda uv: np.asarray(uv, float) @ A.T + b


def tree_outline(mapper, r_px=22):
    tiers, _ = tree_local()
    u = None
    for pts in tiers.values():
        pg = Polygon([xz(*q) for q in mapper(np.array(pts, float))])
        u = pg if u is None else u.union(pg)
    r = r_px * S
    u = u.buffer(r, join_style=1).buffer(-2 * r, join_style=1).buffer(r, join_style=1)
    return orient(u, 1.0)


def wall(outline, y0, h, w, inward=True):
    """Rounded-top wall swept along an outline (outside face on the outline
    when inward=True)."""
    pts, nin = ring(outline, 0.1)
    c = pts + nin * (w / 2 if inward else -w / 2)
    prof = [(-w / 2, 0.0)]
    for t in np.linspace(np.pi, 0, 13):
        prof.append((w / 2 * np.cos(t), h - w / 2 + w / 2 * np.sin(t)))
    prof.append((w / 2, 0.0))
    return sweep_closed(c, -nin, [(o, y) for o, y in prof[::-1]], y0)


def gift_box():
    outer = tree_outline(box_map)
    outer = orient(outer.buffer(-6 * S + RIM_W / 2, join_style=1), 1.0)   # rim ridge -> outer face
    walls = wall(outer, 0.0, BOX_H, RIM_W)
    floor = slab(outer, 0.0, FLOOR_T, bevel_top=0.05, bevel_bot=0.02)
    return walls, floor


def lid():
    parts = {}
    M = lid_affine()
    tiers, _ = tree_local()
    y0 = BOX_H + 0.05
    outline = tree_outline(M)
    parts["Lid_Skirt"] = (wall(outline, y0 - 1.7, 1.75, 0.6), "Lid_Blue")
    order = [("Trunk", 0), ("Tier_3", 0), ("Tier_2", 1), ("Tier_1", 2)]
    for name, k in order:
        pg = poly_px([tuple(q) for q in M(np.array(tiers[name], float))], 30)
        parts["Lid_" + name] = (slab(pg, y0 + 1.2 * k, 1.2, bevel_top=0.5, bevel_bot=0.1), "Lid_Blue")
    top = y0 + 3 * 1.2
    snow = poly_px(SNOW, 9)
    parts["Lid_Snow_Cap"] = (slab(snow, top, 1.2, bevel_top=0.5, bevel_bot=0.1), "Snow_White")
    cx, cy = STAR["center"]
    pts = []
    for k in range(10):
        ang = np.radians(STAR["first"] + 36 * k)
        r = STAR["R"] * (1 if k % 2 == 0 else STAR["inner"])
        pts.append((cx + r * np.cos(ang), cy + r * np.sin(ang)))
    star = poly_px(pts, 0)
    rr = 11 * S
    star = orient(star.buffer(-rr, join_style=1).buffer(2 * rr, join_style=1).buffer(-rr, join_style=1), 1.0)
    parts["Star"] = (radial_dome(star, xz(cx, cy), top + 1.2, 1.9, puff=0.8), "Gold")
    return parts


def snowflake(phi0, ymid, rc, size=0.32, wire=0.028):
    """Small raised snowflake on a cylinder of radius rc around local Y."""
    segs = []
    for k in range(3):
        a = np.radians(90 + 60 * k)
        d = np.array([np.cos(a), np.sin(a)])
        segs.append((-d * size, d * size))
        for s in (-1, 1):                          # little V branches
            base = d * size * 0.55 * s
            for b in (-1, 1):
                bd = np.array([np.cos(a + b * np.radians(45)), np.sin(a + b * np.radians(45))]) * s
                segs.append((base, base + bd * size * 0.32))
    ms = []
    for p, q in segs:
        t = np.linspace(0, 1, 6)[:, None]
        uv = p + (q - p) * t
        ang = phi0 + uv[:, 0] / rc
        P = np.column_stack([(rc + 0.02) * np.sin(ang), ymid + uv[:, 1], (rc + 0.02) * np.cos(ang)])
        ms.append(tube(P, wire, 6))
    return cat(ms)


def ornament(name, cfg):
    R = cfg["r"] * S
    th = 0.32
    # local frame: x right, y up (image up), z toward the camera (world +Y)
    glass = cat([trimesh.creation.icosphere(5, R),
                 trimesh.creation.icosphere(5, R - th)])
    glass.faces[len(glass.faces) // 2:] = glass.faces[len(glass.faces) // 2:][:, ::-1]
    # gold cap with rims, sitting on the sphere
    rc, hc = 2.05, 2.25
    yb = np.sqrt(R ** 2 - rc ** 2) - 0.15
    yt = yb + hc
    prof = [(0.0, yt + 0.35), (0.45, yt + 0.33), (rc * 0.72, yt + 0.22), (rc + 0.08, yt + 0.02),
            (rc + 0.12, yt - 0.10), (rc + 0.12, yt - 0.30), (rc, yt - 0.36), (rc, yb + 0.36),
            (rc + 0.14, yb + 0.30), (rc + 0.14, yb + 0.06), (rc - 0.05, yb), (0.0, yb)]
    cap = lathe(prof, 96); cap.merge_vertices(); cap.fix_normals()
    flakes = cat([snowflake(np.radians(a), (yb + yt) / 2, rc) for a in range(0, 360, 45)])
    loop_r, loop_w = 0.9, 0.14
    a = np.linspace(0, 2 * np.pi, 97)
    loop = tube(np.column_stack([loop_r * np.sin(a), yt + 0.35 + loop_r - 0.12 + loop_r * np.cos(a),
                                 np.zeros_like(a)]), loop_w, 16, cap=False)
    # filament text in the centre plane
    W = None
    pieces, leads = [], []
    curves = label_curves(cfg["label"])
    allp = np.vstack([c for c, _, _ in curves])
    H = cfg["tw"] * S / np.ptp(allp[:, 0])
    off = np.array([(cfg["tc"][0] - cfg["c"][0]) * S, (cfg["c"][1] - cfg["tc"][1]) * S])
    wire_r = 0.065
    for c, lead, zoff in curves:
        lead_pt = c[lead] * H if lead is not None else None
        p = resample(c * H, wire_r * 0.8)
        z, _ = lift_crossings(p, wire_r)
        P = np.column_stack([p[:, 0] + off[0], p[:, 1] + off[1], z])
        pieces.append(P)
        if lead_pt is not None:
            leads.append(P[int(np.argmin(np.linalg.norm(p - lead_pt, axis=1)))])
    fil = cat([tube(P, wire_r, 12) for P in pieces])
    J = np.array([(cfg["junction"][0] - cfg["c"][0]) * S, (cfg["c"][1] - cfg["junction"][1]) * S, 0.0])
    hang = [tube(np.linspace([0, yb + 0.05, 0], J, 30), 0.045, 10)]
    for L in leads:
        mid = (J + L) / 2 + np.array([0, -0.15, 0.0])
        hang.append(tube(bezier(J, J + (mid - J) * 0.7, L + (mid - L) * 0.7, L, 40), 0.04, 10))
    knot = trimesh.creation.icosphere(3, 0.16); knot.apply_translation(J)
    hang.append(knot)

    t = np.radians(cfg["tilt"])
    Rm = np.array([[np.cos(t), np.sin(t), 0], [-np.sin(t), np.cos(t), 0], [0, 0, 1.0]])
    X, Z = xz(*cfg["c"])
    Yc = FLOOR_T + R
    # local (x, y, z) -> world (X + x', Yc + z, Z - y')
    M = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.0]]) @ Rm
    T = np.array([X, Yc, Z])
    out = {
        name + "_Glass": (moved(glass, M, T), cfg["glass"]),
        name + "_Cap": (moved(cat([cap, flakes]), M, T), "Gold"),
        name + "_Loop": (moved(loop, M, T), "Gold"),
        name + "_Filament": (moved(fil, M, T), "Filament_Glow"),
        name + "_Hanger": (moved(cat(hang), M, T), "Hanger_Wire"),
    }
    return out


def megaphone():
    L, r_m, r_b = 8.4, 4.05, 1.28
    ys = np.linspace(0, L, 40)
    rad = r_b + (r_m - r_b) * (ys / L) ** 1.7
    outer = [(0.0, -1.7), (0.9, -1.68), (1.25, -1.5), (1.36, -1.2), (1.36, -0.05)]
    outer += list(zip(rad, ys))
    lip = [(r_m + 0.12, L + 0.05), (r_m + 0.08, L + 0.22), (r_m - 0.08, L + 0.25), (r_m - 0.2, L + 0.1)]
    inner = list(zip(rad[::-1] - 0.2, ys[::-1] - 0.0))
    inner = [(r, y) for r, y in inner if y > 0.7] + [(r_b - 0.25, 0.7), (0.0, 0.7)]
    prof = outer + lip + inner
    body = lathe(prof[::-1], 96); body.merge_vertices(); body.fix_normals()
    # the light-blue inside of the horn is the same lathe offset slightly in
    inside = lathe([(r - 0.01, y) for r, y in inner[:-2]] + [(0.0, 0.71)], 96)
    driver = lathe([(0.0, 2.3), (0.45, 2.28), (0.58, 2.15), (0.6, 0.72), (0.0, 0.72)], 48)
    for m in (inside, driver):
        m.merge_vertices(); m.fix_normals()
    axis_img = np.array([0.54, 0.84]); axis_img /= np.linalg.norm(axis_img)
    alpha = np.radians(43)
    axis = np.array([axis_img[0] * np.sin(alpha), np.cos(alpha), axis_img[1] * np.sin(alpha)])
    Rm = rot_to(axis)
    # spin around the axis so the handle points to the image left
    mouth = xz(928, 570)
    mouth3 = np.array([mouth[0], 0.0, mouth[1]])
    back = mouth3 - axis * L
    lift = 1.45 - back[1]
    T = np.array([back[0], back[1] + lift, back[2]])
    parts = {
        "Megaphone_Horn": (moved(body, Rm, T), "Megaphone_Blue"),
        "Megaphone_Horn_Inside": (moved(inside, Rm, T), "Megaphone_Light"),
        "Megaphone_Driver": (moved(driver, Rm, T), "Gold"),
    }
    # handle: horizontal bar from the back of the horn to the left
    A = np.array([*xz(842, 503)]); E = np.array([*xz(762, 516)])
    yA = T[1] + 0.2
    a3 = np.array([A[0], yA, A[1]]); e3 = np.array([E[0], 0.75, E[1]])
    d = (e3 - a3) / np.linalg.norm(e3 - a3)
    n_ = np.linalg.norm(e3 - a3)
    h_prof = [(0.0, n_ + 0.05), (0.45, n_), (0.62, n_ - 0.25), (0.62, 0.0), (0.0, -0.2)]
    handle = lathe(h_prof, 48); handle.merge_vertices(); handle.fix_normals()
    collar = lathe([(0.0, 1.6), (0.74, 1.6), (0.78, 1.4), (0.78, 0.95), (0.74, 0.75), (0.0, 0.75)], 48)
    collar.merge_vertices(); collar.fix_normals()
    Rh = rot_to(d)
    parts["Megaphone_Handle"] = (moved(handle, Rh, a3), "Megaphone_Light")
    parts["Megaphone_Collar"] = (moved(collar, Rh, a3), "Gold")
    return parts


def clapperboard(prefix, corner_px, angle_deg, open_deg=14, W=15.0, H=11.5):
    """Board with chalk lines and a striped clapper. corner_px is the board's
    top-left (hinge) corner in the image; angle rotates clockwise on screen."""
    a = np.radians(angle_deg)
    O = xz(*corner_px)
    Rt = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])

    def P(pts):                                   # local (u right, v down) cm -> world XZ
        return orient(Polygon([O + Rt @ np.array(p) for p in pts]), 1.0)
    board = slab(P([(0, 0), (W, 0), (W, H), (0, H)]).buffer(-0.2, join_style=1).buffer(0.2, join_style=1),
                 0.0, 1.1, bevel_top=0.25, bevel_bot=0.05)
    chalk = cat([slab(P(q), 1.1, 0.06, bevel_top=0.02, bevel_bot=0.0) for q in [
        [(0.8, 3.6), (W - 0.6, 3.6), (W - 0.6, 3.82), (0.8, 3.82)],
        [(0.8, 7.0), (W - 0.6, 7.0), (W - 0.6, 7.22), (0.8, 7.22)],
        [(W * 0.55, 3.82), (W * 0.55 + 0.22, 3.82), (W * 0.55 + 0.22, 7.0), (W * 0.55, 7.0)]]])
    whites, navies = [], []

    def stick(v0, v1, y0, rot):
        ca, sa = np.cos(rot), np.sin(rot)
        def T(u, v):                              # rotate around the hinge (0, v1)
            return (u * ca - (v - v1) * sa, v1 + u * sa + (v - v1) * ca)
        sw, slant = 1.45, 0.9
        u = 0.0; k = 0
        while u < W:
            u2 = min(u + sw, W)
            q = [T(max(u, 0), v1), T(u2, v1), T(min(u2 + slant, W), v0), T(min(u + slant, W), v0)]
            if u == 0:
                q[3] = T(0, v0)
            (whites if k % 2 == 0 else navies).append(slab(P(q), y0, 1.0, bevel_top=0.12, bevel_bot=0.03))
            u = u2; k += 1
    stick(-1.5, -0.1, 0.0, 0.0)                               # fixed stick
    stick(-3.0, -1.6, 0.25, -np.radians(open_deg))            # hinged, opened
    screws = []
    for u, v in [(0.7, -0.8), (2.4, -0.8)]:
        s = trimesh.creation.cylinder(0.32, 0.3, sections=24)
        s.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        X, Z = O + Rt @ np.array([u, v])
        s.apply_translation([X, 1.1, Z]); screws.append(s)
    return {
        prefix + "_Board": (cat([board] + navies), "Clapper_Navy"),
        prefix + "_Stripes": (cat(whites), "Clapper_White"),
        prefix + "_Chalk": (chalk, "Clapper_White"),
        prefix + "_Screws": (cat(screws), "Silver"),
    }


def needle_branch(stem_px, y=1.0, needle=(2.2, 3.4), spacing=0.32, seed=0, spread=(35, 70)):
    rng = np.random.default_rng(seed)
    st = np.array([xz(*p) for p in stem_px])
    st = resample(st, 0.08)
    ms = [tube(np.column_stack([st[:, 0], np.full(len(st), y), st[:, 1]]), 0.09, 8)]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(st, axis=0), axis=1))])
    for d in np.arange(0.3, s[-1], spacing):
        i = int(np.searchsorted(s, d)); i = min(i, len(st) - 2)
        t = st[i + 1] - st[i]; t /= np.linalg.norm(t)
        for side in (-1, 1):
            for _ in range(2):
                ang = np.radians(rng.uniform(*spread)) * side
                dvec = np.array([t[0] * np.cos(ang) - t[1] * np.sin(ang), t[0] * np.sin(ang) + t[1] * np.cos(ang)])
                ln = rng.uniform(*needle) * (0.55 + 0.45 * min(1, (s[-1] - d) / 4 + 0.3))
                p0 = np.array([st[i][0], y, st[i][1]])
                p2 = p0 + np.array([dvec[0] * ln, rng.uniform(-0.2, 0.5), dvec[1] * ln])
                p1 = (p0 + p2) / 2 + np.array([0, 0.15, 0])
                ms.append(tube(bezier(p0, p1, p1, p2, 6), rng.uniform(0.05, 0.07), 5))
    return cat(ms)


def leaf_spray(base_px, leaves, y=1.2):
    """Frosted lance-shaped leaves: (tip_px, width_px) from a common stem."""
    ms = []
    b = xz(*base_px)
    for tip, wpx in leaves:
        t = xz(*tip)
        d = t - b; ln = np.linalg.norm(d); d /= ln
        nrm = np.array([-d[1], d[0]])
        u = np.linspace(0, 1, 24)
        w = wpx * S / 2 * np.sin(np.pi * np.clip(u * 1.02, 0, 1)) ** 0.8
        start = b + d * ln * 0.12
        axis = start[None, :] + d[None, :] * (ln * 0.88 * u)[:, None]
        outline = np.vstack([axis + nrm * w[:, None], (axis - nrm * w[:, None])[::-1]])
        poly = orient(Polygon(outline).buffer(0), 1.0)
        m = slab(poly, y, 0.16, bevel_top=0.07, bevel_bot=0.02, steps=4, step=0.1)
        # curl the leaf up slightly toward its tip
        dist = (m.vertices[:, [0, 2]] - start) @ d
        m.vertices[:, 1] += 0.5 * np.clip(dist / ln, 0, 1) ** 2
        ms.append(m)
        ms.append(tube(np.array([[*[b[0]], y + 0.05, b[1]], [start[0] + d[0] * ln * 0.5, y + 0.12,
                                                             start[1] + d[1] * ln * 0.5]]), 0.06, 6))
    return cat(ms)


def branches():
    top = leaf_spray((600, 118), [((452, 45), 34), ((470, 5), 30), ((520, -10), 30), ((548, 85), 30),
                                  ((585, -15), 32), ((640, -5), 34), ((690, 30), 32), ((735, 70), 30),
                                  ((660, 95), 28), ((520, 60), 28)], y=1.5)
    right1 = needle_branch([(1140, 640), (1080, 665), (1030, 680), (985, 688)], y=1.6, seed=1)
    right1b = leaf_spray((1150, 760), [((1085, 700), 34), ((1090, 790), 32), ((1110, 690), 30)], y=1.2)
    right2 = needle_branch([(1140, 965), (1060, 1000), (990, 1040), (935, 1065)], y=1.6, seed=2)
    right2b = needle_branch([(1140, 1060), (1080, 1100), (1040, 1125)], y=1.3, seed=3)
    return {"Branch_Top": (top, "Pine_Frost"),
            "Branch_Right_Upper": (cat([right1, right1b]), "Pine_Frost"),
            "Branch_Right_Lower": (cat([right2, right2b]), "Pine_Frost")}


def sparkles():
    ms = []
    for px, py in SPARKLES:
        X, Z = xz(px, py)
        core = trimesh.creation.icosphere(2, 0.13); core.apply_translation([X, 0.3, Z])
        ms.append(core)
        for ang in (0, 90):                       # four tiny rays
            a = np.radians(ang)
            d = np.array([np.cos(a), 0, np.sin(a)]) * 0.38
            ms.append(tube(np.array([[X, 0.3, Z] - d, [X, 0.3, Z] + d]), 0.035, 6))
    return {"Sparkles": (cat(ms), "Sparkle_Glow")}


def build():
    parts = {"Background": (background(), "Background_Blue")}
    walls, floor = gift_box()
    parts["Box_Floor"] = (floor, "Box_Floor")
    parts["Box_Walls"] = (walls, "Box_Wall")
    parts.update(lid())
    for name, cfg in ORNAMENTS.items():
        parts.update(ornament(name, cfg))
    parts.update(megaphone())
    parts.update(clapperboard("Clapper_Right", (918, 1262), -9.5))
    W = 15.0
    a = np.radians(33)
    tr = np.array([78, 1302.0])                         # left board's top-right corner
    tl = tr - np.array([np.cos(a), np.sin(a)]) * W / S
    parts.update(clapperboard("Clapper_Left", tuple(tl), 33))
    parts.update(branches())
    parts.update(sparkles())
    return parts


def write_glb(path, parts):
    """GLB with colours converted from sRGB (as listed above) to linear."""
    lin = lambda c: [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    scene = trimesh.Scene()
    for name, (m, mat) in parts.items():
        col, metal, rough, emis, opac = mb.MATERIALS[mat]
        mm = m.copy()
        mm.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=mat, baseColorFactor=[*lin(col), opac], metallicFactor=metal,
            roughnessFactor=rough, emissiveFactor=lin(emis),
            alphaMode="BLEND" if opac < 1 else "OPAQUE", doubleSided=False))
        scene.add_geometry(mm, node_name=name, geom_name=name)
    scene.export(path, include_normals=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    for m, _ in parts.values():
        m.merge_vertices()
    mb.write_obj(os.path.join(OUT, "christmas_tray_scene.obj"), parts)
    write_glb(os.path.join(OUT, "christmas_tray_scene.glb"), parts)
    print("%d objects, %d triangles" % (len(parts), sum(len(m.faces) for m, _ in parts.values())))


if __name__ == "__main__":
    main()
